import json
from math import isfinite
from secrets import token_hex
from time import time

from flask import abort, request, render_template, current_app
from flask_login import current_user

from app.assessment.scoring import decimal_value, mark_question, storable
from app.data.nsc import TOPICS, SUBJECTS
from app.data.activities import SUBJECT_PAIRS
from .core import role, portal, saved, value, audit
from .models import db, Definition, Assignment, Sitting, Mark
from .storage import publish, answers, restore, calculate, digest_of, snapshot_of
from .rooms import teacher_room, distribute, publications, settle, unfinished
from .models import Room, Account, Edition
from hashlib import sha256
import re

KINDS = {"choice":"Multiple choice", "boolean":"True or false", "multiple":"Select several",
         "number":"Number", "short":"Short text", "blank":"Fill in the blank", "written":"Written response"}


def clean(raw, size=500, required=True):
    if not isinstance(raw, str) or len(raw) > size or "\x00" in raw or (required and not raw.strip()):
        abort(400, "Check required text and field lengths.")
    return raw.strip()


def readable(item):
    """Check every value in a draft, including any the builder does not use, before it is stored as JSON."""
    if isinstance(item, dict):
        return all(readable(part) for pair in item.items() for part in pair)
    if isinstance(item, list):
        return all(map(readable, item))
    return storable(item) == item if isinstance(item, str) else not isinstance(item, float) or isfinite(item)


def build(data, slug):
    if not isinstance(data, dict):
        abort(400)
    grade, subject = data.get("grade"), data.get("subject")
    if type(grade) != int or subject not in SUBJECT_PAIRS.get(grade, ()):
        abort(400, "Choose a subject for this grade.")
    duration = data.get("minutes")
    if type(duration) != int or not 1 <= duration <= 180:
        abort(400)
    timing = data.get("timing","optional")
    if timing not in ("optional","timed","untimed"):
        abort(400)
    questions, sections = [], []
    rows = data.get("questions")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 60:
        abort(400, "Include between one and sixty questions.")
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            abort(400)
        title = clean(row.get("section"), 80)
        if not sections or sections[-1]["title"] != title:
            sections.append(dict(title=title, context="", questions=[]))
        kind, marks = row.get("kind"), row.get("marks")
        if not isinstance(kind,str) or kind not in KINDS or type(marks) != int or not 1 <= marks <= 20:
            abort(400)
        topic = clean(row.get("topic",""), 60, False)
        if topic and (topic not in TOPICS or not TOPICS[topic]["verified"] or TOPICS[topic]["grade"] != grade
                      or TOPICS[topic]["subject"] != SUBJECTS[subject]):
            abort(400, "Choose a matching topic or leave it unclassified.")
        answer = clean(row.get("answer"), 1000)
        choices = clean(row.get("choices",""), 1500, False).splitlines()
        field = dict(id="answer", label=KINDS[kind], marks=marks, kind=kind, answer=answer, topic=topic or None)
        if kind in ("choice", "multiple"):
            choices = [s.strip() for s in choices]
            if not 2 <= len(choices) <= 8 or not all(choices) or len(set(choices)) != len(choices):
                abort(400, "Provide two to eight distinct choices.")
            field["choices"] = [(str(n), label) for n,label in enumerate(choices,1)]
            keys = [k.strip() for k in answer.split(",")]
            if not set(keys) <= set(dict(field["choices"])) or len(set(keys)) != len(keys) or (kind=="choice" and len(keys)!=1):
                abort(400, "Enter correct choice numbers.")
            field.update(answer=keys[0] if kind=="choice" else keys, presentation="radio")
        elif kind == "boolean":
            if answer.lower() not in ("true","false"):
                abort(400, "Enter true or false.")
            field["answer"] = answer.lower()
        elif kind == "written":
            guidance = clean(row.get("rubric"), 2500).splitlines()
            if len(guidance) != marks or not all(s.strip() for s in guidance):
                abort(400, "Add one rubric line for each written mark.")
            field["rubric"] = guidance
        else:
            options = tuple(a.strip() for a in answer.split("|"))
            if not all(options) or any(len(a)>200 for a in options) or (
                    kind=="number" and any(decimal_value(a) is None for a in options)):
                abort(400, "Check the accepted answers.")
            field["answer"] = options
        q = dict(id=f"q{index:02}", label=str(index), prompt=clean(row.get("prompt"), 1500),
                 solution=clean(row.get("solution",""), 2000, False), fields=[field])
        questions.append(q)
        sections[-1]["questions"].append(q)
    paper = dict(resource="tests", id=slug, title=heading(data), grade=grade, subject=subject, minutes=duration,
                type="Performance Task", intro=clean(data.get("description",""),1000,False),
                instructions=clean(data.get("instructions",""),1500,False).splitlines(), references=[],
                sections=sections, questions=questions, topics=[])
    # Preserve existing edition digests for unchanged student-choice tests.
    if timing != "optional":
        paper["timing"] = timing
    return paper


def heading(data, resource="tests"):
    prefix = f"Grade {data['grade']} {data['subject'].replace('-', ' ').title()}"
    topic = clean(data.get("title", ""), 100, False)
    if topic.startswith(prefix + " — "):
        topic = topic[len(prefix)+3:]
    suffix = "Flashcard Set" if resource=="cards" else "Practice Test"
    return f"{prefix} — {topic}" if topic else f"{prefix} {suffix}"


def build_cards(data, slug):
    if not isinstance(data, dict) or type(data.get("grade")) != int or data.get("subject") not in SUBJECT_PAIRS.get(data["grade"], ()):
        abort(400)
    topic = clean(data.get("theme"), 100)
    rows = data.get("questions")
    if not isinstance(rows, list) or not rows:
        abort(400, "Add a card.")
    cards, seen = [], set()
    for row in rows:
        if not isinstance(row, dict):
            abort(400)
        front, back = clean(row.get("prompt"), 1000), clean(row.get("answer"), 2000)
        key = sha256((front + chr(0) + back).encode()).hexdigest()[:24]
        if key in seen:
            abort(400, "Remove duplicate cards.")
        seen.add(key)
        cards.append(dict(id=key, question=front, answer=back))
    clean(data.get("title"), 100)
    deck = dict(resource="cards", id=slug, title=heading(data,"cards"), grade=data["grade"],
                subject=data["subject"], topic=topic, cards=cards)
    if description := clean(data.get("description",""),1000,False):
        deck["description"] = description
    deck["version"] = sha256(json.dumps(deck, sort_keys=True).encode()).hexdigest()
    return deck


def first_draft(cards):
    """Create the draft for a page's first save, or find it if that save already arrived.

    The page chooses the key, so a repeat after a lost reply, or two saves at once, reach one draft.
    """
    key = request.form.get("draft_key","")
    slug = ("deck-" if cards else "custom-") + token_hex(12)
    if not key:
        doc = Definition(owner_id=current_user.id, slug=slug, title="")
        db.session.add(doc)
        return doc, True
    if not re.fullmatch(r"[A-Za-z0-9_-]{16,64}", key):
        abort(400)
    if db.engine.dialect.name == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    else:
        from sqlalchemy.dialects.sqlite import insert
    created = db.session.scalar(insert(Definition).values(owner_id=current_user.id, slug=slug, title="", origin=key).on_conflict_do_nothing(
        index_elements=["owner_id","origin"]).returning(Definition.id))
    doc = Definition.query.filter_by(owner_id=current_user.id, origin=key).with_for_update().one()
    if doc.archived or doc.slug.startswith("deck-") != bool(cards):
        abort(409)
    return doc, bool(created)


def draft_digest(doc):
    build_resource = build_cards if doc.slug.startswith("deck-") else build
    return digest_of(snapshot_of(build_resource(doc.draft,doc.slug)))


@portal.route("/builder", defaults={"did":None}, methods=["GET","POST"])
@portal.route("/builder/<int:did>", methods=["GET","POST"])
@role("teacher")
def builder(did):
    doc = Definition.query.filter_by(id=did, owner_id=current_user.id, archived=False).with_for_update().first_or_404() if did else None
    cards = doc.slug.startswith("deck-") if doc else request.args.get("kind") == "cards"
    rooms = Room.query.filter_by(owner_id=current_user.id, archived=False).order_by(Room.title).limit(200).all()
    from .dashboards import eligible_rooms
    rooms = eligible_rooms(rooms)
    versions = dict(publications().filter(Definition.id==did,Room.id.in_([r.id for r in rooms]))
                    .with_entities(Room.id,Edition.digest).all()) if doc else {}
    selected_rooms = set(versions)
    if request.method == "POST":
        action = value("action")
        if action not in {"publish","preview","save","duplicate","archive"} or (action=="archive" and not doc):
            abort(400)
        if doc and action == "archive":
            links = [i for i, in publications().filter(Definition.id==did).with_entities(Assignment.id)]
            if question := settle(links, "archive", f"/dashboard?view={'cards' if cards else 'tests'}" if request.form.get("stored")=="1" else f"/builder/{did}"):
                return question
            doc.archived = True
            audit(f"Archived assessment {did}")
            return saved("Flashcard set archived." if cards else "Practice test archived.",view="cards" if cards else "tests")
        try:
            stored = doc and action in {"preview","duplicate"} and request.form.get("stored")=="1"
            data = doc.draft if stored else json.loads(value("data", 500000))
            supported = readable(data)
        except (ValueError, RecursionError):
            abort(400)
        if not supported:
            abort(400, "Remove unsupported characters from the text.")
        if not doc or action == "duplicate":
            doc, created = first_draft(cards)
            if action == "duplicate" and not created:
                # The copy was already made, and may have been edited since.
                return saved("Draft saved.", "builder", did=doc.id)
        paper = (build_cards if cards else build)(data, doc.slug)
        if action == "publish":
            selected = set(request.form.getlist("room"))
            allowed = {str(r.id) for r in rooms if r.grade == paper["grade"]}
            if not selected or not selected <= allowed:
                abort(400, "Select your classrooms for this grade.")
            digest = digest_of(snapshot_of(paper))
            closing = [i for i,rid,shared in publications().filter(Definition.id==doc.id, Room.id.in_([r.id for r in rooms]))
                       .with_entities(Assignment.id,Room.id,Edition.digest) if str(rid) not in selected or shared != digest]
            if question := settle(closing, "update", f"/builder/{doc.id}"):
                return question
        if not stored or action=="duplicate":
            doc.draft, doc.title = dict(data, updated=time()), paper["title"]
        db.session.flush()
        if action == "publish":
            edition = publish(paper, doc)
            distribute(doc, edition, {int(i) for i in selected}, managed={r.id for r in rooms})
            audit(f"Published assessment version {edition.id}")
            suffix = "s" if len(selected)!=1 else ""
            return saved(f"{doc.title} shared with {len(selected)} classroom{suffix}.")
        if action == "preview":
            if request.headers.get("X-Editor")=="save":
                return saved("","builder",did=doc.id,preview=1)
            db.session.commit()
            return preview_resource(doc,paper,cards)
        return saved("Draft saved.", "builder", did=doc.id)
    if doc and request.args.get("preview")=="1":
        return preview_resource(doc,(build_cards if cards else build)(doc.draft,doc.slug),cards)
    current_digest = draft_digest(doc) if versions else None
    return render_template("builder.html", title="Flashcard Builder" if cards else "Practice Test Builder", cards=cards, selected_rooms=selected_rooms,
                           older=set(r for r,v in versions.items() if v!=current_digest), rooms=rooms, doc=doc, topics=TOPICS,
                           subjects=SUBJECT_PAIRS, kinds=KINDS, draft_key=token_hex(16),
                           working=bool(versions and unfinished([i for i, in publications().filter(Definition.id==did).with_entities(Assignment.id)])))


def preview_resource(doc,paper,cards):
    if cards:
        return render_template("study.html",deck=paper,cards=paper["cards"],sync=None,
            subject={"name":paper["subject"].replace("-"," ").title()},preview=doc.id)
    return render_template("preview.html",title="Practice Test Preview",paper=paper,doc=doc)


@portal.route("/mark/<int:sid>", methods=["GET","POST"])
@role("teacher")
def mark(sid):
    row = Sitting.query.filter_by(id=sid).with_for_update().first_or_404()
    if not row.assignment_id or not row.completed:
        abort(404)
    room = teacher_room(db.get_or_404(Assignment, row.assignment_id).room_id)
    paper, responses = restore(row.edition), answers(row)
    items = []
    for q in paper["questions"]:
        rows = row.result.get("automatic", {}).get(q["id"]) or mark_question(q, responses)
        for f, result in zip(q["fields"], rows, strict=True):
            items.append((q, f, result, q["id"]+"."+f["id"]))
    manual = [item for item in items if item[2]["status"]=="Awaiting review"]
    mark = row.marking or Mark(teacher_id=current_user.id)
    if request.method == "POST":
        action = value("action")
        if not manual or action not in ("save","finalize","release"):
            abort(400)
        scores = {}
        for q, f, result, key in items:
            if result["status"] != "Awaiting review":
                continue
            if action == "save" and not request.form.get(key):
                continue
            points = request.form.get(key,type=int)
            if points is None or not 0 <= points <= f["marks"]:
                abort(400, "Check every written mark.")
            scores[key] = points
        data = dict(scores=scores, comment=value("comment", 2000, True))
        row.marking = mark
        if action == "release":
            if not mark.final or mark.draft != data:
                abort(409, "Finalize these marks before releasing them.")
            # Marks belong to the classroom. The trail records that they were released, not what they were.
            audit(f"Released {sid}")
            mark.released = data
            calculate(row, paper, responses)
            mark.final = False
        else:
            mark.final = action == "finalize"
            mark.draft = data
            audit(f"{action} marking {sid}")
        return saved("Marking updated.", "mark", sid=sid,back=request.args.get("back"))
    return render_template("mark.html", title="Manual Marking" if manual else "Assessment review", items=manual, room=room,
                           submission=row, review=items if not manual or request.args.get("review")=="1" else [],
                           automatic=sum(result["marks"] or 0 for _,_,result,_ in items),
                           total=sum(f["marks"] for _,f,_,_ in items),
                           learner=db.get_or_404(Account,row.student_id), released=mark.released, paper=paper, draft=mark.draft or {"scores":{}}, final=mark.final)
