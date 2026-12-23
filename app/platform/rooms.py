from secrets import token_urlsafe
from time import time

from flask import abort, render_template, request, redirect, url_for, current_app
from flask_login import current_user
from sqlalchemy.orm import raiseload

from .core import portal, role, value, number, saved, audit, record
from .models import (db, Room, School, Membership, Enrollment, Account, Assignment, Definition,
                     Edition, Sitting, Study, Withdrawal)
from .storage import restore, expire_due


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


def publications():
    return Assignment.query.join(Edition).join(Definition).join(
        Room, Room.id == Assignment.room_id).filter(
        Assignment.published.is_(True), Definition.archived.is_(False),
        Definition.owner_id == Room.owner_id, Room.archived.is_(False),
        Edition.snapshot["resource"].as_string().in_(("tests", "cards")))


def authorized_assignment(aid, uid, starting=True):
    a = publications().filter(Assignment.id == aid).with_for_update().first_or_404()
    enrolled(db.get_or_404(Room, a.room_id), uid)
    return a


def distribute(doc, edition, rooms, managed=None):
    # Preserve link IDs for unchanged publications and historical submissions.
    prior = Assignment.query.join(Edition).filter(
        Edition.definition_id == doc.id, Edition.snapshot["resource"].as_string().is_not(None),
        Assignment.published.is_(True)).all()
    keep = set(rooms)
    for link in prior:
        if managed is not None and link.room_id not in managed:
            continue
        if link.room_id in keep and link.edition_id == edition.id:
            keep.remove(link.room_id)
        else:
            link.published = False
    for rid in sorted(keep):
        db.session.add(Assignment(room_id=rid, edition_id=edition.id,
                                  published=True, title=edition.snapshot["title"]))
    db.session.flush()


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
    code = request.form.get("code","").strip()
    if not code or len(code)>100 or chr(0) in code:
        return saved("Enter the code your teacher gave you.",view="rooms",join="error")
    room = Room.query.filter_by(code=code, archived=False).with_for_update().first()
    if not room or (room.school_id and not active_school(room.school_id, room.owner_id)):
        return saved("Check the class code with your teacher and try again.",view="rooms",join="error")
    entry = Enrollment.query.filter_by(room_id=room.id, student_id=current_user.id).first()
    if not entry or entry.status == "removed":
        if not entry:
            entry = Enrollment(room_id=room.id, student_id=current_user.id)
            db.session.add(entry)
        entry.status = "requested"
        record(room.owner_id, "New enrollment request for " + room.title, True)
        return saved("Request sent. Waiting for teacher approval.",view="rooms")
    return saved("You already belong to this classroom." if entry.status=="active"
                 else "Your request is already waiting for teacher approval.",view="rooms")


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
        if room.archived:
            abort(409)
        action = value("action")
        if action in ("approve", "remove"):
            row = Enrollment.query.filter_by(room_id=rid, id=number("member")).first_or_404()
            if action == "approve" and row.status != "requested":
                abort(409)
            row.status = "active" if action == "approve" else "removed"
            record(row.student_id, ("Joined " if action == "approve" else "Left ") + room.title, True)
            audit(f"{action} enrollment {row.id}")
        elif action in ("rotate", "revoke"):
            room.code = token_urlsafe(10) if action == "rotate" else None
        elif action == "share":
            from .builder import build, build_cards
            from .storage import publish
            doc = Definition.query.filter_by(id=number("document"),owner_id=current_user.id,
                archived=False).with_for_update().first_or_404()
            build_resource = build_cards if doc.slug.startswith("deck-") else build
            paper = build_resource(doc.draft,doc.slug)
            if paper["grade"] != room.grade:
                abort(400)
            distribute(doc,publish(paper,doc),[rid],managed={rid})
            audit(f"Shared resource {doc.id} in {rid}")
        elif action == "unshare":
            link = publications().filter(Assignment.id==number("link"),Room.id==rid).with_for_update().first_or_404()
            link.published = False
            audit(f"Unshared link {link.id} from {rid}")
        elif action == "edit":
            room.title, room.description = value("title"), value("description", 500, True)
        elif action == "archive":
            room.archived, room.code = True, None
            audit(f"Archived classroom {rid}")
            return saved("Classroom archived.")
        else:
            abort(400)
        if action in ("share","unshare"):
            return saved("Classroom updated.","classroom",rid=rid,tab=request.args.get("tab","tests"))
        return saved("Classroom updated.", "classroom", rid=rid)
    from .dashboards import resources
    from .activity import performance
    context = dict(room=room, teacher=teacher, owner=db.get_or_404(Account, room.owner_id),
                   school=db.session.get(School,room.school_id) if room.school_id else None)
    if teacher:
        if room.archived:
            return render_template("classroom.html",title=room.title,**context)
        members = db.session.query(Enrollment,Account).join(Account).filter(
            Enrollment.room_id==rid,Enrollment.status!="removed").order_by(Account.name).all()
        selected = request.args.get("student",type=int)
        if selected:
            enrolled(room,selected)
        expire_due(Sitting.query.join(Assignment).filter(Assignment.room_id==rid))
        context["shareable"] = Definition.query.filter_by(owner_id=current_user.id,archived=False).filter(
            Definition.draft["grade"].as_integer()==room.grade).order_by(Definition.title).all()
        context.update(members=members,selected=next((u.name for m,u in members if u.id==selected),None))
        if request.args.get("tab","students") not in ("students","tests","cards","performance"):
            abort(404)
        if selected or request.args.get("pending") or request.args.get("tab")=="performance":
            context.update(performance([rid],selected,request.args.get("pending")=="1"))
        if selected:
            timestamps = [db.session.query(db.func.max(stamp)).select_from(model).join(Assignment).filter(
                Assignment.room_id==rid,model.student_id==selected).scalar() or 0 for model,stamp in
                [(Study,Study.updated),(Sitting,db.func.coalesce(Sitting.completed,Sitting.started))]]
            context["last_seen"] = max(timestamps)
    context["resources"] = resources([room], None if teacher else current_user.id)
    if teacher and context["resources"]:
        from .builder import draft_digest
        links = [p["link"] for p in context["resources"]]
        versions = {aid:(doc,digest) for aid,doc,digest in publications().filter(
            Assignment.id.in_(links),Room.id==rid).with_entities(Assignment.id,Definition,Edition.digest)}
        completions = {}
        for model in (Sitting,Study):
            completions.update(db.session.query(model.assignment_id,db.func.count(db.distinct(model.student_id))).filter(
                model.assignment_id.in_(links),model.completed.is_not(None)).group_by(model.assignment_id).all())
        for item in context["resources"]:
            doc,digest = versions[item["link"]]
            item.update(changed=draft_digest(doc)!=digest,document=doc.id,finished_count=completions.get(item["link"],0))
    return render_template("classroom.html",title=room.title,**context)


@portal.post("/resources/<int:aid>/start")
@role("student")
def start_work(aid):
    uid = current_user.id
    a = authorized_assignment(aid, uid)
    edition = db.get_or_404(Edition, a.edition_id)
    if edition.snapshot["resource"] != "tests":
        abort(404)
    paper = restore(edition)
    if db.session.get(Withdrawal, paper["id"]):
        abort(404)
    query = Sitting.query.filter_by(student_id=uid, assignment_id=aid)
    expire_due(query)
    existing = query.filter_by(completed=None).first()
    if existing:
        token = existing.token
    else:
        token = current_app.extensions["assessment_attempts"].start(
            None, paper["id"], timed=paper.get("timing")=="timed" or (paper.get("timing","optional")=="optional" and request.form.get("timer")=="on"), minutes=paper["minutes"], edition=edition, assignment=a)
    return redirect(url_for("assessment.attempt", token=token))
