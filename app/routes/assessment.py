"""Public library paper pages and private guest attempt endpoints."""
import json
from dataclasses import replace
from math import ceil
from pathlib import Path
from secrets import compare_digest

from flask import Blueprint, abort, current_app, jsonify, redirect, render_template, request, send_from_directory, session, url_for

from app.assessment.catalog import PROVISIONAL_IDS, available_paper, reference_images
from app.assessment.scoring import normalize, progress
from app.assessment.results import report
from app.data.curriculum import get_subject
from app.platform.models import db, Edition, Sitting, Withdrawal
from app.platform.core import limit, student
from app.platform.storage import decode, hashed

assessment_bp = Blueprint("assessment", __name__, url_prefix="/practice")


@assessment_bp.after_request
def protect_private_pages(response):
    if request.endpoint in {"assessment.results", "assessment.review"}:
        response.cache_control.no_store = True
    return response


def _store():
    return current_app.extensions["assessment_attempts"]


def _csrf_owner():
    token = session.get("grade_csrf_token")
    submitted = request.form.get("grade_csrf_token", "")
    if not token or not compare_digest(token.encode(), submitted.encode()):
        abort(400, "Invalid assessment form token. Reload the page and try again.")
    return token


def _render(template, paper, **context):
    from app.platform.titles import title
    paper = dict(paper, title=title(paper))
    subject = get_subject(paper["grade"], paper["subject"])
    return render_template(template, title=paper["title"], paper=paper, subject=subject,
                           provisional=paper["id"] in PROVISIONAL_IDS,
                           **context)


def _available_or_404(paper_id):
    paper = available_paper(paper_id)
    if paper is None or db.session.get(Withdrawal, paper_id):
        abort(404)
    return paper


@assessment_bp.get("/papers/<paper_id>")
def overview(paper_id):
    paper = _available_or_404(paper_id)
    single_choice = all(len(item["fields"]) == 1 and item["fields"][0]["kind"] == "choice"
                        for item in paper["questions"])
    token = session.get("assessment_drafts", {}).get(paper_id)
    with _store().access(token, session.get("grade_csrf_token")) as (draft, _):
        resume = token if draft and draft.paper_id == paper_id and draft.completed is None else None
    return _render("assessment_intro.html", paper, single_choice=single_choice, resume=resume)


@assessment_bp.post("/papers/<paper_id>/start")
def start(paper_id):
    paper = _available_or_404(paper_id)
    owner = _csrf_owner()
    timer = request.form.getlist("timer")
    if timer not in ([], ["on"]):
        abort(400, "Invalid timer setting.")
    if not student():
        # Guests need no account, so bound how many attempts one address can store.
        limit("assessment.start", 300)
    token = _store().start(owner, paper_id, timed=bool(timer), minutes=paper["minutes"])
    session["grade"] = paper["grade"]
    session["assessment_drafts"] = {**session.get("assessment_drafts", {}), paper_id: token}
    return redirect(url_for(".attempt", token=token), code=303)


@assessment_bp.get("/papers/<paper_id>/art/<filename>")
def artwork(paper_id, filename):
    paper = available_paper(paper_id)
    if not paper or db.session.get(Withdrawal, paper_id) or filename not in reference_images(paper):
        # A finished attempt keeps its pictures after its paper is withdrawn or revised.
        owner = session.get("grade_csrf_token")
        mine = Sitting.student_id == student() if student() else db.and_(Sitting.guest.is_not(None), Sitting.guest == hashed(owner))
        kept = db.session.query(Edition.snapshot).join(Sitting).filter(mine, Sitting.completed.is_not(None),
            Edition.snapshot["id"].as_string() == paper_id).order_by(Sitting.id.desc()).limit(50)
        if not any(filename in reference_images(decode(snapshot)) for snapshot, in kept):
            abort(404)
    return send_from_directory(Path(current_app.root_path) / "assessment" / "art", filename)


@assessment_bp.after_request
def protect_attempt(response):
    if request.endpoint in {
        "assessment.attempt", "assessment.respond", "assessment.save_batch", "assessment.results",
        "assessment.overview", "assessment.artwork", "assessment.status"
    }:
        response.headers["Cache-Control"] = "private, no-store"
    return response


def _question(paper, question_id):
    if question_id is None:
        return paper["questions"][0]
    for question in paper["questions"]:
        if question["id"] == question_id:
            return question
    abort(404)


def _workspace_items(paper):
    items, sources, references = [], [], []
    for part, section in enumerate(paper["sections"], 1):
        for question in section["questions"]:
            primary = question.get("reference")
            refs = ([primary] if primary else []) + [ref for ref in paper["references"] if ref != primary]
            indexes = []
            for ref in refs:
                if ref not in references:
                    references.append(ref)
                indexes.append(references.index(ref))
            if indexes and indexes not in sources:
                sources.append(indexes)
            items.append(dict(question=question, section=section, part=part, index=len(items),
                              source=sources.index(indexes) if refs else None))
    return items, sources, references


def _set_responses(state, question, values):
    for field in question["fields"]:
        key = f'{question["id"]}.{field["id"]}'
        value = normalize(field, values(key))
        if value is None:
            state.responses.pop(key, None)
        else:
            state.responses[key] = value


@assessment_bp.get("/attempts/<token>")
def attempt(token):
    with _store().access(token, session.get("grade_csrf_token")) as (state, now):
        if state is None:
            abort(404)
        paper = state.paper
        if state.completed is not None:
            return redirect(url_for(".results", token=token))
        question = _question(paper, request.args.get("question") or state.question_id)
        state.question_id = question["id"]
        state.generation += 1
        state.revisions.clear()
        snapshot = replace(state, responses=state.responses.copy(), flags=state.flags.copy())
    items, sources, references = _workspace_items(paper)
    active = next(item for item in items if item["question"] is question)
    counts = progress(paper, snapshot.responses)
    remaining_ms = remaining = None
    time_text = ""
    if snapshot.deadline is not None:
        remaining_ms = ceil((snapshot.deadline - now) * 1000)
        remaining = ceil(remaining_ms / 1000)
        minutes, seconds = divmod(remaining, 60)
        time_text = f"{minutes // 60}:{minutes % 60:02d}:{seconds:02d}" if minutes >= 60 else f"{minutes:02d}:{seconds:02d}"
    return _render("assessment_attempt.html", paper, state=snapshot, token=token, question=question,
                   items=items, active=active, sources=sources, references=references, counts=counts, time_text=time_text,
                   remaining=remaining, remaining_ms=remaining_ms,
                   field_count=sum(len(q["fields"]) for q in paper["questions"]))


@assessment_bp.get("/attempts/<token>/status")
def status(token):
    """What the server has, for a page that lost its connection. Reading it submits a test only if its time is up."""
    with _store().access(token, session.get("grade_csrf_token")) as (state, now):
        if state is None:
            abort(404)
        return jsonify(complete=state.completed is not None, expired=state.expired, generation=state.generation,
                       remaining_ms=max(0, ceil((state.deadline - now) * 1000)) if state.deadline and state.completed is None else None,
                       saved=state.revisions, url=url_for(".results", token=token))


@assessment_bp.post("/attempts/<token>/responses")
def respond(token):
    owner = _csrf_owner()
    action = request.form.get("action") or f'goto:{request.form.get("question", "")}'
    with _store().access(token, owner) as (state, now):
        if state is None:
            abort(404)
        paper = state.paper
        if state.completed is not None:
            if action == "save":
                return jsonify(complete=True)
            return redirect(url_for(".results", token=token), code=303)
        generation = request.form.get("generation")
        if state.revisions or ((generation is not None or student()) and generation != str(state.generation)):
            abort(409, "Reload this assessment before changing responses.")
        question_id = request.form.get("question", "")
        question = _question(paper, question_id)
        target = question
        if action.startswith("goto:"):
            target = _question(paper, action.partition(":")[2])
        elif action not in {"save", "submit", "exit"}:
            abort(400)
        flag = request.form.getlist("flagged")
        if flag not in ([], ["yes"], ["no"]):
            abort(400, "Invalid review flag.")
        if flag == ["yes"]:
            state.flags.add(question_id)
        elif flag == ["no"] or request.form.get("flag_control") == "1":
            state.flags.discard(question_id)
        _set_responses(state, question, request.form.getlist)
        if action == "save":
            return jsonify(complete=False, answered=progress(paper, state.responses)[question_id],
                           flagged=question_id in state.flags)
        if action == "submit":
            state.completed = now
            return redirect(url_for(".results", token=token), code=303)
        state.question_id = target["id"]
        if action == "exit":
            return redirect(url_for("practice.practice"), code=303)
        return redirect(url_for(".attempt", token=token, question=target["id"]), code=303)


@assessment_bp.get("/attempts/<token>/results")
def results(token):
    return _submitted(token, False)


@assessment_bp.get("/attempts/<token>/review")
def review(token):
    return _submitted(token, True)


def _submitted(token, reviewing):
    with _store().access(token, session.get("grade_csrf_token")) as (state, _):
        if state is None:
            abort(404)
        paper = state.paper
        if state.completed is None:
            return redirect(url_for(".attempt", token=token))
        elapsed = max(0, int(state.completed - state.started))
        snapshot = dict(state.responses)
        expired, timed = state.expired, state.deadline is not None
    context = report(paper, snapshot, state.feedback.get("scores"), state.automatic)
    context["feedback"] = state.feedback
    context["assigned"] = state.assigned
    context["review_locked"] = bool(state.assigned and context["stats"]["pending"])
    if reviewing and context["review_locked"]:
        abort(403, "Your teacher has not released the answer review yet.")
    if reviewing:
        items, sources, references = _workspace_items(paper)
        return _render("assessment_review.html", paper, token=token, items=items,
                       sources=sources, references=references, **context)
    retake = bool(available_paper(paper["id"]) and not db.session.get(Withdrawal, paper["id"]))
    return _render("assessment_results.html", paper, token=token, expired=expired, timed=timed, retake=retake,
                   duration=f"{elapsed // 60} min {elapsed % 60} sec", **context)


@assessment_bp.post("/attempts/<token>/drafts")
def save_batch(token):
    owner = _csrf_owner()
    try:
        payload = json.loads(request.form.get("draft", ""))
    except (ValueError, RecursionError):
        abort(400)
    if not isinstance(payload, dict):
        abort(400)
    action = payload.get("action")
    if action not in ("save", "exit", "submit"):
        abort(400)
    with _store().access(token, owner) as (state, now):
        if state is None:
            abort(404)
        paper = state.paper
        if state.completed is not None:
            return jsonify(complete=True, url=url_for(".results", token=token))
        generation = payload.get("generation")
        if type(generation) is not int or generation != state.generation:
            return jsonify(stale=True), 409
        questions = {question["id"]: question for question in paper["questions"]}
        entries = payload.get("changes")
        current = payload.get("current")
        if not isinstance(current, str) or current not in questions or not isinstance(entries, list) or len(entries) > len(questions):
            abort(400)
        if action != "save" and entries:
            abort(400)
        validated = []
        seen = set()
        for entry in entries:
            if not isinstance(entry, dict):
                abort(400)
            key, revision, flagged, values = (entry.get(name) for name in ("id", "revision", "flagged", "values"))
            if (not isinstance(key, str) or key not in questions or key in seen or
                    type(revision) is not int or not 0 < revision <= 2**53 - 1 or type(flagged) is not bool or
                    not isinstance(values, dict)):
                abort(400)
            expected = {f'{key}.{field["id"]}' for field in questions[key]["fields"]}
            if (values.keys() - expected or any(not isinstance(group, list) or len(group) > 100 or
                    any(not isinstance(value, str) or len(value) > 3000 for value in group) for group in values.values())):
                abort(400)
            seen.add(key)
            validated.append((key, revision, flagged, values))
        for key, revision, flagged, values in validated:
            if revision <= state.revisions.get(key, 0):
                continue
            _set_responses(state, questions[key], lambda field: values.get(field, []))
            if flagged:
                state.flags.add(key)
            else:
                state.flags.discard(key)
            state.revisions[key] = revision
        if action == "submit":
            state.completed = now
            return jsonify(complete=True, url=url_for(".results", token=token))
        state.question_id = current
        if action == "exit":
            return jsonify(url=url_for("practice.practice"))
        counts = progress(paper, state.responses)
        return jsonify(complete=False, saved={
            key: dict(revision=state.revisions[key], answered=counts[key], flagged=key in state.flags)
            for key in seen
        })
