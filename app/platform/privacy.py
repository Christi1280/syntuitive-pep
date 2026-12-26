"""Personal data: guardian consent, access and export, erasure, and how long things are kept.

Only platform administrators act on requests. Every action that releases, erases or withdraws needs their password again.
"""
import io
import json
import os
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from secrets import choice
from time import time

from email_validator import EmailNotValidError, validate_email
from flask import abort, current_app, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user
from sqlalchemy import func, or_
from werkzeug.exceptions import BadRequest
from werkzeug.security import check_password_hash, generate_password_hash

from app.assessment.results import report
from app.data.activities import DECKS
from . import mail, policies
from .core import audit, audit_text, limit, portal, role, value
from .mail import cancel, digest, queue
from .models import (Account, Assignment, Audit, Consent, Definition, Edition, Enrollment, Erasure, Event, Heartbeat, Mail,
                     Mark, Membership, PrivacyRequest, Rating, Response, Room, School, Sitting, Study, Throttle, Ticket, db)
from .storage import answers, decode, digest_of, released, restore

DAY = policies.DAY
KINDS = {"access": "Find out what is held about an account", "export": "Get a copy of the data as a file", "correction": "Correct something",
         "deletion": "Delete the account", "withdrawal": "Withdraw a guardian’s agreement"}
SHORT = {"access": "Access", "export": "Export", "correction": "Correction", "deletion": "Deletion", "withdrawal": "Consent withdrawal"}
STATES = {"new": "Not confirmed", "open": "Needs identity check", "verified": "Ready to act", "completed": "Completed",
          "declined": "Declined", "expired": "Expired"}
OPEN = ("new", "open", "verified")
SOURCES = {"phone": "Phone", "person": "In person", "letter": "Letter or email", "school": "Through a school"}
REASONS = {"identity": "Identity could not be confirmed", "authority": "The person may not act for this account",
           "duplicate": "Duplicate of another request", "cancelled": "Cancelled by the person who asked",
           "legal": "A recorded legal duty requires the data to be kept"}


# Consent

def consents(user):
    return Consent.query.filter_by(user_id=user.id).order_by(Consent.id.desc())


def end_consent(user, reason):
    Consent.query.filter_by(user_id=user.id, withdrawn=None).update(
        {"withdrawn": time(), "reason": reason}, synchronize_session=False)


def replace_consent(user, consent):
    """Only one agreement is in force. Earlier ones stay on record with the reason they ended."""
    end_consent(user, "Replaced by a new agreement")
    db.session.add(consent)


def pause(user, reason):
    """End the current agreement, close the account to its user and stop every session and link. Nothing is deleted."""
    from .auth import sign_out_everywhere
    end_consent(user, reason)
    user.hold = True
    sign_out_everywhere(user)


def consent_state(user, latest):
    if not user.verified:
        return "Waiting for guardian"
    if latest and not latest.withdrawn and latest.review != "accepted":
        # A paused account whose guardian has agreed again also waits here.
        return "Needs review"
    if user.hold:
        return "Paused"
    if not latest or latest.withdrawn:
        return "No record"
    return "Reviewed"


# Names inside free text

GONE = "[name removed]"


def redact(content, names, parts=True, words=True):
    """Take people's names out of text, or out of every text inside a structure. Whole names match in any case.

    With `parts`, a first or last name on its own goes too, however the account spells it. It has to be capitalized in
    the text, so ordinary words stay. Without `words`, a whole name that is a single word has to be capitalized as well.
    """
    if isinstance(content, dict):
        return {k: redact(v, names, parts, words) for k, v in content.items()}
    if isinstance(content, (list, tuple)):
        return type(content)(redact(v, names, parts, words) for v in content)
    if not isinstance(content, str):
        return content
    whole = sorted({n.strip() for n in names if n and len(n.strip()) > 2}, key=len, reverse=True)
    if not words:
        whole = [n for n in whole if not n.isalpha()]
    single = {p[0].upper() + p[1:] for n in names if n and "@" not in n for p in re.split(r"[\s.]+", n) if len(p) > 1} if parts else ()
    for name in whole:
        content = re.sub(rf"(?<!\w){re.escape(name)}(?!\w)", GONE, content, flags=re.I)
    for name in single:
        content = re.sub(rf"(?<!\w){re.escape(name)}(?!\w)", GONE, content)
    return content


def people_in(rooms, besides):
    """The names and usernames of everyone who has belonged to these classrooms, apart from one account."""
    pupils = db.session.query(Account.name, Account.username).join(Enrollment, Enrollment.student_id == Account.id).filter(
        Enrollment.room_id.in_(rooms), Account.id != besides.id)
    owners = db.session.query(Account.name, Account.username).join(Room, Room.owner_id == Account.id).filter(
        Room.id.in_(rooms), Account.id != besides.id)
    own = {part.casefold() for part in [*besides.name.split(), besides.name, besides.username]}
    return {n for row in pupils.union(owners) for n in row if n.casefold() not in own}


# Erasure

def fingerprint(user):
    """What identifies one exact account in a restored backup."""
    return f"{user.id}:{user.created!r}:{user.username}"


def close(case, status, outcome):
    """Keep the least that shows the request was handled: its kind, dates, outcome and who handled it."""
    case.status, case.outcome, case.closed = status, outcome, time()
    case.username = case.contact = case.details = None


def footprint(user):
    """What erasing this account affects, as counts for the confirmation page."""
    def count(query):
        return query.count()
    rows = [("Tests and answers", count(Sitting.query.filter_by(student_id=user.id))),
            ("Flashcard rounds", count(Study.query.filter_by(student_id=user.id))),
            ("Classroom memberships", count(Enrollment.query.filter_by(student_id=user.id))),
            ("Consent records", count(Consent.query.filter_by(user_id=user.id))),
            ("School memberships", count(Membership.query.filter_by(user_id=user.id))),
            ("Classrooms to archive", count(Room.query.filter_by(owner_id=user.id, archived=False))),
            ("Tests and flashcard sets", count(Definition.query.filter_by(owner_id=user.id))),
            ("Submissions that would stay unmarked", count(Sitting.query.join(Assignment).join(Room).filter(
                Room.owner_id == user.id, Sitting.result["stats"]["pending"].as_integer() > 0)))]
    return [(label, n) for label, n in rows if n]


def erase(user, remember=True):
    """Remove an account and everything that identifies its owner, in the caller's transaction.

    Nothing about a student is kept, not even under a number: their answers, marks and ratings are deleted. When a teacher
    is erased, their own details and unused drafts go. The exact tests that students took stay, without an author, because
    they are part of those students' records. Foreign keys refuse the change if a new table is ever left out of this list.
    """
    user = Account.query.filter_by(id=user.id).with_for_update().populate_existing().one()
    if user.role == "platform":
        abort(403, "Platform administrator accounts are not erased here.")
    uid, username = user.id, user.username
    if remember:
        # A slow, salted hash, so the list cannot be used to test guesses at who was erased.
        db.session.add(Erasure(subject=uid, digest=generate_password_hash(fingerprint(user))))

    def drop(model, *where):
        model.query.filter(*where).delete(synchronize_session=False)

    def change(model, values, *where):
        model.query.filter(*where).update(values, synchronize_session=False)

    # Feedback to classmates can name this person. Only capitalized names go, so a comment about a river stays.
    if user.role == "student":
        for mark in Mark.query.join(Sitting, Sitting.id == Mark.sitting_id).join(Assignment, Assignment.id == Sitting.assignment_id).filter(
                Assignment.room_id.in_(db.select(Enrollment.room_id).where(Enrollment.student_id == uid)), Sitting.student_id != uid):
            mark.draft, mark.released = [redact(text, {user.name, username}, words=False) if text else text
                                         for text in (mark.draft, mark.released)]
    # Learning records.
    sittings = db.select(Sitting.id).where(Sitting.student_id == uid)
    drop(Response, Response.sitting_id.in_(sittings))
    drop(Mark, Mark.sitting_id.in_(sittings))
    drop(Sitting, Sitting.student_id == uid)
    drop(Rating, Rating.study_id.in_(db.select(Study.id).where(Study.student_id == uid)))
    drop(Study, Study.student_id == uid)
    drop(Enrollment, Enrollment.student_id == uid)
    # Links made for one student are from an earlier version. One nobody else used can go. The rest must not reopen for a class.
    used = or_(Assignment.id.in_(db.select(Sitting.assignment_id).where(Sitting.assignment_id.is_not(None))),
               Assignment.id.in_(db.select(Study.assignment_id).where(Study.assignment_id.is_not(None))))
    drop(Assignment, Assignment.student_id == uid, ~used)
    change(Assignment, {"student_id": None, "published": False}, Assignment.student_id == uid)
    # Work as a teacher. A class name or description can hold the teacher's own name.
    rooms = Room.query.filter_by(owner_id=uid).all()
    if rooms:
        owned = [room.id for room in rooms]
        change(Enrollment, {"status": "removed"}, Enrollment.room_id.in_(owned))
        change(Assignment, {"published": False}, Assignment.room_id.in_(owned))
        for room in rooms:
            room.owner_id = room.code = None
            room.archived, room.title, room.description = True, f"Grade {room.grade} classroom", ""
    called = {user.name, username, user.email}
    for mark in Mark.query.filter_by(teacher_id=uid):
        mark.teacher_id = None
        # Comments that were never released go. Students keep the ones they were given, without the name.
        mark.draft = redact(dict(mark.draft, comment=""), called) if mark.draft else mark.draft
        mark.released = redact(mark.released, called) if mark.released else mark.released
    documents = db.select(Definition.id).where(Definition.owner_id == uid)
    taken = or_(Edition.id.in_(db.select(Sitting.edition_id)), Edition.id.in_(
        db.select(Assignment.edition_id).join(Study, Study.assignment_id == Assignment.id).where(Assignment.edition_id.is_not(None))))
    unused = db.select(Edition.id).where(Edition.definition_id.in_(documents), ~taken)
    drop(Assignment, Assignment.edition_id.in_(unused))
    drop(Edition, Edition.definition_id.in_(documents), ~taken)
    drop(Definition, Definition.owner_id == uid, ~Definition.id.in_(db.select(Edition.definition_id)))
    for document in Definition.query.filter(Definition.owner_id == uid).all():
        for edition in Edition.query.filter_by(definition_id=document.id):
            paper = edition.snapshot
            label = f"Grade {paper['grade']} {paper['subject'].replace('-', ' ').title()} " + (
                "Flashcard Set" if paper.get("resource") == "cards" else "Practice Test")
            change(Assignment, {"title": label, "instructions": ""}, Assignment.edition_id == edition.id)
            # Questions may use a common first name, so only the full name, username or address is taken out of those.
            full = {n for n in called if n and (" " in n or n != user.name)}
            clean_copy = {k: redact(v, full, False) if k in ("questions", "sections", "references", "cards") else redact(v, called)
                          for k, v in paper.items() if k not in ("id", "version", "grade", "subject", "resource")}
            clean_copy = {**paper, **clean_copy}
            if clean_copy != paper:
                edition.snapshot = clean_copy
                edition.digest = digest(f"{edition.id}:{digest_of(clean_copy)}")
            document.title = label
        document.owner_id = document.origin = document.draft = None
        document.archived = True
    # The account itself.
    drop(Mail, Mail.user_id == uid)
    drop(Ticket, Ticket.user_id == uid)
    drop(Consent, Consent.user_id == uid)
    drop(Event, Event.user_id == uid)
    drop(Membership, or_(Membership.user_id == uid, Membership.invitee == username))
    drop(Audit, Audit.actor_id == uid, Audit.action == "Signed in")
    change(Audit, {"actor_id": None}, Audit.actor_id == uid)
    # Entries about the account name it by number.
    about = re.compile(rf"^(User|Appointed|Revoked school administrator|School \d+ released student|School recovery for|"
                       rf"Corrected the guardian contact for|Requested guardian agreement for) {uid}\b")
    for entry in Audit.query.filter(Audit.action.contains(f" {uid}")):
        entry.action = about.sub(r"\1 an erased account", entry.action)
    change(Consent, {"basis": "School authority attested"}, Consent.basis == f"School authority attested by {uid}")
    same = [PrivacyRequest.user_id == uid, PrivacyRequest.username == username]
    if user.email and not Account.query.filter(func.lower(Account.email) == user.email.lower(), Account.id != uid).first():
        # A request with a mistyped username still holds this person's address.
        same.append(db.and_(PrivacyRequest.user_id.is_(None), func.lower(PrivacyRequest.contact) == user.email.lower()))
    for case in PrivacyRequest.query.filter(or_(*same)).all():
        case.user_id = None
        if case.status in OPEN:
            close(case, "completed", "Account erased")
    db.session.flush()
    drop(Account, Account.id == uid)
    db.session.expire_all()


def ledger_lines(rows):
    return {row["digest"]: row for row in rows}


def read_ledger(path):
    """One JSON object to a line. A missing file or a damaged line stops the job, because either could bring an account back."""
    rows = [json.loads(line) for line in Path(path).read_text("utf8").splitlines() if line.strip()]
    if any(type(r.get("subject")) != int or type(r.get("digest")) != str or not isinstance(r.get("created"), (int, float)) for r in rows):
        raise ValueError("Unreadable erasure ledger")
    return rows


def write_ledger(path, create=False):
    """Merge the database's list into the file. A restored database knows less than the file, so nothing recent is dropped.

    Only `portal erasures PATH` may create the file. Anywhere else a missing one means a wrong path or a lost disk.
    """
    keep = time() - (current_app.config["BACKUP_DAYS"] + 7) * DAY
    rows = {} if create and not Path(path).exists() else ledger_lines(read_ledger(path))
    rows.update(ledger_lines(dict(subject=e.subject, digest=e.digest, created=e.created) for e in Erasure.query))
    text = "".join(json.dumps(r) + "\n" for r in sorted(rows.values(), key=lambda r: r["created"]) if r["created"] > keep)
    temporary = Path(f"{path}.{os.getpid()}.new")
    temporary.write_text(text, "utf8")
    os.replace(temporary, path)
    return text.count("\n")


def reapply(rows):
    """Erase again any account a restored backup brought back. An ID used by someone else never matches."""
    again = 0
    known = {d for d, in db.session.query(Erasure.digest)}
    for row in rows:
        user = db.session.get(Account, row["subject"])
        found = bool(user and check_password_hash(row["digest"], fingerprint(user)))
        if found:
            erase(user, remember=False)
            again += 1
        if row["digest"] not in known:
            db.session.add(Erasure(subject=row["subject"], digest=row["digest"], created=row["created"]))
        db.session.commit()
    if again:
        audit(f"Erased {again} restored accounts again")
        db.session.commit()
    return again


# Export

def stamp(at):
    return datetime.fromtimestamp(at, timezone.utc).isoformat(timespec="seconds") if at else None


def collect(user):
    """Everything held about one account in plain words. Other people's names, answers and accounts are left out."""
    schools = db.session.query(Membership.status, School.name).join(School).filter(Membership.user_id == user.id).all()
    data = dict(
        about="Data held by Syntech Academy about one account. Times are in UTC.",
        created=stamp(time()),
        account=dict(username=user.username, name=user.name, role=user.role, grade=user.grade, contact_email=user.email,
                     created=stamp(user.created), confirmed=user.verified, open=user.enabled and not user.hold,
                     managed_by=db.session.get(School, user.managed_by).name if user.managed_by else None),
        # An earlier guardian may be someone else, so only the agreement in force names one.
        guardian_agreements=[dict(given=stamp(c.created), method=policies.METHODS.get(c.method, c.basis.split(" by ")[0]),
            wording=(policies.WORDING | policies.SCHOOL_WORDING).get(c.version, "Not recorded"), wording_version=c.version,
            notice_version=c.notice, review=c.review, withdrawn=stamp(c.withdrawn), reason=c.reason,
            **(dict(guardian=c.guardian, relationship=c.relationship, contact_email=c.contact) if not c.withdrawn else {}))
            for c in consents(user)],
        login_history=[stamp(a.created) for a in Audit.query.filter_by(actor_id=user.id, action="Signed in").order_by(Audit.id)],
        # The numbers in these entries point at other records.
        account_activity=[dict(at=stamp(a.created), what=re.sub(r"\s*\b\d+\b", "", audit_text(a.action))) for a in
            Audit.query.filter(Audit.actor_id == user.id, Audit.action != "Signed in").order_by(Audit.id)],
        messages_sent=[dict(at=stamp(m.created), about=mail.LABELS.get(m.kind, m.kind), status=m.status)
                       for m in Mail.query.filter_by(user_id=user.id).order_by(Mail.id)],
        privacy_requests=[dict(reference=r.reference, about=KINDS[r.kind], received=stamp(r.created), status=STATES[r.status])
                          for r in PrivacyRequest.query.filter_by(user_id=user.id).order_by(PrivacyRequest.id)],
    )
    if user.role == "student":
        # A classroom's name often includes the teacher's.
        data["classrooms"] = [dict(name=f"Grade {grade} classroom", grade=grade, school=school, status=status) for grade, school, status in
            db.session.query(Room.grade, School.name, Enrollment.status).select_from(Enrollment).join(
                Room, Room.id == Enrollment.room_id).outerjoin(School, School.id == Room.school_id).filter(
                Enrollment.student_id == user.id).order_by(Enrollment.id)]
        rows = Sitting.query.filter_by(student_id=user.id).order_by(Sitting.id).all()
        rounds = Study.query.filter_by(student_id=user.id).order_by(Study.id).all()
        # Classwork is written by a teacher, whose text can name the teacher or another child.
        places = dict(db.session.query(Assignment.id, Assignment.room_id).filter(
            Assignment.id.in_({r.assignment_id for r in [*rows, *rounds]} - {None})).all())
        names = {room: people_in([room], user) for room in set(places.values())}
        data["practice_tests"] = [attempt_record(row, names.get(places.get(row.assignment_id), ())) for row in rows]
        data["flashcard_rounds"] = card_records(rounds, places, names)
    else:
        data["schools"] = [dict(name=name, status=status) for status, name in schools]
        rooms = Room.query.filter_by(owner_id=user.id).order_by(Room.id).all()
        names = people_in([r.id for r in rooms], user)
        data["classrooms"] = [dict(name=redact(r.title, names), description=redact(r.description, names), grade=r.grade,
                                   archived=r.archived) for r in rooms]
        data["resources"] = [dict(title=redact(d.title, names), archived=d.archived, draft=redact(d.draft, names))
                             for d in Definition.query.filter_by(owner_id=user.id).order_by(Definition.id)]
        # Students' work belongs to their own records, so only the amount of marking appears here.
        data["submissions_marked"] = Mark.query.filter_by(teacher_id=user.id).count()
    return data


def attempt_record(row, names=()):
    paper, given, feedback = restore(row.edition), answers(row), released(row)
    record = dict(title=redact(paper["title"], names), from_teacher=bool(row.assignment_id), started=stamp(row.started),
                  time_limit=stamp(row.deadline), submitted=stamp(row.completed), ran_out_of_time=row.expired)
    results = {}
    if row.completed:
        outcome = report(paper, given, feedback.get("scores"), (row.result or {}).get("automatic"))
        # The same rule as the results page: a class test keeps its marks back until the teacher releases them.
        waiting = bool(row.assignment_id and outcome["stats"]["pending"])
        record["marks"] = "Waiting for the teacher to release marks" if waiting else dict(
            earned=outcome["stats"]["earned"], available=outcome["stats"]["total"], percent=outcome["stats"]["score"])
        if not waiting:
            results = {q["id"]: rows for q, rows in outcome["marks"]["questions"]}
        if feedback.get("comment"):
            record["teacher_comment"] = redact(feedback["comment"], names)
    marked = {a.question for a in row.answers if a.flagged}
    record["answers"] = [dict(question=redact(q.get("prompt") or q.get("label"), names), flagged=q["id"] in marked, parts=[
        dict(part=redact(f["label"], names), answer=given.get(f"{q['id']}.{f['id']}"),
             **({"marks": results[q["id"]][i]["marks"], "out_of": f["marks"]} if q["id"] in results else {}))
        for i, f in enumerate(q["fields"])]) for q in paper["questions"]]
    return record


def card_records(rounds, places, names):
    decks = dict(db.session.query(Assignment.id, Edition.snapshot).join(Edition).filter(
        Assignment.id.in_({r.assignment_id for r in rounds} - {None})).all())
    records = []
    for row in rounds:
        deck = decks.get(row.assignment_id)
        deck = redact(decode(deck), names.get(places.get(row.assignment_id), ())) if deck else DECKS.get(row.deck) or {}
        cards = {c["id"]: c["question"] for c in deck.get("cards", [])}
        records.append(dict(title=deck.get("title", row.deck), from_teacher=bool(row.assignment_id), last_studied=stamp(row.updated),
            finished=stamp(row.completed), ratings=[dict(card=cards.get(r.card, "A card from an earlier version"),
                rating="Got It" if r.value == "got" else "Needs Practice") for r in row.ratings]))
    return records


def package(user):
    """Build the files in memory. No copy is written to disk or kept after the reply is sent."""
    data, buffer = collect(user), io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as files:
        files.writestr("read-me-first.html", render_template("privacy_export.html", data=data))
        files.writestr("data.json", json.dumps(data, indent=2, ensure_ascii=False))
    buffer.seek(0)
    response = send_file(buffer, "application/zip", as_attachment=True, download_name="syntech-academy-data.zip")
    response.cache_control.no_store = True
    return response


# Retention

def expired(now=None):
    """The rows each policy would remove now, as queries. The retention page counts them and `clean` deletes them."""
    now, config = now or time(), current_app.config
    return dict(
        # An account with any work, or with a link that can still be opened, is never an abandoned registration.
        registrations=Account.query.filter(Account.verified.is_(False), Account.managed_by.is_(None),
            Account.created < now - config["REGISTRATION_DAYS"] * DAY, Account.role.in_(("student", "teacher")),
            ~db.exists().where(Ticket.user_id == Account.id, Ticket.used.is_(False), Ticket.expires > now, Ticket.purpose != "session"),
            *[~db.exists().where(column == Account.id) for column in (
                Sitting.student_id, Study.student_id, Enrollment.student_id, Room.owner_id, Definition.owner_id, Membership.user_id)]),
        links=Ticket.query.filter(or_(Ticket.expires < now, db.and_(Ticket.purpose == "session",
                                  Ticket.seen < now - config["SESSION_IDLE_MINUTES"] * 60))),
        mail=Mail.query.filter(Mail.finished < now - config["MAIL_RECORD_DAYS"] * DAY),
        unconfirmed=PrivacyRequest.query.filter(PrivacyRequest.status == "new",
                                                PrivacyRequest.created < now - config["REQUEST_UNCONFIRMED_DAYS"] * DAY),
        requests=PrivacyRequest.query.filter(PrivacyRequest.closed < now - config["REQUEST_RECORD_DAYS"] * DAY),
        erasures=Erasure.query.filter(Erasure.created < now - (config["BACKUP_DAYS"] + 7) * DAY),
        logins=Audit.query.filter(Audit.action == "Signed in", Audit.created < now - config["SIGN_IN_DAYS"] * DAY),
        guests=Sitting.query.filter(Sitting.student_id.is_(None), Sitting.started < now - DAY),
    )


def clean():
    """Apply the retention policies. Without RETENTION_CLEANUP only expired links, counters and guest work go, as before."""
    done, due = {}, expired()
    done["guests"] = 0
    for row in due["guests"].limit(1000):
        db.session.delete(row)
        done["guests"] += 1
    done["links"] = due["links"].delete(synchronize_session=False)
    Throttle.query.filter(Throttle.expires < time()).delete(synchronize_session=False)
    db.session.commit()
    if not current_app.config["RETENTION_CLEANUP"]:
        return done
    done["registrations"] = 0
    for number, in due["registrations"].with_entities(Account.id).order_by(Account.id).limit(500).all():
        # Someone may be confirming it at this moment, so look again under a lock.
        user = Account.query.filter_by(id=number, verified=False).with_for_update().populate_existing().first()
        if user and expired()["registrations"].filter(Account.id == number).first():
            erase(user, remember=False)
            done["registrations"] += 1
        db.session.commit()
    done["unconfirmed"] = 0
    for case in due["unconfirmed"].limit(500):
        close(case, "expired", "Not confirmed in time")
        case.user_id = None
        done["unconfirmed"] += 1
    for name in ("mail", "requests", "erasures", "logins"):
        done[name] = due[name].delete(synchronize_session=False)
    if done["registrations"]:
        audit(f"Retention removed {done['registrations']} unconfirmed registrations")
    db.session.commit()
    return done


def beat(name, detail=None):
    db.session.merge(Heartbeat(name=name, at=time(), detail=detail))
    db.session.commit()


# Public pages

@portal.get("/privacy")
def privacy_notice():
    return render_template("privacy_notice.html", title="Privacy notice", version=policies.NOTICE, approved=policies.NOTICE_APPROVED,
                           wording=policies.WORDING[policies.CONSENT], config=current_app.config)


def reference():
    # Letters and digits that are hard to confuse when read out over the phone.
    return "PR-" + "".join(choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789") for _ in range(8))


def account_named(username):
    return Account.query.filter_by(username=username).first() if username else None


@portal.route("/privacy/request", methods=["GET", "POST"])
def privacy_request():
    """Anyone may ask. The reply never shows whether the account exists or whether the address matched."""
    if request.method == "POST":
        try:
            kind, username, contact = value("kind"), value("username", 40).lower(), value("email", 254)
            details = value("details", 1000, True)
            if kind not in KINDS:
                abort(400, "Choose what you would like us to do.")
            try:
                contact = validate_email(contact, check_deliverability=False).normalized
            except EmailNotValidError:
                abort(400, "Enter a valid email address.")
        except BadRequest as error:
            return render_template("privacy_request.html", title="Make a privacy request", kinds=KINDS, error=error.description), 400
        user = account_named(username)
        case = PrivacyRequest(reference=reference(), kind=kind, username=username, contact=contact, details=details or None)
        db.session.add(case)
        db.session.flush()
        if user and user.email and user.email.casefold() == contact.casefold():
            case.user_id = user.id
            if mail.recent(user, "privacy") < 5:
                queue(user, "privacy", case.id)
        db.session.commit()
        mail.kick()
        return render_template("privacy_request.html", title="Request received", kinds=KINDS, done=case.reference)
    return render_template("privacy_request.html", title="Make a privacy request", kinds=KINDS)


def private_link(code, prefix):
    item = Ticket.query.filter(Ticket.digest == digest(code), Ticket.used.is_(False), Ticket.purpose.like(prefix + ":%")).first_or_404()
    user = db.session.get(Account, item.user_id, with_for_update=True)
    item = Ticket.query.filter_by(id=item.id, used=False).with_for_update().populate_existing().first_or_404()
    if item.expires < time():
        abort(410)
    case = PrivacyRequest.query.filter_by(id=int(item.purpose.partition(":")[2]), user_id=user.id).with_for_update().first_or_404()
    return item, user, case


@portal.route("/privacy/confirm/<code>", methods=["GET", "POST"])
def privacy_confirm(code):
    item, user, case = private_link(code, "privacy")
    if case.status != "new":
        abort(410)
    if request.method == "POST":
        item.used, case.status, case.confirmed = True, "open", time()
        if case.kind == "withdrawal" and user.role == "student":
            # Withdrawing has to be as easy as agreeing was. This closes the account at once and can be undone.
            pause(user, "Withdrawn from the contact email")
            audit(f"Consent withdrawn, request {case.reference}", user.id)
        db.session.commit()
        return render_template("privacy_link.html", title="Request confirmed", case=case, kinds=KINDS, done=True, paused=user.hold)
    return render_template("privacy_link.html", title="Confirm your request", case=case, kinds=KINDS, username=user.username)


@portal.route("/privacy/export/<code>", methods=["GET", "POST"])
def privacy_export(code):
    item, user, case = private_link(code, "export")
    if case.status != "verified":
        abort(410)
    if request.method == "POST":
        response = package(user)
        item.used = True
        close(case, "completed", "Copy downloaded from the private link")
        audit(f"Data export delivered, request {case.reference}", user.id)
        db.session.commit()
        return response
    return render_template("privacy_link.html", title="Download your data", case=case, kinds=KINDS, export=True, username=user.username)


# Administration

def password_again():
    """These actions cannot be undone or reveal private data, so an open session is not enough."""
    key = limit(f"privacy:password:{current_user.id}", 15, everywhere=True)
    if not check_password_hash(current_user.password, request.form.get("password", "")[:129]):
        abort(400, "That is not your password. Nothing was changed.")
    from .core import forgive
    forgive([key])


def email_address():
    try:
        return validate_email(value("email", 254), check_deliverability=False).normalized
    except EmailNotValidError:
        abort(400, "Enter a valid email address.")


def back(message, endpoint, **params):
    db.session.commit()
    if message:
        flash(message)
    return redirect(url_for("portal." + endpoint, **params), code=303)


def problem(error, view, target):
    """Show the page again with the reason beside the form. What was typed stays, except the password."""
    db.session.rollback()
    return view(target, error.description), 400


@portal.route("/admin/privacy", methods=["GET", "POST"])
@role("platform")
def privacy():
    from .dashboards import listing
    tab = request.args.get("tab", "requests")
    if tab not in ("requests", "consent", "retention"):
        abort(404)
    if request.method == "POST":
        user = account_named(value("username", 40).lower())
        kind, source = value("kind"), value("source")
        if kind not in KINDS or source not in SOURCES:
            abort(400)
        if not user:
            flash("No account has that username. Check it with the person who asked.", "error")
            return redirect(url_for(".privacy"), code=303)
        case = PrivacyRequest(reference=reference(), kind=kind, source=source, status="open", username=user.username,
                              contact=user.email, user_id=user.id, handler_id=current_user.id)
        db.session.add(case)
        db.session.flush()
        audit(f"Recorded privacy request {case.reference}")
        return back("Request recorded.", "privacy_case", rid=case.id)
    context = {}
    if tab == "requests":
        query, status = PrivacyRequest.query, request.args.get("status", "waiting")
        if status == "waiting":
            query = query.filter(PrivacyRequest.status.in_(OPEN))
        elif status in STATES:
            query = query.filter_by(status=status)
        if request.args.get("kind") in KINDS:
            query = query.filter_by(kind=request.args["kind"])
        context["page"] = listing(query, (PrivacyRequest.reference, PrivacyRequest.username), dict(
            oldest=(PrivacyRequest.created, PrivacyRequest.id), recent=(PrivacyRequest.id.desc(),)))
    elif tab == "consent":
        newest = db.select(func.max(Consent.id)).group_by(Consent.user_id)
        query = db.session.query(Account, Consent).select_from(Account).outerjoin(
            Consent, db.and_(Consent.user_id == Account.id, Consent.id.in_(newest))).filter(Account.role == "student")
        live = db.and_(Account.verified.is_(True), Account.hold.is_(False), Consent.id.is_not(None), Consent.withdrawn.is_(None))
        review = db.and_(Account.verified.is_(True), Consent.id.is_not(None), Consent.withdrawn.is_(None), Consent.review != "accepted")
        states = {"Needs review": review, "Reviewed": db.and_(live, Consent.review == "accepted"),
                  "Paused": db.and_(Account.verified.is_(True), Account.hold.is_(True), ~func.coalesce(review, False)),
                  "Waiting for guardian": Account.verified.is_(False),
                  "No record": db.and_(Account.verified.is_(True), Account.hold.is_(False),
                                       or_(Consent.id.is_(None), Consent.withdrawn.is_not(None)))}
        if request.args.get("status") in states:
            query = query.filter(states[request.args["status"]])
        context.update(states=list(states), state=consent_state, page=listing(query, (Account.username, Account.name),
            dict(review=(db.case((states["Needs review"], 0), else_=1), Consent.created.desc().nulls_last(), Account.id.desc()),
                 recent=(Consent.created.desc().nulls_last(), Account.id.desc()), name=(Account.name, Account.id))))
    else:
        beat_row = db.session.get(Heartbeat, "maintenance")
        context.update(policies=policies.schedule(current_app.config), due={k: q.count() for k, q in expired().items()},
                       ran=beat_row, active=current_app.config["RETENTION_CLEANUP"], ledger=bool(current_app.config["ERASURE_LEDGER"]),
                       backup_days=current_app.config["BACKUP_DAYS"], approved=policies.NOTICE_APPROVED, notice=policies.NOTICE,
                       wording=policies.CONSENT, contact=current_app.config["PRIVACY_CONTACT"])
    return render_template("privacy_admin.html", title="Privacy and data", panel="privacy", tab=tab, kinds=KINDS, short=SHORT, labels=STATES,
                           sources=SOURCES, **context)


@portal.route("/admin/privacy/<int:rid>", methods=["GET", "POST"])
@role("platform")
def privacy_case(rid):
    if request.method == "POST":
        try:
            return act(rid)
        except BadRequest as error:
            return problem(error, show_case, rid)
    return show_case(rid)


def show_case(rid, error=None):
    case = PrivacyRequest.query.filter_by(id=rid).first_or_404()
    user = db.session.get(Account, case.user_id) if case.user_id else account_named(case.username) if case.status in OPEN else None
    others = PrivacyRequest.query.filter(PrivacyRequest.id != rid, PrivacyRequest.status.in_(OPEN), or_(
        PrivacyRequest.user_id == user.id, PrivacyRequest.username == user.username)).order_by(PrivacyRequest.id).limit(5).all() if user else []
    return render_template("privacy_case.html", title=f"Request {case.reference}", panel="privacy", case=case, user=user, short=SHORT,
        error=error, others=others, agreed=consents(user).first() if user and user.role == "student" else None,
        kinds=KINDS, labels=STATES, sources=SOURCES, identity=policies.IDENTITY, reasons=REASONS, open=case.status in OPEN,
        matched=bool(user and user.email and case.contact and user.email.casefold() == case.contact.casefold()),
        school=db.session.get(School, user.managed_by) if user and user.managed_by else None,
        effects=footprint(user) if user and case.kind == "deletion" else [], hours=current_app.config["EXPORT_HOURS"],
        sent=bool(user and case.outcome and case.status == "verified"),
        handler=db.session.get(Account, case.handler_id) if case.handler_id else None,
        ledger=bool(current_app.config["ERASURE_LEDGER"]), owed=owed(user, case.id) if user else [])


def owed(user, rid):
    """Requests for the data that deleting it would make impossible to answer."""
    return [r.reference for r in PrivacyRequest.query.filter(PrivacyRequest.user_id == user.id, PrivacyRequest.id != rid,
        PrivacyRequest.kind.in_(("access", "export")), PrivacyRequest.status.in_(OPEN)).order_by(PrivacyRequest.id)]


def act(rid):
    """Move one request forward. Its row and the account stay locked, so two administrators cannot both act on it."""
    action = value("action")
    # Accounts are always locked before anything that refers to them.
    found = PrivacyRequest.query.filter_by(id=rid).first_or_404()
    target = found.user_id or getattr(account_named(found.username), "id", None)
    user = db.session.get(Account, target, with_for_update=True, populate_existing=True) if target else None
    case = PrivacyRequest.query.filter_by(id=rid).with_for_update().populate_existing().one()
    if case.status not in OPEN:
        abort(409, "This request is already closed.")
    if action == "decline":
        reason = value("reason")
        if reason not in REASONS:
            abort(400, "Choose a reason.")
        cancel(user.id, f"export:{case.id}", f"privacy:{case.id}") if user else None
        close(case, "declined", REASONS[reason])
        case.handler_id = current_user.id
        audit(f"Declined privacy request {case.reference}")
        return back("Request declined.", "privacy_case", rid=rid)
    if not user:
        abort(400, "No account matches this request, so it can only be declined.")
    if user.role == "platform" and case.kind == "deletion":
        abort(400, "Platform administrator accounts are not erased here.")
    case.handler_id = current_user.id
    if action == "verify":
        method = value("identity")
        if method not in policies.IDENTITY or (method == "account" and (user.role == "student" or not case.confirmed)):
            abort(400, "Choose how you confirmed who is asking.")
        if request.form.get("authority") != "yes":
            abort(400, "Confirm that this person may act for the account.")
        case.user_id, case.status, case.identity, case.verified = user.id, "verified", method, time()
        audit(f"Verified identity for privacy request {case.reference}")
        return back("Identity recorded. You can now act on the request.", "privacy_case", rid=rid)
    if case.status != "verified" or case.user_id != user.id:
        abort(409, "Record the identity check first.")
    if action == "erase" and case.kind == "deletion" and value("confirm", 40).lower() != user.username:
        abort(400, "The username does not match. Nothing was deleted.")
    if action == "erase" and case.kind == "deletion" and request.form.get("unfinished") != "yes" and (waiting := owed(user, rid)):
        abort(400, f"Finish {' and '.join(waiting)} first, or confirm that you are deleting without it. Nothing was deleted.")
    password_again()
    # The counter above is saved at once, which releases the locks. Take them again before changing anything.
    user = db.session.get(Account, user.id, with_for_update=True, populate_existing=True)
    case = PrivacyRequest.query.filter_by(id=rid).with_for_update().populate_existing().one()
    if not user or case.status != "verified" or case.user_id != user.id:
        abort(409, "This request changed while you were working. Open it again.")
    name = case.reference
    if action == "download" and case.kind in ("access", "export"):
        response = package(user)
        cancel(user.id, f"export:{case.id}")
        close(case, "completed", "Copy downloaded by the administrator to hand over")
        audit(f"Data export released, request {name}")
        db.session.commit()
        return response
    if action == "email" and case.kind in ("access", "export"):
        if not user.email:
            abort(400, "This account has no contact email. Download the copy and hand it over instead.")
        cancel(user.id, f"export:{case.id}")
        queue(user, "export", case.id)
        case.outcome = "Private link sent"
        audit(f"Data export link sent, request {name}")
        response = back("Private link sent to the contact email.", "privacy_case", rid=rid)
        mail.kick()
        return response
    if action == "correct" and case.kind == "correction":
        user.name = value("name", 60)
        if user.role != "student":
            address = email_address()
            if address != user.email:
                # Links already sent went to the old address.
                user.email = address
                cancel(user.id)
        if user.role == "student" and not user.managed_by:
            grade = request.form.get("grade", type=int)
            if grade not in (4, 5, 6):
                abort(400, "Choose a grade from 4 to 6.")
            user.grade = grade
        close(case, "completed", "Details corrected")
        audit(f"Corrected account details, request {name}")
        return back("Details corrected.", "privacy_case", rid=rid)
    if action == "withdraw" and case.kind == "withdrawal" and user.role == "student":
        # Also when the account is already paused. A new agreement may be waiting, or a link to give one.
        pause(user, "Withdrawn through a verified request")
        close(case, "completed", "Agreement withdrawn and account paused")
        audit(f"Consent withdrawn, request {name}")
        return back("Agreement withdrawn. The account is paused.", "privacy_case", rid=rid)
    if action == "erase" and case.kind == "deletion":
        erase(user)
        case = db.session.get(PrivacyRequest, rid)
        case.handler_id = current_user.id
        audit(f"Erased an account, request {name}")
        response = back("Account erased.", "privacy_case", rid=rid)
        try:
            if current_app.config["ERASURE_LEDGER"]:
                write_ledger(current_app.config["ERASURE_LEDGER"])
        except (OSError, ValueError) as error:
            # The database still holds the entry, and maintenance writes the file again.
            current_app.logger.error("Erasure ledger not written (%s)", type(error).__name__)
        return response
    abort(400, "That action does not fit this request.")


@portal.route("/admin/privacy/consent/<int:uid>", methods=["GET", "POST"])
@role("platform")
def privacy_consent(uid):
    if request.method == "POST":
        try:
            return review_consent(uid)
        except BadRequest as error:
            return problem(error, show_consent, uid)
    return show_consent(uid)


def show_consent(uid, error=None):
    user = Account.query.filter_by(id=uid, role="student").first_or_404()
    history = consents(user).all()
    return render_template("privacy_consent.html", title="Guardian agreement", panel="privacy", user=user, history=history, error=error,
        state=consent_state(user, history[0] if history else None), checks=policies.CHECKS, methods=policies.METHODS,
        wording=policies.WORDING | policies.SCHOOL_WORDING, school=db.session.get(School, user.managed_by) if user.managed_by else None,
        waiting=Ticket.query.filter(Ticket.user_id == uid, Ticket.used.is_(False), Ticket.expires > time(),
                                    Ticket.purpose.in_(("verify", "consent"))).first())


def review_consent(uid):
    action = value("action")
    if action in ("accept", "decline", "correct"):
        password_again()
    user = Account.query.filter_by(id=uid, role="student").with_for_update().populate_existing().first_or_404()
    latest = consents(user).with_for_update().first()
    if action in ("accept", "decline"):
        # The page names the record it showed, so a newer agreement is never judged unseen.
        if not latest or latest.withdrawn or request.form.get("consent", type=int) != latest.id:
            abort(400, "This agreement has changed. Read the latest one first.")
        latest.reviewed = time()
        if action == "accept":
            method = value("checked")
            if method not in policies.CHECKS:
                abort(400, "Choose how you checked the guardian.")
            latest.review, latest.checked_by, user.hold = "accepted", method, False
            message = "Guardian reviewed."
        else:
            latest.review = "declined"
            pause(user, "Guardian could not be confirmed")
            message = "Agreement declined. The account is paused."
        audit(f"Guardian agreement {latest.id} {latest.review}")
        return back(message, "privacy_consent", uid=uid)
    if action not in ("resend", "correct") or user.managed_by:
        abort(400, "A school manages this account, so the school renews its agreement under Students." if user.managed_by else "Unknown action.")
    if action == "correct":
        address, method = email_address(), value("identity", optional=True)
        if user.verified or user.hold:
            # This address can reset the password and open the account, so it is as sensitive as an export.
            if method not in policies.CHECKS:
                abort(400, "Choose how you confirmed who is asking.")
            if request.form.get("authority") != "yes":
                abort(400, "Confirm that this person may act for the student.")
            # The person who agreed used the old address, so the account waits for the right guardian and a review.
            pause(user, "Contact address corrected")
        cancel(user.id)
        user.email = address
        audit(f"Corrected the guardian contact for {user.id}" + (f", identity check: {method}" if method else ""))
    if not user.email:
        abort(400, "Add the guardian’s email address first.")
    queue(user, "consent" if user.verified else "verify")
    audit(f"Requested guardian agreement for {user.id}")
    response = back("A new private link is on its way. Earlier links have stopped working.", "privacy_consent", uid=uid)
    mail.kick()
    return response
