"""Accounts: signing up, logging in, private links and sessions."""
import hmac
import re
from secrets import token_urlsafe
from time import time

from email_validator import validate_email, EmailNotValidError
from flask import abort, current_app, g, jsonify, make_response, render_template, request, session, redirect, url_for
from flask_login import login_user, logout_user, current_user
from itsdangerous import BadData, URLSafeTimedSerializer
from werkzeug.exceptions import BadRequest
from werkzeug.security import generate_password_hash, check_password_hash

from . import mail, policies
from .core import portal, role, value, number, saved, audit, limit, attempt, forgive, idle_limit
from .mail import digest
from .models import db, Account, Ticket, Consent

DUMMY = generate_password_hash(token_urlsafe())
DEVICE_DAYS = 180


def password():
    raw = request.form.get("password", "")
    if not 12 <= len(raw) <= 128:
        abort(400, "Use a password of 12 to 128 characters.")
    return generate_password_hash(raw)


def address():
    try:
        return validate_email(value("email", 254), check_deliverability=False).normalized
    except EmailNotValidError:
        abort(400, "Enter a valid contact email.")


def issue_session(user):
    nonce = token_urlsafe(32)
    db.session.add(Ticket(user_id=user.id, purpose="session", digest=digest(nonce), seen=time(),
                          expires=time()+current_app.permanent_session_lifetime.total_seconds()))
    return nonce


def revoke_session():
    nonce = session.get("login_nonce")
    if nonce:
        Ticket.query.filter_by(purpose="session",digest=digest(nonce)).update({"used":True})


def sign_out_everywhere(user, keep=None):
    """End every session and private link the account has, apart from links of the kind to keep."""
    user.epoch += 1
    mail.cancel(user.id, keep=keep)


# Wrong passwords. Every try is counted before the password is checked, so simultaneous guesses cannot slip past,
# and a correct one is taken back afterwards.

def fingerprint(username):
    return hmac.digest(str(current_app.secret_key).encode(), b"device:"+username.encode(), "sha256").hex()[:24]


def devices():
    return URLSafeTimedSerializer(current_app.secret_key, salt="login-device")


def known_device():
    """This browser's ID and the accounts that have logged in on it, as coded values the browser cannot forge."""
    try:
        data = devices().loads(request.cookies.get("device",""), max_age=DEVICE_DAYS*86400)
        return data["id"], list(data["accounts"])
    except (BadData, KeyError, TypeError):
        return token_urlsafe(16), []


def remember_device(response, username):
    device, accounts = known_device()
    code = fingerprint(username)
    # A shared school computer keeps the latest few, so the cookie stays small.
    accounts = [code]+[a for a in accounts if a!=code][:29]
    response.set_cookie("device", devices().dumps(dict(id=device,accounts=accounts)), max_age=DEVICE_DAYS*86400,
                        httponly=True, samesite="Lax", secure=current_app.config["SESSION_COOKIE_SECURE"], path="/")
    return response


# Wrong passwords allowed in ten minutes. The wide limits stop scripts. They are set far above what classmates reach by
# hand, because a new browser on the same network has to wait once one is used up.
GUESSES = dict(device=15, browser=10, network=60, everywhere=100, names=400, requests=600)


def guess(username):
    """Limit wrong passwords without letting one person lock another out.

    A browser that has logged in to this account before has its own allowance, which nobody else can use up. It is
    checked before anything shared. Other browsers are limited one by one, then by network and across all networks.
    """
    device, accounts = known_device()
    if fingerprint(username) in accounts:
        key, count = attempt(f"login:device:{device}:{username}", everywhere=True)
        if count<=GUESSES["device"]:
            return [key]
    limit("login:requests", GUESSES["requests"])
    keys = [limit(f"login:browser:{session['csrf_token']}:{username}", GUESSES["browser"])]
    keys.append(limit("login:network:"+username, GUESSES["network"]))
    keys.append(limit("login:all:"+username, GUESSES["everywhere"], everywhere=True))
    # Many usernames tried from one network is a sign of stolen password lists.
    keys.append(limit("login:wrong", GUESSES["names"]))
    return keys


# Private links

def confirmation(message="If eligible, the account contact will receive a private link."):
    """Answer the same way, at the same speed, whether or not the username exists."""
    if current_app.config["DEVELOPMENT"]:
        message = "Development only. Check the local outbox for eligible accounts. No email was sent."
    response = saved(message, "login")
    mail.kick()
    return response


def account_page(title, status=200, **context):
    return render_template("account.html", title=title, **context), status


@portal.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        try:
            return create_account()
        except BadRequest as error:
            # Keep what was typed so one mistake does not empty the form.
            return account_page("Sign up", 400, error=error.description)
    return account_page("Sign up")


def create_account():
    username = value("username", 40).lower()
    kind = value("role")
    if not re.fullmatch("[a-z0-9_-]{4,40}", username) or kind not in ("student", "teacher"):
        abort(400, "Choose a valid username and account type.")
    user = Account(username=username, name=value("name", 60), email=address(), role=kind,
                   grade=number("grade", 4, 6) if kind == "student" else None, password=password())
    if not Account.query.filter_by(username=username).first():
        db.session.add(user)
        db.session.flush()
        mail.queue(user, "verify")
    return confirmation()


@portal.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = value("username", 40).lower()
        tries = guess(username)
        user = Account.query.filter_by(username=username).first()
        valid = check_password_hash(user.password if user else DUMMY, request.form.get("password", "")[:129])
        if not valid or not user or not user.enabled or not user.verified:
            return account_page("Log in", 401, error="That username and password don’t match an active account. If the account is new, open the link we emailed first.")
        forgive(tries)
        if user.hold:
            db.session.commit()
            return account_page("Log in", 403, error="This account is paused until a parent or guardian’s agreement is confirmed. Saved work is safe. The contact on the account can open the link we emailed, or ask for help from the privacy page.")
        revoke_session()
        session.clear()
        login_user(user)
        session["login_nonce"] = issue_session(user)
        session["grade_csrf_token"] = token_urlsafe(32)
        if user.grade:
            session["grade"] = user.grade
        audit("Signed in")
        return remember_device(make_response(saved("")), username)
    ended = request.args.get("ended")=="idle"
    return account_page("Log in", note=f"You were logged out after {current_app.config['SESSION_IDLE_MINUTES']} minutes without activity. Work that was saved is safe." if ended else None)


@portal.post("/logout")
@role()
def logout():
    revoke_session()
    db.session.commit()
    logout_user()
    session.clear()
    return redirect(url_for("main.index"))


@portal.route("/session", methods=["GET", "POST"])
def session_state():
    """How long this session has left. Reading it changes nothing. A POST says that the person is still here."""
    ticket = current_user.is_authenticated and g.get("session_ticket")
    if not ticket:
        return jsonify(ended=True), 401
    if request.method == "POST":
        ticket.seen = time()
        Ticket.query.filter_by(id=ticket.id).update({"seen":ticket.seen}, synchronize_session=False)
        db.session.commit()
    left = min((ticket.seen or time())+idle_limit(), ticket.expires)-time()
    return jsonify(remaining=max(0,round(left)), absolute=ticket.expires-time()<=left+1)


@portal.route("/recover", methods=["GET", "POST"])
def recover():
    if request.method == "POST":
        user = Account.query.filter_by(username=value("username", 40).lower(), enabled=True, hold=False).first()
        # Enough for someone who mislaid a message, but not enough to flood the contact address.
        if user and user.email and mail.recent(user, "verify", "reset") < 5:
            mail.queue(user, "reset" if user.verified else "verify")
        return confirmation()
    return account_page("Recover access")


@portal.route("/contact-email", methods=["GET", "POST"])
def contact():
    """Correct the address on an account that nobody has confirmed. Only the person who chose its password can."""
    if request.method == "POST":
        username = value("username", 40).lower()
        try:
            corrected = address()
        except BadRequest as error:
            return account_page("Correct an email address", 400, error=error.description)
        tries = guess(username)
        user = Account.query.filter_by(username=username).with_for_update().first()
        valid = check_password_hash(user.password if user else DUMMY, request.form.get("password", "")[:129])
        if valid and user and user.enabled and not user.verified and not user.hold:
            forgive(tries)
            if mail.recent(user, "verify", "reset") < 5:
                user.email = corrected
                # Earlier messages may have reached a stranger, so none of their links work any more.
                mail.cancel(user.id)
                mail.queue(user, "verify")
                audit("Corrected an unconfirmed contact address", user.id)
        return confirmation("If those details match an account waiting for confirmation, we have emailed a new link to that address.")
    return account_page("Correct an email address")


def agree(user, basis):
    """Record a guardian's agreement exactly as it was shown to them."""
    from .privacy import replace_consent
    guardian, relationship = value("guardian", 80), value("relationship", 60)
    if not request.form.get("consent"):
        abort(400, "Guardian confirmation is required.")
    if relationship not in policies.RELATIONSHIPS:
        abort(400, "Choose your relationship to the student.")
    if request.form.get("version") != policies.CONSENT:
        abort(400, "The wording has changed since you opened this page. Read it again before you agree.")
    replace_consent(user, Consent(user_id=user.id, basis=basis, method="email", version=policies.CONSENT,
        notice=policies.NOTICE, guardian=guardian, relationship=relationship, contact=user.email))
    # Control of an email address does not prove guardianship. Policy decides whether a new account waits for a review.
    # An account that was paused always does, or the same address could undo an administrator's decision.
    user.hold = user.hold or current_app.config["GUARDIAN_REVIEW_REQUIRED"]


@portal.route("/confirm/<code>", methods=["GET", "POST"])
def ticket(code):
    item = Ticket.query.filter_by(digest=digest(code), used=False).filter(
        Ticket.purpose.in_(("verify","reset","consent"))).first_or_404()
    # Lock the account before the link, in the same order as every other change to an account.
    user = db.session.get(Account, item.user_id, with_for_update=True)
    item = Ticket.query.filter_by(id=item.id, used=False).with_for_update().populate_existing().first_or_404()
    if item.expires < time() or not user.enabled:
        abort(410)
    guardian = user.role == "student" and item.purpose in ("verify","consent")
    page = dict(guardian=guardian, target=user, wording=policies.WORDING[policies.CONSENT], version=policies.CONSENT,
                relationships=policies.RELATIONSHIPS, new=item.purpose=="verify")
    title = "Reset password" if item.purpose == "reset" else "Guardian agreement" if item.purpose == "consent" else "Confirm account"
    if request.method == "POST":
        try:
            if guardian:
                agree(user, "Guardian confirmed via email")
            if item.purpose == "reset":
                user.password = password()
                user.epoch += 1
            else:
                user.verified = True
        except BadRequest as error:
            db.session.rollback()
            return account_page(title, 400, error=error.description, **page)
        mail.cancel(user.id, keep="privacy")
        audit("Account " + item.purpose, user.id)
        revoke_session()
        session.clear()
        return saved("Thank you. We will check the guardian’s details before the account opens." if user.hold
                     else "Account updated. Log in to continue.", "login")
    return account_page(title, **page)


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
            Membership.user_id==user.id,Membership.status=="active",School.operating())]
    if request.method == "POST":
        action = value("action")
        if action == "profile":
            name = request.form.get("name","").strip()
            if not name or len(name)>60 or chr(0) in name or (editable and request.form.get("grade") not in ("4","5","6")):
                flash("Enter a display name of up to 60 characters and select a supported grade.", "error")
                return render_template("settings.html",title="Settings",editable=editable,schools=schools),400
            user.name = name
            if editable:
                user.grade = number("grade", 4, 6)
                session["grade"] = user.grade
            return saved("Profile updated.", "settings")
        if not check_password_hash(user.password, request.form.get("current", "")):
            flash("Check your current password.", "error")
            return render_template("settings.html", title="Settings", editable=editable,schools=schools), 400
        if action == "security" and request.form.get("password") == request.form.get("confirm"):
            user.password = password()
        elif action == "deactivate" and user.role != "student" and request.form.get("deactivate") == "yes":
            if user.role=="teacher":
                active = Room.query.filter_by(owner_id=user.id,archived=False).first()
                pending = Sitting.query.join(Assignment).join(Room).filter(Room.owner_id==user.id,
                    Sitting.result["stats"]["pending"].as_integer()>0).first()
                if active or pending:
                    flash("Release outstanding marks and archive active classrooms before deactivating. Contact your administrator if a classroom is inaccessible.", "error")
                    return render_template("settings.html",title="Settings",editable=False,schools=schools),409
            user.enabled = False
        else:
            flash("Check your confirmation and try again.", "error")
            return render_template("settings.html", title="Settings", editable=editable,schools=schools), 400
        # A guardian's link to withdraw or delete is not the student's to cancel.
        sign_out_everywhere(user, keep="privacy")
        audit("Password changed" if user.enabled else "Account deactivated")
        session.clear()
        return saved("Settings saved. All sessions have ended.", "login")
    return render_template("settings.html", title="Settings", editable=editable,schools=schools)
