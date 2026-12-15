from time import time
from flask import abort, request, jsonify, url_for
from flask_login import current_user

from app.data.activities import DECKS
from .core import portal, role, record, student
from .models import db, Study, Rating, Withdrawal, Room
from .rooms import authorized_assignment


def study_context(deck):
    aid = request.args.get("assignment", type=int)
    if "assignment" in request.args and (not aid or not student()):
        abort(404)
    if not student():
        return None
    if aid:
        assignment = authorized_assignment(aid, student())
        if assignment.deck != deck["id"]:
            abort(404)
    sessions = Study.query.filter_by(student_id=student(), deck=deck["id"], version=deck["version"],
                                     assignment_id=aid).order_by(Study.id.desc()).limit(100).all()
    overall = {}
    for row in reversed(sessions):
        overall.update({r.card:r.value for r in row.ratings})
    latest = sessions[0] if sessions else None
    return dict(url=url_for("portal.save_study", deck_id=deck["id"], assignment=aid),
                can_repeat=bool(aid and Study.query.filter_by(assignment_id=aid,student_id=student(),
                    version=deck["version"]).filter(Study.completed.is_not(None)).count() < assignment.attempts),
                overall=overall, state=latest.state if latest else None,
                id=latest.id if latest else None, revision=latest.revision if latest else None)


@portal.post("/study/<deck_id>")
@role("student")
def save_study(deck_id):
    deck = DECKS.get(deck_id)
    if not deck or db.session.get(Withdrawal, deck_id):
        abort(404)
    aid = request.args.get("assignment", type=int)
    assignment = authorized_assignment(aid, student()) if aid else None
    if assignment and assignment.deck != deck_id:
        abort(404)
    payload = request.get_json()
    if not isinstance(payload,dict) or not isinstance(payload.get("state"),dict):
        abort(400)
    state = payload["state"]
    order, ratings, index = state.get("order"), state.get("ratings"), state.get("index")
    ids = {c["id"] for c in deck["cards"]}
    if (set(state) != {"version","order","ratings","index","practice","done"} or
        state["version"] != deck["version"] or type(state["done"]) != bool or type(state["practice"]) != bool
        or not isinstance(order,list) or not order or not all(isinstance(i,str) and i in ids for i in order)
        or len(set(order)) != len(order) or (not state["practice"] and set(order) != ids)
        or type(index)!=int or not 0<=index<len(order) or not isinstance(ratings,dict)
        or not set(ratings)<=set(order) or any(v not in ("again","got") for v in ratings.values())):
        abort(400)
    from .models import Account
    db.session.get(Account, student(), with_for_update=True)
    query = Study.query.filter_by(student_id=student(), deck=deck_id, assignment_id=aid, version=deck["version"])
    row = query.order_by(Study.id.desc()).first()
    if (row.id if row else None, row.revision if row else None) != (payload.get("id"), payload.get("revision")):
        abort(409)
    if not row or payload.get("new"):
        if assignment and query.filter(Study.completed.is_not(None)).count() >= assignment.attempts:
            abort(409)
        row = Study(student_id=student(), deck=deck_id, version=deck["version"], assignment_id=aid)
        db.session.add(row)
    elif row.completed:
        abort(409)
    row.state, row.updated = state, time()
    prior = {r.card:r for r in row.ratings}
    if not prior.keys() <= ratings.keys():
        abort(409)
    for card, rating in ratings.items():
        if card in prior:
            prior[card].value = rating
        else:
            row.ratings.append(Rating(card=card, value=rating))
    if state["done"]:
        if assignment and (set(ratings)!=ids or state["practice"]):
            abort(400, "Rate every assigned card to finish.")
        row.completed = time()
        record(student(), "Finished " + deck["title"])
        if assignment:
            room = db.session.get(Room, assignment.room_id)
            record(room.owner_id, "Flashcards submitted in " + room.title, True)
    db.session.commit()
    return jsonify(id=row.id, revision=row.revision, can_repeat=bool(
        assignment and query.filter(Study.completed.is_not(None)).count() < assignment.attempts))
