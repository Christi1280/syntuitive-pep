from functools import wraps
from time import time
from datetime import datetime, timezone
from secrets import token_urlsafe
import hashlib
import os
import re
import sqlite3

from flask import Blueprint, abort, current_app, request, session, redirect, url_for, flash
from flask_login import LoginManager, current_user
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.orm.exc import StaleDataError
from sqlalchemy.exc import IntegrityError

from .models import db, Account, Event, Audit, Throttle, Ticket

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
    user = Account.query.join(Ticket).filter(Account.id==int(number), Ticket.purpose=="session",
        Ticket.used.is_(False), Ticket.expires>time(), Ticket.digest==hashlib.sha256(nonce.encode()).hexdigest()).first()
    if user and user.enabled and user.verified and str(user.epoch) == epoch:
        return user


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


def record(uid, message, notice=False, key=None):
    if uid and (not key or not Event.query.filter_by(dedup=key).first()):
        db.session.add(Event(user_id=uid, message=message, notice=notice, dedup=key))


def saved(message, endpoint="dashboard", **params):
    db.session.commit()
    if message:
        flash(message)
    target = url_for("portal." + endpoint, **params)
    if request.endpoint in ("portal.mark","portal.builder") and request.headers.get("X-Editor")=="save":
        return {"next":target}
    return redirect(target, code=303)


def limit(bucket, maximum=15):
    now = time()
    raw = f"{bucket}:{request.remote_addr}:{int(now // 600)}"
    key = hashlib.sha256(raw.encode()).hexdigest()
    if db.engine.dialect.name == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    else:
        from sqlalchemy.dialects.sqlite import insert
    statement = insert(Throttle).values(id=key, expires=now+600, count=1)
    count = db.session.scalar(statement.on_conflict_do_update(
        index_elements=[Throttle.id], set_={"count":Throttle.count+1}).returning(Throttle.count))
    db.session.commit()
    if count > maximum:
        abort(429, "Please wait a few minutes before trying again.")


@portal.before_request
def protect_forms():
    if request.method == "POST":
        csrf.protect()
        if request.endpoint in {"portal.login", "portal.register", "portal.recover"}:
            limit(request.endpoint, 150)
            limit(request.endpoint+":"+value("username",40).lower())
        elif request.endpoint in {"portal.ticket", "portal.join", "portal.settings"}:
            limit(request.endpoint, 150)
            limit(request.endpoint+":"+session["csrf_token"])
        elif request.endpoint in {"portal.admin", "portal.school", "portal.builder","portal.mark"}:
            limit(request.endpoint+":"+session["csrf_token"], 120)


@portal.after_request
def privacy(response):
    response.cache_control.no_store = True
    # HTTPS CSRF checks require the origin. Keep confirmation codes out of referrers.
    response.headers["Referrer-Policy"] = "strict-origin"
    return response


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


def setup(app, local):
    app.config.setdefault("SQLALCHEMY_DATABASE_URI", "sqlite://" if app.testing else os.getenv("DATABASE_URL") or "sqlite://")
    app.config.setdefault("DEVELOPMENT", local)
    app.config.setdefault("PUBLIC_URL", os.getenv("PUBLIC_URL", "http://127.0.0.1:5000"))
    app.config.update(WTF_CSRF_CHECK_DEFAULT=False, SQLALCHEMY_TRACK_MODIFICATIONS=False)
    app.config["MAX_CONTENT_LENGTH"] = 2_000_000
    db.init_app(app)
    Migrate(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    from . import errors, titles, auth, rooms, builder, learning, dashboards, commands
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

    @app.after_request
    def headers(response):
        if request.endpoint != "static" and current_user.is_authenticated:
            response.cache_control.no_store = True
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        return response
