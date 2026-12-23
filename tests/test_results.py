import unittest
from unittest.mock import patch

from app import create_app
from app.assessment.catalog import PAPERS
from app.assessment.results import report
from app.data.nsc import MAPPINGS, classification

MATH = PAPERS["pep-2027-grade-6-mathematics"]


class ResultsTests(unittest.TestCase):
    def test_strands_reconcile_and_prioritize_attempted_questions(self):
        answers = {q["id"] + ".answer": q["fields"][0]["answer"]
                   for q in MATH["questions"] if q["id"] in {"q33", "q34", "q42"}}
        data = report(MATH, answers)
        first = data["strands"][0]
        self.assertEqual((first["name"], first["tried"], first["accuracy"]), ("Measurement", 2, 100))
        self.assertTrue(all(group["accuracy"] is None for group in data["strands"][1:]))
        self.assertEqual(sum(s["earned"] for s in data["strands"]), 2)
        self.assertEqual(data["unclassified"]["earned"], 1)
        self.assertEqual(data["stats"]["earned"], 3)
        self.assertNotIn("Awaiting review", data["filters"])

    def test_task_question_and_mark_counts(self):
        paper = PAPERS["reading-garden-station"]
        data = report(paper, {"counts.almond": "24", "counts.cedar": "14",
                              "area.working": "length times width"})
        strands = {s["name"]: s for s in data["strands"]}
        graph = strands["Statistics and Probability"]
        self.assertEqual((graph["question_count"], graph["tried"], graph["accuracy"]), (2, 1, 50))
        area = strands["Measurement"]
        self.assertEqual((area["tried"], area["pending"], area["accuracy"]), (1, 1, None))
        self.assertIn("Awaiting review", data["filters"])
        self.assertIn("Partially correct", data["filters"])
        self.assertNotIn("Partially correct", report(paper, {})["filters"])

    def test_paper_maps_and_reconciliation(self):
        for paper in PAPERS.values():
            expected = {q["id"] + "." + f["id"] for q in paper["questions"] for f in q["fields"]}
            self.assertEqual(expected, set(MAPPINGS[paper["id"]]))
            data = report(paper, {})
            self.assertEqual(data["stats"]["counts"]["Unanswered"], len(expected))
            self.assertIsNone(data["stats"]["accuracy"])
            self.assertTrue(all(t["evidence"] == "Not attempted" for t in data["topics"].values()))
            self.assertEqual(data["stats"]["total"], sum(t["total"] for t in data["topics"].values())
                             + data["unclassified"]["total"])

    def test_validation(self):
        question = MATH["questions"][0]
        for invalid in ("6.n.unknown", "4.n.place", "6.r.main"):
            with patch.dict(MAPPINGS[MATH["id"]], {"q01.answer": invalid}), self.assertRaises(ValueError):
                classification(MATH, question, question["fields"][0])
        with patch.dict(MAPPINGS[MATH["id"]], {}, clear=True):
            self.assertEqual(report(MATH, {})["unclassified"]["total"], 60)

    def test_accuracy_and_completion(self):
        good, bad = {}, {}
        for q in MATH["questions"]:
            field = q["fields"][0]
            key = q["id"] + ".answer"
            good[key] = field["answer"]
            bad[key] = next(k for k, _ in field["choices"] if k != good[key])
        for answers, score in [(good, 100), (bad, 0)]:
            data = report(MATH, answers)
            self.assertEqual(data["stats"]["score"], score)
            self.assertEqual(data["stats"]["accuracy"], score)
            self.assertEqual(data["stats"]["earned"], sum(t["earned"] for t in data["topics"].values())
                             + data["unclassified"]["earned"])
        answers = dict(list(good.items())[:11] + list(bad.items())[11:15])
        data = report(MATH, answers)
        stats = data["stats"]
        self.assertEqual((stats["earned"], stats["total"], stats["attempted"]), (11, 60, 15))
        self.assertEqual(stats["counts"], {"Correct": 11, "Incorrect": 4, "Unanswered": 45})
        self.assertEqual((stats["score"], stats["accuracy"], stats["completion"]), (18.3, 73.3, 25))
        self.assertEqual(data["topics"]["6.n.rounding"]["accuracy"], 100)
        self.assertEqual(data["topics"]["6.n.factors"]["accuracy"], 0)
        self.assertNotIn("4.n.place", data["topics"])
        self.assertEqual(data["topics"]["6.m.area"]["completion"], 0)

    def test_manual_and_partial(self):
        data = report(PAPERS["reading-garden-station"], {"counts.almond":"24", "reason.reason":"Because"})
        self.assertEqual(data["reviews"][0]["status"], "Partially correct")
        self.assertEqual(data["stats"]["pending"], 2)
        self.assertIsNone(data["stats"]["score"])
        self.assertEqual(data["topics"]["5.s.graph"]["completion"], 33.3)
        self.assertEqual(data["stats"]["accuracy"], 100)
        q = dict(id="x", fields=[dict(kind="multiple", id="a", marks=3, label="Pick",
                                     answer=["a", "b", "c"])])
        data = report(dict(MATH, id="sample", questions=[q]), {"x.a":["a", "b"]})
        self.assertEqual(data["stats"]["accuracy"], 66.7)
        self.assertEqual(data["stats"]["counts"]["Partially correct"], 1)

    def test_review_access_and_retake(self):
        app = create_app(local=True)
        client = app.test_client()
        intro = "/practice/papers/" + MATH["id"]
        client.get(intro)
        with client.session_transaction() as session:
            csrf = session["grade_csrf_token"]
        form = dict(grade_csrf_token=csrf)
        path = client.post(intro + "/start", data=form).location
        self.assertEqual(client.get(path + "/review").status_code, 302)
        self.assertNotIn(b"Worked solution", client.get(path).data)
        with app.extensions["assessment_attempts"].access(path.split("/")[-1], csrf) as (state, now):
            state.completed = now
        self.assertEqual(app.test_client().get(path + "/review").status_code, 404)
        page = client.get(path + "/review")
        self.assertIn(b"Worked solution", page.data)
        self.assertNotIn(b"<input", page.data)
        self.assertNotEqual(client.post(intro + "/start", data=form).location, path)
        self.assertEqual(client.get(path + "/review").status_code, 200)
