from functools import wraps
from time import time
from datetime import datetime, timezone
import base64
import hashlib
import os
import re
import sqlite3

from flask import Blueprint, abort, current_app, g, request, session, redirect, url_for, flash
from flask_login import LoginManager, current_user
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import event, or_
from sqlalchemy.engine import Engine
from sqlalchemy.orm.exc import StaleDataError
from sqlalchemy.exc import DataError, IntegrityError

from . import assets, policies
from .models import db, Account, Audit, Throttle, Ticket

portal = Blueprint("portal", __name__)
login_manager = LoginManager()
csrf = CSRFProtect()


@event.listens_for(Engine, "connect")
def sqlite_integrity(connection, _):
    if isinstance(connection, sqlite3.Connection):
        connection.execute("PRAGMA foreign_keys=ON")


@login_manager.user_loader
def identify(value):
    number, _, epoch = value.partition(":")
    nonce = session.get("login_nonce")
    if not nonce or not number.isdigit():
        return None
    now = time()
    found = db.session.query(Account, Ticket).join(Ticket, Ticket.user_id==Account.id).filter(
        Account.id==int(number), Ticket.purpose=="session", Ticket.used.is_(False), Ticket.expires>now,
        or_(Ticket.seen.is_(None), Ticket.seen>now-idle_limit()),
        Ticket.digest==hashlib.sha256(nonce.encode()).hexdigest()).first()
    if not found:
        return None
    user, ticket = found
    if user.enabled and user.verified and not user.hold and str(user.epoch) == epoch:
        g.session_ticket = ticket
        return user


def idle_limit():
    return current_app.config["SESSION_IDLE_MINUTES"]*60


# Requests a page makes by itself. They must not keep an abandoned session alive.
UNATTENDED = {"static", "health", "portal.session_state", "assessment.status"}


def keep_session():
    """Note that someone is still here. Once a minute is enough, and it never extends the absolute limit."""
    if request.endpoint in UNATTENDED or "X-Background" in request.headers or not current_user.is_authenticated:
        return
    ticket, now = g.get("session_ticket"), time()
    if ticket and (ticket.seen or 0) < now-60:
        Ticket.query.filter_by(id=ticket.id).update({"seen":now}, synchronize_session=False)
        db.session.commit()
        ticket.seen = now


def role(*allowed):
    def decorate(fn):
        @wraps(fn)
        def require(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("portal.login"))
            if allowed and current_user.role not in allowed:
                abort(403)
            return fn(*args, **kwargs)
        return require
    return decorate


def student():
    if current_user.is_authenticated and current_user.role == "student":
        return current_user.id


def value(name, limit=100, optional=False):
    raw = request.form.get(name, "").strip()
    if len(raw) > limit or (not optional and not raw) or "\x00" in raw:
        abort(400, f"Check the {name.replace('_', ' ')} field.")
    return raw


def number(name, low=1, high=2147483647):
    n = request.form.get(name, type=int)
    if n is None or not low <= n <= high:
        abort(400, f"Invalid {name}.")
    return n


def audit(action, actor=None):
    db.session.add(Audit(actor_id=actor or (current_user.id if current_user and current_user.is_authenticated else None),
                         action=action))


def saved(message, endpoint="dashboard", **params):
    db.session.commit()
    if message:
        flash(message)
    target = url_for("portal." + endpoint, **params)
    if editor_save():
        return {"next":target}
    return redirect(target, code=303)


def editor_save():
    """The builder and marking pages save in the background and follow the address in the reply."""
    return request.endpoint in ("portal.mark","portal.builder") and request.headers.get("X-Editor")=="save"


def limit(bucket, maximum=15, everywhere=False):
    """Count one try in this ten-minute window and refuse it once there are too many. Returns the counter."""
    key, count = attempt(bucket, everywhere)
    if count > maximum:
        abort(429, "Please wait a few minutes before trying again.")
    return key


def forgive(keys):
    """Take back tries that turned out to be genuine."""
    Throttle.query.filter(Throttle.id.in_(keys), Throttle.count>0).update(
        {"count":Throttle.count-1}, synchronize_session=False)


def attempt(bucket, everywhere=False):
    now = time()
    raw = f"{bucket}:{'' if everywhere else request.remote_addr}:{int(now // 600)}"
    key = hashlib.sha256(raw.encode()).hexdigest()
    if db.engine.dialect.name == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    else:
        from sqlalchemy.dialects.sqlite import insert
    statement = insert(Throttle).values(id=key, expires=now+600, count=1)
    count = db.session.scalar(statement.on_conflict_do_update(
        index_elements=[Throttle.id], set_={"count":Throttle.count+1}).returning(Throttle.count))
    db.session.commit()
    return key, count


@portal.before_request
def protect_forms():
    if request.method == "POST":
        if request.endpoint == "portal.session_state" and request.headers.get("X-Active") == "1":
            # Another site cannot send this header, and all the request does is keep the visitor's own session open.
            return
        csrf.protect()
        if request.endpoint == "portal.contact":
            # A whole school can share one address. auth.guess() limits wrong passwords here and at login.
            limit(request.endpoint, 600)
        elif request.endpoint == "portal.privacy_request":
            limit(request.endpoint, 30)
            limit(request.endpoint+":"+session["csrf_token"], 5)
        elif request.endpoint in {"portal.register", "portal.recover"}:
            limit(request.endpoint, 150)
            username = value("username",40).lower()
            limit(request.endpoint+":"+username)
            limit(request.endpoint+":all:"+username, 100, everywhere=True)
        elif request.endpoint in {"portal.ticket", "portal.join", "portal.settings", "portal.privacy_confirm", "portal.privacy_export"}:
            limit(request.endpoint, 150)
            limit(request.endpoint+":"+session["csrf_token"])
        elif request.endpoint in {"portal.admin", "portal.school", "portal.builder","portal.mark",
                                  "portal.privacy", "portal.privacy_case", "portal.privacy_consent"}:
            limit(f"{request.endpoint}:{current_user.get_id()}", 120)


@portal.after_request
def privacy(response):
    response.cache_control.no_store = True
    # HTTPS CSRF checks require the origin. Keep confirmation codes out of referrers.
    response.headers["Referrer-Policy"] = "strict-origin"
    return response


@portal.app_template_filter("audit_text")
def audit_text(action):
    """Marks belong to the classroom's teacher. Administrators see that marking happened, not the scores."""
    return re.sub(r"^(Released \d+|(?:save|finalize) marking \d+)\b.*", r"\1", action, flags=re.S)


@portal.app_template_filter("when")
def when(timestamp):
    return datetime.fromtimestamp(timestamp - 18000, timezone.utc).strftime("%d %b %Y, %I:%M %p").replace(", 0", ", ").lstrip("0") if timestamp else ""


@portal.app_template_filter("ago")
def ago(timestamp):
    """Name the day in Jamaican time. Recent days are easier to scan than full dates."""
    if not timestamp:
        return ""
    at,today = [datetime.fromtimestamp(t - 18000, timezone.utc) for t in (timestamp,time())]
    days = (today.date() - at.date()).days
    if days < 1:
        return "Today, " + at.strftime("%I:%M %p").lstrip("0")
    if days < 31:
        return "Yesterday" if days == 1 else f"{days} days ago"
    return at.strftime("%d %b" if at.year == today.year else "%d %b %Y").lstrip("0")


@portal.app_template_filter("percent")
def percent(score):
    """One decimal place at most, and none for whole numbers."""
    return f"{round(score, 1):g}%"


@portal.app_template_filter("short_title")
def short_title(title):
    """Drop the grade and subject prefix where the interface already shows them."""
    return re.sub(r"^Grade \d+ ", "", title.split(" — ", 1)[-1])


def content_policies(app):
    """Pages run only our own files. The exported Unity player also needs its one inline script and WebAssembly."""
    shared = "default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'self'"
    with app.open_resource("static/games/pep-space-race/index.html") as page:
        # Browsers normalize line endings before hashing, so a checkout with CRLF still matches.
        scripts = re.findall(rb"<script>(.*?)</script>", page.read().replace(b"\r\n", b"\n"), re.S)
    hashes = " ".join(f"'sha256-{base64.b64encode(hashlib.sha256(s).digest()).decode()}'" for s in scripts)
    return (f"{shared}; style-src 'self'; style-src-attr 'unsafe-inline'",
            f"{shared}; script-src 'self' 'wasm-unsafe-eval' {hashes}")


def setup(app, local):
    app.config.setdefault("SQLALCHEMY_DATABASE_URI", "sqlite://" if app.testing else os.getenv("DATABASE_URL") or "sqlite://")
    app.config.setdefault("DEVELOPMENT", local)
    app.config.setdefault("PUBLIC_URL", os.getenv("PUBLIC_URL", "http://127.0.0.1:5000"))
    app.config.update(WTF_CSRF_CHECK_DEFAULT=False, SQLALCHEMY_TRACK_MODIFICATIONS=False)
    app.config["MAX_CONTENT_LENGTH"] = 2_000_000
    # Form tokens last as long as the session they belong to, so a long edit can still be saved.
    app.config.setdefault("WTF_CSRF_TIME_LIMIT", None)
    policies.configure(app)
    db.init_app(app)
    Migrate(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    from . import errors, titles, auth, rooms, builder, learning, dashboards, privacy, commands
    app.register_blueprint(portal)
    app.extensions["outbox"] = []
    if app.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite:"):
        with app.app_context():
            from weakref import finalize
            finalize(app, db.engine.dispose)
            db.create_all()

    errors.register(app)

    @app.get("/health")
    def health():
        db.session.execute(db.select(Account.id).limit(1))
        return {"status": "ok"}

    @app.errorhandler(StaleDataError)
    @app.errorhandler(IntegrityError)
    def conflict(error):
        db.session.rollback()
        message = "The record changed or already exists. Refresh and try again."
        return errors.page(409) if errors.wants_page() else message, 409

    @app.errorhandler(DataError)
    def unreadable(error):
        """An ID beyond the column's range, or a NUL in a search, is a bad request. Anything else is a fault."""
        state = getattr(error.orig, "sqlstate", None)
        if state not in (None, "22003"):
            app.logger.error("Unreadable data in %s (%s)", request.endpoint, state)
            errors.log_failure()
            return (errors.page(500) if errors.wants_page() else "We could not complete your request."), 500
        db.session.rollback()
        return (errors.page(404) if errors.wants_page() else "Not found."), 404

    app.before_request(keep_session)
    assets.register(app)
    page_policy, game_policy = content_policies(app)

    @app.after_request
    def headers(response):
        if request.endpoint == "static":
            # An address that names the exact version of a file never needs checking again.
            if response.status_code in (200,304) and "v" in request.args and request.args["v"] == assets.version(app, request.view_args["filename"]):
                response.cache_control.no_cache = None
                response.cache_control.public, response.cache_control.max_age, response.cache_control.immutable = True, 31536000, True
        elif current_user.is_authenticated:
            response.cache_control.no_store = True
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["Permissions-Policy"] = "camera=(), geolocation=(), microphone=()"
        response.headers.setdefault("Content-Security-Policy",
            game_policy if request.path.startswith("/static/games/") else page_policy)
        return response
