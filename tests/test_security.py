"""Regression tests for the technical and security audit. See docs/TECHNICAL_SECURITY_AUDIT.md.

Set ACADEMY_TEST_URL to a disposable PostgreSQL database to include the checks that SQLite cannot make:
JSON the server refuses to read, integer ranges, row locks and real concurrency.
"""
import importlib
import json
import os
import re
import smtplib
import sys
import unittest
from collections import Counter
from threading import Barrier, Event, Thread
from time import time
from unittest.mock import patch

from flask import request

from app.assessment.scoring import mark_question, normalize
from app.platform import mail
from app.platform.commands import sample
from app.platform.models import Assignment, Audit, Definition, Mail, Room, Sitting, Throttle, Ticket, db
from tests.isolated import PASSWORD, POSTGRES, IsolatedCase


class Security(IsolatedCase):
    def draft(self, client, path, action, status=200, **values):
        page = client.get(path)
        generation = int(re.search(rb'data-generation="(\d+)"', page.data)[1])
        with client.session_transaction() as session:
            token = session["grade_csrf_token"]

        def send(action, changes):
            payload = dict(action=action, current="q01", changes=changes, generation=generation)
            return client.post(path + "/drafts", data=dict(grade_csrf_token=token, draft=json.dumps(payload)))
        changes = [dict(id=key, revision=1, flagged=False, values={f"{key}.answer": [value]})
                   for key, value in values.items()]
        response = send("save", changes)
        if action == "submit" and response.status_code == 200:
            response = send("submit", [])
        self.assertEqual(response.status_code, status, response.data[:300])
        return response

    # Stored text

    def test_unreadable_characters_cannot_break_shared_pages(self):
        for answer in ("before\x00after", "before\ud800after"):
            with self.subTest(answer=ascii(answer)):
                client, path = self.begin("river")
                self.draft(client, path, "submit", q02=answer)
                with self.app.app_context():
                    row = Sitting.query.filter_by(token=path.split("/")[-1]).one()
                    self.assertEqual(row.answers[0].values_map, {"q02.answer": "beforeafter"})
                for name, page in [("taylor", "/dashboard"), ("taylor", "/dashboard?view=marking"),
                                   ("taylor", "/dashboard?view=analytics"), ("river", "/dashboard"),
                                   ("taylor", "/classrooms/1?tab=performance"), ("river", "/dashboard?view=analytics")]:
                    self.assertEqual(self.client(name).get(page).status_code, 200, (name, page))

    def test_builder_rejects_unreadable_text_anywhere_in_a_draft(self):
        teacher = self.client("taylor")
        with self.app.app_context():
            before = Definition.query.count()
        for change in (dict(unused="\x00"), dict(unused=[{"\ud800": 1}]), dict(unused=float("nan")),
                       dict(description="\ud83d")):
            self.post(teacher, "/builder", 400, action="save", data=json.dumps(dict(sample(), **change)))
        with self.app.app_context():
            self.assertEqual(Definition.query.count(), before)
        self.post(teacher, "/builder", action="save", data=json.dumps(dict(sample(), description="Caf\u00e9 \U0001f600")))

    @unittest.skipUnless(POSTGRES, "PostgreSQL enforces these limits")
    def test_oversized_ids_and_nul_searches_are_not_server_faults(self):
        huge = "9" * 20
        student, teacher, guest = self.client("river"), self.client("taylor"), self.client()
        guest.get("/")
        for client, path in [(teacher, f"/classrooms/{huge}"), (teacher, f"/mark/{huge}"),
                             (teacher, f"/classrooms/1?student={huge}"), (student, "/dashboard?view=history&q=%00"),
                             (student, f"/dashboard?view=history&page={huge}"), (guest, "/practice/attempts/%00")]:
            self.assertEqual(client.get(path).status_code, 404, path)
        with self.app.app_context():
            self.assertEqual(Audit.query.filter(Audit.action.like("Server error%")).count(), 0)

    # Scoring

    def test_accepted_answers_may_end_with_a_full_stop(self):
        field = dict(id="answer", label="Answer", kind="short", marks=1, answer=("It is hot.", "Very warm"))
        question = dict(id="q", fields=[field])
        for answer, marks in [("It is hot.", 1), ("it is  hot", 1), ("Very warm.", 1), ("It is", 0), (".", 0)]:
            self.assertEqual(mark_question(question, {"q.answer": answer})[0]["marks"], marks, answer)
        self.assertIsNone(normalize(field, ["\x00"]))

    # Attempts

    def test_overdue_attempt_is_replaced_by_one_new_attempt(self):
        with self.app.app_context():
            row = Sitting(student_id=self.person("river").id, token="overdue", assignment_id=self.link,
                          edition_id=db.session.get(Assignment, self.link).edition_id,
                          started=time()-900, deadline=time()-10)
            db.session.add(row)
            db.session.commit()
        client = self.client("river")
        first, again = [self.post(client, f"/resources/{self.link}/start", 302).location for _ in range(2)]
        self.assertEqual(first, again)
        with self.app.app_context():
            self.assertTrue(Sitting.query.filter_by(token="overdue").one().expired)

    def together(self, jobs):
        barrier, results = Barrier(len(jobs)), [None] * len(jobs)

        def run(index, job):
            barrier.wait()
            results[index] = job()
        threads = [Thread(target=run, args=pair) for pair in enumerate(jobs)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        return results

    @unittest.skipUnless(POSTGRES, "SQLite has no row locks")
    def test_simultaneous_starts_share_one_attempt(self):
        for attempt in range(6):
            with self.app.app_context():
                uid = self.person("river").id
                Sitting.query.filter_by(student_id=uid, completed=None).update({"completed": time(), "result": None})
                db.session.add(Sitting(student_id=uid, token=f"late{attempt}", assignment_id=self.link,
                                       edition_id=db.session.get(Assignment, self.link).edition_id,
                                       started=time()-900, deadline=time()-10))
                db.session.commit()
            pairs = [(c, self.token(c)) for c in [self.client("river") for _ in range(4)]]
            path = f"/resources/{self.link}/start"
            codes = self.together([lambda c=c, t=t: c.post(path, data=dict(csrf_token=t)).status_code for c, t in pairs])
            with self.app.app_context():
                active = Sitting.query.filter_by(student_id=uid, assignment_id=self.link, completed=None).count()
            self.assertEqual((active, Counter(codes)), (1, Counter({302: 4})))

    @unittest.skipUnless(POSTGRES, "SQLite has no row locks")
    def test_simultaneous_submissions_agree_with_the_saved_answers(self):
        client, path = self.begin("river")
        page = client.get(path)
        generation = int(re.search(rb'data-generation="(\d+)"', page.data)[1])
        with client.session_transaction() as session:
            token = session["grade_csrf_token"]

        def send(action, revision=0, value=""):
            changes = [dict(id="q01", revision=revision, flagged=False, values={"q01.answer": [value]})] if revision else []
            payload = dict(action=action, current="q01", changes=changes, generation=generation)
            return client.post(path + "/drafts", data=dict(grade_csrf_token=token, draft=json.dumps(payload))).status_code
        self.assertEqual(send("save", 1, "6"), 200)
        codes = self.together([lambda: send("submit"), lambda: send("save", 2, "99"),
                               lambda: send("submit"), lambda: send("save", 3, "98")])
        self.assertEqual(set(codes), {200})
        with self.app.app_context():
            row = Sitting.query.filter_by(token=path.split("/")[-1]).one()
            self.assertEqual(row.result["automatic"]["q01"][0]["response"], row.answers[0].values_map["q01.answer"])

    # Accounts

    def test_disabling_a_teacher_closes_their_classrooms(self):
        student, path = self.begin("river")
        with self.app.app_context():
            finished = Sitting.query.filter_by(student_id=self.person("river").id, assignment_id=self.link).filter(
                Sitting.completed.is_not(None)).first().token
            teacher, code = self.person("taylor").id, db.session.get(Room, 1).code
        self.post(self.client("platform"), "/admin", action="toggle", user=teacher)
        self.assertEqual(student.get("/classrooms/1").status_code, 404)
        self.assertEqual(student.get(path).status_code, 404)
        self.post(student, f"/resources/{self.link}/start", 404)
        self.assertNotIn(b"Blue Bay Primary", student.get("/dashboard?view=rooms").data)
        self.assertIn("join=error", self.post(self.client("independent"), "/join", code=code).location)
        # Finished work still belongs to the student.
        self.assertEqual(student.get(f"/practice/attempts/{finished}/results").status_code, 200)
        self.post(self.client("platform"), "/admin", action="toggle", user=teacher)
        self.assertEqual(student.get("/classrooms/1").status_code, 200)

    def test_school_reset_stops_the_old_password(self):
        principal = self.client("principal")
        page = self.post(principal, "/school", 200, action="provision", authority="yes", name="Alex", grade=4, username="alex4")
        name = re.search(rb"Set password for (alex4-\d{4})<", page.data)[1].decode()
        link = re.search(rb"/confirm/[\w-]+", page.data)[0].decode()
        self.post(self.client(), link, password=PASSWORD)
        self.post(self.client(), "/login", username=name, password=PASSWORD)
        with self.app.app_context():
            student = self.person(name).id
        self.post(self.client("director"), "/school", 404, action="recover", student=student)
        self.post(self.client(), "/login", username=name, password=PASSWORD)
        self.post(principal, "/school", 200, action="recover", student=student)
        self.post(self.client(), "/login", 401, username=name, password=PASSWORD)

    def test_disabling_an_account_cancels_its_links(self):
        self.post(self.client(), "/recover", username="kai4")
        link = "/confirm/" + self.app.extensions["outbox"][-1][1].rpartition("/")[2]
        with self.app.app_context():
            uid = self.person("kai4").id
        for _ in range(2):
            self.post(self.client("platform"), "/admin", action="toggle", user=uid)
        self.assertEqual(self.client().get(link).status_code, 404)

    def test_guessing_one_username_is_limited_across_addresses(self):
        self.hold_clock()
        client = self.client()
        with patch("app.platform.auth.check_password_hash", return_value=False):
            for n in range(100):
                self.post(client, "/login", 401, address=f"203.0.113.{n}", username="river", password="wrong")
            self.post(client, "/login", 429, address="203.0.113.200", username="river", password="wrong")
            self.post(client, "/login", 401, address="203.0.113.200", username="skye", password="wrong")

    def test_a_school_sharing_one_address_can_log_in(self):
        with patch("app.platform.core.time", return_value=1_800_000_000):
            with self.app.test_request_context("/login", method="POST", environ_base={"REMOTE_ADDR": "203.0.113.9"}):
                from app.platform.core import limit
                for _ in range(400):
                    limit("portal.login", 600)
            self.post(self.client(), "/login", address="203.0.113.9", username="river", password=PASSWORD)

    def test_guest_attempts_are_bounded_per_address(self):
        self.hold_clock()
        guest = self.client()
        guest.get("/")
        with guest.session_transaction() as session:
            data = dict(grade_csrf_token=session["grade_csrf_token"])
        start = "/practice/papers/reading-garden-station/start"
        self.assertEqual(guest.post(start, data=data).status_code, 303)
        with self.app.app_context():
            Throttle.query.update({"count": 300})
            db.session.commit()
            before = Sitting.query.count()
        self.assertEqual(guest.post(start, data=data).status_code, 429)
        with self.app.app_context():
            self.assertEqual(Sitting.query.count(), before)

    def test_mail_does_not_reveal_accounts_or_fail_the_request(self):
        self.app.config.update(TESTING=False, DEVELOPMENT=False)
        release, tried = Event(), []

        def unavailable(*args, **kwargs):
            release.wait(10)
            tried.append(args)
            raise smtplib.SMTPServerDisconnected
        environment = dict(SMTP_HOST="mail.invalid", SMTP_USER="x", SMTP_PASSWORD="x", MAIL_FROM="a@example.invalid")
        fields = dict(role="teacher", email="a@example.org", password=PASSWORD, name="A")
        with patch.dict(os.environ, environment), patch("app.platform.mail.smtplib.SMTP_SSL", unavailable):
            # Every request is answered while the mail server is still holding the connection open.
            answers = [self.post(self.client(), "/recover", username=name) for name in ("river", "nobody")]
            answers += [self.post(self.client(), "/register", username=name, **fields) for name in ("river", "newcomer")]
            self.assertEqual(tried, [])
            self.assertEqual(len({(r.status_code, r.location, r.data) for r in answers}), 1)
            release.set()
            mail.mailer.submit(int).result(10)
        self.assertEqual(len(tried), 2)
        with self.app.app_context():
            # Both messages wait for another try, and the record of the fault names nobody.
            self.assertEqual([(m.status, m.attempts, m.error) for m in Mail.query], [("pending", 1, "SMTPServerDisconnected")]*2)
        with self.app.app_context():
            # The account survives a mail outage, and recovery sends a new link later.
            self.assertFalse(self.person("newcomer").verified)
            self.assertEqual(Ticket.query.filter_by(user_id=self.person("newcomer").id, purpose="verify").count(), 1)

    def test_administrators_do_not_see_marks(self):
        teacher = self.client("taylor")
        with self.app.app_context():
            sid = next(s.id for s in Sitting.query.filter_by(assignment_id=self.link) if s.result["stats"]["pending"])
        for action in ("save", "finalize", "release"):
            self.post(teacher, f"/mark/{sid}", action=action, comment="Private note", **{"q02.answer": 1})
        with self.app.app_context():
            self.assertEqual(Audit.query.filter(Audit.action.like("%q02.answer%")).count(), 0)
            # Earlier versions stored the marks. Those rows are covered until they are scrubbed.
            Audit.query.filter(Audit.action == f"Released {sid}").one().action = f"Released {sid} {{'q02.answer': 1}}"
            db.session.commit()
        for page in ("/admin", "/admin?view=audit"):
            shown = self.client("platform").get(page).data
            self.assertIn(b"Released %d<" % sid, shown)
            self.assertNotIn(b"q02.answer", shown)


class Production(unittest.TestCase):
    """The entry point real visitors use. No database is needed: it only has to fail safely."""

    def site(self, **changes):
        environment = dict(FLASK_SECRET_KEY="k"*40, PUBLIC_URL="https://academy.example.org", SMTP_HOST="mail.invalid",
                           DATABASE_URL="postgresql+psycopg://nobody@127.0.0.1:1/none?connect_timeout=2",
                           SMTP_USER="x", SMTP_PASSWORD="x", MAIL_FROM="a@example.org", RENDER_EXTERNAL_HOSTNAME="")
        self.addCleanup(sys.modules.pop, "wsgi", None)
        with patch.dict(os.environ, {**environment, **changes}):
            return importlib.import_module("wsgi").app

    def test_health_checks_may_use_the_hosts_own_names(self):
        """Render checks /health under any verified domain, or under its own address."""
        app = self.site(RENDER_EXTERNAL_HOSTNAME="academy.onrender.com")
        app.view_functions["health"] = lambda: {"host": request.host}
        client = app.test_client()
        for host in ("academy.example.org", "www.academy.example.org", "academy.onrender.com", "www.academy.example.org:10000"):
            with self.subTest(host=host):
                page = client.get("/health", base_url="https://" + host)
                # The site itself only ever sees its own name.
                self.assertEqual((page.status_code, page.json), (200, {"host": "academy.example.org"}))
        for host in ("attacker.example", "www.academy.example.org.attacker.example", "x.academy.example.org", "10.0.0.1"):
            with self.subTest(host=host):
                self.assertEqual(client.get("/health", base_url="https://" + host).status_code, 400)
        for host in ("www.academy.example.org", "academy.onrender.com"):
            for path in ("/", "/login", "/health/", "/healthy", "/static/css/styles.css"):
                with self.subTest(host=host, path=path):
                    self.assertEqual(client.get(path, base_url="https://" + host).status_code, 400)
            self.assertEqual(client.post("/health", base_url="https://" + host).status_code, 400)

    def test_other_hosts_are_refused_without_a_fault(self):
        app = self.site()
        client = app.test_client()
        browser = {"Accept": "text/html,application/xhtml+xml"}
        for host in ("attacker.example", "www.academy.example.org", "academy.onrender.com"):
            with self.subTest(host=host), self.assertNoLogs(app.logger, "ERROR"):
                # A forwarded name must not stand in for the real one.
                page = client.get("/", base_url="https://" + host, headers={**browser, "X-Forwarded-Host": "academy.example.org"})
                self.assertEqual(page.status_code, 400)
                self.assertNotIn(host, page.text)
                self.assertNotIn("Set-Cookie", page.headers)
        page = client.get("/", base_url="https://academy.example.org", headers={**browser, "X-Forwarded-Host": "attacker.example"})
        self.assertEqual(page.status_code, 200)
        self.assertNotIn("attacker.example", page.text)

    def test_configuration_headers_and_faults(self):
        for key, value in [("PUBLIC_URL", "http://academy.example.org"), ("FLASK_SECRET_KEY", "short"),
                           ("DATABASE_URL", "sqlite://"), ("SMTP_HOST", "")]:
            with self.assertRaises(RuntimeError):
                self.site(**{key: value})
        app = self.site()
        self.assertFalse(app.debug or app.testing or app.config["DEVELOPMENT"])
        origin = "https://academy.example.org"
        client = app.test_client()
        page = client.get("/", base_url=origin)
        self.assertEqual(page.status_code, 200)
        self.assertIn("max-age=", page.headers["Strict-Transport-Security"])
        cookie = page.headers["Set-Cookie"]
        for flag in ("Secure", "HttpOnly", "SameSite=Lax"):
            self.assertIn(flag, cookie)
        self.assertEqual(client.get("/", base_url="https://attacker.example").status_code, 400)

        def fail():
            raise ValueError("River answered 42")
        app.view_functions["main.index"] = fail
        with self.assertLogs(app.logger, "ERROR") as logs:
            page = client.get("/", base_url=origin, headers={"Accept": "text/html"})
        self.assertEqual(page.status_code, 500)
        self.assertIn(b"Something went wrong on our side", page.data)
        fault = "".join(logs.output)
        self.assertIn("ValueError", fault)
        self.assertRegex(fault, r"test_security\.py:\d+ fail")
        self.assertNotIn("River", fault + page.text)


if __name__ == "__main__":
    unittest.main()
