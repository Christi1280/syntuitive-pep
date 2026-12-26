"""A durable queue for account mail. Rows survive a restart, retry with growing gaps and stop at the link's expiry.

A row never holds the private link. It holds a random seed, and only this application's signing key can turn the seed
into the link. The seed and the address are cleared as soon as the row is finished.
"""
import base64
import hashlib
import hmac
import os
import smtplib
import ssl
from concurrent.futures import ThreadPoolExecutor
from email.message import EmailMessage
from pathlib import Path
from secrets import token_urlsafe
from time import time
from urllib.parse import urlsplit

from flask import current_app
from sqlalchemy import or_

from .models import Account, Mail, Ticket, db

MINUTE = 60
# A worker that stops mid-send gives the message back after this long.
LEASE = 5 * MINUTE
GAPS = (MINUTE, 5 * MINUTE, 15 * MINUTE, 60 * MINUTE, 180 * MINUTE, 360 * MINUTE)
ATTEMPTS = len(GAPS) + 1

SUBJECT = "Syntech Academy: "
# Purpose, how long the link lasts, where it leads, the subject and what the message says.
KINDS = {
    "verify": (86400, "/confirm/", "confirm a new account",
               "Someone created the account {username} with this address. Open this private link to confirm it."),
    "consent": (7 * 86400, "/confirm/", "guardian agreement needed",
                "The student account {username} needs a parent or guardian’s agreement. Open this private link to read and give it."),
    "reset": (1800, "/confirm/", "choose a new password",
              "Someone asked for a new password for {username}. Open this private link within 30 minutes. Earlier links have stopped working."),
    "privacy": (86400, "/privacy/confirm/", "confirm your privacy request",
                "We received a privacy request about {username}. Open this private link to confirm that you sent it."),
    "export": (None, "/privacy/export/", "your data is ready",
               "The data you asked for about {username} is ready. Open this private link to download it. The link works once."),
}
LABELS = {"verify": "Account confirmation", "consent": "Guardian agreement", "reset": "Password reset",
          "privacy": "Privacy request", "export": "Data export"}
# A new link replaces the earlier links that did the same job.
REPLACES = {"verify": ("verify", "consent"), "consent": ("verify", "consent"), "reset": ("reset",)}

mailer = ThreadPoolExecutor(max_workers=1, thread_name_prefix="mail")


def digest(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def code_for(seed):
    secret = current_app.secret_key
    secret = secret if isinstance(secret, bytes) else secret.encode()
    return base64.urlsafe_b64encode(hmac.digest(secret, b"private link:" + seed.encode(), "sha256")).rstrip(b"=").decode()


def cancel(user_id, *kinds, keep=None):
    """Stop links that have not been used. Without kinds, stop every link and session the account has, apart from `keep`."""
    query = Ticket.query.filter_by(user_id=user_id, used=False)
    if keep:
        query = query.filter(~Ticket.purpose.startswith(keep + ":"))
    if kinds:
        query = query.filter(or_(*[Ticket.purpose == k for k in kinds]))
    query.update({"used": True}, synchronize_session=False)


def queue(user, kind, reference=None):
    """Store a private link and the message that carries it. Both appear only if the caller commits."""
    lifetime = KINDS[kind][0] or current_app.config["EXPORT_HOURS"] * 3600
    # Two requests at once would otherwise each miss the link the other is about to add.
    db.session.get(Account, user.id, with_for_update=True)
    if kind in REPLACES:
        cancel(user.id, *REPLACES[kind])
    seed, expires = token_urlsafe(24), time() + lifetime
    ticket = Ticket(user_id=user.id, digest=digest(code_for(seed)), expires=expires,
                    purpose=f"{kind}:{reference}" if reference else kind)
    db.session.add(ticket)
    db.session.flush()
    db.session.add(Mail(kind=kind, user_id=user.id, ticket_id=ticket.id, recipient=user.email, seed=seed, expires=expires))


def recent(user, *kinds):
    """How many of these messages the account was sent in the last hour."""
    return Mail.query.filter(Mail.user_id == user.id, Mail.kind.in_(kinds), Mail.created > time() - 3600).count()


def finish(job, status, error=None):
    job.status, job.finished, job.error = status, time(), error
    job.seed = job.recipient = None


def claim():
    """Take the next message that is due. Other workers skip a row while it is being taken."""
    while True:
        now = time()
        job = Mail.query.filter(Mail.status.in_(("pending", "sending")), Mail.due <= now).order_by(
            Mail.due, Mail.id).with_for_update(skip_locked=True).first()
        if not job:
            db.session.rollback()
            return None
        ticket = db.session.get(Ticket, job.ticket_id) if job.ticket_id else None
        if job.expires <= now or not ticket or ticket.used or ticket.expires <= now:
            finish(job, "expired", "The link was replaced or ran out first")
        elif ticket.digest != digest(code_for(job.seed)):
            finish(job, "failed", "The signing key has changed")
        elif job.attempts >= ATTEMPTS:
            finish(job, "failed", job.error or "The worker stopped while sending")
        else:
            job.status, job.attempts, job.due = "sending", job.attempts + 1, now + LEASE
            user = db.session.get(Account, job.user_id)
            taken = dict(id=job.id, kind=job.kind, to=job.recipient, seed=job.seed, attempt=job.attempts, username=user.username)
            db.session.commit()
            return taken
        db.session.commit()


def compose(job):
    _, path, subject, text = KINDS[job["kind"]]
    origin = current_app.config["PUBLIC_URL"].rstrip("/")
    link = origin + path + code_for(job["seed"])
    message = EmailMessage()
    message["To"], message["From"] = job["to"], os.getenv("MAIL_FROM", "development@localhost")
    message["Subject"] = SUBJECT + subject
    # The same message keeps the same ID if a crash makes us send it twice, so mail software can drop the copy.
    message["Message-ID"] = f"<{digest(job['seed'])[:32]}@{urlsplit(origin).hostname}>"
    message.set_content(f"{text.format(username=job['username'])} Ignore this message if you did not expect it.\n\n{link}\n")
    return message, link


def transmit(message, link):
    if current_app.testing or current_app.config["DEVELOPMENT"]:
        current_app.extensions["outbox"].append((message["To"], link))
        if not current_app.testing:
            folder = Path(current_app.instance_path)
            folder.mkdir(exist_ok=True)
            with (folder / "mail.local").open("a", encoding="utf8") as file:
                file.write(f"Development only {message['To']} {link}\n")
        return
    with smtplib.SMTP_SSL(os.environ["SMTP_HOST"], int(os.getenv("SMTP_PORT", "465")),
                          context=ssl.create_default_context(), timeout=10) as smtp:
        smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        smtp.send_message(message)


def permanent(error):
    """The address or the message was refused for good. Connection and login faults are ours, so those are retried."""
    if isinstance(error, smtplib.SMTPRecipientsRefused):
        return all(code >= 500 for code, _ in error.recipients.values())
    return isinstance(error, smtplib.SMTPDataError) and error.smtp_code >= 500


def drain(most=100):
    """Send what is due. Returns how many messages were sent and how many were not."""
    sent = failed = 0
    while sent + failed < most and (job := claim()):
        error = None
        try:
            transmit(*compose(job))
        except Exception as problem:
            # An address could appear in the message of any of these, so only the type is kept.
            error = problem
        row = Mail.query.filter_by(id=job["id"], status="sending", attempts=job["attempt"]).with_for_update().first()
        if error is None:
            sent += 1
            if row:
                finish(row, "sent")
        else:
            failed += 1
            name = type(error).__name__
            current_app.logger.error("Mail delivery failed (%s)", name)
            if row:
                again = time() + GAPS[min(row.attempts, len(GAPS)) - 1]
                if permanent(error) or row.attempts >= ATTEMPTS or again >= row.expires:
                    finish(row, "failed", name)
                else:
                    row.status, row.due, row.error = "pending", again, name
        db.session.commit()
    return sent, failed


def background(app):
    with app.app_context():
        try:
            drain()
        except Exception as error:
            app.logger.error("Mail queue stopped (%s)", type(error).__name__)
        finally:
            db.session.remove()


def kick():
    """Start sending after a commit. If this process stops first, scheduled maintenance sends the message."""
    if current_app.testing or current_app.config["DEVELOPMENT"]:
        drain()
    else:
        mailer.submit(background, current_app._get_current_object())


def retry(job):
    """Queue a failed message again while its link can still be used. A finished row has no seed, so it needs a new link."""
    if job.status != "pending":
        return False
    job.due = time()
    return True
