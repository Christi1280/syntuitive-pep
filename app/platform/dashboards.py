from collections import defaultdict
from datetime import datetime, timezone
import re
from secrets import token_urlsafe
from time import time

from flask import abort, request, render_template, session, redirect, url_for, current_app
from flask_login import current_user
from werkzeug.security import generate_password_hash
from sqlalchemy import or_

from app.assessment.catalog import PAPERS, PROVISIONAL_IDS
from app.data.activities import DECKS
from .core import portal, role, saved, record, audit, number, value
from .models import (db, Account, School, Membership, Room, Enrollment, Definition, Event, Assignment,
                     Sitting, Study, Withdrawal, Audit, Consent, Ticket)
from .rooms import active_school
from .storage import expire_due
from .auth import send_ticket


def insights(rows):
    grouped = defaultdict(lambda: [0,0,0,0,0])
    for row in rows:
        if not row.result:
            continue
        subject = row.edition.snapshot["subject"].replace("-", " ").title()
        def add(key, data):
            for i, k in enumerate(("earned","marked","attempted","count","pending")):
                grouped[key][i] += data[k]
        add(subject, row.result["stats"])
        for strand in row.result["strands"]:
            add(subject + " / " + strand["name"], strand)
            for topic in strand["topics"]:
                add(subject + " / " + strand["name"] + " / " + topic["name"], topic)
        if row.result["unclassified"]["count"]:
            add(subject + " / Topic under review", row.result["unclassified"])
    return sorted(grouped.items())


def assignment_rows(room_ids):
    uid = current_user.id
    work = Assignment.query.filter(Assignment.room_id.in_(room_ids), Assignment.published.is_(True),
           or_(Assignment.student_id.is_(None), Assignment.student_id==uid)).order_by(
               Assignment.due.asc().nullslast()).all()
    ids = [a.id for a in work]
    grouped = defaultdict(list)
    for model in (Sitting, Study):
        for row in model.query.filter(model.student_id==uid, model.assignment_id.in_(ids)).order_by(model.id.desc()):
            grouped[row.assignment_id].append(row)
    result = []
    now = time()
    for a in work:
        attempts = grouped[a.id]
        last = attempts[0] if attempts else None
        done = sum(x.completed is not None for x in attempts)
        late = a.due and a.due <= now
        status = "Not started"
        if last:
            if not last.completed:
                status = "In progress"
            elif isinstance(last, Sitting) and last.result["stats"]["pending"]:
                status = "Submitted · Awaiting marking"
            else:
                status = "Completed"
        if late and (not last or not last.completed):
            status = "Overdue"
        if a.starts > now:
            status = "Opens " + datetime.fromtimestamp(a.starts, timezone.utc).strftime("%d %b %H:%M UTC")
        if a.due and 0 < a.due-now <= 3*86400 and not done:
            record(uid, "Due soon · " + a.title, True, f"due:{uid}:{a.id}")
        result.append((a, status, a.starts <= now and (not late or a.late) and done < a.attempts, last))
    db.session.commit()
    return result


@portal.get("/dashboard")
@role()
def dashboard():
    uid = current_user.id
    kind = current_user.role
    context = dict(now=time(), events=Event.query.filter_by(user_id=uid).order_by(Event.id.desc()).limit(12).all())
    if kind == "student":
        query = Sitting.query.filter_by(student_id=uid)
        expire_due(query)
        rooms = Room.query.join(Enrollment).filter(Enrollment.student_id==uid, Enrollment.status=="active",
                                                   Room.archived.is_(False)).all()
        rooms = [r for r in rooms if not r.school_id or active_school(r.school_id, r.owner_id)]
        work = assignment_rows([r.id for r in rooms])
        history = query.order_by(Sitting.started.desc())
        panel = request.args.get("view", "home")
        page = db.paginate(history.statement, per_page=20, error_out=False)
        sessions = Study.query.filter_by(student_id=uid, assignment_id=None).order_by(Study.id.desc()).limit(150).all()
        decks = {}
        for s in sessions:
            if s.deck in DECKS and s.version == DECKS[s.deck]["version"]:
                info = decks.setdefault(s.deck, dict(deck=DECKS[s.deck], latest=s, ratings={}))
                for r in s.ratings:
                    info["ratings"].setdefault(r.card,r.value)
        context.update(rooms=rooms, work=work, page=page, panel=panel, decks=decks,
                       active=query.filter_by(completed=None).all(),
                       analytics=insights(history.limit(100).all()) if panel=="analytics" else [])
    elif kind == "teacher":
        schools = db.session.query(Membership, School).join(School).filter(
            Membership.user_id==uid, Membership.status!="removed", School.active.is_(True)).all()
        active = [s.id for m,s in schools if m.status=="active"]
        rooms = Room.query.filter(Room.owner_id==uid, Room.archived.is_(False),
                                  or_(Room.school_id.is_(None),Room.school_id.in_(active))).all()
        ids = [r.id for r in rooms]
        query = Sitting.query.join(Assignment).filter(Assignment.room_id.in_(ids))
        expire_due(query)
        submitted = query.filter(Sitting.completed.is_not(None)).order_by(Sitting.completed.desc()).limit(100).all()
        context["names"] = dict(db.session.query(Account.id,Account.name).filter(
            Account.id.in_({s.student_id for s in submitted})).all())
        context.update(rooms=rooms, schools=schools, submissions=submitted,
            learners=Enrollment.query.filter(Enrollment.room_id.in_(ids),Enrollment.status=="active")
                       .with_entities(Enrollment.student_id).distinct().count(),
            work=Assignment.query.filter(Assignment.room_id.in_(ids), Assignment.published.is_(True),
                 or_(Assignment.due.is_(None), Assignment.due>time())).order_by(Assignment.due.asc().nullslast()).all(),
            papers=Definition.query.filter_by(owner_id=uid, archived=False).all())
    elif kind == "school":
        return redirect(url_for(".school"))
    else:
        return redirect(url_for(".admin"))
    return render_template("dashboard.html", title="My learning" if kind=="student" else "Teaching hub", **context)


@portal.get("/continue/<deck>")
@role("student")
def continue_set(deck):
    if deck not in DECKS:
        abort(404)
    session["grade"] = DECKS[deck]["grade"]
    return redirect(url_for("practice.study", deck_id=deck))


@portal.route("/notifications", methods=["GET","POST"])
@role()
def notifications():
    query = Event.query.filter_by(user_id=current_user.id, notice=True)
    if request.method=="POST":
        query.update({"seen":True})
        return saved("Notifications read.", "notifications")
    return render_template("notifications.html", title="Notifications", events=query.order_by(Event.id.desc()).limit(100))


@portal.post("/membership/<int:mid>")
@role("teacher")
def accept(mid):
    member = Membership.query.filter_by(id=mid, user_id=current_user.id, status="invited").first_or_404()
    member.status = "accepted"
    audit(f"Accepted invitation {mid}")
    return saved("Invitation accepted. A school administrator can now approve your membership.")


@portal.route("/school", methods=["GET","POST"])
@role("school")
def school():
    school = School.query.join(Membership).filter(Membership.user_id==current_user.id,
            Membership.status=="active", School.active.is_(True)).first_or_404()
    sid = school.id
    if request.method=="POST":
        action = value("action")
        if action=="edit":
            school.name, school.description = value("name"), value("description",500,True)
        elif action=="invite":
            user = Account.query.filter_by(username=value("username").lower(),role="teacher",enabled=True).first_or_404()
            m = Membership.query.filter_by(user_id=user.id,school_id=sid).first()
            if m and m.status!="removed":
                abort(409)
            if not m:
                m = Membership(user_id=user.id, school_id=sid)
                db.session.add(m)
            m.status = "invited"
            record(user.id, "Invitation to " + school.name, True)
            audit(f"Invited teacher {user.id} to school {sid}")
        elif action in ("approve","remove"):
            m = Membership.query.join(Account).filter(Account.role=="teacher",Membership.school_id==sid,
                                                       Membership.id==number("member")).first_or_404()
            if action=="approve" and m.status!="accepted":
                abort(409)
            m.status = "active" if action=="approve" else "removed"
            record(m.user_id, school.name+" membership "+m.status, True)
            audit(f"School {sid} membership {m.id} {m.status}")
        elif action=="archive":
            room = Room.query.filter_by(id=number("room"),school_id=sid).first_or_404()
            room.archived, room.code = True,None
            audit(f"School archived classroom {room.id}")
        elif action in ("provision","recover"):
            if action=="provision":
                if not request.form.get("authority"):
                    abort(400)
                username = value("username",40).lower()
                if not re.fullmatch("[a-z0-9_-]{4,40}", username):
                    abort(400)
                user = Account(username=username,name=value("name",60),role="student",
                               grade=number("grade",4,6), password=generate_password_hash(token_urlsafe()),
                               managed_by=sid,verified=True)
                db.session.add(user)
                db.session.flush()
                db.session.add(Consent(user_id=user.id, basis=f"School authority attested by {current_user.id}"))
            else:
                user = Account.query.filter_by(id=number("student"),managed_by=sid,role="student").first_or_404()
                user.epoch += 1
                Ticket.query.filter_by(user_id=user.id).update({"used":True})
            from .auth import digest
            code = token_urlsafe(32)
            db.session.add(Ticket(user_id=user.id,digest=digest(code),purpose="reset",expires=time()+1800))
            audit(f"School recovery for {user.id}")
            db.session.commit()
            return render_template("recovery.html",title="Private setup link",code=code,learner=user)
        else:
            abort(400)
        audit(f"School {sid} {action}")
        return saved("School updated.", "school")
    rooms = Room.query.filter_by(school_id=sid).all()
    ids = [room.id for room in rooms]
    return render_template("school.html",title=school.name,school=school,rooms=rooms,
        members=db.session.query(Membership,Account).join(Account).filter(Membership.school_id==sid,
                 Account.role=="teacher",Membership.status!="removed").all(),
        students=Account.query.filter_by(managed_by=sid).all(),
        population=Enrollment.query.filter(Enrollment.room_id.in_(ids),Enrollment.status=="active")
                   .with_entities(Enrollment.student_id).distinct().count(),
        analytics=insights(Sitting.query.join(Assignment).filter(Assignment.room_id.in_(ids),
                           Sitting.completed.is_not(None)).order_by(Sitting.completed.desc()).limit(100).all()))


@portal.route("/admin", methods=["GET","POST"])
@role("platform")
def admin():
    if request.method=="POST":
        action = value("action")
        if action=="school":
            school = School(name=value("name"))
            db.session.add(school)
        elif action=="approve":
            db.get_or_404(School,number("school")).active = True
        elif action=="appoint":
            school = db.get_or_404(School,number("school"))
            user = Account.query.filter_by(username=value("username").lower(),role="teacher",verified=True).first_or_404()
            if not school.active or Room.query.filter_by(owner_id=user.id,archived=False).first():
                abort(409,"Use a verified staff account without active classes.")
            user.role = "school"
            user.epoch += 1
            db.session.add(Membership(school_id=school.id,user_id=user.id,status="active"))
            audit(f"Appointed {user.id} to {school.id}")
        elif action=="toggle":
            user = db.get_or_404(Account,number("user"))
            if user.role=="platform":
                abort(403)
            user.enabled = not user.enabled
            user.epoch += 1
            audit(f"User {user.id} enabled={user.enabled}")
        elif action=="content":
            key = value("slug")
            if key not in PAPERS and key not in DECKS:
                abort(400)
            row = db.session.get(Withdrawal,key)
            if row:
                db.session.delete(row)
            else:
                db.session.add(Withdrawal(slug=key))
            audit(f"Changed publication {key}")
        else:
            abort(400)
        audit("Administration " + action)
        return saved("Changes saved.", "admin")
    query = Account.query.order_by(Account.id)
    return render_template("admin.html", title="Platform overview", users=db.paginate(query.statement,per_page=25),
        schools=School.query.all(), rooms=Room.query.all(), papers=PAPERS,decks=DECKS, provisional=PROVISIONAL_IDS,
        hidden={w.slug for w in Withdrawal.query.all()}, audits=Audit.query.order_by(Audit.id.desc()).limit(50).all(),
        attempts=Sitting.query.count())
