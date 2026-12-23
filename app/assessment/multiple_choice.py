"""Stable, author-reviewed ordering for single-select practice items."""
from random import Random

from .content import field, paper, question, section


def multiple_choice_paper(key, title, grade, subject, minutes, assessment_type, groups, *, seed):
    # Balance positions across a paper while giving each item a fixed order.
    total = sum(len(rows.strip().splitlines()) for _, _, rows in groups)
    positions = [i % 4 for i in range(total)]
    Random(seed).shuffle(positions)
    parts = []
    index = 0
    for heading, source, rows in groups:
        items = []
        for line in rows.strip().splitlines():
            prompt, answer, wrong1, wrong2, wrong3, explanation = line.strip().split("|")
            position = positions[index]
            choices = [wrong1, wrong2, wrong3]
            choices.insert(position, answer)
            index += 1
            items.append(question(f"q{index:02}", str(index), prompt,
                                  [field("answer", "Choose one answer", "choice", "abcd"[position],
                                         choices=tuple(zip("abcd", choices)), presentation="radio")],
                                  explanation, reference=source))
        parts.append(section(heading, "Choose the best answer for each question.", *items))
    return paper(key, 1, title, "Original Syntech Academy multiple-choice practice for the reported 2027 format.",
                 tuple(heading for heading, _, _ in groups), tuple(parts), grade=grade, subject=subject,
                 assessment_type=assessment_type, minutes=minutes,
                 instructions=("Choose one of the four options for each question.",
                               "You can revise an answer before submitting.",
                               "Use the reference beside a question when one is provided."))
