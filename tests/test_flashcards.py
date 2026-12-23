import json
import unittest
from copy import deepcopy
from pathlib import Path

from app import create_app
from app.assessment.catalog import PAPERS
from app.data.activities import DECKS, FLASHCARDS, SUBJECT_PAIRS, catalogue
from app.data.nsc import TOPICS


class FlashcardTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app(local=True).test_client()
        self.sample = json.loads(Path("app/data/cards/g4_lit.json").read_text(encoding="utf-8"))

    def test_public_library(self):
        self.client.get("/")
        with self.client.session_transaction() as session:
            token = session["grade_csrf_token"]
        for grade, subjects in SUBJECT_PAIRS.items():
            response = self.client.post("/grade", data=dict(grade=grade, return_to="/flashcards",
                                        grade_csrf_token=token), follow_redirects=True)
            self.assertEqual(response.data.count(b"Study Flashcards for"), 12)
            for subject in subjects:
                listing = self.client.get("/flashcards?subject=" + subject).text
                self.assertEqual(listing.count("Study Flashcards for"), 6)
                decks = FLASHCARDS[grade][subject]
                self.assertEqual(sum(len(deck["cards"]) for deck in decks), 60)
                for deck in decks:
                    self.assertIn(f'{len(deck["cards"])} flashcards', listing)
                    self.assertIn('/flashcards/' + deck["id"], listing)
                    page = self.client.get('/flashcards/' + deck["id"])
                    self.assertEqual(page.status_code, 200)
                    self.assertNotIn('correctAnswerIndex', page.text)
                    self.assertNotIn(deck["cards"][0]["id"], listing)
                    self.assertIn(deck["cards"][0]["id"], page.text)
                    self.assertNotIn(decks[decks.index(deck)-1]["cards"][0]["id"], page.text)

    def test_sources_and_confidentiality(self):
        prompts = {q["prompt"].casefold() for paper in PAPERS.values() for q in paper["questions"]}
        solutions = {q["solution"] for paper in PAPERS.values() for q in paper["questions"]}
        for deck in DECKS.values():
            for card in deck["cards"]:
                self.assertTrue(TOPICS[card["topic"]]["verified"])
                self.assertNotIn(card["question"].casefold(), prompts)
                self.assertNotIn(card.get("explanation"), solutions)
                source = card["source"]
                if "/" in source:
                    paper, question = source.split("/")
                    self.assertIn(question, {q["id"] for q in PAPERS[paper]["questions"]})
                    self.assertEqual((PAPERS[paper]["grade"], PAPERS[paper]["subject"]),
                                     (card["grade"], card["subject"]))
                elif source.startswith("G"):
                    self.assertRegex(source, rf'^G{card["grade"]}_(LIT|NUM|LA|MATH)_0([0-8]\d|90)$')
                else:
                    self.assertEqual(source, card["reference"])

    def test_validation(self):
        doc = self.sample
        deck = doc["sets"][0]
        first, second = deck["cards"][:2]
        for record, key, value in [
                (doc, "grade", 7), (doc, "subject", "science"), (deck, "status", "live"),
                (deck, "id", doc["sets"][1]["id"]), (deck, "cards", []),
                (first, "id", second["id"]), (first, "source", ""), (first, "review", "unknown"),
                (first, "question", second["question"].upper() + "!!"), (first, "answer", ""),
                (first, "topic", "6.i.scan"), (first, "topic", "4.n.place"),
                (first, "topic", "missing"), (first, "status", "visible")]:
            with self.subTest(key=key, value=value):
                original = record[key]
                record[key] = value
                with self.assertRaises(ValueError):
                    catalogue([doc])
                record[key] = original

    def test_publication_and_version(self):
        doc = deepcopy(self.sample)
        deck = doc["sets"][0]
        cards = deck["cards"]
        cards[0]["review"] = "pending"
        cards[1]["status"] = "draft"
        cards[2]["topic"] = "4.h.plural"
        releases = catalogue([doc])[1][deck["id"]]
        self.assertEqual(len(releases["cards"]), len(cards)-3)
        self.assertNotEqual(releases["version"], DECKS[deck["id"]]["version"])
        deck["status"] = "draft"
        self.assertNotIn(deck["id"], catalogue([doc])[1])
        for slug in ("invalid", deck["id"]):
            self.assertEqual(self.client.get("/flashcards/" + slug).status_code, 404)
