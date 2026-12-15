"""UTC instants use Unix seconds, matching the assessment clock."""
from time import time

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Boolean, CheckConstraint, Column, Float, ForeignKey, Integer, JSON, Text, UniqueConstraint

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


class Consent(db.Model):
    id = key()
    user_id = link("account")
    basis = text()
    created = instant()


class Throttle(db.Model):
    id = Column(Text, primary_key=True)
    count = Column(Integer, nullable=False)
    expires = Column(Float, nullable=False)


class Membership(db.Model):
    id = key()
    school_id = link("school")
    user_id = link("account")
    status = text("invited")
    __table_args__ = (UniqueConstraint("school_id", "user_id"),)


class Room(db.Model):
    id = key()
    owner_id = link("account")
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
    teacher_id = link("account")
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
