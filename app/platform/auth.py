import hashlib
import os
import re
import smtplib
import ssl
from email.message import EmailMessage
from secrets import token_urlsafe
from time import time

from email_validator import validate_email, EmailNotValidError
from flask import abort, current_app, render_template, request, session, redirect, url_for
from flask_login import login_user, logout_user, current_user
from werkzeug.exceptions import BadRequest
from werkzeug.security import generate_password_hash, check_password_hash

from .core import portal, role, value, number, saved, audit
from .models import db, Account, Ticket, Consent

DUMMY = generate_password_hash(token_urlsafe())


def password():
    raw = request.form.get("password", "")
    if not 12 <= len(raw) <= 128:
        abort(400, "Use a password of 12 to 128 characters.")
    return generate_password_hash(raw)


def digest(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def issue_session(user):
    nonce = token_urlsafe(32)
    db.session.add(Ticket(user_id=user.id, purpose="session", digest=digest(nonce),
                          expires=time()+current_app.permanent_session_lifetime.total_seconds()))
    return nonce


def revoke_session():
    nonce = session.get("login_nonce")
    if nonce:
        Ticket.query.filter_by(purpose="session",digest=digest(nonce)).update({"used":True})


def send_ticket(user, purpose):
    code = token_urlsafe(32)
    db.session.add(Ticket(user_id=user.id, digest=digest(code), purpose=purpose,
                          expires=time() + (86400 if purpose == "verify" else 1800)))
    link = current_app.config["PUBLIC_URL"].rstrip("/") + url_for(".ticket", code=code)
    message = EmailMessage()
    message["To"] = user.email
    message["From"] = os.getenv("MAIL_FROM", "development@localhost")
    message["Subject"] = "Syntech Academy account confirmation"
    message.set_content(f"Account {user.username}. Open this private link to {purpose} the account. "
                        f"Ignore it if you did not request this.\n{link}")
    if current_app.testing or current_app.config["DEVELOPMENT"]:
        current_app.extensions["outbox"].append((user.email, link))
        if not current_app.testing:
            from pathlib import Path
            folder = Path(current_app.instance_path)
            folder.mkdir(exist_ok=True)
            with (folder / "mail.local").open("a", encoding="utf8") as f:
                f.write(f"Development only {user.email} {link}\n")
    else:
        with smtplib.SMTP_SSL(os.environ["SMTP_HOST"], int(os.getenv("SMTP_PORT", "465")),
                              context=ssl.create_default_context(), timeout=10) as smtp:
            smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
            smtp.send_message(message)


def confirmation():
    message = "If eligible, the account contact will receive a private link."
    if current_app.config["DEVELOPMENT"]:
        message = "Development only. Check the local outbox for eligible accounts. No email was sent."
    return saved(message, "login")


@portal.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        try:
            return create_account()
        except BadRequest as error:
            # Keep what was typed so one mistake does not empty the form.
            return render_template("account.html", title="Sign up", error=error.description), 400
    return render_template("account.html", title="Sign up")


def create_account():
    username = value("username", 40).lower()
    kind = value("role")
    if not re.fullmatch("[a-z0-9_-]{4,40}", username) or kind not in ("student", "teacher"):
        abort(400, "Choose a valid username and account type.")
    try:
        address = validate_email(value("email", 254), check_deliverability=False).normalized
    except EmailNotValidError:
        abort(400, "Enter a valid contact email.")
    user = Account(username=username, name=value("name", 60), email=address, role=kind,
                   grade=number("grade", 4, 6) if kind == "student" else None, password=password())
    if not Account.query.filter_by(username=username).first():
        db.session.add(user)
        db.session.flush()
        send_ticket(user, "verify")
    return confirmation()


@portal.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = Account.query.filter_by(username=value("username", 40).lower()).first()
        valid = check_password_hash(user.password if user else DUMMY, request.form.get("password", "")[:129])
        if not valid or not user or not user.enabled or not user.verified:
            return render_template("account.html", title="Log in", error="That username and password don’t match an active account. If the account is new, open the link we emailed first."), 401
        revoke_session()
        session.clear()
        login_user(user)
        session["login_nonce"] = issue_session(user)
        session["grade_csrf_token"] = token_urlsafe(32)
        if user.grade:
            session["grade"] = user.grade
        audit("Signed in")
        return saved("")
    return render_template("account.html", title="Log in")


@portal.post("/logout")
@role()
def logout():
    revoke_session()
    db.session.commit()
    logout_user()
    session.clear()
    return redirect(url_for("main.index"))


@portal.route("/recover", methods=["GET", "POST"])
def recover():
    if request.method == "POST":
        user = Account.query.filter_by(username=value("username", 40).lower(), enabled=True).first()
        if user and user.email:
            send_ticket(user, "reset" if user.verified else "verify")
        return confirmation()
    return render_template("account.html", title="Recover access")


@portal.route("/confirm/<code>", methods=["GET", "POST"])
def ticket(code):
    item = Ticket.query.filter_by(digest=digest(code), used=False).filter(
        Ticket.purpose.in_(("verify","reset"))).with_for_update().first_or_404()
    user = db.session.get(Account, item.user_id, with_for_update=True)
    if item.expires < time() or not user.enabled:
        abort(410)
    if request.method == "POST":
        if item.purpose == "verify":
            if user.role == "student":
                if not request.form.get("consent"):
                    abort(400, "Guardian confirmation is required.")
                db.session.add(Consent(user_id=user.id, basis="Guardian confirmed via email"))
            user.verified = True
        else:
            user.password = password()
            user.epoch += 1
        Ticket.query.filter_by(user_id=user.id).update({"used": True})
        audit("Account " + item.purpose, user.id)
        revoke_session()
        session.clear()
        return saved("Account updated. Log in to continue.", "login")
    return render_template("account.html", title="Confirm account" if item.purpose == "verify" else "Reset password",
                           guardian=user.role == "student" and item.purpose == "verify", target=user)


@portal.route("/settings", methods=["GET", "POST"])
@role()
def settings():
    from flask import flash
    user = current_user
    editable = user.role == "student" and not user.managed_by
    from .models import School, Membership, Room, Sitting, Assignment
    schools = []
    if user.role=="teacher":
        schools = [name for name, in db.session.query(School.name).join(Membership).filter(
            Membership.user_id==user.id,Membership.status=="active",School.active.is_(True))]
    if request.method == "POST":
        action = value("action")
        if action == "profile":
            name = request.form.get("name","").strip()
            if not name or len(name)>60 or chr(0) in name or (editable and request.form.get("grade") not in ("4","5","6")):
                flash("Enter a display name of up to 60 characters and select a supported grade.")
                return render_template("settings.html",title="Settings",editable=editable,schools=schools),400
            user.name = name
            if editable:
                user.grade = number("grade", 4, 6)
                session["grade"] = user.grade
            return saved("Profile updated.", "settings")
        if not check_password_hash(user.password, request.form.get("current", "")):
            flash("Check your current password.")
            return render_template("settings.html", title="Settings", editable=editable,schools=schools), 400
        if action == "security" and request.form.get("password") == request.form.get("confirm"):
            user.password = password()
        elif action == "deactivate" and user.role != "student" and request.form.get("deactivate") == "yes":
            if user.role=="teacher":
                active = Room.query.filter_by(owner_id=user.id,archived=False).first()
                pending = Sitting.query.join(Assignment).join(Room).filter(Room.owner_id==user.id,
                    Sitting.result["stats"]["pending"].as_integer()>0).first()
                if active or pending:
                    flash("Release outstanding marks and archive active classrooms before deactivating. Contact your administrator if a classroom is inaccessible.")
                    return render_template("settings.html",title="Settings",editable=False,schools=schools),409
            user.enabled = False
        else:
            flash("Check your confirmation and try again.")
            return render_template("settings.html", title="Settings", editable=editable,schools=schools), 400
        user.epoch += 1
        Ticket.query.filter_by(user_id=user.id).update({"used": True})
        audit("Password changed" if user.enabled else "Account deactivated")
        session.clear()
        return saved("Settings saved. All sessions have ended.", "login")
    return render_template("settings.html", title="Settings", editable=editable,schools=schools)
