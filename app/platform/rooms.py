from datetime import datetime, timezone
from secrets import token_urlsafe
from time import time

from flask import abort, render_template, request, redirect, url_for, session, current_app
from flask_login import current_user

from app.assessment.catalog import PAPERS, available_paper
from app.data.activities import DECKS
from .core import portal, role, value, number, saved, audit, record
from .models import (db, Room, School, Membership, Enrollment, Account, Assignment, Definition,
                     Edition, Sitting, Study, Withdrawal)
from .storage import publish, restore, expire_due


def active_school(sid, uid):
    return bool(Membership.query.join(School).filter(
        Membership.school_id == sid, Membership.user_id == uid, Membership.status == "active",
        School.active.is_(True)).first())


def teacher_room(rid):
    room = Room.query.filter_by(id=rid, owner_id=current_user.id).first_or_404()
    if room.school_id and not active_school(room.school_id, current_user.id):
        abort(404)
    return room


def enrolled(room, uid):
    if room.archived or (room.school_id and not active_school(room.school_id, room.owner_id)):
        abort(404)
    return Enrollment.query.filter_by(room_id=room.id, student_id=uid, status="active").first_or_404()


def authorized_assignment(aid, uid, starting=True):
    a = Assignment.query.filter_by(id=aid, published=True).with_for_update().first_or_404()
    if a.student_id and a.student_id != uid:
        abort(404)
    enrolled(db.get_or_404(Room, a.room_id), uid)
    if starting and (a.starts > time() or (a.due and not a.late and a.due <= time())):
        abort(403, "This assignment is outside its study window.")
    return a


@portal.post("/classrooms")
@role("teacher")
def create_room():
    school_id = number("school") if request.form.get("school") else None
    if school_id and not active_school(school_id, current_user.id):
        abort(403)
    room = Room(owner_id=current_user.id, school_id=school_id, title=value("title"),
                description=value("description", 500, True), grade=number("grade", 4, 6),
                code=token_urlsafe(10))
    db.session.add(room)
    db.session.flush()
    audit(f"Created classroom {room.id}")
    return saved("Classroom ready.", "classroom", rid=room.id)


@portal.post("/join")
@role("student")
def join():
    room = Room.query.filter_by(code=value("code"), archived=False).first_or_404()
    if room.school_id and not active_school(room.school_id, room.owner_id):
        abort(404)
    entry = Enrollment.query.filter_by(room_id=room.id, student_id=current_user.id).first()
    if not entry or entry.status == "removed":
        if not entry:
            entry = Enrollment(room_id=room.id, student_id=current_user.id)
            db.session.add(entry)
        entry.status = "requested"
        record(room.owner_id, "New enrolment request for " + room.title, True)
    return saved("Request recorded. Your teacher can approve it.")


@portal.route("/classrooms/<int:rid>", methods=["GET", "POST"])
@role("teacher", "student")
def classroom(rid):
    teacher = current_user.role == "teacher"
    room = teacher_room(rid) if teacher else db.get_or_404(Room, rid)
    if not teacher:
        enrolled(room, current_user.id)
    if request.method == "POST":
        if not teacher:
            abort(403)
        action = value("action")
        if action in ("approve", "remove"):
            row = Enrollment.query.filter_by(room_id=rid, id=number("member")).first_or_404()
            if action == "approve" and row.status != "requested":
                abort(409)
            row.status = "active" if action == "approve" else "removed"
            record(row.student_id, ("Joined " if action == "approve" else "Left ") + room.title, True)
            audit(f"{action} enrolment {row.id}")
        elif action in ("rotate", "revoke"):
            room.code = token_urlsafe(10) if action == "rotate" else None
        elif action == "edit":
            room.title, room.description = value("title"), value("description", 500, True)
        elif action == "archive":
            room.archived, room.code = True, None
            audit(f"Archived classroom {rid}")
            return saved("Classroom archived.")
        else:
            abort(400)
        return saved("Classroom updated.", "classroom", rid=rid)
    from .dashboards import assignment_rows, insights
    assignments = Assignment.query.filter_by(room_id=rid).order_by(Assignment.id.desc())
    members, submissions, studies = [], [], []
    counts, selected = {}, None
    if teacher:
        members = db.session.query(Enrollment, Account).join(Account).filter(
            Enrollment.room_id == rid, Enrollment.status != "removed").all()
        query = Sitting.query.join(Assignment).filter(Assignment.room_id == rid)
        study_query = Study.query.join(Assignment).filter(Assignment.room_id == rid)
        selected = request.args.get("student", type=int)
        if selected:
            enrolled(room, selected)
            query = query.filter(Sitting.student_id == selected)
            study_query = study_query.filter(Study.student_id == selected)
        expire_due(query)
        submissions = query.order_by(Sitting.started.desc()).limit(100).all()
        studies = study_query.order_by(Study.updated.desc()).limit(100).all()
        for model, source in ((Study,study_query),(Sitting,query)):
            counts.update(dict(source.filter(model.completed.is_not(None)).with_entities(
                model.assignment_id, db.func.count(db.distinct(model.student_id))
            ).group_by(model.assignment_id).all()))
        assignments = assignments.all()
    else:
        assignments = assignment_rows([rid])
    names = {u.id: u.name for _, u in members}
    scores = [r.result["stats"]["score"] for r in submissions if r.result and r.result["stats"]["score"] is not None]
    return render_template("classroom.html", title=room.title, room=room, teacher=teacher,
                           counts=counts, selected=names.get(selected), finalized=len(scores),
                           average=round(sum(scores)/len(scores),1) if scores else None,
                           members=members, assignments=assignments, submissions=submissions, studies=studies,
                           names=names, analytics=insights(submissions))


def moment(field):
    raw = value(field, 32, True)
    try:
        return datetime.strptime(raw, "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc).timestamp() if raw else None
    except ValueError:
        abort(400)


def publish_work(a):
    a.published = True
    for member in Enrollment.query.filter_by(room_id=a.room_id, status="active"):
        if not a.student_id or member.student_id == a.student_id:
            record(member.student_id, "Assigned " + a.title, True, f"work:{a.id}:{member.student_id}")
    audit(f"Published assignment {a.id}")


@portal.route("/classrooms/<int:rid>/assign", methods=["GET", "POST"])
@role("teacher")
def assign(rid):
    room = teacher_room(rid)
    if room.archived:
        abort(403)
    hidden = {row.slug for row in Withdrawal.query.all()}
    options = {"paper:" + k: p["title"] for k,p in PAPERS.items()
               if p["grade"] == room.grade and available_paper(k) and k not in hidden}
    options.update({"cards:" + k: d["title"] + " · Flashcards" for k,d in DECKS.items()
                    if d["grade"] == room.grade and k not in hidden})
    versions = Edition.query.join(Definition).filter(Definition.owner_id == current_user.id,
                                                      Definition.archived.is_(False)).all()
    options.update({"version:" + str(v.id): v.snapshot["title"] + f" · Version {v.id}"
                    for v in versions if v.snapshot["grade"] == room.grade})
    if request.method == "POST":
        if request.form.get("publish"):
            a = Assignment.query.filter_by(room_id=rid, id=number("publish"), published=False).first_or_404()
            publish_work(a)
        else:
            resource = value("resource")
            if resource not in options:
                abort(400)
            kind, key = resource.split(":")
            uid = number("student") if request.form.get("student") else None
            if uid:
                enrolled(room, uid)
            a = Assignment(room_id=rid, student_id=uid, title=value("title"),
                           instructions=value("instructions", 1500, True), starts=moment("starts") or time(),
                           due=moment("due"), late=bool(request.form.get("late")),
                           timed=bool(request.form.get("timed")), attempts=number("attempts", 1, 10))
            if a.due and a.due <= a.starts:
                abort(400, "Set a deadline after the start.")
            if kind == "cards":
                a.deck = key
            else:
                a.edition_id = int(key) if kind == "version" else publish(PAPERS[key]).id
            db.session.add(a)
            db.session.flush()
            if request.form.get("action") == "publish":
                publish_work(a)
        return saved("Assignment saved.", "classroom", rid=rid)
    learners = Account.query.join(Enrollment, Enrollment.student_id == Account.id).filter(
        Enrollment.room_id == rid, Enrollment.status == "active").all()
    return render_template("assign.html", title="Create assignment", room=room, options=options, learners=learners)


@portal.post("/assignments/<int:aid>/start")
@role("student")
def start_work(aid):
    uid = current_user.id
    a = authorized_assignment(aid, uid)
    if a.deck:
        session["grade"] = DECKS[a.deck]["grade"]
        return redirect(url_for("practice.study", deck_id=a.deck, assignment=aid))
    edition = db.get_or_404(Edition, a.edition_id)
    paper = restore(edition)
    if db.session.get(Withdrawal, paper["id"]):
        abort(404)
    query = Sitting.query.filter_by(student_id=uid, assignment_id=aid)
    existing = query.filter_by(completed=None).first()
    if existing:
        token = existing.token
    else:
        if query.count() >= a.attempts:
            abort(409, "No attempts remaining.")
        token = current_app.extensions["assessment_attempts"].start(
            None, paper["id"], timed=a.timed, minutes=paper["minutes"], edition=edition, assignment=a)
    return redirect(url_for("assessment.attempt", token=token))
