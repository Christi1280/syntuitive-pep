"""Read-only projections. Callers supply student or classroom scoped queries."""
from collections import defaultdict
from datetime import datetime, timezone
from math import ceil
from time import time

from flask import request
from sqlalchemy.orm import raiseload

from app.data.activities import DECKS
from app.assessment.catalog import PAPERS
from .models import db, Assignment, Edition, Sitting, Study, Rating, Account, Room, Enrollment, Mark

DAY = 86400

# Internal learning indicators for a classroom's own teacher. They are not official PEP levels.
TESTS_NEEDED = 3
LEVELS = ((80, "Performing well"), (60, "Making progress"), (0, "Needs support"))
NO_LEVEL = "Insufficient data"


def standing(total, count):
    """Describe the average for a number of different tests. The level follows the average as displayed."""
    average = round(total/count,1) if count else None
    level = NO_LEVEL if count < TESTS_NEEDED else next(name for least,name in LEVELS if average >= least)
    return dict(average=average, count=count, level=level)


def midnight():
    return int((time()-18000)//DAY)*DAY+18000


def date_filter(query, column):
    days = request.args.get("days", type=int)
    if days in (7, 28, 84, 365):
        return query.filter(column >= midnight()-(days-1)*DAY)
    return query


def activity(tests, cards, default="4"):
    span = request.args.get("span",default)
    end = midnight()+DAY
    width, count = 7*DAY, 12 if span=="12" else 4
    sources = [(tests,Sitting.completed),(cards,Study.completed)]
    if span=="all":
        first = min([q.with_entities(db.func.min(col)).scalar() or end for q,col in sources])
        days = max(28,ceil((end-first)/DAY))
        width = max(1,ceil(days/84))*7*DAY
        count = ceil(days*DAY/width)
    start = end-width*count
    periods = []
    for i in range(count):
        stamp = start+i*width
        day = datetime.fromtimestamp(stamp-18000,timezone.utc)
        last = datetime.fromtimestamp(stamp+width-18001,timezone.utc)
        periods.append([day.strftime("%d %b" if count*width < 365*DAY else "%b %y"),0,0,day.strftime("%d %b %Y")+" – "+last.strftime("%d %b %Y")])
    for index,(query,col) in enumerate(sources,1):
        bucket = db.case(*[(col < start+i*width,i-1) for i in range(1,count)],else_=count-1).label("period")
        for n,total in query.with_entities(bucket,db.func.count()).filter(col>=start,col<end).group_by(bucket):
            periods[n][index] = total
    peak = max(max(p[1:3]) for p in periods)
    return dict(periods=periods, step=max(1,ceil(peak/4)), peak=peak,
                interval=width//DAY, span=span)


def marking_piles(query):
    """Group pending submissions by test and classroom. The caller scopes the query."""
    rows = query.join(Edition,Edition.id==Sitting.edition_id).join(Account,Account.id==Sitting.student_id).filter(
        Sitting.result["stats"]["pending"].as_integer()>0).with_entities(
            Sitting.id,Sitting.completed,Account.name,Assignment.room_id,Assignment.title,
            Edition.definition_id,Edition.snapshot["subject"].as_string().label("subject")
        ).order_by(Sitting.completed,Sitting.id).limit(500).all()
    piles = {}
    for row in rows:
        pile = piles.setdefault((row.room_id,row.definition_id),dict(first=row.id,oldest=row.completed,
            room=row.room_id,assessment=row.definition_id,title=row.title,subject=row.subject,count=0,names=[]))
        pile["count"] += 1
        if row.name not in pile["names"]:
            pile["names"].append(row.name)
    return list(piles.values())


def register(ids, days=14):
    """Count the students who practiced in each classroom on each of the last days."""
    start = midnight()-(days-1)*DAY
    present = defaultdict(set)
    for model,col in [(Sitting,db.func.coalesce(Sitting.completed,Sitting.started)),(Study,Study.updated)]:
        bucket = db.case(*[(col < start+i*DAY,i-1) for i in range(1,days)],else_=days-1).label("day")
        for rid,uid,day in db.session.query(Assignment.room_id,model.student_id,bucket).join(
                model,model.assignment_id==Assignment.id).filter(
                Assignment.room_id.in_(ids),col>=start).distinct():
            present[rid,day].add(uid)
    dates = [datetime.fromtimestamp(start+i*DAY-18000,timezone.utc) for i in range(days)]
    return dict(days=[dict(name=d.strftime("%a"),number=d.day,full=d.strftime("%A %d %B").replace(" 0"," "),
                           weekend=d.weekday()>4) for d in dates],
                rows={rid:[len(present[rid,i]) for i in range(days)] for rid in ids})


def decorate(items, uid):
    """Rank once per card and per attempt category. Ignore retired versions."""
    links = [p["link"] for p in items if p.get("link")]
    def visible(model):
        return db.or_(model.assignment_id.is_(None),model.assignment_id.in_(links))

    decks = {(p.get("link"),p["id"],p["version"]):p for p in items if p["resource"]=="cards"}
    tests = {(p.get("link"),p["id"]):p for p in items if p["resource"]=="tests"}
    knowledge = {}
    if decks:
        key = (Study.assignment_id,Study.deck,Study.version)
        latest = db.session.query(*key,Study.completed,Study.updated,db.func.row_number().over(
            partition_by=key,order_by=Study.id.desc()).label("pos")).filter(
                Study.student_id==uid,visible(Study)).subquery()
        for item in decks.values():
            item.update(reviewed=0,again=0,got=0)
        for r in db.session.execute(db.select(latest).where(latest.c.pos==1)):
            item = decks.get((r.assignment_id,r.deck,r.version))
            if item:
                item.update(updated=r.updated,finished=bool(r.completed))
        ranked = db.session.query(*key,Study.id,Rating.card,Rating.value,db.func.row_number().over(
            partition_by=(*key,Rating.card),order_by=Study.id.desc()).label("pos")).join(Rating).filter(
                Study.student_id==uid,visible(Study)).subquery()
        for r in db.session.execute(db.select(ranked).where(ranked.c.pos==1).order_by(ranked.c.id.desc())):
            item = decks.get((r.assignment_id,r.deck,r.version))
            if item:
                item["reviewed"] += 1
                item[r.value] += 1
                knowledge.setdefault((r.deck,r.version,r.card),r.value)
    if tests:
        slug = Edition.snapshot["id"].as_string()
        category = db.case((Sitting.completed.is_(None),"active"),
                           (Sitting.result["stats"]["pending"].as_integer()>0,"pending"),else_="final")
        ranked = db.session.query(Sitting.id,slug.label("slug"),category.label("kind"),
            db.func.row_number().over(partition_by=(Sitting.assignment_id,slug,category),
            order_by=(db.func.coalesce(Sitting.completed,Sitting.started).desc(),Sitting.id.desc())).label("pos")
            ).join(Edition).filter(Sitting.student_id==uid,visible(Sitting)).subquery()
        for row,slug,kind in db.session.query(Sitting,ranked.c.slug,ranked.c.kind).join(
                ranked,ranked.c.id==Sitting.id).filter(ranked.c.pos==1).options(raiseload(Sitting.marking)):
            item = tests.get((row.assignment_id,slug))
            if not item:
                continue
            if kind=="active":
                item.update(token=row.token,answered=sum(bool(a.values_map) for a in row.answers),updated=row.started)
            else:
                if kind=="final":
                    item["score"] = row.result["stats"]["score"]
                if row.completed > item.get("last",0):
                    item.update(last=row.completed,results=row.token,pending=kind=="pending")
    return dict(total=len(knowledge),got=list(knowledge.values()).count("got"),
                again=list(knowledge.values()).count("again"))


def card_metadata():
    # Public decks live in files. Private metadata comes from the exact historical edition.
    subject = db.func.coalesce(Edition.snapshot["subject"].as_string(),
        db.case({k:p["subject"] for k,p in DECKS.items()},value=Study.deck))
    title = db.func.coalesce(Edition.snapshot["title"].as_string(),
        db.case({k:p["title"] for k,p in DECKS.items()},value=Study.deck),Study.deck)
    return subject,title


def history(uid, items):
    cards = request.args.get("tab")=="cards"
    model = Study if cards else Sitting
    links = [p["link"] for p in items if p.get("link")]
    query = model.query.filter(model.student_id==uid)
    status = request.args.get("status")
    if cards:
        query = query.outerjoin(Assignment,Study.assignment_id==Assignment.id).outerjoin(
            Edition,Assignment.edition_id==Edition.id)
        subject,title = card_metadata()
        stamp = Study.updated
    else:
        query = query.join(Edition).options(raiseload(Sitting.answers),raiseload(Sitting.marking)).filter(
            db.or_(Sitting.completed.is_not(None), Sitting.assignment_id.is_(None),Sitting.assignment_id.in_(links)))
        subject = Edition.snapshot["subject"].as_string()
        prefix = db.literal("Grade ")+db.cast(Edition.snapshot["grade"].as_integer(),db.String)+" "+db.func.replace(subject,"-"," ")
        title = db.case((Edition.snapshot["resource"].as_string()=="tests",Edition.snapshot["title"].as_string()),
                        (Edition.snapshot["id"].as_string()=="demo-garden",prefix+" — Area"),else_=prefix+" Practice Test 1")
        stamp = db.func.coalesce(Sitting.completed,Sitting.started)
    if request.args.get("subject"):
        query = query.filter(subject==request.args["subject"])
    if request.args.get("source"):
        query = query.filter(model.assignment_id.is_(None) if request.args["source"]=="Syntech Academy" else model.assignment_id.is_not(None))
    if request.args.get("q"):
        query = query.filter(title.icontains(request.args["q"].strip()[:100],autoescape=True))
    if status=="In progress":
        query = query.filter(model.completed.is_(None))
    elif status=="Completed":
        query = query.filter(model.completed.is_not(None))
        if not cards:
            query = query.filter(Sitting.result["stats"]["pending"].as_integer()==0)
    elif status=="Awaiting marking" and not cards:
        query = query.filter(Sitting.result["stats"]["pending"].as_integer()>0)
    asc = request.args.get("sort")=="old"
    query = date_filter(query,stamp).order_by(stamp.asc() if asc else stamp.desc(),model.id.asc() if asc else model.id.desc())
    page = db.paginate(query.statement,per_page=20,max_per_page=20,error_out=False)
    if cards:
        available = {(p.get("link"),p["id"],p["version"]) for p in items if p["resource"]=="cards"}
        snapshots = dict(db.session.query(Assignment.id,Edition.snapshot).join(Edition).filter(
            Assignment.id.in_([r.assignment_id for r in page.items])).all())
        for r in page.items:
            r.meta = snapshots.get(r.assignment_id) or DECKS.get(r.deck,{})
            r.available = (r.assignment_id,r.deck,r.version) in available
    else:
        allowed = {p["id"] for p in items}
        for r in page.items:
            # Finished work opens even when its paper was withdrawn or its link closed.
            r.available = bool(r.completed) or r.edition.snapshot["id"] in allowed or bool(r.assignment_id and r.edition.snapshot["id"] not in PAPERS)
    return page


def performance(ids, student=None, queue=False, preview=False):
    from .dashboards import insights
    tests = Sitting.query.join(Assignment).join(Edition,Edition.id==Sitting.edition_id).filter(Assignment.room_id.in_(ids))
    studies = Study.query.join(Assignment).outerjoin(Edition,Edition.id==Assignment.edition_id).filter(Assignment.room_id.in_(ids))
    if student:
        tests = tests.filter(Sitting.student_id==student)
        studies = studies.filter(Study.student_id==student)
    filters = {}
    if queue:
        # Keep the selected learner and test visible even if the chosen dates or
        # subject yield no submissions. Classroom scope has already been applied.
        tests = tests.filter(Sitting.completed.is_not(None))
        filters["assessments"] = tests.with_entities(Edition.definition_id,Assignment.title).distinct().order_by(
            Assignment.title, Edition.definition_id).all()
        filters["learners"] = tests.join(Account,Account.id==Sitting.student_id).with_entities(
            Account.id,Account.name).distinct().order_by(Account.name,Account.id).all()
    subject = request.args.get("subject")
    if subject and not preview:
        tests = tests.filter(Edition.snapshot["subject"].as_string()==subject)
        studies = studies.filter(card_metadata()[0]==subject)
    if not preview:
        tests = date_filter(tests,db.func.coalesce(Sitting.completed,Sitting.started))
        studies = date_filter(studies,Study.updated)
    if not preview and not queue and request.args.get("span") in ("4","12"):
        start = midnight()-(int(request.args["span"])*7-1)*DAY
        tests = tests.filter(db.func.coalesce(Sitting.completed,Sitting.started)>=start)
        studies = studies.filter(Study.updated>=start)
    pending = Sitting.result["stats"]["pending"].as_integer()>0
    from app.data.activities import SUBJECT_PAIRS
    choices = sorted({key for grade, in db.session.query(Room.grade).filter(Room.id.in_(ids)).distinct()
                      for key in SUBJECT_PAIRS[grade]})
    filters["subject_choices"] = choices
    if queue:
        if did := request.args.get("assessment",type=int):
            tests = tests.filter(Edition.definition_id==did)
        if uid := request.args.get("learner",type=int):
            tests = tests.filter(Sitting.student_id==uid)
        tests = tests.outerjoin(Mark, Mark.sitting_id==Sitting.id)
        states = {"draft":db.and_(pending,Mark.final.is_(False)),
                  "final":db.and_(pending,Mark.final.is_(True)),
                  "new":db.and_(pending,Mark.id.is_(None)),
                  "released":Mark.released.is_not(None)}
        tests = tests.filter(states.get(request.args.get("status"),pending))
    listing = tests.options(raiseload(Sitting.answers)).order_by(
        db.func.coalesce(Sitting.completed,Sitting.started).desc(),Sitting.id.desc())
    page = db.paginate(listing.statement,per_page=20,max_per_page=20,error_out=False) if not preview else None
    # Releasing the last submission on a page can make the return URL stale.
    if page and 0 < page.pages < page.page:
        page = db.paginate(listing.statement,page=page.pages,per_page=20,max_per_page=20,error_out=False)
    rows = page.items if page else listing.limit(5).all()
    waiting = tests.filter(pending).order_by(Sitting.completed).limit(4).all() if preview or (student and not queue) else []
    rounds = [] if queue else studies.order_by(Study.updated.desc()).limit(5 if preview else 20).all()
    users = {r.student_id for r in rows+waiting+rounds}
    keys = {r.assignment_id for r in rows+waiting+rounds}
    data = dict(**filters,page=page,submissions=rows,waiting=waiting,studies=rounds,
        names=dict(db.session.query(Account.id,Account.name).filter(Account.id.in_(users)).all()),
        classes=dict(db.session.query(Assignment.id,Room.title).join(Room).filter(Assignment.id.in_(keys)).all()),
        deck_names=dict(db.session.query(Assignment.id,Assignment.title).filter(Assignment.id.in_(keys)).all()))
    if not queue and not preview:
        complete = tests.filter(Sitting.completed.is_not(None))
        score = Sitting.result["stats"]["score"].as_float()
        count,final,average = complete.with_entities(db.func.count(),db.func.count(score),db.func.avg(score)).one()
        # Indicators use the latest eligible attempt at each test. An attempt is eligible once it is submitted
        # with at least one answer and no marks pending. Editions of one definition are versions of the same test.
        latest = complete.filter(~pending,Sitting.result["stats"]["attempted"].as_integer()>0).with_entities(
            Assignment.room_id,Sitting.student_id,Edition.snapshot["subject"].as_string().label("subject"),
            score.label("score"),db.func.row_number().over(
                partition_by=(Assignment.room_id,Sitting.student_id,Edition.definition_id),
                order_by=(Sitting.completed.desc(),Sitting.id.desc())).label("pos")).subquery()
        group = (latest.c.room_id,latest.c.student_id,latest.c.subject)
        graded = defaultdict(dict)
        for rid,uid,key,total,n in db.session.query(*group,db.func.sum(latest.c.score),db.func.count()).filter(
                latest.c.pos==1).group_by(*group):
            graded[rid,uid][key] = (total,n)
        def levels(rid, uid):
            parts = graded.get((rid,uid),{})
            whole = standing(sum(t for t,_ in parts.values()),sum(n for _,n in parts.values()))
            keys = [subject] if subject in choices else choices
            return dict(whole,subjects=[(key,standing(*parts.get(key,(0,0)))) for key in keys])
        data.update(levels=LEVELS,tests_needed=TESTS_NEEDED,no_level=NO_LEVEL)
        if student:
            data["standing"] = levels(ids[0],student)
            from .rooms import finished_sets
            data["finished"] = {i for i, in complete.with_entities(Assignment.id).distinct()}
            sizes = {aid:len(snapshot["cards"]) for aid,snapshot in studies.filter(Edition.id.is_not(None)).with_entities(
                Assignment.id,Edition.snapshot).order_by(None).all()}
            data["finished"].update(aid for aid,people in finished_sets(sizes,student).items() if people)
        else:
            learners = db.session.query(Room.id,Room.title,Account.id,Account.name).select_from(Room).join(
                Enrollment,Enrollment.room_id==Room.id).join(Account,Account.id==Enrollment.student_id).filter(
                Room.id.in_(ids),Enrollment.status=="active").order_by(Account.name,Room.title).all()
            scores = {(rid,uid):(n,last)
                for rid,uid,n,last in tests.with_entities(Assignment.room_id,Sitting.student_id,
                db.func.count(Sitting.completed),
                db.func.max(db.func.coalesce(Sitting.completed,Sitting.started))).group_by(
                    Assignment.room_id,Sitting.student_id)}
            cards = {(rid,uid):(n,last) for rid,uid,n,last in studies.with_entities(
                Assignment.room_id,Study.student_id,db.func.count(Study.completed),db.func.max(Study.updated)
                ).group_by(Assignment.room_id,Study.student_id)}
            data["roster"] = []
            for rid,title,uid,name in learners:
                if subject and (rid,uid) not in scores and (rid,uid) not in cards:
                    continue
                n,last = scores.get((rid,uid),(0,0))
                rounds_done,updated = cards.get((rid,uid),(0,0))
                data["roster"].append((rid,title,uid,name,n,levels(rid,uid),rounds_done,max(last,updated)))
            data["enrolled_count"] = len({row[2] for row in learners})
        data.update(chart=activity(tests,studies,"all"),analytics=insights(complete.options(
            raiseload(Sitting.answers),raiseload(Sitting.marking)).order_by(Sitting.completed.desc()).limit(100).all()),
            completed=count,finalized=final,average=round(average,1) if average is not None else None,
            rounds=studies.filter(Study.completed.is_not(None)).count())
        for key in choices:
            if not subject or key==subject:
                data["analytics"].setdefault(key.replace("-"," ").title(),dict(values=None,children={}))
    return data
