"""Assessment registry and publication policy."""
from collections import Counter

from .language_papers import BORROWING
from .maths_papers import READING_STATION
from .pep2027_language import LANGUAGE, LITERACY
from .pep2027_maths import MATHS, NUMERACY


PAPERS = {paper["id"]: paper for paper in (BORROWING, READING_STATION, LITERACY, NUMERACY, MATHS, LANGUAGE)}
PROVISIONAL_IDS = {paper["id"] for paper in (LITERACY, NUMERACY, MATHS, LANGUAGE)}
PUBLICATION = {
    "books-without-the-wait": "published",
    "reading-garden-station": "published",
    "pep-2027-grade-4-literacy": "published",
    "pep-2027-grade-4-numeracy": "published",
    "pep-2027-grade-6-mathematics": "published",
    "pep-2027-grade-6-language-arts": "published",
}


def validate_publication(limit):
    if type(limit) is not int or limit < 1:
        raise ValueError("Assessment publication limit must be a positive integer.")
    if set(PUBLICATION) != set(PAPERS) or set(PUBLICATION.values()) - {"draft", "published"}:
        raise ValueError("Each assessment must have a valid publication status.")
    published = Counter((PAPERS[key]["grade"], PAPERS[key]["subject"])
                        for key, status in PUBLICATION.items() if status == "published")
    if any(count > limit for count in published.values()):
        raise ValueError("Published assessments exceed the configured grade and subject limit.")


def available_paper(paper_id):
    return PAPERS.get(paper_id) if PUBLICATION.get(paper_id) == "published" else None


def papers_for(grade, subject=None):
    return [paper for paper in PAPERS.values()
            if grade == paper["grade"] and (subject is None or subject == paper["subject"])
            and PUBLICATION[paper["id"]] == "published"]


def reference_images(paper):
    refs = list(paper["references"]) + [q.get("reference") for q in paper["questions"]]
    return {ref["filename"].rsplit("/", 1)[-1] for ref in refs if ref and ref.get("filename")}
