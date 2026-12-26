from flask import abort, Blueprint, render_template, request, session

from app.data.activities import DECKS, FLASHCARDS, SUBJECT_PAIRS
from app.assessment.catalog import papers_for
from app.platform.learning import study_context, resolve
from app.platform.core import student
from flask import redirect
from app.platform.models import Withdrawal, db
from app.data.curriculum import DEFAULT_GRADE, get_pep_subjects, get_subject

practice_bp = Blueprint("practice", __name__)


@practice_bp.get("/flashcards")
def flashcards():
    if student():
        return redirect("/dashboard?view=cards")
    grade = session.get("grade", DEFAULT_GRADE)
    subjects = [get_subject(grade, key) for key in SUBJECT_PAIRS[grade]]
    subject = request.args.get("subject")
    if subject not in SUBJECT_PAIRS[grade]:
        subject = None
    hidden = {item.slug for item in Withdrawal.query.all()}
    sets = [deck for key in SUBJECT_PAIRS[grade] if not subject or key == subject
            for deck in FLASHCARDS.get(grade, {}).get(key, []) if deck["id"] not in hidden]
    return render_template("flashcards.html", title="Flashcards", grade=grade, subjects=subjects,
                           subject=subject, sets=sets, names={s["slug"]: s["name"] for s in subjects})


@practice_bp.get("/flashcards/<deck_id>")
def study(deck_id):
    deck, aid = resolve(deck_id)
    if not student() and deck["grade"] != session.get("grade", DEFAULT_GRADE):
        abort(404)
    cards = [{k: card.get(k) for k in ("id", "question", "answer", "explanation", "example")}
             for card in deck["cards"]]
    return render_template("study.html", deck=deck, cards=cards, sync=study_context(deck, aid),
                           subject=get_subject(deck["grade"], deck["subject"]))


@practice_bp.get("/practice")
def practice():
    if student():
        return redirect("/dashboard?view=tests")
    hidden = {item.slug for item in Withdrawal.query.all()}
    grade = session.get("grade", DEFAULT_GRADE)
    subjects = get_pep_subjects(grade)
    subject_names = {item["slug"]: item["name"] for item in subjects}
    subject = request.args.get("subject")
    if subject not in subject_names:
        subject = None
    return render_template(
        "practice.html",
        title="Practice Tests",
        grade=grade,
        subjects=subjects,
        subject=subject,
        papers=[paper for paper in papers_for(grade, subject) if paper["subject"] in subject_names and paper["id"] not in hidden],
        subject_names=subject_names,
    )


@practice_bp.get("/game")
def game():
    return render_template("game.html", title="Games" if student() else "PEP Space Race",panel="games")
