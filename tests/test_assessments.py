import json
import re
import unittest

from app import create_app
from app.assessment.catalog import PAPERS
from app.assessment.language_papers import BORROWING
from app.assessment.maths_papers import READING_STATION
from app.assessment.scoring import mark_question, normalize, summary


def question(paper, key):
    return next(q for q in paper["questions"] if q["id"] == key)


class AssessmentContentTests(unittest.TestCase):
    def test_structure_and_mark_totals(self):
        for paper, expected in ((BORROWING, (2, 7, 4, 11)), (READING_STATION, (4, 12, 22, 10))):
            result = summary(paper, {})
            self.assertEqual((len(paper["sections"]), len(paper["questions"]), result["automatic"],
                              result["unattempted_manual"]), expected)
            self.assertEqual(len({q["id"] for q in paper["questions"]}), len(paper["questions"]))
            for q in paper["questions"]:
                self.assertTrue(q["solution"])
                for field in q["fields"]:
                    if field["kind"] == "written":
                        self.assertEqual(len(field["rubric"]), field["marks"])

    def test_partial_credit_follow_through_and_invalid_responses(self):
        item = {"id": "sample", "fields": [{"id": "choices", "kind": "multiple", "marks": 2,
                "label": "Choose materials", "answer": ("wood", "paper")}]}
        result = mark_question(item, {"sample.choices": ["wood"]})[0]
        self.assertEqual((result["marks"], result["status"]), (1, "Partial credit"))
        result = mark_question(question(READING_STATION, "packs"),
                               {"area.area": "7", "packs.packs": "12"})[0]
        self.assertEqual((result["marks"], result["status"]), (1, "Follow-through"))
        self.assertIsNone(normalize({"kind": "number"}, ["1e999999999"]))
        self.assertIsNone(normalize({"kind": "number"}, ["NaN"]))
        self.assertIsNone(normalize({"kind": "bar", "maximum": 8}, ["9"]))
        self.assertIsNone(normalize({"kind": "tally", "maximum": 14}, ["1.5"]))
        self.assertIsNone(normalize({"kind": "boolean"}, ["maybe"]))
        self.assertIsNone(normalize({"kind": "choice", "choices": (("a", "A"),)}, ["b"]))
        self.assertEqual(normalize({"kind": "label", "choices": (("a", "A"),)}, ["a"]), "a")


class AttemptTests(unittest.TestCase):
    def setUp(self):
        self.now = 10000
        self.app = create_app({"TESTING": True, "ASSESSMENT_STORE_OPTIONS": {"clock": lambda: self.now}},
                              local=True)
        self.client = self.app.test_client()

    def test_introductions_show_metadata_and_untimed_default(self):
        for paper_id, paper in PAPERS.items():
            with self.subTest(paper=paper_id):
                html = self.client.get(f"/practice/papers/{paper_id}").get_data(as_text=True)
                self.assertIn(f"<dd>{len(paper['questions'])}</dd>", html)
                self.assertIn(f"<dd>{paper['minutes']} min</dd>", html)
                self.assertIn(f"<dd>{paper['type']}</dd>", html)
                self.assertIn('role="switch" name="timer" value="on" aria', html)
                self.assertNotIn("checked", html)
                self.assertIn("Before you begin", html)
                self.assertNotIn('name="mode"', html)
                self.assertIn("<dt>Questions</dt>", html)
        endpoint = "/practice/papers/reading-garden-station/start"
        with self.client.session_transaction() as session:
            token = session["grade_csrf_token"]
        for invalid in ("off", ["on", "on"]):
            response = self.client.post(endpoint, data={"grade_csrf_token": token, "timer": invalid})
            self.assertEqual(response.status_code, 400)

    def start(self, paper="reading-garden-station", *, timed=False):
        path = f"/practice/papers/{paper}"
        page = self.client.get(path).get_data(as_text=True)
        self.csrf = re.search(r'name="grade_csrf_token" value="([^"]+)"', page)[1]
        response = self.client.post(f"{path}/start", data={"grade_csrf_token": self.csrf, **({"timer": "on"} if timed else {})})
        self.assertEqual(response.status_code, 303)
        return response.location

    def respond(self, path, question_id, action, **answers):
        return self.client.post(f"{path}/responses", data={"question": question_id, "action": action,
                                "grade_csrf_token": self.csrf, **answers})

    def test_every_question_renders_and_answers_stay_server_side(self):
        for paper_id, paper in PAPERS.items():
            path = self.start(paper_id, timed=True)
            for q in paper["questions"]:
                with self.subTest(paper=paper_id, question=q["id"]):
                    response = self.client.get(f'{path}?question={q["id"]}&review=1')
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.headers["Cache-Control"], "private, no-store")
                    html = response.get_data(as_text=True)
                    self.assertNotIn("Worked solution", html)
                    self.assertNotIn(q["solution"], html)
                    self.assertNotIn('value="review"', html)
                    self.assertNotIn("data-correct-answer", html)
                    self.assertNotIn("data-explanation", html)
                    for field in q["fields"]:
                        self.assertIn(f'name="{q["id"]}.{field["id"]}"', html)
            self.assertEqual(self.respond(path, paper["questions"][0]["id"], "review").status_code, 400)

    def test_untimed_navigation_revision_and_submission(self):
        path = self.start()
        response = self.respond(path, "counts", "goto:total", **{"counts.almond": "24", "counts.cedar": "18"})
        self.assertTrue(response.location.endswith("?question=total"))
        self.assertIn(b'value="2" aria-labelledby="paper-completion"', self.client.get(response.location).data)
        response = self.respond(path, "total", "goto:counts", **{"total.people": "78"})
        self.assertIn(b'value="24"', self.client.get(response.location).data)
        self.now += 5401
        active = self.client.get(path + "?question=counts&review=1")
        for text in (b"data-remaining", b"Worked solution", b"value=\"review\"", b">Hint<", b"Expected answer:"):
            self.assertNotIn(text, active.data)
        self.assertEqual(self.respond(path, "counts", "review").status_code, 400)
        self.assertEqual(self.respond(path, "counts", "save", **{"counts.almond": "25", "counts.cedar": "18"}).json["answered"], 2)
        self.assertIn(b'value="25"', self.client.get(path).data)
        response = self.respond(path, "budget", "save", **{"budget.plan": "<script>sample</script>"})
        self.assertEqual(response.json, {"complete": False, "answered": 1, "flagged": False})
        self.now += 75
        response = self.respond(path, "budget", "submit", **{"budget.plan": "<script>sample</script>"})
        page = self.client.get(response.location)
        for text in (b"Provisional results", b"2 / 22", b"Awaiting review", b"Retake Test"):
            self.assertIn(text, page.data)
        # Time away from an untimed test is not time taken.
        self.assertNotIn(b"Time taken", page.data)
        review = self.client.get(path + "/review")
        for text in (b"Worked solution", b"&lt;script&gt;sample&lt;/script&gt;"):
            self.assertIn(text, review.data)
        self.assertEqual(self.respond(path, "counts", "save").json, {"complete": True})
        self.assertEqual(self.client.get(path).location, response.location)

    def test_timer_rejects_late_changes_and_finalizes_with_saved_answers(self):
        path = self.start(timed=True)
        self.assertIn(b'data-remaining="5400"', self.client.get(path).data)
        self.now += 125
        self.assertIn(b'data-remaining="5275"', self.client.get(path + "?timer=off").data)
        self.now += 5273
        self.assertEqual(self.respond(path, "counts", "save", **{"counts.almond": "24"}).json["answered"], 1)
        self.now += 2
        response = self.respond(path, "counts", "submit", **{"counts.almond": "99", "counts.cedar": "18"})
        page = self.client.get(response.location)
        self.assertIn(b"Time expired", page.data)
        self.assertIn(b"90 min 0 sec", page.data)
        self.assertIn(b"1 / 22", page.data)
        self.assertNotIn(b">99<", page.data)

    def test_csrf_and_session_ownership(self):
        path = self.start()
        other = self.app.test_client()
        self.assertEqual(other.get(path).status_code, 404)
        self.assertEqual(other.get(path + "/results").status_code, 404)
        self.assertEqual(self.client.post(path + "/responses", data={"action": "submit"}).status_code, 400)
        self.assertEqual(self.client.get(path + "?question=missing").status_code, 404)
        self.assertEqual(self.client.get("/practice/papers/missing").status_code, 404)

    def test_batch_revisions_confidentiality_and_expiration(self):
        path = self.start(timed=True)
        html = self.client.get(path).get_data(as_text=True)
        generation = int(re.search(r'data-generation="(\d+)"', html)[1])
        self.assertEqual(html.count('data-question="'), len(READING_STATION["questions"]) - 1)
        for q in READING_STATION["questions"]:
            self.assertNotIn(q["solution"], html)

        def batch(changes=(), *, action="save", version=generation, csrf=self.csrf, client=self.client):
            return client.post(f"{path}/drafts", data={"grade_csrf_token": csrf, "draft": json.dumps(
                dict(action=action, changes=changes, generation=version, current="counts"))})

        def entry(revision, value, flagged=True):
            return dict(id="counts", revision=revision, flagged=flagged, values={"counts.almond": [value]})

        self.assertEqual(batch(csrf="wrong").status_code, 400)
        self.assertEqual(batch([entry(2, "24"), entry(1, "99")]).status_code, 400)
        self.assertEqual(batch([entry(2, "24"), dict(id="total", revision=3, flagged=False,
                         values={"total.people": ["78"]})]).json["saved"]["counts"]["revision"], 2)
        self.assertEqual(batch([entry(1, "99", False)]).json["saved"]["counts"],
                         {"answered": 1, "flagged": True, "revision": 2})
        refreshed = self.client.get(path).get_data(as_text=True)
        self.assertIn('value="24"', refreshed)
        self.assertEqual(batch([entry(3, "99")]).status_code, 409)
        self.assertEqual(batch([entry(1, "99")], version=generation + 1, action="submit").status_code, 400)
        self.now += 5400
        expired = batch([entry(2, "99")], version=generation + 1)
        self.assertTrue(expired.json["complete"])
        self.assertNotIn(b">99<", self.client.get(expired.json["url"]).data)
        self.assertTrue(batch(action="submit", version=generation + 1).json["complete"])

    def test_manual_batch_submission_freezes_acknowledged_answers(self):
        path = self.start("pep-2027-grade-4-literacy")
        html = self.client.get(path).get_data(as_text=True)
        generation = int(re.search(r'data-generation="(\d+)"', html)[1])
        question_id = "q01"
        correct = PAPERS["pep-2027-grade-4-literacy"]["questions"][0]["fields"][0]["answer"]
        wrong = next(value for value in "abcd" if value != correct)

        def batch(action, changes):
            return self.client.post(f"{path}/drafts", data={"grade_csrf_token": self.csrf, "draft": json.dumps(
                dict(action=action, generation=generation, current=question_id, changes=changes))}).json

        entry = dict(id=question_id, revision=1, flagged=False, values={"q01.answer": [correct]})
        self.assertEqual(batch("save", [entry])["saved"][question_id]["answered"], 1)
        result = batch("submit", [])
        self.assertTrue(result["complete"])
        entry.update(revision=2, values={"q01.answer": [wrong]})
        self.assertEqual(batch("save", [entry]), result)
        self.assertEqual(batch("submit", []), result)
        self.assertIn(b"1 / 30", self.client.get(result["url"]).data)

    def test_save_and_exit_resumes_last_question_and_keeps_deadline(self):
        path = self.start(timed=True)
        overview = "/practice/papers/reading-garden-station"
        self.assertEqual(self.respond(path, "counts", "save", flagged=["yes", "no"]).status_code, 400)
        self.assertTrue(self.respond(path, "counts", "save", flagged="yes").json["flagged"])
        self.respond(path, "counts", "goto:total", **{"counts.almond": "24"})
        exit_response = self.respond(path, "total", "exit", flagged="yes", **{"total.people": "78"})
        self.assertEqual(exit_response.location, "/practice")
        self.assertIn(f'href="{path}"', self.client.get(overview).get_data(as_text=True))
        self.assertNotIn(b"Resume Test", self.app.test_client().get(overview).data)
        self.now += 60
        active = self.client.get(path).get_data(as_text=True)
        for text in ('name="question" value="total"', 'value="78"', 'data-remaining="5340"',
                     'partially answered, flagged for review'):
            self.assertIn(text, active)
        self.assertFalse(self.respond(path, "total", "save", flag_control="1").json["flagged"])
        self.now += 5340
        self.assertNotIn(b"Resume Test", self.client.get(overview).data)
        self.assertTrue(self.client.get(path).location.endswith("/results"))
