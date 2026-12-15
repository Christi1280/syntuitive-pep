import json
from secrets import token_hex
from time import time

from flask import abort, request, render_template, current_app
from flask_login import current_user

from app.assessment.scoring import decimal_value, mark_question
from app.data.nsc import TOPICS, SUBJECTS
from app.data.activities import SUBJECT_PAIRS
from .core import role, portal, saved, value, audit, record
from .models import db, Definition, Assignment, Sitting, Mark
from .storage import publish, answers, restore, calculate
from .rooms import teacher_room

KINDS = {"choice":"Multiple choice", "boolean":"True or false", "multiple":"Select several",
         "number":"Number", "short":"Short text", "blank":"Fill in the blank", "written":"Written response"}


def clean(raw, size=500, required=True):
    if not isinstance(raw, str) or len(raw) > size or "\x00" in raw or (required and not raw.strip()):
        abort(400, "Check required text and field lengths.")
    return raw.strip()


def build(data, slug):
    if not isinstance(data, dict):
        abort(400)
    grade, subject = data.get("grade"), data.get("subject")
    if type(grade) != int or subject not in SUBJECT_PAIRS.get(grade, ()):
        abort(400, "Choose a subject for this grade.")
    duration = data.get("minutes")
    if type(duration) != int or not 1 <= duration <= 180:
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
    return dict(id=slug, title=clean(data.get("title"),100), grade=grade, subject=subject, minutes=duration,
                type="Performance Task", intro=clean(data.get("description",""),1000,False),
                instructions=clean(data.get("instructions",""),1500,False).splitlines(), references=[],
                sections=sections, questions=questions, topics=[])


@portal.route("/builder", defaults={"did":None}, methods=["GET","POST"])
@portal.route("/builder/<int:did>", methods=["GET","POST"])
@role("teacher")
def builder(did):
    doc = Definition.query.filter_by(id=did, owner_id=current_user.id, archived=False).first_or_404() if did else None
    if request.method == "POST":
        action = value("action")
        if action not in {"publish","preview","save","duplicate","archive"} or (action=="archive" and not doc):
            abort(400)
        if doc and action == "archive":
            doc.archived = True
            audit(f"Archived assessment {did}")
            return saved("Assessment archived.")
        try:
            data = json.loads(value("data", 500000))
        except (ValueError, RecursionError):
            abort(400)
        if not doc or action == "duplicate":
            doc = Definition(owner_id=current_user.id, slug="custom-" + token_hex(12))
            db.session.add(doc)
        paper = build(data, doc.slug)
        doc.draft, doc.title = data, paper["title"]
        db.session.flush()
        if action == "publish":
            edition = publish(paper, doc)
            audit(f"Published assessment version {edition.id}")
            return saved("Version ready to assign from a classroom.")
        if action == "preview":
            db.session.commit()
            return render_template("preview.html", title="Assessment preview", paper=paper, doc=doc)
        return saved("Draft saved.", "builder", did=doc.id)
    return render_template("builder.html", title="Assessment builder", doc=doc, topics=TOPICS,
                           subjects=SUBJECT_PAIRS, kinds=KINDS)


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
        for f, result in zip(q["fields"], mark_question(q, responses)):
            items.append((q, f, result, q["id"]+"."+f["id"]))
    mark = row.marking or Mark(teacher_id=current_user.id)
    if request.method == "POST":
        action = value("action")
        if action not in ("save","finalize","release"):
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
            audit(f"Released {sid} from {(mark.released or {}).get('scores')} to {scores}")
            mark.released = data
            calculate(row, paper, responses)
            record(row.student_id, "Results and feedback released for " + paper["title"], True)
            record(current_user.id, "Marked " + paper["title"])
            mark.final = False
        else:
            mark.final = action == "finalize"
            mark.draft = data
            audit(f"{action} marking {sid} {scores}")
        return saved("Marking updated.", "mark", sid=sid)
    return render_template("mark.html", title="Review submission", items=items, room=room,
                           paper=paper, draft=mark.draft or {"scores":{}}, final=mark.final)
