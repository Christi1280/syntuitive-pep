from time import time
from flask import abort, request, jsonify, url_for
from collections import defaultdict

from app.data.activities import DECKS
from .core import portal, role, student
from .models import db, Study, Rating, Withdrawal, Room, Edition
from .rooms import authorized_assignment


def latest_ratings(uid, aid=None, deck=None, version=None):
    """One current self-rating per card, including cards absent from recent rounds."""
    query = db.session.query(Study.deck, Study.version, Rating.card, Rating.value,
        db.func.row_number().over(partition_by=(Study.deck, Study.version, Rating.card),
                                 order_by=Study.id.desc()).label("rank")
    ).join(Rating, Rating.study_id == Study.id).filter(Study.student_id == uid, Study.assignment_id == aid)
    if deck:
        query = query.filter(Study.deck == deck)
    ranked = query.subquery()
    result = defaultdict(dict)
    for row in db.session.execute(db.select(ranked).where(ranked.c.rank == 1)):
        if row.version == (version or DECKS.get(row.deck, {}).get("version")):
            result[row.deck][row.card] = row.value
    return result


def resolve(deck_id):
    if "assignment" in request.args:
        abort(404)
    if "resource" in request.args:
        aid = request.args.get("resource", type=int)
        if not aid or not student():
            abort(404)
        link = authorized_assignment(aid, student(), starting=False)
        deck = db.get_or_404(Edition, link.edition_id).snapshot
        if deck["resource"] != "cards" or deck["id"] != deck_id:
            abort(404)
        return deck, aid
    if deck_id not in DECKS or db.session.get(Withdrawal, deck_id):
        abort(404)
    return DECKS[deck_id], None


def study_context(deck, aid):
    if not student():
        return None
    latest = Study.query.filter_by(student_id=student(), deck=deck["id"], version=deck["version"],
                                   assignment_id=aid).order_by(Study.id.desc()).first()
    overall = latest_ratings(student(), aid, deck["id"], deck["version"])[deck["id"]]
    return dict(url=url_for("portal.save_study", deck_id=deck["id"], resource=aid),
                overall=overall, state=latest.state if latest else None,
                id=latest.id if latest else None, revision=latest.revision if latest else None)


@portal.post("/study/<deck_id>")
@role("student")
def save_study(deck_id):
    deck, aid = resolve(deck_id)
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
        or not set(ratings)<=set(order) or any(v not in ("again","got") for v in ratings.values())
        # A round is finished only when every card in it has a rating.
        or (state["done"] and set(ratings) != set(order))):
        abort(400)
    from .models import Account
    db.session.get(Account, student(), with_for_update=True)
    query = Study.query.filter_by(student_id=student(), deck=deck_id, assignment_id=aid, version=deck["version"])
    row = query.order_by(Study.id.desc()).first()
    if (row.id if row else None, row.revision if row else None) != (payload.get("id"), payload.get("revision")):
        abort(409)
    if not row or payload.get("new"):
        row = Study(student_id=student(), deck=deck_id, version=deck["version"], assignment_id=aid)
        db.session.add(row)
    elif row.completed or row.state["practice"] != state["practice"] or set(row.state["order"]) != set(order):
        # A round keeps its cards. Choosing others starts a new round.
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
        row.completed = time()
    db.session.commit()
    return jsonify(id=row.id, revision=row.revision)
