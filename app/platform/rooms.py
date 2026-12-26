"""Classrooms, membership, shared resources and the work that depends on them."""
from secrets import token_urlsafe
from time import time

from flask import abort, render_template, request, redirect, url_for, current_app
from flask_login import current_user
from sqlalchemy.orm import raiseload

from .core import portal, role, value, number, saved, audit, editor_save
from .models import (db, Room, School, Membership, Enrollment, Account, Assignment, Definition,
                     Edition, Rating, Sitting, Study, Withdrawal)
from .storage import restore, expire_due


def active_school(sid, uid):
    return bool(Membership.query.join(School).filter(
        Membership.school_id == sid, Membership.user_id == uid, Membership.status == "active",
        School.operating()).first())


def teacher_room(rid):
    room = Room.query.filter_by(id=rid, owner_id=current_user.id).first_or_404()
    if room.school_id and not active_school(room.school_id, current_user.id):
        if Membership.query.filter_by(school_id=room.school_id, user_id=current_user.id, status="active").first():
            explain_suspension(room)
        abort(404)
    return room


def explain_suspension(room):
    """Tell people who belong to a classroom why it is closed. Everyone else gets the usual “not found”."""
    if not room.archived and room.school_id and db.session.get(School, room.school_id).suspended:
        abort(403, "This school is paused on Syntech Academy, so its classrooms are closed for now. Nothing has been deleted.")


def open_room(room):
    """A classroom closes to students when it is archived or its teacher loses access."""
    owner = db.session.get(Account, room.owner_id) if room.owner_id else None
    return bool(not room.archived and owner and owner.enabled
            and (not room.school_id or active_school(room.school_id, room.owner_id)))


def enrolled(room, uid):
    if not open_room(room):
        if Enrollment.query.filter_by(room_id=room.id, student_id=uid, status="active").first():
            explain_suspension(room)
        abort(404)
    return Enrollment.query.filter_by(room_id=room.id, student_id=uid, status="active").first_or_404()


def publications():
    return Assignment.query.join(Edition).join(Definition).join(
        Room, Room.id == Assignment.room_id).filter(
        Assignment.published.is_(True), Definition.archived.is_(False),
        Definition.owner_id == Room.owner_id, Room.archived.is_(False),
        Edition.snapshot["resource"].as_string().in_(("tests", "cards")))


def authorized_assignment(aid, uid, starting=True):
    # Starting work locks the link so repeated requests share one attempt. Classmates saving answers
    # share it. Locking the joined rows as well would queue the whole class and could deadlock.
    a = publications().filter(Assignment.id == aid).with_for_update(
        of=Assignment, read=not starting).first_or_404()
    if starting and db.session.scalar(db.select(Definition.archived).join(Edition).where(Edition.id == a.edition_id)):
        # Archived while this request waited for the lock.
        abort(404)
    enrolled(db.get_or_404(Room, a.room_id), uid)
    return a


def finished_sets(sizes, student=None):
    """Who has finished each shared flashcard set: a whole round, or a rating for every card across shorter rounds.

    `sizes` maps a link to its number of cards. A short practice round on its own does not finish a set.
    """
    done = {aid:set() for aid in sizes}
    whole = db.session.query(Study.assignment_id,Study.student_id).filter(Study.assignment_id.in_(sizes),
        Study.completed.is_not(None),Study.state["practice"].as_boolean().is_(False))
    rated = db.session.query(Study.assignment_id,Study.student_id,db.func.count(db.distinct(Rating.card))).join(Rating).filter(
        Study.assignment_id.in_(sizes)).group_by(Study.assignment_id,Study.student_id)
    if student:
        whole, rated = whole.filter(Study.student_id==student), rated.filter(Study.student_id==student)
    for aid,uid in whole.distinct():
        done[aid].add(uid)
    for aid,uid,n in rated:
        if n>=sizes[aid]:
            done[aid].add(uid)
    return done


def unfinished(links, student=None):
    """The current students' tests and flashcard rounds that stop working if these links close, with whose they are
    and which link they belong to.

    A test whose time has run out is left out. It is submitted at its deadline either way.
    """
    def current(model):
        query = db.session.query(model.id, model.student_id, model.assignment_id).join(Assignment, Assignment.id==model.assignment_id).join(
            Enrollment, db.and_(Enrollment.room_id==Assignment.room_id, Enrollment.student_id==model.student_id)).filter(
            Enrollment.status=="active", Assignment.id.in_(links), Assignment.published.is_(True), model.completed.is_(None))
        return query.filter(model.student_id==student) if student else query
    latest = db.select(db.func.max(Study.id)).where(Study.assignment_id.in_(links)).group_by(Study.assignment_id, Study.student_id)
    rows = {f"t{i}":(uid,link) for i,uid,link in current(Sitting).filter(db.or_(Sitting.deadline.is_(None), Sitting.deadline>time()))}
    rows.update({f"c{i}":(uid,link) for i,uid,link in current(Study).filter(Study.id.in_(latest))})
    return rows


# What the teacher is about to do, and what it does to work in progress.
CLOSING = {
    "update": ("Share Anyway", "Sharing the new version closes the unfinished work below. Those students start again on the new version."),
    "unshare": ("Stop Sharing Anyway", "If you stop sharing now, the unfinished work below closes."),
    "archive": ("Archive Anyway", "If you archive this now, the unfinished work below closes."),
    "remove": ("Remove Anyway", "If you remove this student now, their unfinished work in this classroom closes."),
}


def settle(links, reason, back, student=None):
    """Ask before closing work in progress. Returns the question, or None once the teacher has agreed to this exact work.

    The links stay locked until the change is saved, so nobody can start in between. If more students began since the
    question was shown, their work is not in the answer and the question comes back with the new count.
    """
    ids = [i for i, in db.session.query(Assignment.id).filter(Assignment.id.in_(links)).order_by(Assignment.id).with_for_update()]
    work = unfinished(ids, student)
    agreed = set(filter(None, request.form.get("confirmed","").split(",")))
    if work.keys() <= agreed:
        return None
    db.session.rollback()
    tests = sum(k[0]=="t" for k in work)
    label, consequence = CLOSING[reason]
    question = dict(tests=tests, rounds=len(work)-tests, students=len({uid for uid,_ in work.values()}), consequence=consequence,
                    label=label, changed=bool(agreed), confirmed=",".join(sorted(work)))
    if editor_save():
        return dict(confirm=question), 409
    fields = [(k,v) for k,v in request.form.items(multi=True) if k not in ("csrf_token","confirmed","action")]
    return render_template("interrupt.html", title="Work in progress", question=question, fields=fields,
                           action=request.form["action"], back=back), 409


def room_links(rid):
    return [i for i, in db.session.query(Assignment.id).filter_by(room_id=rid, published=True)]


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
    if not room or not open_room(room):
        return saved("Check the class code with your teacher and try again.",view="rooms",join="error")
    entry = Enrollment.query.filter_by(room_id=room.id, student_id=current_user.id).first()
    if not entry or entry.status == "removed":
        if not entry:
            entry = Enrollment(room_id=room.id, student_id=current_user.id)
            db.session.add(entry)
        entry.status = "requested"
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
            # The student may be cancelling or leaving at this moment.
            row = Enrollment.query.filter_by(room_id=rid, id=number("member")).with_for_update().first_or_404()
            if action == "approve" and row.status != "requested":
                abort(409)
            if action == "remove" and (question := settle(room_links(rid), "remove", request.full_path, row.student_id)):
                return question
            row.status = "active" if action == "approve" else "removed"
            audit(f"{action} enrollment {row.id}")
        elif action in ("rotate", "revoke"):
            room.code = token_urlsafe(10) if action == "rotate" else None
        elif action == "share":
            from .builder import build, build_cards
            from .storage import publish, digest_of, snapshot_of
            doc = Definition.query.filter_by(id=number("document"),owner_id=current_user.id,
                archived=False).with_for_update().first_or_404()
            build_resource = build_cards if doc.slug.startswith("deck-") else build
            paper = build_resource(doc.draft,doc.slug)
            if paper["grade"] != room.grade:
                abort(400)
            prior = [i for i,e in Assignment.query.join(Edition).filter(Edition.definition_id==doc.id, Assignment.room_id==rid,
                Assignment.published.is_(True)).with_entities(Assignment.id, Edition.digest) if e != digest_of(snapshot_of(paper))]
            if question := settle(prior, "update", request.full_path):
                return question
            distribute(doc,publish(paper,doc),[rid],managed={rid})
            audit(f"Shared resource {doc.id} in {rid}")
        elif action == "unshare":
            link = publications().filter(Assignment.id==number("link"),Room.id==rid).with_for_update(of=Assignment).first_or_404()
            if question := settle([link.id], "unshare", request.full_path):
                return question
            link.published = False
            audit(f"Unshared link {link.id} from {rid}")
        elif action == "edit":
            room.title, room.description = value("title"), value("description", 500, True)
        elif action == "archive":
            if question := settle(room_links(rid), "archive", request.full_path):
                return question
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
        completions = {aid:n for aid,n in db.session.query(Sitting.assignment_id,db.func.count(db.distinct(Sitting.student_id))).filter(
            Sitting.assignment_id.in_(links),Sitting.completed.is_not(None)).group_by(Sitting.assignment_id)}
        sets = {p["link"]:len(p["cards"]) for p in context["resources"] if p["resource"]=="cards"}
        for aid,people in finished_sets(sets).items():
            completions[aid] = len(people)
        working = {}
        for uid,link in unfinished(links).values():
            working.setdefault(link,set()).add(uid)
        # The page leaves these questions to the server, which has the exact numbers.
        context["busy"] = set().union(*working.values())
        for item in context["resources"]:
            doc,digest = versions[item["link"]]
            item.update(changed=draft_digest(doc)!=digest,document=doc.id,finished_count=completions.get(item["link"],0),
                        working=len(working.get(item["link"],())))
    elif not teacher:
        context["open_work"] = len(unfinished(room_links(rid), current_user.id))
    return render_template("classroom.html",title=room.title,**context)


@portal.post("/classrooms/<int:rid>/leave")
@role("student")
def leave_room(rid):
    """A student may always leave, even while the classroom is closed. Their account and finished work stay."""
    row = Enrollment.query.filter_by(room_id=rid, student_id=current_user.id).filter(
        Enrollment.status.in_(("active","requested"))).with_for_update().first_or_404()
    if request.form.get("confirm") != "yes":
        abort(400, "Confirm that you want to leave this classroom.")
    asked = row.status == "requested"
    row.status = "removed"
    audit(f"Student left classroom {rid}")
    return saved("Request cancelled." if asked else "You left the classroom. Your finished work is still in History.", view="rooms")


@portal.post("/resources/<int:aid>/start")
@role("student")
def start_work(aid):
    uid = current_user.id
    query = Sitting.query.filter_by(student_id=uid, assignment_id=aid)
    # Expiry commits, which would release the lock taken below.
    expire_due(query)
    a = authorized_assignment(aid, uid)
    edition = db.get_or_404(Edition, a.edition_id)
    if edition.snapshot["resource"] != "tests":
        abort(404)
    paper = restore(edition)
    if db.session.get(Withdrawal, paper["id"]):
        abort(404)
    existing = query.filter_by(completed=None).first()
    if existing:
        token = existing.token
    else:
        token = current_app.extensions["assessment_attempts"].start(
            None, paper["id"], timed=paper.get("timing")=="timed" or (paper.get("timing","optional")=="optional" and request.form.get("timer")=="on"), minutes=paper["minutes"], edition=edition, assignment=a)
    return redirect(url_for("assessment.attempt", token=token))
