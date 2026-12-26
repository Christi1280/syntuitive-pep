"""Who may reach, change or release work. Each check guards a rule that could be removed unnoticed before."""
import json
import unittest
from time import time

from app.assessment.scoring import mark_question
from app.data.activities import DECKS
from app.platform.commands import sample
from app.platform.models import (Account, Assignment, Definition, Enrollment, Membership, School, Sitting, Ticket, db)
from tests.isolated import PASSWORD, IsolatedCase

PAPER = "/practice/papers/reading-garden-station"


class Access(IsolatedCase):
    def attempt(self, path):
        return Sitting.query.filter_by(token=path.split("/")[-1])

    def grade_token(self, client):
        client.get("/practice", follow_redirects=True)
        with client.session_transaction() as session:
            return session["grade_csrf_token"]

    def practice(self, client):
        token = self.grade_token(client)
        return client.post(PAPER + "/start", data=dict(grade_csrf_token=token)).location, token

    # Attempts

    def test_attempts_belong_to_one_person(self):
        guest = self.client()
        for owner, others in [(self.client("river"), [self.client("skye"), self.client("taylor"), guest]),
                              (self.client(), [guest, self.client("skye")])]:
            path, token = self.practice(owner)
            for finished in (False, True):
                for other in others:
                    # Each visitor holds a valid token of their own, so only ownership can stop them.
                    own = self.grade_token(other)
                    for page in ("", "/results", "/review"):
                        self.assertEqual(other.get(path + page).status_code, 404, (finished, page))
                    for page, data in [("/responses", dict(question="counts", action="submit", generation=1)),
                                       ("/drafts", dict(draft='{"action": "submit"}'))]:
                        self.assertEqual(other.post(path + page, data=dict(data, grade_csrf_token=own)).status_code, 404)
                with self.app.app_context():
                    self.assertEqual(self.attempt(path).one().completed is not None, finished)
                if not finished:
                    owner.get(path)
                    self.assertEqual(owner.post(path + "/responses", data=dict(
                        grade_csrf_token=token, question="counts", action="submit", generation=1)).status_code, 303)

    def test_guest_attempts_end_after_a_day(self):
        client = self.client()
        path, _ = self.practice(client)
        self.assertEqual(client.get(path).status_code, 200)
        self.change(lambda: self.attempt(path), started=time() - 86401)
        self.assertEqual(client.get(path).status_code, 404)

    def test_stale_forms_cannot_change_answers(self):
        client = self.client("river")
        path, token = self.practice(client)
        for _ in range(2):
            client.get(path)
        form = {"grade_csrf_token": token, "question": "counts", "action": "save", "counts.almond": "24"}
        for generation in (dict(generation=1), {}):
            self.assertEqual(client.post(path + "/responses", data={**form, **generation}).status_code, 409)
        with self.app.app_context():
            self.assertEqual(self.attempt(path).one().answers, [])

    def test_withdrawn_papers_close_open_attempts(self):
        client = self.client("river")
        path, _ = self.practice(client)
        self.post(self.client("platform"), "/admin", action="content", slug="reading-garden-station")
        self.assertEqual(client.get(path).status_code, 404)

    def test_history_keeps_the_edition_that_was_taken(self):
        with self.app.app_context():
            row = next(s for s in Sitting.query.filter_by(assignment_id=self.link) if not s.result["stats"]["pending"])
            token, definition = row.token, row.edition.definition_id
        revised = sample()
        revised["questions"][0].update(prompt="Revised prompt", answer="7")
        self.post(self.client("taylor"), f"/builder/{definition}", action="publish", room=1, data=json.dumps(revised))
        page = self.client("river").get(f"/practice/attempts/{token}/review").data
        self.assertNotIn(b"Revised prompt", page)
        self.assertIn(b"How many square metres", page)

    def test_card_sets_cannot_start_as_tests(self):
        with self.app.app_context():
            cards = Assignment.query.filter(Assignment.title.like("%Measuring Area")).one().id
        self.post(self.client("river"), f"/resources/{cards}/start", 404)

    def test_study_rejects_an_old_version(self):
        client, deck = self.client("skye"), DECKS["g5-mathematics-area"]
        state = dict(version="old", order=[c["id"] for c in deck["cards"]], index=0, done=False, practice=False, ratings={})
        response = client.post("/study/" + deck["id"], json=dict(state=state), headers={"X-CSRFToken": self.token(client)})
        self.assertEqual(response.status_code, 400)

    def test_partial_credit(self):
        field = dict(id="a", label="", kind="multiple", answer=["1", "2", "3"])
        for chosen, maximum, marks in [("123", 3, 3), ("12", 3, 2), ("1234", 3, 2), ("14", 3, 0), ("45", 3, 0),
                                       ("1", 3, 1), ("1234", 2, 1), ("12", 1, 0)]:
            question = dict(id="q", fields=[dict(field, marks=maximum)])
            self.assertEqual(mark_question(question, {"q.a": list(chosen)})[0]["marks"], marks, (chosen, maximum))

    # Classrooms and marking

    def test_school_status_and_membership_open_and_close_classrooms(self):
        student, teacher = self.client("river"), self.client("taylor")

        def reachable(expected):
            for client in (student, teacher):
                self.assertEqual(client.get("/classrooms/1").status_code, 200 if expected else 404)
            self.post(student, f"/resources/{self.link}/start", 302 if expected else 404)

        def membership():
            return Membership.query.filter_by(user_id=self.person("taylor").id)
        reachable(True)
        for status in ("removed", "accepted", "active"):
            self.change(membership, status=status)
            reachable(status == "active")
        self.change(lambda: School.query.filter_by(id=1), active=False)
        reachable(False)
        self.change(lambda: School.query.filter_by(id=1), active=True)
        self.interrupt(teacher, "/classrooms/1", action="archive")
        self.assertEqual(student.get("/classrooms/1").status_code, 404)
        self.post(teacher, "/classrooms/1", 409, action="rotate")

    def test_enrollment_changes_stay_in_their_classroom(self):
        teacher = self.client("taylor")
        with self.app.app_context():
            mine = Enrollment.query.filter_by(room_id=1, student_id=self.person("river").id).one().id
            theirs = Enrollment.query.filter_by(room_id=3).first().id
        self.post(teacher, "/classrooms/1", 404, action="remove", member=theirs)
        self.post(teacher, "/classrooms/1", action="remove", member=mine)
        # A removed student has to ask again.
        self.post(teacher, "/classrooms/1", 409, action="approve", member=mine)
        with self.app.app_context():
            self.assertEqual([db.session.get(Enrollment, i).status for i in (mine, theirs)], ["removed", "active"])

    def test_teachers_reach_only_their_own_independent_classrooms(self):
        self.post(self.client("coach"), "/classrooms", title="Independent", grade=5)
        with self.app.app_context():
            room = db.session.execute(db.text("SELECT max(id) FROM room")).scalar()
        # No school is involved, so only ownership can refuse the second teacher.
        self.assertEqual(self.client("coach").get(f"/classrooms/{room}").status_code, 200)
        self.assertEqual(self.client("taylor").get(f"/classrooms/{room}").status_code, 404)
        self.post(self.client("taylor"), f"/classrooms/{room}", 404, action="archive")

    def test_resources_stay_in_their_grade(self):
        with self.app.app_context():
            definition = Definition.query.filter_by(slug="mvp-draft-v1").one().id
        self.post(self.client("taylor"), "/classrooms/2", 400, action="share", document=definition)
        with self.app.app_context():
            self.assertEqual(Assignment.query.filter_by(room_id=2).count(), 0)

    def test_marks_are_released_only_when_final_and_unchanged(self):
        teacher = self.client("taylor")
        with self.app.app_context():
            sid = next(s.id for s in Sitting.query.filter_by(assignment_id=self.link) if s.result["stats"]["pending"])

        def send(action, marks, status=303):
            self.post(teacher, f"/mark/{sid}", status, action=action, comment="", **{"q02.answer": marks})
        send("save", 1)
        send("release", 1, 409)
        send("finalize", 1)
        send("release", 2, 409)
        with self.app.app_context():
            self.assertIsNone(db.session.get(Sitting, sid).marking.released)
        send("release", 1)
        send("release", 1, 409)

    def test_unfinished_attempts_cannot_be_marked(self):
        _, path = self.begin("river")
        with self.app.app_context():
            sid = self.attempt(path).one().id
        self.assertEqual(self.client("taylor").get(f"/mark/{sid}").status_code, 404)

    # Accounts and administration

    def test_sessions_and_links_expire(self):
        client = self.client("river")
        self.assertEqual(client.get("/settings").status_code, 200)
        self.change(lambda: Ticket.query.filter_by(purpose="session"), expires=time() - 1)
        self.assertEqual(client.get("/settings").status_code, 302)
        self.post(client, "/recover", username="river")
        link = "/confirm/" + self.app.extensions["outbox"][-1][1].rpartition("/")[2]
        self.change(lambda: Ticket.query.filter_by(purpose="reset"), expires=time() - 1)
        self.assertEqual(self.client().get(link).status_code, 410)

    def test_disabling_an_account_ends_its_session(self):
        client = self.client("river")
        self.change(lambda: Account.query.filter_by(username="river"), enabled=False)
        self.assertEqual(client.get("/settings").status_code, 302)

    def test_registration_never_creates_staff(self):
        for role in ("platform", "school"):
            self.post(self.client(), "/register", 400, role=role, username="intruder", name="A",
                      email="a@example.org", grade=5, password=PASSWORD)
        with self.app.app_context():
            self.assertIsNone(Account.query.filter_by(username="intruder").first())

    def test_school_membership_needs_both_sides(self):
        principal, coach = self.client("principal"), self.client("coach")
        self.post(principal, "/school", action="invite", username="coach")
        with self.app.app_context():
            member = Membership.query.filter_by(status="invited").one().id
        self.post(principal, "/school", 409, action="approve", member=member)
        self.post(coach, f"/membership/{member}")
        self.post(principal, "/school", action="approve", member=member)
        self.post(principal, "/school", action="remove", member=member)
        self.post(coach, f"/membership/{member}", 404)
        with self.app.app_context():
            self.assertEqual(db.session.get(Membership, member).status, "removed")

    def test_administrative_guards(self):
        principal, platform = self.client("principal"), self.client("platform")
        self.post(principal, "/school", 400, action="provision", name="Alex", grade=4, username="alex4")
        with self.app.app_context():
            self.assertIsNone(Account.query.filter_by(username="alex4").first())
            administrator = self.person("platform").id
        self.post(platform, "/admin", 403, action="toggle", user=administrator)
        self.post(platform, "/admin", 409, action="appoint", username="taylor", school=1)
        with self.app.app_context():
            self.assertTrue(self.person("platform").enabled)
            self.assertEqual(self.person("taylor").role, "teacher")

    def test_join_codes_cannot_be_guessed_quickly(self):
        self.hold_clock()
        client = self.client("independent")
        for _ in range(15):
            self.post(client, "/join", code="wrong")
        self.post(client, "/join", 429, code="wrong")

    def test_maintenance_removes_only_old_guest_work(self):
        client = self.client()
        recent, old = [self.practice(client)[0] for _ in range(2)]
        self.change(lambda: self.attempt(old), started=time() - 90000)
        with self.app.app_context():
            kept = Sitting.query.filter(Sitting.student_id.is_not(None)).count()
        result = self.app.test_cli_runner().invoke(args=["portal", "maintenance"])
        self.assertEqual(result.exit_code, 0, result.output)
        with self.app.app_context():
            self.assertEqual([self.attempt(path).count() for path in (recent, old)], [1, 0])
            self.assertEqual(Sitting.query.filter(Sitting.student_id.is_not(None)).count(), kept)


if __name__ == "__main__":
    unittest.main()
