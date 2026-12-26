"""Versioned wording and provisional limits for personal data. Every notice here is a draft awaiting legal review.

Never edit wording that someone may already have agreed to. Add a version and point CONSENT at it.
"""
import os

DAY = 86400

# Consent wording by version. Records keep the version, so an old agreement can always be read as it was shown.
WORDING = {
    "2026-12-15": "I am the parent or guardian and agree to storing the student’s nickname, grade, learning records and "
                  "classroom activity. Teachers can see activity on their classroom resources.",
    "2026-12-26": "I am an adult and the student’s parent or legal guardian. I agree to Syntech Academy storing the "
                  "student’s nickname, grade, test answers, results, flashcard ratings and classroom activity. Teachers can "
                  "see activity on the resources they share with a classroom the student has joined. I can withdraw this "
                  "agreement at any time.",
}
CONSENT = "2026-12-26"
SCHOOL_WORDING = {"school-2026-12-15": "I have documented authority to create this account."}
SCHOOL_CONSENT = "school-2026-12-15"

# The notice on /privacy. Set NOTICE_APPROVED only after a qualified professional has approved this exact version.
NOTICE = "2026-12-26"
NOTICE_APPROVED = False

RELATIONSHIPS = ("Parent", "Legal guardian", "Other adult with legal responsibility")
METHODS = {"email": "Link sent to the contact email", "school": "Attested by a school administrator"}
CHECKS = {
    "document": "Identity and guardianship documents seen",
    "school": "Confirmed by the student’s school",
    "call": "Call to a number already on record",
    "person": "Checked in person",
}
# Proof that someone may act for an account. Control of the contact address supports a request but does not settle it.
IDENTITY = dict(CHECKS, account="Adult account holder, confirmed from their account email")

# Statistics for a school describe at least this many different students, or they are not shown.
AGGREGATE_MINIMUM = 5


def whole(name, default, low=1, high=3650):
    raw = os.getenv(name) or default
    try:
        number = int(raw)
    except ValueError:
        number = None
    if number is None or not low <= number <= high:
        raise RuntimeError(f"{name} must be a whole number from {low} to {high}.")
    return number


def configure(app):
    """Provisional business policies. Each can be changed by environment without a code change."""
    defaults = dict(
        # Minutes without activity before a session ends. The absolute limit is PERMANENT_SESSION_LIFETIME.
        SESSION_IDLE_MINUTES=whole("SESSION_IDLE_MINUTES", 30, 5, 720),
        REGISTRATION_DAYS=whole("REGISTRATION_DAYS", 7),
        BACKUP_DAYS=whole("BACKUP_DAYS", 30),
        EXPORT_HOURS=whole("EXPORT_HOURS", 24, 1, 168),
        REQUEST_UNCONFIRMED_DAYS=whole("REQUEST_UNCONFIRMED_DAYS", 30),
        REQUEST_RECORD_DAYS=whole("REQUEST_RECORD_DAYS", 365),
        MAIL_RECORD_DAYS=whole("MAIL_RECORD_DAYS", 30),
        SIGN_IN_DAYS=whole("SIGN_IN_DAYS", 180),
        # Hold each new student account until an administrator has reviewed the guardian's details.
        GUARDIAN_REVIEW_REQUIRED=os.getenv("GUARDIAN_REVIEW_REQUIRED") == "1",
        PRIVACY_CONTACT=os.getenv("PRIVACY_CONTACT", "").strip(),
        # A file kept apart from database backups. It lists erased accounts so a restore cannot bring them back.
        ERASURE_LEDGER=os.getenv("ERASURE_LEDGER", "").strip(),
        # Local development data is never removed by age unless someone turns this on.
        RETENTION_CLEANUP=os.getenv("RETENTION_CLEANUP", "0" if app.config["DEVELOPMENT"] else "1") == "1",
    )
    for name, value in defaults.items():
        app.config.setdefault(name, value)


def schedule(config):
    """What is kept, for how long, and the name of the cleanup that enforces it."""
    return [
        ("registrations", "Accounts nobody confirmed", f"{config['REGISTRATION_DAYS']} days after sign-up"),
        ("links", "Private links and ended sessions", "Until they expire"),
        ("mail", "Delivery records, without address or content", f"{config['MAIL_RECORD_DAYS']} days"),
        ("unconfirmed", "Privacy requests nobody confirmed", f"{config['REQUEST_UNCONFIRMED_DAYS']} days"),
        ("requests", "Minimal record of a closed privacy request", f"{config['REQUEST_RECORD_DAYS']} days"),
        ("erasures", "Coded list of erased accounts", f"{config['BACKUP_DAYS'] + 7} days, one week longer than backups"),
        ("logins", "Login entries in the audit trail", f"{config['SIGN_IN_DAYS']} days"),
        ("guests", "Guest test attempts", "24 hours"),
    ]
