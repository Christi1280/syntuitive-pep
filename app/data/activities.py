"""Validate editable deck files and expose only supported, released cards."""
import hashlib
import json
import re
from pathlib import Path

from app.data.nsc import SUBJECTS, TOPICS

SUBJECT_PAIRS = {4: ("literacy", "numeracy"), 5: ("language-arts", "mathematics"),
                 6: ("language-arts", "mathematics")}


def check_record(record, fields, ids):
    if any(not isinstance(record.get(k), str) or not record[k].strip() for k in fields):
        raise ValueError(f"Missing field in {record.get('id')}")
    if record.get("status") not in ("draft", "published") or record["id"] in ids:
        raise ValueError(f"Invalid status or duplicate ID {record['id']}")
    ids.add(record["id"])


def catalogue(files):
    ids, questions = set(), set()
    library, decks = {}, {}
    for document in files:
        grade, subject = document.get("grade"), document.get("subject")
        if subject not in SUBJECT_PAIRS.get(grade, ()) or not document.get("sets"):
            raise ValueError("Invalid grade or subject, or missing sets")
        for deck in document["sets"]:
            check_record(deck, ("id", "title"), ids)
            if not deck.get("cards"):
                raise ValueError(f"Empty deck {deck['id']}")
            released = []
            for card in deck["cards"]:
                check_record(card, ("id", "question", "answer", "source", "topic"), ids)
                topic = TOPICS.get(card["topic"])
                if not topic or topic["grade"] != grade or topic["subject"] != SUBJECTS[subject]:
                    raise ValueError(f"Incompatible topic for {card['id']}")
                if card.get("review") not in ("pending", "checked"):
                    raise ValueError(f"Invalid review status for {card['id']}")
                prompt = re.sub(r'[\s,?!“”"’]+|\.(?!\d)', '', card["question"].casefold())
                if prompt in questions:
                    raise ValueError(f"Repeated prompt for {card['id']}")
                questions.add(prompt)
                if (card["status"] == "published" and card["review"] == "checked"
                        and topic["verified"]):
                    released.append(dict(card, grade=grade, subject=subject, set_id=deck["id"],
                                         strand=topic["strand_id"], reference=topic["source"]))
            if deck["status"] == "published" and released:
                revision = hashlib.sha256(json.dumps(released, sort_keys=True).encode()).hexdigest()[:16]
                item = dict(deck, grade=grade, subject=subject, cards=released, version=revision)
                decks[deck["id"]] = item
                library.setdefault(grade, {}).setdefault(subject, []).append(item)
    return library, decks


FLASHCARDS, DECKS = catalogue(json.loads(path.read_text(encoding="utf-8"))
                             for path in sorted(Path(__file__).with_name("cards").glob("*.json")))
