"""Read-only projections of submitted, server-marked responses."""
from collections import Counter, defaultdict

from .scoring import summary
from app.data.nsc import classification, TOPICS

SYMBOLS = {"Correct": "✓", "Incorrect": "×", "Unanswered": "–",
           "Partially correct": "◐", "Awaiting review": "…"}
STATUS = {"Not answered": "Unanswered", "Follow-through": "Correct",
          "Partial credit": "Partially correct"}


def percent(value, total):
    return round(100 * value / total, 1) if total else None


def metrics(rows):
    counts = Counter(row["result"] for row in rows)
    attempted = len(rows) - counts["Unanswered"]
    earned = sum(row["marks"] or 0 for row in rows)
    total = sum(row["maximum"] for row in rows)
    pending = sum(row["maximum"] for row in rows if row["result"] == "Awaiting review")
    marked = sum(row["maximum"] for row in rows
                 if row["marks"] is not None and row["result"] != "Unanswered")
    evidence = attempted - counts["Awaiting review"]
    return dict(counts=counts, count=len(rows), attempted=attempted, earned=earned,
                total=total, pending=pending, marked=marked,
                score=None if pending else percent(earned, total),
                accuracy=percent(earned, marked), completion=percent(attempted, len(rows)),
                evidence="Not attempted" if not attempted else "Awaiting review" if pending
                else "Limited evidence" if evidence < 3 else "Reviewed performance")


def breakdown(rows):
    """Count multipart questions once, but weight each marked field independently."""
    return dict(**metrics(rows), question_count=len({r["question"] for r in rows}),
                tried=len({r["question"] for r in rows if r["result"] != "Unanswered"}))


def report(paper, responses, manual=None, original=None):
    result = summary(paper, responses, original)
    groups = defaultdict(list)
    reviews, all_rows = [], []
    for question, rows in result["questions"]:
        for field, row in zip(question["fields"], rows, strict=True):
            if "frozen_topics" in paper:
                topic = field.get("topic")
            else:
                mapping = classification(paper, question, field)
                topic = mapping["topic"] if mapping["verified"] else None
            key = f'{question["id"]}.{field["id"]}'
            if manual and key in manual and row["status"] == "Awaiting review":
                points = manual[key]
                row.update(marks=points, status="Correct" if points == row["maximum"] else
                           "Partial credit" if points else "Incorrect")
            row.update(result=STATUS.get(row["status"], row["status"]), topic=topic, question=question["id"],
                       selected=responses.get(f'{question["id"]}.{field["id"]}'))
            groups[topic].append(row)
            all_rows.append(row)
        stats = metrics(rows)
        status = ("Awaiting review" if stats["pending"] else
                  "Unanswered" if not stats["attempted"] else
                  "Correct" if stats["earned"] == stats["total"] else
                  "Partially correct" if stats["earned"] else "Incorrect")
        reviews.append(dict(rows=rows, stats=stats, status=status,
                            topics=sorted({r["topic"] for r in rows if r["topic"]})))
    taxonomy = paper.get("frozen_topics", TOPICS)
    topics = {key: dict(**taxonomy[key], **breakdown(rows)) for key, rows in groups.items() if key}
    strands = defaultdict(list)
    for key, topic in topics.items():
        strands[topic["strand"]].extend(groups[key])
    summaries = [dict(name=name, **breakdown(rows),
                      topics=[t for t in topics.values() if t["strand"] == name])
                 for name, rows in strands.items()]
    summaries.sort(key=lambda strand: not strand["tried"])
    task = paper["type"] == "Performance Task"
    statuses = {review["status"] for review in reviews}
    return dict(marks=result, stats=metrics(all_rows), topics=topics, reviews=reviews, strands=summaries,
                unclassified=metrics(groups[None]), task=task,
                symbols=dict(list(SYMBOLS.items())[:5 if task else 3]),
                filters={k: v for k, v in SYMBOLS.items()
                         if k in ("Correct", "Incorrect", "Unanswered") or k in statuses})
