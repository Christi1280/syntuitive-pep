"""Publication and independently checked lifecycle tests for the launch papers."""
import re
import unittest
from unittest.mock import patch

from app import create_app
from app.assessment.catalog import PAPERS, PUBLICATION


# Objective responses transcribed from independent calculations and source readings.
EXPECTED = {
    "books-without-the-wait": {"rank.problem": "finding the right shelf", "source.source": "the table",
                               "inference.answer": "c", "organisation.answer": "b"},
    "reading-garden-station": {
        "counts.almond": 24, "counts.cedar": 18, "total.people": 24 + 36 + 18, "highest.station": "bamboo",
        **{f"criteria.{station}-{criterion}": str(value <= limit).lower()
           for station, values in (("almond", (18, 16, 24)), ("bamboo", (12, 10, 36)), ("cedar", (27, 24, 18)))
           for criterion, value, limit in zip(("distance", "time", "count"), values, (20, 18, 24))},
        "site.station": "almond", "area.area": 3 * 2, "packs.packs": 5 * 3 * 2 // 3,
        "harbour.cost": 8 * 1800, "cedar.cost": 10 * (1700 - 200), "cheaper.supplier": "Harbour",
        "cheaper.difference": 15000 - 14400, "budget.total": 2 * 2500 + 2 * 6000 + 4 * 850 + 14400,
        "budget.over": 34800 - 34000,
    },
}
COUNTS = {
    "books-without-the-wait": (5, "language-arts", 2, 7, 4, 11),
    "reading-garden-station": (5, "mathematics", 4, 12, 22, 10),
}


def start(client, paper_id, *, timed=True):
    url = f"/practice/papers/{paper_id}"
    page = client.get(url)
    assert page.status_code == 200
    token = re.search(rb'name="grade_csrf_token" value="([^"]+)"', page.data)[1].decode()
    response = client.post(url + "/start", data={"grade_csrf_token": token, **({"timer": "on"} if timed else {})})
    assert response.status_code == 303
    return response.location, token


class PublicationTests(unittest.TestCase):
    def test_draft_is_hidden_from_library_and_direct_routes(self):
        paper_id = "reading-garden-station"
        path = f"/practice/papers/{paper_id}"
        with patch.dict(PUBLICATION, {paper_id: "draft"}):
            for config, local in (({}, True), ({"SECRET_KEY": "test-key"}, False)):
                client = create_app(config, local=local).test_client()
                with client.session_transaction() as session:
                    session["grade"] = 5
                self.assertNotIn(b"Grade 5 Mathematics Practice Test 1", client.get("/practice").data)
                self.assertEqual(client.get(path).status_code, 404)
                self.assertEqual(client.post(path + "/start").status_code, 404)
                self.assertEqual(client.get(path + "/art/reading-panel.svg").status_code, 404)
                self.assertEqual(client.get("/tests/reference_papers/grade_4/math2025.pdf").status_code, 404)

    def test_withdrawing_a_paper_keeps_finished_attempts(self):
        client = create_app(local=True).test_client()
        path, token = start(client, "books-without-the-wait", timed=False)
        client.post(path + "/responses", data={"question": "rank", "action": "submit", "grade_csrf_token": token})
        before = [client.get(path + page).data for page in ("/results", "/review")]
        with patch.dict(PUBLICATION, {"books-without-the-wait": "draft"}):
            self.assertEqual(client.get("/practice/papers/books-without-the-wait").status_code, 404)
            self.assertEqual(client.get(path).location, path + "/results")
            results = client.get(path + "/results")
            self.assertEqual(results.status_code, 200)
            self.assertNotIn(b"Retake Test", results.data)
            self.assertIn(b"Retake Test", before[0])
            self.assertEqual(client.get(path + "/review").data, before[1])
            # Nobody else can use the open results.
            self.assertEqual(create_app(local=True).test_client().get(path + "/review").status_code, 404)

    def test_withdrawn_unfinished_attempts_are_blocked(self):
        client = create_app(local=True).test_client()
        path, token = start(client, "books-without-the-wait", timed=False)
        with patch.dict(PUBLICATION, {"books-without-the-wait": "draft"}):
            for page in ("", "/results", "/review", "/status"):
                self.assertEqual(client.get(path + page).status_code, 404)
            self.assertEqual(client.post(path + "/responses", data={"question": "rank", "action": "save",
                                                                   "grade_csrf_token": token}).status_code, 404)
            self.assertEqual(client.post(path + "/drafts", data={"grade_csrf_token": token,
                                          "draft": '{"action":"save"}'}).status_code, 404)


class ExpansionTests(unittest.TestCase):
    def test_both_performance_tasks_complete_exam_lifecycles(self):
        client = create_app(local=True).test_client()
        for key, (_, _, _, _, auto, manual) in COUNTS.items():
            with self.subTest(paper=key):
                paper = PAPERS[key]
                path, csrf = start(client, key)
                self.assertIn(b'data-remaining="5400"', client.get(path).data)
                seen = set()
                questions = paper["questions"]
                for index, item in enumerate(questions):
                    qid = item["id"]
                    page = client.get(path + f"?question={qid}&review=1")
                    self.assertEqual(page.status_code, 200)
                    html = page.get_data(as_text=True)
                    self.assertNotIn('value="review"', html)
                    self.assertNotIn(item["solution"], html)
                    if paper["subject"] in {"literacy", "language-arts"}:
                        self.assertIn("Reference materials", html)
                    payload = {"question": qid, "grade_csrf_token": csrf,
                               "action": "submit" if index == len(questions) - 1 else f'goto:{questions[index+1]["id"]}'}
                    for field in item["fields"]:
                        name = f'{qid}.{field["id"]}'
                        self.assertIn(f'name="{name}"', html)
                        if field["kind"] == "written":
                            payload[name] = "Written response for review."
                        else:
                            payload[name] = str(EXPECTED[key][name])
                            seen.add(name)
                    response = client.post(path + "/responses", data=payload)
                    self.assertEqual(response.status_code, 303)
                self.assertEqual(seen, set(EXPECTED[key]))
                result = client.get(response.location)
                self.assertIn(f"{auto} / {auto}".encode(), result.data)
                self.assertIn(f"<dd>{manual}</dd>".encode(), result.data)
                self.assertIn(b"Provisional results", result.data)
                self.assertIn(b"Worked solution", client.get(response.location.replace("/results", "/review")).data)

    def test_published_artwork_loads(self):
        client = create_app(local=True).test_client()
        with client.get("/practice/papers/reading-garden-station/art/reading-panel.svg") as artwork:
            self.assertEqual(artwork.status_code, 200)
            self.assertEqual(artwork.mimetype, "image/svg+xml")
