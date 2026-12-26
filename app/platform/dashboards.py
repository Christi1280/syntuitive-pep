from collections import defaultdict
from datetime import datetime, timezone
import re
from secrets import randbelow, token_hex, token_urlsafe
from types import SimpleNamespace
from time import time

from flask import abort, request, render_template, session, redirect, url_for
from flask_login import current_user
from werkzeug.security import generate_password_hash
from sqlalchemy import or_
from sqlalchemy.orm import raiseload

from app.assessment.catalog import PAPERS, PROVISIONAL_IDS
from app.data.activities import DECKS
from . import mail as post, policies
from .core import portal, role, saved, audit, number, value
from .models import (db, Account, School, Membership, Room, Enrollment, Definition, Assignment, Heartbeat, Mail,
                     PrivacyRequest, Sitting, Study, Withdrawal, Audit, Consent, Ticket, Edition, Rating)
from .rooms import publications, settle, room_links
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


def school_insights(rows, least=policies.AGGREGATE_MINIMUM):
    """Accuracy for a whole school, showing nothing that describes fewer than `least` different students.

    Hiding one small topic is not enough when its total and every other topic are on screen, because subtraction gives
    the answer back. So the hidden parts of each group must together cover enough students, and larger parts are hidden
    until they do. Percentages are whole numbers and carry no counts, which also blurs the change one new test makes.
    """
    def node():
        return dict(earned=0, marked=0, students=set(), children=defaultdict(node))
    root = node()
    for row in rows:
        if not row.result:
            continue
        def add(entry, data):
            entry["earned"] += data["earned"]
            entry["marked"] += data["marked"]
            if data["marked"]:
                entry["students"].add(row.student_id)
        subject = root["children"][row.edition.snapshot["subject"]]
        add(subject, row.result["stats"])
        for strand in row.result["strands"]:
            branch = subject["children"][strand["name"]]
            add(branch, strand)
            for topic in strand["topics"]:
                add(branch["children"][topic["name"]], topic)
        if row.result["unclassified"]["count"]:
            add(subject["children"]["Other questions"], row.result["unclassified"])

    def reveal(children):
        parts = [(name,part) for name,part in sorted(children.items()) if part["marked"]]
        shown = {name for name,part in parts if len(part["students"])>=least}
        by_size = sorted(shown, key=lambda name: (len(children[name]["students"]),name))
        def hidden():
            return [part["students"] for name,part in parts if name not in shown]
        while by_size and hidden() and len(set().union(*hidden()))<least:
            shown.remove(by_size.pop(0))
        return [dict(name=name, rate=round(100*part["earned"]/part["marked"]), parts=reveal(part["children"]))
                if name in shown else dict(name=name, rate=None, parts=[]) for name,part in parts]
    # Subjects have no shared total on the page, so each one stands on its own.
    return [part if len(root["children"][part["name"]]["students"])>=least else dict(part, rate=None, parts=[])
            for part in [dict(name=name, rate=round(100*p["earned"]/p["marked"]), parts=reveal(p["children"]))
                         for name,p in sorted(root["children"].items()) if p["marked"]]]


def eligible_rooms(rooms):
    staff = set(db.session.query(Membership.school_id,Membership.user_id).join(School).filter(
        Membership.school_id.in_({r.school_id for r in rooms if r.school_id}),
        Membership.status=="active", School.operating()).all())
    owners = {i for i, in db.session.query(Account.id).filter(
        Account.id.in_({r.owner_id for r in rooms}), Account.enabled.is_(True))}
    return [r for r in rooms if r.owner_id in owners and (not r.school_id or (r.school_id,r.owner_id) in staff)]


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
            paused=[name for name, in db.session.query(School.name).join(Room,Room.school_id==School.id).join(
                Enrollment,Enrollment.room_id==Room.id).filter(Enrollment.student_id==uid,Enrollment.status=="active",
                Room.archived.is_(False),School.suspended.is_not(None)).distinct().order_by(School.name)],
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
            or_(db.and_(Membership.user_id==uid,Membership.status!="removed"),invitation()), School.active.is_(True)).limit(200).all()
        paused = [s.name for m,s in schools if s.suspended and m.status=="active"]
        schools = [(m,s) for m,s in schools if not s.suspended]
        rooms = eligible_rooms(Room.query.filter_by(owner_id=uid,archived=False).order_by(Room.id).all())
        if panel=="marking":
            rooms += eligible_rooms(Room.query.filter_by(owner_id=uid,archived=True).all())
        ids = [r.id for r in rooms]
        query = Sitting.query.join(Assignment).filter(Assignment.room_id.in_(ids))
        expire_due(query)
        context = dict(rooms=rooms, schools=schools, paused=paused)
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
            context.update(by_doc=by_doc, subjects=SUBJECT_PAIRS, draft_key=lambda: token_hex(16))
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


def invitation():
    """Invitations hold only the username that was typed. They reach whoever has it, now or later."""
    return db.and_(Membership.status=="invited",or_(Membership.user_id==current_user.id,
        db.and_(Membership.user_id.is_(None),Membership.invitee==current_user.username)))


@portal.post("/membership/<int:mid>")
@role("teacher")
def accept(mid):
    member = Membership.query.join(School).filter(Membership.id==mid, invitation(), School.operating()).with_for_update(
        of=Membership).first_or_404()
    # Someone who worked at the school before already has a row.
    Membership.query.filter(Membership.school_id==member.school_id,Membership.user_id==current_user.id,Membership.id!=mid,
                            Membership.status=="removed").delete()
    member.user_id, member.invitee, member.status = current_user.id, None, "accepted"
    audit(f"Accepted invitation {mid}")
    return saved("Invitation accepted. A school administrator can now approve your membership.")


def section(*names):
    """Administration pages show one section at a time. Without a name they open on the overview."""
    panel = request.args.get("view","home")
    if panel!="home" and panel not in names:
        abort(404)
    return panel


def place():
    """Return to the same section, search and page so repeated work keeps its place."""
    return {k:v for k,v in request.args.items() if k in ("view","q","role","status","grade","sort","page","kind")}


def listing(query, search, sorts, per_page=25):
    """One page of a long list. `search` holds the columns a term may match and `sorts` the orders on offer.

    Every order ends in an ID, so equal names cannot repeat or go missing between pages.
    """
    if term := request.args.get("q","").strip()[:100].replace("\0",""):
        query = query.filter(or_(*[column.icontains(term,autoescape=True) for column in search]))
    order = sorts.get(request.args.get("sort"), next(iter(sorts.values())))
    query = query.order_by(*order)
    # Rows may hold several entities, so count and slice here instead of using db.paginate.
    page, total = max(1,request.args.get("page",1,type=int)), query.order_by(None).count()
    pages = max(1,-(-total//per_page))
    # Removing the last row of the last page would otherwise leave an empty one.
    page = min(page,pages)
    return SimpleNamespace(items=query.limit(per_page).offset((page-1)*per_page).all(), total=total, page=page, pages=pages,
                           has_prev=page>1, prev_num=page-1, has_next=page<pages, next_num=page+1)


def class_sizes(rooms):
    return dict(db.session.query(Enrollment.room_id,db.func.count()).filter(Enrollment.room_id.in_([r.id for r in rooms]),
        Enrollment.status=="active").group_by(Enrollment.room_id).all())


def names_of(ids):
    return dict(db.session.query(Account.id,Account.name).filter(Account.id.in_(set(ids)-{None})).all())


def room_list(query):
    if (state := request.args.get("status")) in ("Active","Archived"):
        query = query.filter(Room.archived.is_(state=="Archived"))
    if (grade := request.args.get("grade",type=int)) in SUBJECT_PAIRS:
        query = query.filter(Room.grade==grade)
    return query


ROOM_SORTS = dict(grade=(Room.archived,Room.grade,Room.title,Room.id), title=(Room.title,Room.id), recent=(Room.id.desc(),))


def free_username(name):
    base = re.sub("[^a-z0-9_-]","",name.lower())[:30] or "student"
    while True:
        username = f"{base}-{randbelow(9000)+1000}"
        if not Account.query.filter_by(username=username).first():
            return username


def new_student(sid):
    """Create a school-managed student. The number we add means that nobody can test whether a username exists."""
    if not request.form.get("authority"):
        abort(400, "Confirm that you hold authority to create this account.")
    name, wanted = value("name",60), value("username",40,True).lower()
    if wanted and not re.fullmatch("[a-z0-9_-]{2,30}", wanted):
        abort(400, "Start the username with 2 to 30 letters, digits, underscores or hyphens.")
    user = Account(username=free_username(wanted or name), name=name, role="student", grade=number("grade",4,6),
                   password=generate_password_hash(token_urlsafe()), managed_by=sid, verified=True)
    db.session.add(user)
    db.session.flush()
    attest(user)
    return user


def attest(user):
    """The school states that it holds documented authority for this student."""
    db.session.add(Consent(user_id=user.id, basis="School authority attested", method="school",
                           version=policies.SCHOOL_CONSENT, notice=policies.NOTICE))


def daily_figures(school):
    """Statistics for a school, worked out at the first visit of the day and then left alone until the next.

    Live figures would move when one student submits or one teacher releases a mark, which gives that result away.
    """
    day, saved = int((time()-18000)//86400), school.figures or {}
    if (saved.get("day"),saved.get("least")) != (day,policies.AGGREGATE_MINIMUM):
        rows = Sitting.query.join(Assignment).join(Room).filter(Room.school_id==school.id,Sitting.completed.is_not(None)).options(
            raiseload(Sitting.answers),raiseload(Sitting.marking)).order_by(Sitting.completed.desc()).limit(500).all()
        saved = dict(day=day,least=policies.AGGREGATE_MINIMUM,subjects=school_insights(rows))
        school.figures = saved
        db.session.commit()
    return saved["subjects"]


@portal.route("/school", methods=["GET","POST"])
@role("school")
def school():
    school = School.query.join(Membership).filter(Membership.user_id==current_user.id,
            Membership.status=="active", School.active.is_(True)).first_or_404()
    sid = school.id
    panel = section("teachers","classrooms","students","profile")
    if school.suspended:
        if request.method=="POST":
            abort(409, "This school is paused, so nothing can be changed.")
        return render_template("school_paused.html",title=school.name,school=school)
    if request.method=="POST":
        action = value("action")
        if action=="edit":
            school.name, school.description = value("name"), value("description",500,True)
        elif action=="invite":
            # The reply and the list are the same whether or not a teacher has this username.
            username = value("username",40).lower()
            # Only this school's own rows are read, so nothing about other accounts can show.
            School.query.filter_by(id=sid).with_for_update().one()
            known = Membership.query.outerjoin(Account,Account.id==Membership.user_id).filter(Membership.school_id==sid,
                or_(Membership.invitee==username,db.and_(Membership.user_id.is_not(None),Account.username==username)))
            if known.filter(Membership.status!="removed").first():
                abort(409, "That username already has an invitation or belongs to your school.")
            m = known.filter(Membership.invitee==username).first()
            if not m:
                m = Membership(school_id=sid,invitee=username)
                db.session.add(m)
            m.status = "invited"
            audit(f"School {sid} sent an invitation")
            return saved("Invitation saved. If the username belongs to a verified teacher, they will see it under Classrooms.",
                         "school", **place())
        elif action in ("approve","remove"):
            m = Membership.query.outerjoin(Account,Account.id==Membership.user_id).filter(
                or_(Account.role=="teacher",Membership.status=="invited"),Membership.school_id==sid,
                Membership.id==number("member")).first_or_404()
            if action=="approve" and m.status!="accepted":
                abort(409)
            m.status = "active" if action=="approve" else "removed"
            audit(f"School {sid} membership {m.id} {m.status}")
        elif action=="archive":
            room = Room.query.filter_by(id=number("room"),school_id=sid).first_or_404()
            if question := settle(room_links(room.id),"archive",request.full_path):
                return question
            room.archived, room.code = True,None
            audit(f"School archived classroom {room.id}")
        elif action=="release":
            user = Account.query.filter_by(id=number("student"),managed_by=sid,role="student").with_for_update().first_or_404()
            from .privacy import pause
            Enrollment.query.filter(Enrollment.student_id==user.id,Enrollment.room_id.in_(
                db.select(Room.id).where(Room.school_id==sid))).update({"status":"removed"},synchronize_session=False)
            user.managed_by = None
            # The school's authority was the basis for this account, so it waits for a guardian's agreement.
            pause(user,"The student left the school that managed the account")
            audit(f"School {sid} released student {user.id}")
            return saved("Student removed from your school. Their account is paused until a guardian’s agreement is confirmed.",
                         "school",**place())
        elif action=="attest":
            user = Account.query.filter_by(id=number("student"),managed_by=sid,role="student",hold=True).with_for_update().first_or_404()
            if not request.form.get("authority"):
                abort(400, "Confirm that you hold authority for this student.")
            from .privacy import end_consent
            end_consent(user,"Replaced by a new agreement")
            attest(user)
            audit(f"School {sid} renewed an agreement")
            # The account was paused for a reason, so the school's word alone does not open it again.
            return saved("Agreement renewed. The account opens once a platform administrator has reviewed it.","school",**place())
        elif action in ("provision","recover"):
            if action=="provision":
                user = new_student(sid)
            else:
                user = Account.query.filter_by(id=number("student"),managed_by=sid,role="student",hold=False).first_or_404()
                from .auth import sign_out_everywhere
                sign_out_everywhere(user)
                # The old password may be what was shared, so it stops working at once.
                user.password = generate_password_hash(token_urlsafe())
            code = token_urlsafe(32)
            db.session.add(Ticket(user_id=user.id,digest=post.digest(code),purpose="reset",expires=time()+1800))
            audit(f"School recovery for {user.id}")
            db.session.commit()
            return render_template("recovery.html",title="Private setup link",code=code,learner=user)
        else:
            abort(400)
        audit(f"School {sid} {action}")
        return saved("School updated.", "school", **place())
    rooms, context = Room.query.filter_by(school_id=sid), {}
    staff = db.session.query(Membership,Account).select_from(Membership).outerjoin(Account,Account.id==Membership.user_id).filter(
        Membership.school_id==sid, Membership.status!="removed", or_(Account.role=="teacher",Membership.status=="invited"))
    pupils = Account.query.filter_by(managed_by=sid)
    invited = Membership.status=="invited"
    # Until someone accepts, show and search only the username that was typed.
    shown = db.case((invited,db.func.coalesce(Membership.invitee,Account.username)),else_=Account.name)
    if panel=="teachers":
        states = {"Active":"active","Invited":"invited","Awaiting approval":"accepted"}
        if (state := states.get(request.args.get("status"))):
            staff = staff.filter(Membership.status==state)
        context["page"] = listing(staff,(shown,db.case((invited,None),else_=Account.username)),
            dict(name=(shown,Membership.id),recent=(Membership.id.desc(),)))
    elif panel=="classrooms":
        context["page"] = listing(room_list(rooms).outerjoin(Account,Account.id==Room.owner_id),(Room.title,Account.name),ROOM_SORTS)
    elif panel=="students":
        if (grade := request.args.get("grade",type=int)) in SUBJECT_PAIRS:
            pupils = pupils.filter(Account.grade==grade)
        page = listing(pupils,(Account.name,Account.username),
            dict(name=(Account.name,Account.id),grade=(Account.grade,Account.name,Account.id),recent=(Account.id.desc(),)))
        context.update(page=page,renewed={i for i, in db.session.query(Consent.user_id).filter(
            Consent.user_id.in_([u.id for u in page.items if u.hold]),Consent.withdrawn.is_(None))})
    elif panel=="home":
        figures = daily_figures(school)
        ids = db.select(Room.id).where(Room.school_id==sid)
        open_rooms = rooms.filter(Room.archived.is_(False))
        context.update(waiting=staff.filter(Membership.status=="accepted").order_by(Account.name).limit(50).all(),
            members=staff.order_by(shown,Membership.id).limit(6).all(), rooms=open_rooms.order_by(Room.grade,Room.title).limit(6).all(),
            teacher_count=staff.filter(Membership.status=="active").count(), room_count=open_rooms.count(), pupil_count=pupils.count(),
            population=Enrollment.query.filter(Enrollment.room_id.in_(ids),Enrollment.status=="active")
                       .with_entities(Enrollment.student_id).distinct().count(),
            least=policies.AGGREGATE_MINIMUM,
            analytics=figures)
    shown_rooms = context["page"].items if panel=="classrooms" else context.get("rooms",[])
    return render_template("school.html",title=school.name,school=school,panel=panel,sizes=class_sizes(shown_rooms),
        owners=names_of(r.owner_id for r in shown_rooms),grades=list(SUBJECT_PAIRS),**context)


def health():
    """What an operator needs to notice: failures, stuck mail and a scheduler that has stopped."""
    beat = db.session.get(Heartbeat,"maintenance")
    counts = dict(db.session.query(Mail.status,db.func.count()).group_by(Mail.status).all())
    return dict(maintained=beat.at if beat else None, stalled=not beat or beat.at<time()-3600,
                mail_waiting=counts.get("pending",0)+counts.get("sending",0), mail_failed=counts.get("failed",0),
                privacy_open=PrivacyRequest.query.filter(PrivacyRequest.status.in_(("new","open","verified"))).count())


@portal.route("/admin", methods=["GET","POST"])
@role("platform")
def admin():
    panel = section("schools","resources","classrooms","accounts","mail","audit")
    if request.method=="POST":
        action, message = value("action"), "Changes saved."
        if action=="school":
            school = School(name=value("name"))
            db.session.add(school)
            message = f"{school.name} registered. Approve it when you are ready."
        elif action=="approve":
            school = db.get_or_404(School,number("school"))
            school.active, message = True, f"{school.name} approved."
        elif action in ("suspend","reactivate"):
            school = School.query.filter_by(id=number("school"),active=True).with_for_update().first_or_404()
            if bool(school.suspended)==(action=="suspend"):
                abort(409)
            # One field closes everything the school does. No account, classroom, enrollment or record changes.
            school.suspended = time() if action=="suspend" else None
            audit(f"{'Suspended' if school.suspended else 'Reactivated'} school {school.id}")
            message = f"{school.name} {'suspended' if school.suspended else 'reactivated'}."
        elif action=="appoint":
            school = db.get_or_404(School,number("school"))
            user = Account.query.filter_by(username=value("username").lower(),role="teacher",verified=True,
                                           enabled=True).with_for_update().first_or_404()
            if not school.active or school.suspended or Room.query.filter_by(owner_id=user.id,archived=False).first():
                abort(409,"Use a verified staff account without active classes.")
            user.role = "school"
            user.epoch += 1
            memberships = Membership.query.filter_by(user_id=user.id).all()
            for member in memberships:
                member.status = "active" if member.school_id == school.id else "removed"
            if not any(member.school_id==school.id for member in memberships):
                db.session.add(Membership(school_id=school.id,user_id=user.id,status="active"))
            audit(f"Appointed {user.id} to {school.id}")
            message = f"{user.name} is now an administrator of {school.name}."
        elif action=="revoke":
            user = Account.query.filter_by(id=number("user"),role="school").with_for_update().first_or_404()
            Membership.query.filter_by(user_id=user.id).update({"status":"removed"})
            user.epoch += 1
            user.role = "teacher"
            audit(f"Revoked school administrator {user.id}")
            message = f"{user.name} is a teacher again."
        elif action=="toggle":
            user = db.get_or_404(Account,number("user"))
            if user.role=="platform":
                abort(403)
            from .auth import sign_out_everywhere
            user.enabled = not user.enabled
            sign_out_everywhere(user)
            audit(f"User {user.id} enabled={user.enabled}")
            message = f"{user.name} ({user.username}) {'enabled' if user.enabled else 'disabled'}."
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
        elif action=="send":
            job = Mail.query.filter_by(id=number("mail")).with_for_update().first_or_404()
            if not post.retry(job):
                abort(409, "This message is finished. Its link has to be requested again.")
            audit(f"Retried message {job.id}")
            response = saved("Trying again now.", "admin", **place())
            post.kick()
            return response
        else:
            abort(400)
        audit("Administration " + action)
        return saved(message, "admin", **place())
    context = {}
    if panel=="accounts":
        query = Account.query
        if (kind := request.args.get("role")) in ("student","teacher","school","platform"):
            query = query.filter(Account.role==kind)
        if (state := request.args.get("status")) in ("Active","Disabled","Paused"):
            query = query.filter(Account.hold.is_(True)) if state=="Paused" else query.filter(Account.enabled.is_(state=="Active"))
        page = listing(query,(Account.username,Account.name),
            dict(oldest=(Account.id,),name=(Account.name,Account.id),recent=(Account.id.desc(),)))
        context.update(page=page,admins=dict(db.session.query(Membership.user_id,School.name).join(School).filter(
            Membership.user_id.in_([u.id for u in page.items if u.role=="school"]),Membership.status=="active").all()))
    elif panel=="schools":
        states = {"Active":School.operating(),"Suspended":School.suspended.is_not(None),"Awaiting approval":School.active.is_(False)}
        query = School.query
        if request.args.get("status") in states:
            query = query.filter(states[request.args["status"]])
        page = listing(query,(School.name,),dict(status=(School.active,School.name,School.id),name=(School.name,School.id),recent=(School.id.desc(),)))
        heads = defaultdict(list)
        for sid,name in db.session.query(Membership.school_id,Account.name).join(Account,Account.id==Membership.user_id).filter(
                Membership.school_id.in_([s.id for s in page.items]),Account.role=="school",Membership.status=="active").order_by(Account.name):
            heads[sid].append(name)
        # Schools can share a name, so those rows also show the number that tells them apart.
        shared = {name for name, in db.session.query(School.name).filter(School.name.in_([s.name for s in page.items])).group_by(
            School.name).having(db.func.count()>1)}
        context.update(page=page,heads=heads,shared=shared)
    elif panel=="classrooms":
        page = listing(room_list(Room.query).outerjoin(School,School.id==Room.school_id),(Room.title,School.name),
                       dict(title=(Room.archived,Room.title,Room.id),grade=ROOM_SORTS["grade"],recent=ROOM_SORTS["recent"]))
        context.update(page=page,sizes=class_sizes(page.items),school_names=dict(db.session.query(School.id,School.name).filter(
            School.id.in_({r.school_id for r in page.items}-{None})).all()))
    elif panel=="mail":
        states = {"Waiting":("pending","sending"),"Sent":("sent",),"Failed":("failed",),"Out of date":("expired",)}
        query = db.session.query(Mail,Account.username).outerjoin(Account,Account.id==Mail.user_id)
        if request.args.get("status") in states:
            query = query.filter(Mail.status.in_(states[request.args["status"]]))
        context.update(page=listing(query,(Account.username,),dict(recent=(Mail.id.desc(),))),kinds=post.LABELS)
    elif panel=="audit":
        # Older entries can hold marks. They are cleaned before display, but a search could still find them.
        entries = Audit.query.filter(~Audit.action.contains("{")) if request.args.get("q","").strip() else Audit.query
        context["page"] = listing(entries,(Audit.action,),dict(recent=(Audit.id.desc(),)),30)
    elif panel=="home":
        context.update(accounts=Account.query.count(),school_count=School.query.count(),room_count=Room.query.count(),
            attempts=Sitting.query.count(),pending_schools=School.query.filter_by(active=False).order_by(School.name).limit(50).all(),
            failures=Audit.query.filter(Audit.action.like("Server error %")).order_by(Audit.id.desc()).limit(10).all(),
            recent=Audit.query.order_by(Audit.id.desc()).limit(6).all(),**health())
    rows = context["page"].items if panel=="audit" else context.get("recent",[])
    return render_template("admin.html", title="Platform overview", panel=panel, papers=PAPERS, decks=DECKS, provisional=PROVISIONAL_IDS,
        actors=dict(db.session.query(Account.id,Account.username).filter(Account.id.in_({a.actor_id for a in rows}-{None})).all()),
        hidden={w.slug for w in Withdrawal.query.all()}, grades=list(SUBJECT_PAIRS), **context)
