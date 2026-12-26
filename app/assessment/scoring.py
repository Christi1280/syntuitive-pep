"""Server-side normalization and marking for assessment responses."""
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP


NUMERIC = {"number", "tally", "bar"}


def decimal_value(value):
    try:
        result = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return None
    if not result.is_finite() or result.copy_abs() > 100_000_000:
        return None
    return result


def storable(text):
    """PostgreSQL cannot read JSON holding NUL or half of a surrogate pair. One such answer would
    break every query over the column, so leave those characters out."""
    return text.replace("\x00", "").encode("utf-8", "ignore").decode("utf-8")


APOSTROPHES = str.maketrans(dict.fromkeys("\u2018\u2019\u02bc\uff07", "'"))


def comparable(field, text):
    """The form in which a typed answer and an accepted answer are compared.

    Phones type a curly apostrophe and computers a straight one, so the two count as the same character. Leaving one out
    or putting it in the wrong place still matters. Questions about punctuation itself are compared exactly as written.
    """
    topic = field.get("topic") or ""
    if not field.get("punctuation") and topic.rpartition(".")[2] not in ("punctuation", "possessive"):
        text = text.translate(APOSTROPHES)
    # Treat both sides alike, so an accepted answer written with a full stop still matches.
    return " ".join(text.casefold().strip(" .").split())


def normalize(field, values):
    if field["kind"] == "multiple":
        selected = set(values)
        return [key for key, _ in field["choices"] if key in selected] or None
    value = storable(values[0]).strip() if values else ""
    if not value:
        return None
    if field["kind"] in NUMERIC:
        if len(value) > 40:
            return None
        number = decimal_value(value)
        if number is None:
            return None
        if field["kind"] in {"tally", "bar"}:
            if not 0 <= number <= field["maximum"] or number != int(number):
                return None
        if number == 0:
            return "0"
        # Bound both magnitude and precision before expanding scientific notation.
        return str(number) if -12 <= number.as_tuple().exponent <= 9 else None
    if field["kind"] == "boolean":
        return value if value in {"true", "false"} else None
    if field["kind"] in {"choice", "label"}:
        return value if value in dict(field["choices"]) else None
    return value[:3000 if field["kind"] == "written" else 200]


def evaluate(expression, responses):
    if not isinstance(expression, tuple):
        return Decimal(str(expression))
    op, *operands = expression
    if op == "response":
        number = decimal_value(responses.get(operands[0]))
        return number if number is not None and number >= operands[1] else None
    values = [evaluate(operand, responses) for operand in operands]
    if None in values:
        return None
    if op == "+":
        return sum(values)
    if op == "-":
        return values[0] - values[1]
    if op == "*":
        result = Decimal(1)
        for value in values:
            result *= value
        return result
    if op == "/":
        return values[0] / values[1] if values[1] else None
    if op == "floor-div":
        return (values[0] / values[1]).to_integral_value(rounding=ROUND_FLOOR) if values[1] else None
    if op == "ceil":
        return values[0].to_integral_value(rounding=ROUND_CEILING)
    if op == "abs":
        return abs(values[0])
    if op == "min":
        return min(values)
    if op == "gap":
        return max(0, values[0] - values[1])
    if op == "round":
        return (values[0] / values[1]).quantize(Decimal(1), rounding=ROUND_HALF_UP) * values[1]
    raise ValueError(f"Unknown marking operator: {op}")


def format_response(field, value):
    if value is None:
        return "No response"
    choices = dict(field.get("choices", ()))
    if field["kind"] == "boolean" and value not in choices:
        return str(value).capitalize()
    if isinstance(value, (list, tuple)):
        return ", ".join(choices.get(item, str(item)) for item in value)
    return choices.get(value, str(value))


def mark_question(question, responses):
    values = {field["id"]: responses.get(f'{question["id"]}.{field["id"]}') for field in question["fields"]}
    results = []
    for field in question["fields"]:
        kind = field["kind"]
        submitted = values[field["id"]]
        expected = field["answer"]
        maximum = field["marks"]
        marks = None if kind == "written" else 0
        status = "Not answered" if submitted is None else "Incorrect"
        if kind == "written" and submitted is not None:
            status = "Awaiting review"
        elif submitted is not None:
            carried = False
            if kind in NUMERIC:
                actual = decimal_value(submitted)
                options = expected if isinstance(expected, tuple) else (expected,)
                if actual is not None and actual in [decimal_value(option) for option in options]:
                    marks = maximum
                elif actual is not None and "follow" in field and actual == evaluate(field["follow"], responses):
                    marks = maximum
                    carried = True
            elif kind == "multiple":
                if "count" in field:
                    marks = maximum if len(submitted) == field["count"] else 0
                else:
                    chosen, correct = set(submitted), set(expected)
                    if chosen == correct:
                        marks = maximum
                    elif maximum > 1:
                        marks = min(maximum - 1, max(0, len(chosen & correct) - len(chosen - correct)))
            elif kind in {"short", "blank"}:
                options = expected if isinstance(expected, tuple) else (expected,)
                text, *accepted = [comparable(field, item) for item in (submitted, *options)]
                marks = maximum if text in accepted else 0
            else:
                marks = maximum if submitted == expected else 0
            status = "Follow-through" if carried else "Correct" if marks == maximum else "Partial credit" if marks else "Incorrect"
        results.append(dict(label=field["label"], response=format_response(field, submitted),
                            expected=format_response(field, expected), maximum=maximum, marks=marks,
                            status=status, rubric=field.get("rubric")))
    return results


def summary(paper, responses, original=None):
    # Report generation annotates rows. Always copy the immutable automatic marks.
    questions = [(question, [dict(row) for row in original[question["id"]]]
                  if original is not None else mark_question(question, responses))
                 for question in paper["questions"]]
    rows = [row for _, items in questions for row in items]
    return dict(questions=questions,
                marks=sum(row["marks"] for row in rows if row["marks"] is not None),
                automatic=sum(row["maximum"] for row in rows if row["marks"] is not None),
                pending=sum(row["maximum"] for row in rows if row["status"] == "Awaiting review"),
                unattempted_manual=sum(row["maximum"] for row in rows if row["rubric"] and row["status"] == "Not answered"))


def progress(paper, responses):
    return {
        q["id"]: sum(f'{q["id"]}.{field["id"]}' in responses for field in q["fields"])
        for q in paper["questions"]
    }
