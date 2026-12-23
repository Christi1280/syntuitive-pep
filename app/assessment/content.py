"""Question and response builders for authored assessment content."""

def field(key, label, kind, answer=None, marks=1, **options):
    return dict(id=key, label=label, kind=kind, answer=answer, marks=marks, **options)


def number(key, label, answer, **options):
    return field(key, label, "number", answer, **options)


def written(key, label, model, rubric):
    return field(key, label, "written", model, marks=len(rubric), rubric=rubric)


def question(key, label, prompt, fields, solution, **options):
    return dict(id=key, label=label, prompt=prompt, fields=fields, solution=solution, **options)


def section(title, context, *questions):
    return dict(title=title, context=context, questions=questions)


def table(title, headers, rows):
    return dict(title=title, headers=headers, rows=rows)


def passage(title, paragraphs, points=(), *, points_heading=None, points_intro=None):
    return dict(title=title, paragraphs=paragraphs, points=points,
                points_heading=points_heading, points_intro=points_intro)


def pie(title, slices):
    return dict(title=title, slices=slices)


def image(title, filename, alt):
    return dict(title=title, filename=f"images/papers/{filename}.svg", alt=alt)


GENERAL_INSTRUCTIONS = (
    "Read each section and its reference material before answering.",
    "Answer every question where possible. Use the stated units and show your working when asked.",
    "You can move between questions and return to earlier answers until you submit.",
)


def paper(key, number, title, intro, topics, sections, *, instructions=GENERAL_INSTRUCTIONS,
          grade=6, subject="mathematics", assessment_type="Performance Task", minutes=90, references=()):
    return dict(id=key, number=number, title=title, intro=intro, topics=topics,
                grade=grade, subject=subject, type=assessment_type, minutes=minutes,
                instructions=instructions, sections=sections, references=references,
                questions=[q for part in sections for q in part["questions"]])


def ref(question_id, field_id, minimum=1):
    return ("response", f"{question_id}.{field_id}", minimum)


def working(model):
    return written("working", "Show your working", model,
                   ["Show the correct method for the requested calculations, with relevant quantities and units."])
