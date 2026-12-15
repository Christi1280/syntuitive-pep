import unittest
from collections import Counter

from app import create_app
from app.assessment.catalog import PAPERS, PROVISIONAL_IDS, PUBLICATION
from app.assessment.scoring import mark_question
from app.data.curriculum import get_pep_subjects, get_subjects
from tests.test_expansion import start


# Independently solved in item order, using the authored reference tables where required.
MATH_EXPECTED = {
    "pep-2027-grade-4-numeracy": (
        "700", "3,086", "5,402", "600", "424", "336", "192", "12", "8", "7",
        "3/8", "2/4", "5", "6/10", "235", "kilograms", "1 litre", "40 minutes", "J$195", "22 m",
        "cube", "right", "2", "triangle", "34", "Thursday", "9", "33", "Monday and Thursday", "3",
    ),
    "pep-2027-grade-6-mathematics": (
        "500,000 + 6,000 + 90 + 3", "0.08", "0.407", "29,000", "64", "17", "23.45", "12.32", "1,008",
        "203", "11, 13, 15, 17", "48", "6", "29", "55", "11/12", "5/8", "2/3", "27", "3/10",
        "6", "0.375", "7/20", "J$120", "J$900", "15", "3:4", "5", "55%", "10",
        "26 m", "8 cm", "6 m", "96 m²", "64 m²", "120 cm³", "6 cm", "96 cm²", "375 cm", "155",
        "16:10", "square", "triangular prism", "12", "It stays 36 cm².",
        "42", "Tomato and sweet pepper tied", "78", "Pak choi and lettuce", "3/22",
        "52", "4", "3/10", "30", "2", "5", "56.25 L", "275 cm", "12", "150",
    ),
}
LANGUAGE_EXPECTED = {
    "pep-2027-grade-4-literacy": {
        "q02": "To check which route visitors could use.", "q07": "Friday at noon",
        "q12": "Thursday", "q14": "He washed the bowl.", "q16": "He wanted to avoid frightening the birds.",
        "q30": "because",
    },
    "pep-2027-grade-6-language-arts": {
        "q04": "Made the speech difficult to hear.", "q12": "Emptying the container after measuring.",
        "q15": "The records apply to the four weeks measured.", "q22": "Pupil presenters", "q27": "It did not specify a group or clock time.",
        "q32": "9:50 a.m.", "q35": "The workshop fee.", "q60": "submit",
    },
}


class AlignmentTests(unittest.TestCase):
    def test_current_subjects_and_archival_learning_material(self):
        expected = (("literacy", "numeracy"), ("mathematics", "language-arts"),
                    ("mathematics", "language-arts", "ability-test"))
        for grade, subjects in zip((4, 5, 6), expected):
            self.assertEqual(tuple(item["slug"] for item in get_pep_subjects(grade)), subjects)
        self.assertIn("science", {item["slug"] for item in get_subjects(6)})
        client = create_app(local=True).test_client()
        for path in ("/", "/practice"):
            data = client.get(path).data
            self.assertNotIn(b"Science", data)
            self.assertNotIn(b"Social Studies", data)
        self.assertNotIn(b"What is evaporation?", client.get("/flashcards?subject=science").data)
        self.assertIn(b"No practice papers available yet", client.get("/practice?subject=ability-test").data)

    def test_exact_public_catalogue_and_removed_routes(self):
        expected = set(MATH_EXPECTED) | set(LANGUAGE_EXPECTED) | {"books-without-the-wait", "reading-garden-station"}
        self.assertEqual(set(PAPERS), expected)
        self.assertEqual(set(PUBLICATION.values()), {"published"})
        client = create_app(local=True).test_client()
        for key in expected:
            self.assertEqual(client.get(f"/practice/papers/{key}").status_code, 200)
        for key in ("garden-open-day", "school-garden-seed-share", "news-around-cedar-bay",
                    "island-crafts", "school-fun-day", "island-delivery"):
            self.assertEqual(client.get(f"/practice/papers/{key}").status_code, 404)
            self.assertEqual(client.post(f"/practice/papers/{key}/start").status_code, 404)
        data = client.get("/practice").data
        for obsolete in (b"Exam Practice", b"Additional Practice", b"Local review mode",
                         b"Ready for review", b"category="):
            self.assertNotIn(obsolete, data)

    def test_item_quality_and_independent_keys(self):
        for key in sorted(PROVISIONAL_IDS):
            questions = PAPERS[key]["questions"]
            self.assertEqual(len(questions), 30 if PAPERS[key]["grade"] == 4 else 60)
            self.assertEqual(len({q["prompt"] for q in questions}), len(questions))
            balance = Counter()
            for i, item in enumerate(questions):
                field, = item["fields"]
                balance[field["answer"]] += 1
                options = dict(field["choices"])
                self.assertEqual(len(set(options.values())), 4)
                self.assertEqual(field["marks"], 1)
                actual = options[field["answer"]]
                if key in MATH_EXPECTED:
                    self.assertEqual(actual, MATH_EXPECTED[key][i], item["prompt"])
                if item["id"] in LANGUAGE_EXPECTED.get(key, {}):
                    self.assertEqual(actual, LANGUAGE_EXPECTED[key][item["id"]])
                answer_key = f'{item["id"]}.answer'
                for selected in options:
                    self.assertEqual(mark_question(item, {answer_key: selected})[0]["marks"],
                                     int(selected == field["answer"]))
            self.assertLessEqual(max(balance.values()) - min(balance.values()), 1)

    def test_each_new_paper_complete_with_correct_and_incorrect_responses(self):
        client = create_app(local=True).test_client()
        for key in sorted(PROVISIONAL_IDS):
            paper = PAPERS[key]
            with self.subTest(paper=key):
                path, token = start(client, key)
                self.assertIn(f'data-remaining="{60 * paper["minutes"]}"'.encode(), client.get(path).data)
                for index, item in enumerate(paper["questions"]):
                    item_id = item["id"]
                    page = client.get(f"{path}?question={item_id}&review=1").get_data(as_text=True)
                    self.assertEqual(page.count(f'name="{item_id}.answer"'), 4)
                    self.assertNotIn(item["solution"], page)
                    field = item["fields"][0]
                    chosen = (next(value for value, _ in field["choices"] if value != field["answer"])
                              if index == 0 else field["answer"])
                    last = index == len(paper["questions"]) - 1
                    response = client.post(path + "/responses", data={"question": item_id,
                        "grade_csrf_token": token, "action": "submit" if last else f'goto:{paper["questions"][index + 1]["id"]}',
                        f"{item_id}.answer": chosen})
                    self.assertEqual(response.status_code, 303)
                report = client.get(response.location)
                self.assertIn(f'{len(paper["questions"]) - 1} / {len(paper["questions"])}'.encode(), report.data)
                self.assertIn(b"Incorrect", report.data)
                self.assertIn(b"Worked solution", client.get(response.location.replace("/results", "/review")).data)
