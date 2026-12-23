"""Persistent adapter for the existing assessment route protocol."""
from contextlib import contextmanager, nullcontext
from hashlib import sha256
import json
from secrets import token_urlsafe
from time import time

from flask import abort, has_app_context, has_request_context
from flask_login import current_user

from app.assessment.attempts import Attempt
from app.assessment.catalog import PAPERS, available_paper
from app.assessment.results import report
from app.assessment.scoring import mark_question
from app.data.nsc import classification, TOPICS
from .core import record, student
from .models import db, Definition, Edition, Sitting, Response, Withdrawal


def encode(obj):
    if isinstance(obj, tuple):
        return {"__tuple__": [encode(i) for i in obj]}
    if isinstance(obj, list):
        return [encode(i) for i in obj]
    if isinstance(obj, dict):
        return {k: encode(v) for k, v in obj.items()}
    return obj


def decode(obj):
    if isinstance(obj, dict):
        if "__tuple__" in obj:
            return tuple(map(decode, obj["__tuple__"]))
        return {k: decode(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return list(map(decode, obj))
    return obj


def snapshot_of(paper):
    raw = encode(paper)
    data = decode(raw)
    topics = {}
    for q in data.get("questions", []):
        for field in q["fields"]:
            mapping = classification(paper, q, field)
            topic = field.get("topic") or (mapping["topic"] if mapping["verified"] else None)
            field["topic"] = topic
            if topic:
                topics[topic] = TOPICS[topic]
    data["frozen_topics"] = topics
    data["engine"] = 1
    snapshot = encode(data)
    return snapshot


def digest_of(snapshot):
    return sha256(json.dumps(snapshot, sort_keys=True).encode()).hexdigest()


def publish(paper, definition=None):
    snapshot = snapshot_of(paper)
    checksum = digest_of(snapshot)
    if db.engine.dialect.name == "postgresql":
        # Serialize initial publication per slug across application workers.
        db.session.execute(db.text("SELECT pg_advisory_xact_lock(hashtextextended(:slug, 0))"),
                           {"slug": paper["id"]})
    edition = Edition.query.filter_by(digest=checksum).first()
    if edition:
        return edition
    if not definition:
        definition = Definition.query.filter_by(slug=paper["id"]).first()
    if not definition:
        definition = Definition(slug=paper["id"], title=paper["title"])
        db.session.add(definition)
        db.session.flush()
    edition = Edition(definition_id=definition.id, digest=checksum, snapshot=snapshot)
    db.session.add(edition)
    db.session.flush()
    return edition


def restore(edition):
    paper = decode(edition.snapshot)
    from .titles import title
    paper["title"] = title(paper)
    questions = {q["id"]: q for q in paper["questions"]}
    for section in paper["sections"]:
        section["questions"] = [questions[q["id"]] for q in section["questions"]]
    return paper


def answers(row):
    return {key: val for a in row.answers for key, val in a.values_map.items()}


def released(row):
    return row.marking.released if row.marking and row.marking.released else {}


def calculate(row, paper, responses):
    automatic = (row.result or {}).get("automatic")
    if automatic is None:
        automatic = {q["id"]: mark_question(q, responses) for q in paper["questions"]}
    data = report(paper, responses, released(row).get("scores"), automatic)
    row.result = {k: data[k] for k in ("stats", "strands", "unclassified")}
    row.result["automatic"] = automatic


def finish(row, paper, responses):
    calculate(row, paper, responses)
    if row.student_id:
        record(row.student_id, "Submitted " + paper["title"])
        if row.assignment_id:
            from .models import Room, Assignment
            room = db.session.get(Room, db.session.get(Assignment, row.assignment_id).room_id)
            record(room.owner_id, "Submission received in " + room.title, True)


def expire_due(query):
    rows = query.filter(Sitting.completed.is_(None), Sitting.deadline <= time()).with_for_update().all()
    for row in rows:
        row.completed, row.expired = row.deadline, True
        finish(row, restore(row.edition), answers(row))
    if rows:
        db.session.commit()


def owner_id():
    return student() if has_request_context() else None


def hashed(owner):
    return sha256(owner.encode()).hexdigest() if owner else None


class DatabaseStore:
    def __init__(self, app, clock=time, ttl=86400, capacity=256):
        self.app, self.clock, self.ttl = app, clock, ttl

    def start(self, owner, paper_id, *, timed, minutes, edition=None, assignment=None, uid=None):
        with nullcontext() if has_app_context() else self.app.app_context():
            now = self.clock()
            uid = uid or owner_id()
            edition = edition or publish(PAPERS[paper_id])
            deadline = now + minutes * 60 if timed else None
            row = Sitting(token=token_urlsafe(24), student_id=uid, guest=None if uid else hashed(owner),
                          started=now, deadline=deadline, edition_id=edition.id,
                          assignment_id=assignment.id if assignment else None)
            db.session.add(row)
            from .titles import title
            record(uid, "Started " + title(edition.snapshot))
            db.session.commit()
            return row.token

    @contextmanager
    def access(self, token, owner):
        with nullcontext() if has_app_context() else self.app.app_context():
            uid = owner_id()
            now = self.clock()
            if not token or (not uid and not owner):
                yield None, now
                return
            query = Sitting.query.filter_by(token=token, student_id=uid)
            if not uid:
                query = query.filter(Sitting.guest == hashed(owner), Sitting.started > now-self.ttl)
            row = query.with_for_update().populate_existing().first()
            if not row:
                yield None, now
                return
            paper = restore(row.edition)
            slug = paper["id"]
            if slug in PAPERS and (not available_paper(slug) or db.session.get(Withdrawal, slug)):
                abort(404)
            if row.assignment_id and row.completed is None:
                from .rooms import authorized_assignment
                authorized_assignment(row.assignment_id, uid, starting=False)
            state = Attempt(owner, slug, row.started, row.deadline, answers(row), row.completed,
                            row.expired, {a.question for a in row.answers if a.flagged},
                            row.position, row.generation,
                            {a.question: a.revision for a in row.answers if a.revision})
            state.paper, state.feedback = paper, released(row)
            state.automatic = (row.result or {}).get("automatic")
            state.assigned = bool(row.assignment_id)
            state.expire(now)
            yield state, now
            if row.completed is not None:
                return
            row.position, row.generation = state.question_id, state.generation
            row.completed, row.expired = state.completed, state.expired
            existing = {a.question: a for a in row.answers}
            for q in paper["questions"]:
                key = q["id"]
                values = {k: v for k, v in state.responses.items() if k.startswith(key + ".")}
                if key not in existing and not values and key not in state.flags and key not in state.revisions:
                    continue
                a = existing.get(key)
                if not a:
                    a = Response(question=key)
                    row.answers.append(a)
                a.values_map, a.flagged, a.revision = values, key in state.flags, state.revisions.get(key, 0)
            if row.completed is not None:
                finish(row, paper, state.responses)
            db.session.commit()
