"""UTC instants use Unix seconds, matching the assessment clock."""
from time import time

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Boolean, CheckConstraint, Column, Float, ForeignKey, Index, Integer, JSON, Text, UniqueConstraint, and_, false

db = SQLAlchemy(session_options={"expire_on_commit": False})


def key():
    return Column(Integer, primary_key=True)


def link(table, optional=False):
    return Column(Integer, ForeignKey(table + ".id", ondelete="RESTRICT"), index=True, nullable=optional)


def text(default=None):
    return Column(Text, nullable=False, default=default)


def instant():
    return Column(Float, nullable=False, default=time, index=True)


class School(db.Model):
    id = key()
    name = text()
    description = text("")
    active = Column(Boolean, default=False, nullable=False)
    # When a platform administrator suspended the school. Empty while it is open or awaiting approval.
    suspended = Column(Float)
    # The day's published statistics. Showing one saved copy means that nobody can watch them move.
    figures = Column(JSON)

    @staticmethod
    def operating():
        """Approved and not suspended. Every school rule on the server asks this question."""
        return and_(School.active.is_(True), School.suspended.is_(None))


class Account(UserMixin, db.Model):
    id = key()
    username = Column(Text, unique=True, nullable=False)
    name = text()
    email = Column(Text, index=True)
    password = text()
    role = text()
    grade = Column(Integer)
    managed_by = link("school", True)
    verified = Column(Boolean, default=False, nullable=False)
    enabled = Column(Boolean, default=True, nullable=False)
    # Guardian consent is missing, withdrawn or under review. Nobody can log in until it is settled.
    hold = Column(Boolean, default=False, nullable=False, server_default=false())
    epoch = Column(Integer, default=1, nullable=False)
    created = instant()
    __table_args__ = (CheckConstraint("role IN ('student','teacher','school','platform')"),
                      CheckConstraint("grade IS NULL OR grade BETWEEN 4 AND 6"))

    def get_id(self):
        return f"{self.id}:{self.epoch}"


class Ticket(db.Model):
    id = key()
    digest = Column(Text, unique=True, nullable=False)
    user_id = link("account")
    purpose = text()
    expires = Column(Float, nullable=False)
    used = Column(Boolean, default=False, nullable=False)
    # The last thing the person did in this session. Background requests leave it alone.
    seen = Column(Float)


class Consent(db.Model):
    """One agreement for a student's account. A new agreement adds a row, so earlier ones stay on record."""
    id = key()
    user_id = link("account")
    basis = text()
    created = instant()
    method = Column(Text)
    version = Column(Text)
    notice = Column(Text)
    guardian = Column(Text)
    relationship = Column(Text)
    contact = Column(Text)
    # Confirming by email shows control of the address, not guardianship. A reviewer settles the rest.
    review = Column(Text, nullable=False, default="pending", server_default="pending")
    checked_by = Column(Text)
    reviewed = Column(Float)
    withdrawn = Column(Float)
    reason = Column(Text)
    __table_args__ = (CheckConstraint("review IN ('pending','accepted','declined')", name="consent_review"),)


class Throttle(db.Model):
    id = Column(Text, primary_key=True)
    count = Column(Integer, nullable=False)
    expires = Column(Float, nullable=False)


class Membership(db.Model):
    id = key()
    school_id = link("school")
    # An invitation holds the username that was typed. The account is linked when its owner accepts.
    user_id = link("account", True)
    invitee = Column(Text)
    status = text("invited")
    __table_args__ = (UniqueConstraint("school_id", "user_id"), UniqueConstraint("school_id", "invitee", name="membership_invitee"))


class Room(db.Model):
    id = key()
    # Empty once the teacher's account has been erased. Such a classroom is archived.
    owner_id = link("account", True)
    school_id = link("school", True)
    title = text()
    description = text("")
    grade = Column(Integer, nullable=False)
    code = Column(Text, unique=True)
    archived = Column(Boolean, default=False, nullable=False)
    __table_args__ = (CheckConstraint("grade BETWEEN 4 AND 6"),)


class Enrollment(db.Model):
    id = key()
    room_id = link("room")
    student_id = link("account")
    status = text("requested")
    __table_args__ = (UniqueConstraint("room_id", "student_id"),)


class Definition(db.Model):
    id = key()
    owner_id = link("account", True)
    slug = Column(Text, unique=True, nullable=False)
    title = text()
    draft = Column(JSON)
    archived = Column(Boolean, default=False, nullable=False)
    # Chosen by the page that first saves the draft, so repeating that save finds the same draft.
    origin = Column(Text)
    __table_args__ = (UniqueConstraint("owner_id", "origin", name="definition_origin"),)


class Edition(db.Model):
    id = key()
    definition_id = link("definition")
    digest = Column(Text, unique=True, nullable=False)
    snapshot = Column(JSON, nullable=False)
    created = instant()


class Assignment(db.Model):
    id = key()
    room_id = link("room")
    student_id = link("account", True)
    edition_id = link("edition", True)
    deck = Column(Text)
    title = text()
    instructions = text("")
    published = Column(Boolean, default=False, nullable=False)
    timed = Column(Boolean, default=False, nullable=False)
    late = Column(Boolean, default=False, nullable=False)
    starts = Column(Float, nullable=False, default=time)
    due = Column(Float, index=True)
    attempts = Column(Integer, nullable=False, default=1)
    __table_args__ = (CheckConstraint("(edition_id IS NULL) <> (deck IS NULL)"),
                      CheckConstraint("attempts BETWEEN 1 AND 10"))


class Sitting(db.Model):
    id = key()
    token = Column(Text, unique=True, nullable=False)
    student_id = link("account", True)
    guest = Column(Text, index=True)
    edition_id = link("edition")
    assignment_id = link("assignment", True)
    started = instant()
    deadline = Column(Float, index=True)
    completed = Column(Float, index=True)
    expired = Column(Boolean, default=False, nullable=False)
    position = Column(Text)
    generation = Column(Integer, default=0, nullable=False)
    result = Column(JSON)
    revision = Column(Integer, nullable=False)
    __mapper_args__ = {"version_id_col": revision}
    __table_args__ = (CheckConstraint("(guest IS NULL) <> (student_id IS NULL)"),)
    edition = db.relationship(Edition, lazy="selectin")
    answers = db.relationship("Response", lazy="selectin", cascade="all, delete-orphan")
    marking = db.relationship("Mark", lazy="selectin", uselist=False)


class Response(db.Model):
    id = key()
    sitting_id = link("sitting")
    question = text()
    values_map = Column(JSON, nullable=False)
    flagged = Column(Boolean, nullable=False)
    revision = Column(Integer, nullable=False)
    __table_args__ = (UniqueConstraint("sitting_id", "question"),)


class Mark(db.Model):
    id = key()
    sitting_id = link("sitting")
    teacher_id = link("account", True)
    draft = Column(JSON)
    released = Column(JSON)
    final = Column(Boolean, default=False)
    __table_args__ = (UniqueConstraint("sitting_id"),)


class Study(db.Model):
    id = key()
    student_id = link("account")
    deck = text()
    version = text()
    assignment_id = link("assignment", True)
    state = Column(JSON, nullable=False)
    updated = instant()
    completed = Column(Float)
    revision = Column(Integer, nullable=False)
    __mapper_args__ = {"version_id_col": revision}
    ratings = db.relationship("Rating", lazy="selectin")


class Rating(db.Model):
    id = key()
    study_id = link("study")
    card = text()
    value = text()
    __table_args__ = (UniqueConstraint("study_id", "card"), CheckConstraint("value in ('again','got')"))


class Event(db.Model):
    """Retired. Nothing writes or shows these rows. `portal scrub` removes the old ones."""
    id = key()
    user_id = link("account")
    message = text()
    created = instant()
    notice = Column(Boolean, default=False, nullable=False)
    seen = Column(Boolean, default=False, nullable=False)
    dedup = Column(Text, unique=True)


class Audit(db.Model):
    id = key()
    actor_id = link("account", True)
    action = text()
    created = instant()


class Withdrawal(db.Model):
    slug = Column(Text, primary_key=True)


class Mail(db.Model):
    """A message waiting to be sent. The private link is rebuilt from `seed` when it is sent, so it is never stored."""
    id = key()
    kind = text()
    user_id = link("account", True)
    ticket_id = Column(Integer, ForeignKey("ticket.id", ondelete="SET NULL"), index=True)
    recipient = Column(Text)
    seed = Column(Text)
    status = Column(Text, nullable=False, default="pending")
    attempts = Column(Integer, nullable=False, default=0)
    created = instant()
    due = Column(Float, nullable=False, default=time)
    expires = Column(Float, nullable=False)
    finished = Column(Float, index=True)
    error = Column(Text)
    __table_args__ = (CheckConstraint("status IN ('pending','sending','sent','failed','expired')", name="mail_status"),
                      Index("ix_mail_queue", "status", "due"))


class PrivacyRequest(db.Model):
    """A request about someone's data. Closing it clears everything but its kind, dates and outcome."""
    id = key()
    reference = Column(Text, unique=True, nullable=False)
    kind = text()
    status = text("new")
    source = text("website")
    user_id = link("account", True)
    username = Column(Text)
    contact = Column(Text)
    details = Column(Text)
    created = instant()
    confirmed = Column(Float)
    identity = Column(Text)
    verified = Column(Float)
    closed = Column(Float, index=True)
    outcome = Column(Text)
    handler_id = link("account", True)
    __table_args__ = (
        CheckConstraint("kind IN ('access','export','correction','deletion','withdrawal')", name="privacy_kind"),
        CheckConstraint("status IN ('new','open','verified','completed','declined','expired')", name="privacy_status"))


class Erasure(db.Model):
    """Which accounts were erased, without naming them, so that a restored backup can erase them again."""
    id = key()
    subject = Column(Integer, nullable=False)
    digest = Column(Text, unique=True, nullable=False)
    created = instant()


class Heartbeat(db.Model):
    """When each scheduled job last finished."""
    name = Column(Text, primary_key=True)
    at = Column(Float, nullable=False)
    detail = Column(JSON)
