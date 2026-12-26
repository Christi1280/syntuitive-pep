from collections import defaultdict
from datetime import datetime, timezone
import re
from secrets import token_urlsafe
from time import time

from flask import abort, request, render_template, session, redirect, url_for
from flask_login import current_user
from werkzeug.security import generate_password_hash
from sqlalchemy import or_
from sqlalchemy.orm import raiseload

from app.assessment.catalog import PAPERS, PROVISIONAL_IDS
from app.data.activities import DECKS
from .core import portal, role, saved, record, audit, number, value
from .models import (db, Account, School, Membership, Room, Enrollment, Definition, Event, Assignment,
                     Sitting, Study, Withdrawal, Audit, Consent, Ticket, Edition, Rating)
from .rooms import publications
from .activity import activity, decorate, history, marking_piles, performance, register
from .titles import title as educational
from app.assessment.catalog import available_paper
from app.data.activities import SUBJECT_PAIRS
from .storage import expire_due


def insights(rows, grade=None):
    grouped = defaultdict(lambda: [0,0,0,0,0,0])
    for row in rows:
        if not row.result:
            continue
        subject = row.edition.snapshot["subject"].replace("-", " ").title()
        def add(key, data):
            for i, k in enumerate(("earned","marked","attempted","count","pending")):
                grouped[key][i] += data[k]
            grouped[key][5] += data["attempted"] - data.get("counts",{}).get("Awaiting review",0)
        add(subject, row.result["stats"])
        for strand in row.result["strands"]:
            add(subject + " / " + strand["name"], strand)
            for topic in strand["topics"]:
                add(subject + " / " + strand["name"] + " / " + topic["name"], topic)
        if row.result["unclassified"]["count"]:
            add(subject + " / Other questions", row.result["unclassified"])
    tree = {}
    for key, values in sorted(grouped.items()):
        parts = key.split(" / ", 2)
        node = tree
        for part in parts:
            entry = node.setdefault(part, {"values":None, "children":{}})
            node = entry["children"]
        entry["values"] = values
    if grade:
        for key in SUBJECT_PAIRS[grade]:
            tree.setdefault(key.replace("-", " ").title(),dict(values=None,children={}))
    return tree


def eligible_rooms(rooms):
    staff = set(db.session.query(Membership.school_id,Membership.user_id).join(School).filter(
        Membership.school_id.in_({r.school_id for r in rooms if r.school_id}),
        Membership.status=="active", School.active.is_(True)).all())
    return [r for r in rooms if not r.school_id or (r.school_id,r.owner_id) in staff]


def resources(rooms, uid):
    names = {r.id:r.title for r in rooms}
    rows = publications().filter(Room.id.in_(names)).with_entities(
        Assignment.id, Assignment.room_id, Edition.snapshot).order_by(Assignment.id.desc()).limit(500)
    result = [dict(p, link=i, rid=rid, classroom=names[rid], source="From your teacher") for i,rid,p in rows]
    if uid:
        decorate(result, uid)
    return result


def student_view(uid, panel, rooms):
    query = Sitting.query.filter_by(student_id=uid)
    expire_due(query)
    if panel=="rooms":
        counts = defaultdict(dict)
        kind = Edition.snapshot["resource"].as_string().label("kind")
        for rid,key,n in publications().filter(Room.id.in_([r.id for r in rooms])).with_entities(
                Room.id,kind,db.func.count()).group_by(Room.id,"kind"):
            counts[rid][key] = n
        context = dict(rooms=rooms, counts=counts)
        context.update(owners=dict(db.session.query(Account.id,Account.name).filter(
            Account.id.in_([r.owner_id for r in rooms])).all()),
            schools_by_id=dict(db.session.query(School.id,School.name).filter(
                School.id.in_([r.school_id for r in rooms])).all()),
            requests=Room.query.join(Enrollment).filter(Enrollment.student_id==uid,
                Enrollment.status=="requested",Room.archived.is_(False)).limit(200).all())
        return context
    shared = resources(rooms,None)
    hidden = {w.slug for w in Withdrawal.query.all()}
    items = shared + [dict(p, title=educational(p), resource="tests", source="Syntech Academy")
                      for k,p in PAPERS.items() if k not in hidden and available_paper(k)]
    items += [dict(d, topic=d["title"], resource="cards", source="Syntech Academy")
              for k,d in DECKS.items() if k not in hidden]
    if panel=="history":
        return dict(page=history(uid,items))
    if panel in ("tests","cards"):
        items = [p for p in items if p["resource"]==panel]
    knowledge = decorate(items, uid)
    recent = sorted([p for p in items if p.get("updated")],key=lambda p:p["updated"],reverse=True)
    context = dict(rooms=rooms, shared=shared, items=items, subjects=SUBJECT_PAIRS,knowledge=knowledge,
        recent_sets=[p for p in recent if p["resource"]=="cards"],
        continuing=[p for p in recent if not p.get("finished")])
    if panel in ("home","analytics"):
        scores = Sitting.result["stats"]["score"].as_float()
        context["completed"], avg = query.filter(Sitting.completed.is_not(None)).with_entities(
            db.func.count(),db.func.avg(scores)).one()
        context.update(average=round(avg,1) if avg is not None else None,
            reviewed=Rating.query.join(Study).filter(Study.student_id==uid).count(),
            rounds=Study.query.filter(Study.student_id==uid,Study.completed.is_not(None)).count())
    if panel=="analytics":
        grade = request.args.get("grade",type=int)
        if grade not in SUBJECT_PAIRS:
            grade = current_user.grade
        latest = query.join(Edition).filter(Edition.snapshot["grade"].as_integer()==grade).options(raiseload(Sitting.answers),raiseload(Sitting.marking)).filter(
            Sitting.completed.is_not(None)).order_by(Sitting.completed.desc()).limit(100).all()
        context.update(chart=activity(query,Study.query.filter_by(student_id=uid)),
                       analytics=insights(latest,grade), performance_grade=grade)
    return context


@portal.get("/dashboard")
@role()
def dashboard():
    uid, kind = current_user.id, current_user.role
    if kind in ("school","platform"):
        return redirect(url_for(".school" if kind=="school" else ".admin"))
    panel = request.args.get("view","home")
    titles = dict(home="Overview",tests="Practice Tests",cards="Flashcards",games="Games",
                  analytics="My Progress",history="History",rooms="My Classrooms")
    if kind=="student":
        if panel=="games":
            return render_template("game.html",title="Games",panel=panel)
        rooms = eligible_rooms(Room.query.join(Enrollment).filter(Enrollment.student_id==uid,
            Enrollment.status=="active",Room.archived.is_(False)).order_by(Room.id).limit(200).all())
        context = student_view(uid,panel,rooms)
    else:
        titles = dict(home="Overview", rooms="Classrooms", tests="Practice Tests", cards="Flashcards", analytics="Student Progress", marking="Marking")
        schools = db.session.query(Membership, School).join(School).filter(
            Membership.user_id==uid, Membership.status!="removed", School.active.is_(True)).limit(200).all()
        rooms = eligible_rooms(Room.query.filter_by(owner_id=uid,archived=False).order_by(Room.id).all())
        if panel=="marking":
            rooms += eligible_rooms(Room.query.filter_by(owner_id=uid,archived=True).all())
        ids = [r.id for r in rooms]
        query = Sitting.query.join(Assignment).filter(Assignment.room_id.in_(ids))
        expire_due(query)
        context = dict(rooms=rooms, schools=schools)
        if panel in ("analytics","marking"):
            rid = request.args.get("room",type=int)
            if rid and rid not in ids:
                abort(404)
            context.update(performance([rid] if rid else ids, queue=panel=="marking"))
        else:
            published = publications().filter(Room.id.in_(ids))
            by_doc = defaultdict(list)
            shared_at = dict(published.with_entities(Definition.id,db.func.max(Assignment.starts))
                             .group_by(Definition.id).all()) if panel in ("tests","cards","home") else {}
            context["shared_at"] = shared_at
            if panel in ("cards","tests"):
                for did,name,digest in published.with_entities(Definition.id,Room.title,Edition.digest):
                    by_doc[did].append((name,digest))
            context.update(by_doc=by_doc, subjects=SUBJECT_PAIRS)
            if panel in ("tests","cards"):
                from .builder import draft_digest
                deck = Definition.slug.startswith("deck-")
                docs = Definition.query.filter_by(owner_id=uid).filter(deck if panel=="cards" else ~deck).order_by(Definition.id.desc()).all()
                context["papers"] = docs
                context["digests"] = {d.id:draft_digest(d) for d in docs if by_doc.get(d.id)}
            else:
                if panel=="rooms":
                    rooms += eligible_rooms(Room.query.filter_by(owner_id=uid,archived=True).all())
                context["school_names"] = {s.id:s.name for _,s in schools}
                counts = defaultdict(dict)
                for rid,status,count in db.session.query(Enrollment.room_id,Enrollment.status,db.func.count()).filter(
                    Enrollment.room_id.in_(ids)).group_by(Enrollment.room_id,Enrollment.status):
                    counts[rid][status]=count
                context.update(counts=counts, resource_counts=dict(published.with_entities(
                    Room.id,db.func.count()).group_by(Room.id).all()))
                if panel=="home":
                    last = {}
                    for model,stamp in [(Sitting,db.func.coalesce(Sitting.completed,Sitting.started)),(Study,Study.updated)]:
                        for rid,at in db.session.query(Assignment.room_id,db.func.max(stamp)).join(
                                model,model.assignment_id==Assignment.id).filter(Assignment.room_id.in_(ids)).group_by(Assignment.room_id):
                            last[rid] = max(last.get(rid,0),at)
                    rooms.sort(key=lambda r:last.get(r.id,0),reverse=True)
                    context.update(last=last,request_count=sum(n.get("requested",0) for n in counts.values()))
                    docs = Definition.query.filter_by(owner_id=uid)
                    context.update(updated=docs.filter_by(archived=False).order_by(
                        Definition.draft["updated"].as_float().desc().nullslast(),Definition.id.desc()).limit(5).all(),
                        requests=[r for r in rooms if counts[r.id].get("requested")])
                    asking = defaultdict(list)
                    for rid,name in db.session.query(Enrollment.room_id,Account.name).join(
                            Account,Account.id==Enrollment.student_id).filter(Enrollment.room_id.in_(ids),
                            Enrollment.status=="requested").order_by(Account.name).limit(200):
                        asking[rid].append(name)
                    context.update(asking=asking,piles=marking_piles(query),
                        register=register([r.id for r in rooms[:6]]),today=time())
                    context.update(performance(ids,preview=True))
                    # Compare both activity types by the timestamp displayed to teachers.
                    events = [(row.completed or row.started, row, "Submitted" if row.completed else "Started",
                               educational(row.edition.snapshot)) for row in context["submissions"]]
                    events.extend((row.updated, row, "Studied", context["deck_names"][row.assignment_id])
                                  for row in context["studies"])
                    context.update(events=sorted(events, key=lambda event: event[0], reverse=True)[:5],
                        pending=query.filter(Sitting.result["stats"]["pending"].as_integer()>0).count(),
                        learners=Enrollment.query.filter(Enrollment.room_id.in_(ids),Enrollment.status=="active")
                            .with_entities(Enrollment.student_id).distinct().count())
    if panel not in titles:
        abort(404)
    return render_template("dashboard.html", title=titles[panel], panel=panel, **context)


@portal.get("/continue/<deck>")
@role("student")
def continue_set(deck):
    if deck not in DECKS:
        abort(404)
    session["grade"] = DECKS[deck]["grade"]
    return redirect(url_for("practice.study", deck_id=deck))


@portal.post("/membership/<int:mid>")
@role("teacher")
def accept(mid):
    member = Membership.query.filter_by(id=mid, user_id=current_user.id, status="invited").first_or_404()
    member.status = "accepted"
    audit(f"Accepted invitation {mid}")
    return saved("Invitation accepted. A school administrator can now approve your membership.")


def section(*names):
    """Administration pages show one section at a time. Without a name they open on the overview."""
    panel = request.args.get("view","home")
    if panel!="home" and panel not in names:
        abort(404)
    return panel


def section_link(panel):
    return {} if panel=="home" else {"view":panel}


@portal.route("/school", methods=["GET","POST"])
@role("school")
def school():
    school = School.query.join(Membership).filter(Membership.user_id==current_user.id,
            Membership.status=="active", School.active.is_(True)).first_or_404()
    sid = school.id
    panel = section("teachers","classrooms","students","profile")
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
        return saved("School updated.", "school", **section_link(panel))
    rooms = Room.query.filter_by(school_id=sid).order_by(Room.archived,Room.grade,Room.title).all()
    ids = [room.id for room in rooms]
    return render_template("school.html",title=school.name,school=school,rooms=rooms,panel=panel,
        owners=dict(db.session.query(Account.id,Account.name).filter(Account.id.in_([r.owner_id for r in rooms])).all()),
        sizes=dict(db.session.query(Enrollment.room_id,db.func.count()).filter(Enrollment.room_id.in_(ids),
            Enrollment.status=="active").group_by(Enrollment.room_id).all()),
        members=db.session.query(Membership,Account).join(Account).filter(Membership.school_id==sid,
                 Account.role=="teacher",Membership.status!="removed").order_by(Account.name).all(),
        students=Account.query.filter_by(managed_by=sid).order_by(Account.name).all(),
        population=Enrollment.query.filter(Enrollment.room_id.in_(ids),Enrollment.status=="active")
                   .with_entities(Enrollment.student_id).distinct().count(),
        analytics=insights(Sitting.query.join(Assignment).filter(Assignment.room_id.in_(ids),
                           Sitting.completed.is_not(None)).order_by(Sitting.completed.desc()).limit(100).all()))


@portal.route("/admin", methods=["GET","POST"])
@role("platform")
def admin():
    panel = section("schools","resources","classrooms","accounts","audit")
    if request.method=="POST":
        action = value("action")
        if action=="school":
            school = School(name=value("name"))
            db.session.add(school)
        elif action=="approve":
            db.get_or_404(School,number("school")).active = True
        elif action=="appoint":
            school = db.get_or_404(School,number("school"))
            user = Account.query.filter_by(username=value("username").lower(),role="teacher",verified=True,
                                           enabled=True).with_for_update().first_or_404()
            if not school.active or Room.query.filter_by(owner_id=user.id,archived=False).first():
                abort(409,"Use a verified staff account without active classes.")
            user.role = "school"
            user.epoch += 1
            memberships = Membership.query.filter_by(user_id=user.id).all()
            for member in memberships:
                member.status = "active" if member.school_id == school.id else "removed"
            if not any(member.school_id==school.id for member in memberships):
                db.session.add(Membership(school_id=school.id,user_id=user.id,status="active"))
            audit(f"Appointed {user.id} to {school.id}")
        elif action=="revoke":
            user = Account.query.filter_by(id=number("user"),role="school").with_for_update().first_or_404()
            Membership.query.filter_by(user_id=user.id).update({"status":"removed"})
            user.epoch += 1
            user.role = "teacher"
            audit(f"Revoked school administrator {user.id}")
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
        # Return to the same section, search and page so repeated work keeps its place.
        return saved("Changes saved.", "admin", **{k:v for k,v in request.args.items()
                     if k in ("view","q","role","status","page")})
    query = Account.query.order_by(Account.id)
    if panel=="accounts":
        if term := request.args.get("q","").strip()[:100].replace("\0",""):
            query = query.filter(or_(Account.username.icontains(term,autoescape=True),Account.name.icontains(term,autoescape=True)))
        if (kind := request.args.get("role")) in ("student","teacher","school","platform"):
            query = query.filter(Account.role==kind)
        if (state := request.args.get("status")) in ("Active","Disabled"):
            query = query.filter(Account.enabled.is_(state=="Active"))
    audits = db.paginate(Audit.query.order_by(Audit.id.desc()).statement,per_page=30 if panel=="audit" else 6,
                         page=request.args.get("page",1,type=int) if panel=="audit" else 1,error_out=False)
    return render_template("admin.html", title="Platform overview", panel=panel, users=db.paginate(query.statement,
            per_page=25,page=request.args.get("page",1,type=int) if panel=="accounts" else 1,error_out=False),
        schools=School.query.order_by(School.active,School.name).all(), rooms=Room.query.order_by(Room.archived,Room.title).all(),
        accounts=Account.query.count(), papers=PAPERS,decks=DECKS, provisional=PROVISIONAL_IDS,
        sizes=dict(db.session.query(Enrollment.room_id,db.func.count()).filter(Enrollment.status=="active").group_by(Enrollment.room_id).all()),
        school_names=dict(db.session.query(School.id,School.name).all()),
        actors=dict(db.session.query(Account.id,Account.username).filter(Account.id.in_({a.actor_id for a in audits.items})).all()),
        hidden={w.slug for w in Withdrawal.query.all()}, audits=audits,
        admins=dict(db.session.query(Membership.user_id,School.name).join(School).join(
            Account,Account.id==Membership.user_id).filter(Account.role=="school",Membership.status=="active").all()),
        failures=Audit.query.filter(Audit.action.like("Server error %")).order_by(Audit.id.desc()).limit(10).all(),
        attempts=Sitting.query.count())
