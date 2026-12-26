"""Sharing, withdrawal, schools, large lists, login limits, links, idle sessions, study rounds, drafts and email."""
import json
import re
import smtplib
import unittest
from threading import Barrier, Thread
from time import time
from unittest.mock import patch
from urllib.parse import urlsplit

from app.assessment.catalog import PAPERS
from app.assessment.scoring import mark_question
from app.data.activities import DECKS
from app.platform import auth, mail
from app.platform.commands import sample
from app.platform.dashboards import school_insights
from app.platform.models import (Account, Assignment, Audit, Definition, Edition, Enrollment, Event, Mail, Membership, Rating, Room, School,
                                 Sitting, Study, Ticket, db)
from tests.isolated import HASH, PASSWORD, POSTGRES, IsolatedCase


def together(*jobs):
    """Run jobs at the same moment and return what each one gave back."""
    barrier, results = Barrier(len(jobs)), [None] * len(jobs)

    def run(i, job):
        barrier.wait()
        results[i] = job()
    threads = [Thread(target=run, args=pair) for pair in enumerate(jobs)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)
    return results


class Interruptions(IsolatedCase):
    """M12: nobody's unfinished work closes without the teacher being told."""

    def begin_test(self, name="river"):
        client = self.client(name)
        return client, self.post(client, f"/resources/{self.link}/start", 302).location

    def test_the_question_counts_work_and_cancelling_changes_nothing(self):
        client, path = self.begin_test()
        teacher = self.client("taylor")
        page = self.post(teacher, "/classrooms/1", 409, action="unshare", link=self.link).data.decode()
        self.assertRegex(page, r"<strong>1 student</strong> has unfinished work: 1 test")
        self.assertIn("Completed work, marks and feedback stay in history", page)
        with self.app.app_context():
            self.assertTrue(db.session.get(Assignment, self.link).published)
        self.assertEqual(client.get(path).status_code, 200)
        self.interrupt(teacher, "/classrooms/1", action="unshare", link=self.link)
        self.assertEqual(client.get(path).status_code, 404)
        with self.app.app_context():
            self.assertGreater(Sitting.query.filter(Sitting.assignment_id == self.link, Sitting.completed.is_not(None)).count(), 4)

    def test_work_that_starts_after_the_question_asks_again(self):
        self.change(lambda: Enrollment.query.filter_by(room_id=3), room_id=1)
        self.begin_test()
        teacher = self.client("taylor")
        page = self.post(teacher, "/classrooms/1", 409, action="unshare", link=self.link).data.decode()
        agreed = re.search(r'name="confirmed" value="([^"]+)"', page)[1]
        self.begin_test("skye")
        page = self.post(teacher, "/classrooms/1", 409, action="unshare", link=self.link, confirmed=agreed).data.decode()
        self.assertIn("More students started", page)
        self.assertRegex(page, r"<strong>2 students</strong> have unfinished work: 2 tests")
        # Work that finished in the meantime needs no new answer.
        self.change(lambda: Sitting.query.filter_by(completed=None), completed=time())
        self.post(teacher, "/classrooms/1", action="unshare", link=self.link, confirmed=agreed)

    def test_the_editor_gets_the_question_as_data(self):
        self.begin_test()
        teacher = self.client("taylor")
        with self.app.app_context():
            did = Assignment.query.filter_by(id=self.link).one().edition_id
            did = Definition.query.filter_by(slug="mvp-area-v1").one().id
        revised = json.dumps(dict(sample(), title="Revised"))
        send = lambda **extra: teacher.post(f"/builder/{did}", headers={"X-Editor": "save"}, data=dict(
            csrf_token=self.token(teacher), action="publish", room=1, data=revised, **extra))
        reply = send()
        self.assertEqual((reply.status_code, reply.json["confirm"]["students"], reply.json["confirm"]["tests"]), (409, 1, 1))
        self.assertEqual(send(confirmed=reply.json["confirm"]["confirmed"]).status_code, 200)

    def test_sharing_the_same_version_interrupts_nobody(self):
        client, path = self.begin_test()
        teacher = self.client("taylor")
        with self.app.app_context():
            doc = Definition.query.filter_by(slug="mvp-area-v1").one()
            did, data = doc.id, json.dumps(doc.draft)
        self.post(teacher, f"/builder/{did}", action="publish", room=1, data=data)
        self.assertEqual(client.get(path).status_code, 200)

    def test_an_unfinished_round_counts(self):
        with self.app.app_context():
            aid = Assignment.query.filter(Assignment.title.like("%Measuring Area")).one().id
            row = Study.query.filter_by(assignment_id=aid).order_by(Study.id.desc()).first()
            row.completed = None
            db.session.commit()
        page = self.post(self.client("taylor"), "/classrooms/1", 409, action="unshare", link=aid).data
        self.assertIn(b"1 flashcard round", page)

    @unittest.skipUnless(POSTGRES, "Needs real row locks")
    def test_starting_at_the_same_moment_is_never_missed(self):
        teacher, student = self.client("taylor"), self.client("river")
        own, theirs = self.token(teacher), self.token(student)
        closed, opened = together(
            lambda: teacher.post("/classrooms/1", data=dict(csrf_token=own, action="unshare", link=self.link)).status_code,
            lambda: student.post(f"/resources/{self.link}/start", data=dict(csrf_token=theirs)).status_code)
        # Either the student was first and the teacher is asked, or the link had already closed.
        self.assertIn((closed, opened), [(409, 302), (303, 404)])


class WithdrawnPapers(IsolatedCase):
    """M13: withdrawing an official paper closes it to new work and keeps what was finished."""

    def test_finished_work_stays_open_to_its_owner(self):
        paper = "reading-garden-station"
        client = self.client("river")
        start = client.get(f"/practice/papers/{paper}")
        token = re.search(rb'name="grade_csrf_token" value="([^"]+)"', start.data)[1].decode()
        begin = lambda: client.post(f"/practice/papers/{paper}/start", data=dict(grade_csrf_token=token))
        finished, unfinished = begin().location, begin().location
        client.get(finished)
        client.post(finished + "/responses", data=dict(grade_csrf_token=token, action="submit", generation=1,
                                                       question=PAPERS[paper]["questions"][0]["id"]))
        self.assertEqual(client.get(finished + "/results").status_code, 200)
        art = re.search(rb'/practice/papers/[^"]+/art/[\w.-]+', client.get(finished + "/review").data)[0].decode()
        self.post(self.client("platform"), "/admin?view=resources", action="content", slug=paper)
        for page in ("/results", "/review"):
            self.assertEqual(client.get(finished + page).status_code, 200)
        self.assertEqual(client.get(unfinished).status_code, 404)
        self.assertEqual(begin().status_code, 404)
        self.assertEqual(client.get(art).status_code, 200)
        self.assertIn((finished + "/review").encode(), client.get("/dashboard?view=history").data)
        for other in (self.client("skye"), self.client()):
            self.assertEqual(other.get(art).status_code, 404)
            self.assertEqual(other.get(finished + "/review").status_code, 404)
        self.assertIn(b"Students keep their finished attempts", self.client("platform").get("/admin?view=resources").data)


class SchoolStatistics(unittest.TestCase):
    """M14: no published figure describes fewer than five students, directly or by subtraction."""

    def row(self, uid, **topics):
        """`topics` maps "strand/topic" to (earned, marked)."""
        from types import SimpleNamespace
        strands = {}
        for key, (earned, marked) in topics.items():
            strand, topic = key.split("__")
            strands.setdefault(strand, []).append(dict(name=topic, earned=earned, marked=marked))
        total = lambda parts: dict(earned=sum(p["earned"] for p in parts), marked=sum(p["marked"] for p in parts))
        rows = [dict(name=name, topics=parts, **total(parts)) for name, parts in strands.items()]
        return SimpleNamespace(student_id=uid, edition=SimpleNamespace(snapshot=dict(subject="mathematics")), result=dict(
            stats=total(rows), strands=rows, unclassified=dict(count=0, earned=0, marked=0)))

    def rates(self, parts):
        return {p["name"]: p["rate"] for p in parts}

    def test_small_groups_are_hidden(self):
        four = [self.row(i, Number__Fractions=(1, 2)) for i in range(4)]
        # One student with many attempts is still one student.
        self.assertEqual(self.rates(school_insights(four * 5)), {"mathematics": None})
        self.assertEqual(school_insights(four)[0]["parts"], [])
        five = school_insights(four + [self.row(4, Number__Fractions=(2, 2))])
        self.assertEqual(self.rates(five), {"mathematics": 60})

    def test_a_hidden_part_cannot_be_worked_out_from_the_rest(self):
        rows = [self.row(i, Number__Fractions=(1, 2), Shape__Angles=(1, 1)) for i in range(8)]
        rows += [self.row(0, Data__Graphs=(0, 1)), self.row(1, Data__Graphs=(1, 1))]
        subject = school_insights(rows)[0]
        shown = self.rates(subject["parts"])
        self.assertIsNone(shown["Data"])
        # Data alone could be found by subtraction, so another strand is hidden with it.
        self.assertEqual(sum(rate is None for rate in shown.values()), 2)
        self.assertIsNotNone(subject["rate"])

    def test_every_published_combination_covers_enough_students(self):
        import random
        source = random.Random(4)
        for _ in range(150):
            rows = [self.row(uid, **{f"S{s}__T{t}": (source.randint(0, 3), 3) for s in range(3) for t in range(3) if source.random() < .3})
                    for uid in range(source.randint(1, 12))]
            who = {}
            for r in rows:
                for strand in r.result["strands"]:
                    who.setdefault(strand["name"], set()).add(r.student_id)
                    for topic in strand["topics"]:
                        who.setdefault((strand["name"], topic["name"]), set()).add(r.student_id)
            for subject in school_insights(rows):
                def check(parts, key):
                    hidden = [who[key(p)] for p in parts if p["rate"] is None]
                    self.assertTrue(all(len(who[key(p)]) >= 5 for p in parts if p["rate"] is not None))
                    if hidden and len(hidden) < len(parts):
                        self.assertGreaterEqual(len(set().union(*hidden)), 5)
                check(subject["parts"], lambda p: p["name"])
                for strand in subject["parts"]:
                    check(strand["parts"], lambda p: (strand["name"], p["name"]))


class Schools(IsolatedCase):
    """M14 to M16 and L14 through the pages."""

    def test_school_page_hides_one_students_results(self):
        page = self.client("principal").get("/school?subject=mathematics&days=7&student=6").data.decode()
        self.assertIn("Not enough students to show yet", page)
        self.assertNotRegex(page, r"<strong>\d+%</strong>")
        for word in ("Performing well", "Making progress", "Needs support", "Insufficient data"):
            self.assertNotIn(word, page)
            self.assertNotIn(word, self.client("platform").get("/admin").data.decode())
            self.assertNotIn(word, self.client("river").get("/dashboard?view=analytics").data.decode())

    def test_school_page_shows_a_large_enough_group(self):
        with self.app.app_context():
            row = Sitting.query.filter(Sitting.assignment_id == self.link, Sitting.completed.is_not(None)).first()
            for i in range(5):
                user = Account(username=f"extra{i}", name="E", password=HASH, role="student", grade=5, verified=True)
                db.session.add(user)
                db.session.flush()
                db.session.add(Sitting(student_id=user.id, token=f"t{i}", edition_id=row.edition_id, assignment_id=self.link,
                                       completed=time()-90000, result=row.result))
            db.session.commit()
        head = self.client("principal")
        rate = lambda: re.search(r"<strong>(\d+%)</strong>", head.get("/school").data.decode())[1]
        first = rate()
        # Releasing one student's marks does not move the figures until the next day.
        with self.app.app_context():
            for row in Sitting.query.filter(Sitting.token.like("t_")):
                row.result = dict(row.result, stats=dict(row.result["stats"], earned=0))
            db.session.commit()
        self.assertEqual(rate(), first)
        with patch("app.platform.dashboards.time", lambda: time() + 86400):
            self.assertNotEqual(rate(), first)

    def test_suspension_closes_the_school_and_can_be_undone(self):
        admin, student, teacher, head = [self.client(n) for n in ("platform", "river", "taylor", "principal")]
        with self.app.app_context():
            token = next(s.token for s in Sitting.query.filter_by(assignment_id=self.link) if not s.result["stats"]["pending"])
            sid = next(s.id for s in Sitting.query.filter_by(assignment_id=self.link) if s.result["stats"]["pending"])
            tables = (Account, School, Membership, Room, Enrollment, Assignment, Sitting, Study)
            counts = [t.query.count() for t in tables]
        for name in ("principal", "taylor", "river"):
            self.post(self.client(name), "/admin", 403, action="suspend", school=1)
        self.post(admin, "/admin?view=schools", action="suspend", school=1)
        self.post(admin, "/admin?view=schools", 409, action="suspend", school=1)
        page = student.get("/classrooms/1")
        self.assertEqual(page.status_code, 403)
        self.assertIn(b"paused on Syntech Academy", page.data)
        self.assertIn(b"Blue Bay Primary is paused", student.get("/dashboard?view=rooms").data)
        self.assertIn(b"Blue Bay Primary is paused", teacher.get("/dashboard?view=rooms").data)
        self.assertIn(b"Blue Bay Primary is paused", head.get("/school").data)
        # People outside the school learn nothing.
        for name in ("skye", "coach"):
            self.assertEqual(self.client(name).get("/classrooms/1").status_code, 404)
        self.post(student, f"/resources/{self.link}/start", 403)
        self.post(teacher, "/classrooms/1", 403, action="rotate")
        self.assertEqual(teacher.get(f"/mark/{sid}").status_code, 403)
        self.post(teacher, "/classrooms", 403, title="New", grade=5, school=1)
        self.post(head, "/school", 409, action="invite", username="coach")
        with self.app.app_context():
            coach = self.person("coach").id
            db.session.add(Membership(user_id=coach, school_id=1, status="invited"))
            db.session.commit()
            mid = Membership.query.filter_by(user_id=coach).one().id
        self.post(self.client("coach"), f"/membership/{mid}", 404)
        # Finished work, private practice and other schools carry on.
        self.assertEqual(student.get(f"/practice/attempts/{token}/results").status_code, 200)
        self.assertEqual(student.get("/dashboard").status_code, 200)
        self.assertEqual(self.client("skye").get("/classrooms/3").status_code, 200)
        self.post(self.client(), "/login", username="taylor", password=PASSWORD)
        self.post(admin, "/admin?view=schools", action="reactivate", school=1)
        self.assertEqual(student.get("/classrooms/1").status_code, 200)
        self.assertEqual(teacher.get(f"/mark/{sid}").status_code, 200)
        with self.app.app_context():
            counts[tables.index(Membership)] += 1
            self.assertEqual([t.query.count() for t in tables], counts)

    def test_students_leave_and_keep_their_history(self):
        client, path = self.begin("river")
        self.assertIn(b"Your 1 unfinished activity here will close", client.get("/classrooms/1").data)
        self.post(client, "/classrooms/1/leave", 400)
        self.post(self.client("skye"), "/classrooms/1/leave", 404, confirm="yes")
        self.post(self.client("taylor"), "/classrooms/1/leave", 403, confirm="yes")
        self.post(client, "/classrooms/1/leave", confirm="yes")
        for gone in ("/classrooms/1", path):
            self.assertEqual(client.get(gone).status_code, 404)
        self.post(client, f"/resources/{self.link}/start", 404)
        self.post(client, "/classrooms/1/leave", 404, confirm="yes")
        with self.app.app_context():
            done = [s.token for s in Sitting.query.filter_by(assignment_id=self.link) if s.completed and not s.result["stats"]["pending"]]
            self.assertTrue(self.person("river").enabled)
        self.assertEqual(client.get(f"/practice/attempts/{done[0]}/review").status_code, 200)
        self.assertIn(done[0].encode(), client.get("/dashboard?view=history").data)
        # The teacher still has the submitted work and nobody can rejoin without approval.
        self.assertIn(b"River", self.client("taylor").get("/dashboard?view=marking").data)
        with self.app.app_context():
            code = db.session.get(Room, 1).code
        self.post(client, "/join", code=code)
        self.assertEqual(client.get("/classrooms/1").status_code, 404)
        self.post(client, "/classrooms/1/leave", confirm="yes")

    def test_invitations_do_not_reveal_accounts(self):
        head = self.client("principal")
        replies, pages = [], []
        for name in ("coach", "river", "platform", "nobody-here"):
            reply = self.post(head, "/school?view=teachers", action="invite", username=name)
            replies.append((reply.status_code, reply.location))
            page = head.get("/school?view=teachers&status=Invited&q=" + name).data.decode()
            row = re.search(r"<tbody>.*?</tbody>", page, re.S)[0]
            pages.append(re.sub(r'(name="csrf_token" value|name="member" value)="[^"]+"', "", row).replace(name, "NAME"))
            pages[-1] = re.sub(r'(<span class="face"[^>]*>)\w', r"\1X", pages[-1])
            self.post(head, "/school?view=teachers", 409, action="invite", username=name)
        self.assertEqual(len(set(replies)), 1)
        self.assertEqual(len(set(pages)), 1, pages)
        self.assertIn(b"Accept invitation", self.client("coach").get("/dashboard?view=rooms").data)
        with self.app.app_context():
            ghost = Membership.query.filter_by(invitee="nobody-here").one().id
        self.post(head, "/school?view=teachers", 409, action="approve", member=ghost)
        self.post(head, "/school?view=teachers", action="remove", member=ghost)

    def test_invitations_do_not_change_when_an_account_does(self):
        head = self.client("principal")
        invite = lambda name, status: self.post(head, "/school?view=teachers", status, action="invite", username=name)
        listed = lambda: re.findall(r'data-label="Username">([^<]+)<', head.get("/school?view=teachers&status=Invited").data.decode())
        for name in ("newteach", "coach"):
            invite(name, 303)
        with self.app.app_context():
            db.session.add(Account(username="newteach", name="New", password=HASH, role="teacher", verified=True))
            self.person("coach").enabled = False
            db.session.commit()
        for name in ("newteach", "coach"):
            invite(name, 409)
        self.assertEqual(sorted(listed()), ["coach", "newteach"])
        self.change(lambda: Account.query.filter_by(username="coach"), enabled=True)
        self.post(self.client("platform"), "/admin?view=schools", action="appoint", school=2, username="coach")
        self.assertEqual(sorted(listed()), ["coach", "newteach"])
        # An invitation reaches someone who signed up later, and nobody else.
        with self.app.app_context():
            mid = Membership.query.filter_by(invitee="newteach").one().id
        self.post(self.client("ellis"), f"/membership/{mid}", 404)
        teacher = self.client("newteach")
        self.assertIn(b"Accept invitation", teacher.get("/dashboard?view=rooms").data)
        self.post(teacher, f"/membership/{mid}")
        self.post(head, "/school?view=teachers", action="approve", member=mid)
        invite("newteach", 409)
        self.post(head, "/school?view=teachers", action="remove", member=mid)
        invite("newteach", 303)
        with self.app.app_context():
            again = Membership.query.filter_by(invitee="newteach").one().id
        self.post(teacher, f"/membership/{again}")

    def test_creating_students_never_tests_a_username(self):
        head = self.client("principal")
        create = dict(action="provision", name="Lee", grade=5, authority="on")
        for name in ("taylor", "river", "nobody-here", ""):
            page = self.post(head, "/school?view=students", 200, username=name, **create).data.decode()
            self.assertRegex(page, rf"Set password for {name or 'lee'}-\d{{4}}<")
        self.post(head, "/school?view=students", 400, username="a b c d", **create)

    def test_long_lists_are_paged_searched_and_sorted_on_the_server(self):
        with self.app.app_context():
            db.session.add_all([Account(username=f"pupil{i:03}", name=f"Pupil {i:03}", password="x", role="student", grade=4 + i % 3,
                                        managed_by=1, verified=True) for i in range(120)])
            db.session.add_all([School(name=f"School {i:03}", active=i % 2 == 0) for i in range(60)])
            teacher = self.person("taylor").id
            db.session.add_all([Room(title=f"Room {i:03}", grade=5, owner_id=teacher, school_id=1) for i in range(60)])
            staff = [Account(username=f"staff{i:03}", name="Same Name", password="x", role="teacher", verified=True) for i in range(60)]
            db.session.add_all(staff)
            db.session.flush()
            db.session.add_all([Membership(school_id=1, user_id=u.id, status="active") for u in staff])
            db.session.commit()
        for name, path, pattern, total in [
                ("platform", "/admin?view=accounts&q=pupil", r"<small>(pupil\d+)</small>", 120), ("platform", "/admin?view=schools&q=School", r"<strong>(School \d+)</strong>", 60),
                ("platform", "/admin?view=classrooms&q=Room", r"<strong>(Room \d+)</strong>", 60), ("principal", "/school?view=students&sort=grade", r'Username">(pupil\d+)<', 120),
                ("principal", "/school?view=teachers&q=staff", r'Username">(staff\d+)<', 60), ("principal", "/school?view=classrooms&sort=title&q=Room", r"<strong>(Room \d+)</strong>", 60),
                ("platform", "/admin/privacy?tab=consent&q=pupil", r"<small>(pupil\d+)</small>", 120)]:
            client, found, page = self.client(name), [], 1
            statements = []
            with self.app.app_context():
                engine = db.engine
            from sqlalchemy import event
            listen = lambda *args: statements.append(args[2])
            event.listen(engine, "before_cursor_execute", listen)
            while True:
                html = client.get(f"{path}&page={page}").data.decode()
                rows = re.findall(pattern, html)
                self.assertLessEqual(len(rows), 25)
                found += rows
                if ">Next</a>" not in html:
                    break
                page += 1
            event.remove(engine, "before_cursor_execute", listen)
            self.assertEqual((len(found), len(set(found))), (total, total), path)
            self.assertLess(len(statements) / page, 14, path)
        admin = self.client("platform")
        # A page past the end shows the last one, and an action returns to the same place.
        self.assertIn(b"Page 5 of 5", admin.get("/admin?view=accounts&q=pupil&page=99").data)
        with self.app.app_context():
            uid = self.person("pupil060").id
        back = self.post(admin, "/admin?view=accounts&q=pupil&page=3", action="toggle", user=uid).location
        self.assertIn("page=3", back)
        self.assertIn("q=pupil", back)
        self.assertEqual(admin.get("/admin?view=accounts&page=-4&sort=unknown&q=%25").status_code, 200)


class Login(IsolatedCase):
    """L12, L13 and L19."""

    def attempt(self, client, password, address="198.51.100.7", username="river"):
        return client.post("/login", data=dict(csrf_token=self.token(client), username=username, password=password),
                           environ_base={"REMOTE_ADDR": address}).status_code

    def test_a_classmate_cannot_lock_out_a_browser_that_has_logged_in(self):
        self.hold_clock()
        own, prankster = self.client(), self.client()
        self.assertEqual(self.attempt(own, PASSWORD), 303)
        self.post(own, "/logout", 302)
        seen = [self.attempt(prankster, "wrong") for _ in range(40)]
        self.assertEqual((seen[0], seen[-1]), (401, 429))
        for _ in range(3):
            self.attempt(self.client(), "wrong")
        self.assertEqual(self.attempt(own, PASSWORD), 303)
        # A new browser on the same network still gets in after one classmate's prank.
        self.assertEqual(self.attempt(self.client(), PASSWORD), 303)
        # The known browser has a limit of its own.
        self.post(own, "/logout", 302)
        self.assertEqual([self.attempt(own, "wrong") for _ in range(40)][-1], 429)

    def test_guessing_stops_across_browsers_networks_and_names(self):
        self.hold_clock()
        self.assertIn(429, [self.attempt(self.client(), "wrong") for _ in range(65)])
        self.assertIn(429, [self.attempt(self.client(), "wrong", f"198.51.{i // 200}.{i % 200}", "kai4") for i in range(105)])
        with patch.dict(auth.GUESSES, names=20):
            self.assertIn(429, [self.attempt(self.client(), "wrong", "192.0.2.9", f"name{i}") for i in range(25)])

    def test_a_flood_from_one_network_does_not_reach_known_browsers(self):
        self.hold_clock()
        own = self.client()
        self.assertEqual(self.attempt(own, PASSWORD), 303)
        self.post(own, "/logout", 302)
        with patch.dict(auth.GUESSES, requests=5, names=5):
            self.assertIn(429, [self.attempt(self.client(), "wrong", username=f"name{i}") for i in range(8)])
            self.assertEqual(self.attempt(own, PASSWORD), 303)

    def test_missing_and_real_names_are_limited_alike(self):
        first, second = self.client(), self.client()
        self.assertEqual([self.attempt(first, "wrong") for _ in range(12)], [self.attempt(second, "wrong", username="nobody") for _ in range(12)])

    def test_a_forged_device_cookie_earns_nothing(self):
        self.hold_clock()
        thief = self.client()
        thief.set_cookie("device", "eyJpZCI6IngifQ.forged.forged")
        self.assertEqual([self.attempt(thief, "wrong") for _ in range(12)][-1], 429)

    def test_a_whole_class_logs_in_from_one_network(self):
        with self.app.app_context():
            db.session.add_all([Account(username=f"class{i:02}", name="C", password=HASH, role="student", grade=5, verified=True) for i in range(35)])
            db.session.commit()
        self.assertEqual({self.attempt(self.client(), PASSWORD, username=f"class{i:02}") for i in range(35)}, {303})

    def reset_link(self):
        self.post(self.client(), "/recover", username="river")
        return urlsplit(self.app.extensions["outbox"][-1][1]).path

    def test_only_the_newest_reset_link_works_and_only_once(self):
        first, second = self.reset_link(), self.reset_link()
        self.assertEqual(self.client().get(first).status_code, 404)
        old = self.client("river")
        self.post(self.client(), second, password="another good password")
        self.assertEqual(old.get("/dashboard").status_code, 302)
        self.post(self.client(), second, 404, password="a third good password")

    def test_reset_links_stop_after_a_password_change_or_suspension(self):
        link = self.reset_link()
        self.post(self.client("river"), "/settings", action="security", current=PASSWORD, password="changed in settings", confirm="changed in settings")
        self.assertEqual(self.client().get(link).status_code, 404)
        link = self.reset_link()
        with self.app.app_context():
            uid = self.person("river").id
        admin = self.client("platform")
        for _ in range(2):
            self.post(admin, "/admin?view=accounts", action="toggle", user=uid)
        self.assertEqual(self.client().get(link).status_code, 404)

    def seen(self, ago):
        self.change(lambda: Ticket.query.filter_by(purpose="session"), seen=time() - ago)

    def test_sessions_end_after_inactivity_but_not_during_use(self):
        client = self.client("river")
        self.seen(29 * 60)
        self.assertEqual(client.get("/dashboard").status_code, 200)
        self.assertGreater(client.get("/session").json["remaining"], 1790)
        self.seen(31 * 60)
        self.assertEqual(client.get("/session").status_code, 401)
        self.assertEqual(client.get("/dashboard").status_code, 302)
        self.app.config["SESSION_IDLE_MINUTES"] = 60
        other = self.client("skye")
        self.seen(31 * 60)
        self.assertEqual(other.get("/dashboard").status_code, 200)

    def test_background_requests_do_not_keep_a_session_open(self):
        client, path = self.begin("river")
        self.seen(20 * 60)
        client.get("/session")
        client.get(path + "/status")
        client.get("/dashboard", headers={"X-Background": "1"})
        self.assertLess(client.get("/session").json["remaining"], 601)
        self.assertEqual(client.post("/session").status_code, 400)
        self.assertGreater(client.post("/session", headers={"X-Active": "1"}).json["remaining"], 1790)

    def test_activity_never_passes_the_absolute_limit(self):
        client = self.client("river")
        self.change(lambda: Ticket.query.filter_by(purpose="session"), expires=time() + 100)
        state = client.post("/session", headers={"X-Active": "1"}).json
        self.assertTrue(state["absolute"])
        self.assertLessEqual(state["remaining"], 100)

    def test_an_idle_end_keeps_saved_answers_and_the_deadline(self):
        client, path = self.begin("river")
        page = client.get(path).data
        token = re.search(rb'name="grade_csrf_token" value="([^"]+)"', page)[1].decode()
        draft = dict(action="save", current="q01", generation=1, changes=[dict(id="q01", revision=1, flagged=False, values={"q01.answer": ["6"]})])
        send = lambda: client.post(path + "/drafts", data=dict(grade_csrf_token=token, draft=json.dumps(draft)))
        self.assertEqual(send().status_code, 200)
        deadline = time() + 500
        self.change(lambda: Sitting.query.filter_by(token=path.split("/")[-1]), deadline=deadline)
        self.seen(31 * 60)
        self.assertEqual(send().status_code, 404)
        again = self.client("river")
        self.assertIn(b'value="6"', again.get(path).data)
        with self.app.app_context():
            self.assertAlmostEqual(Sitting.query.filter_by(token=path.split("/")[-1]).one().deadline, deadline, 2)


class Learning(IsolatedCase):
    """L16, L17, L18 and punctuation."""

    def round(self, client, **changes):
        deck = DECKS["g6-mathematics-ratio"] if "g6-mathematics-ratio" in DECKS else next(d for d in DECKS.values() if d["grade"] == 6)
        ids = [c["id"] for c in deck["cards"]]
        state = dict(version=deck["version"], order=ids, index=len(ids) - 1, practice=False, ratings=dict.fromkeys(ids, "got"), done=True)
        payload = {k: changes.pop(k) for k in ("id", "revision", "new") if k in changes}
        return deck, ids, client.post("/study/" + deck["id"], json=dict(state={**state, **changes}, **payload), headers={"X-CSRFToken": self.token(client)})

    def test_a_round_ends_only_when_every_card_is_rated(self):
        client = self.client("skye")
        deck, ids, response = self.round(client, ratings={})
        self.assertEqual(response.status_code, 400)
        partial = dict.fromkeys(ids[1:], "again")
        self.assertEqual(self.round(client, ratings=partial)[2].status_code, 400)
        saved = self.round(client, ratings=partial, done=False)[2]
        self.assertEqual(saved.status_code, 200)
        page = client.get("/flashcards/" + deck["id"]).data.decode()
        self.assertIn('"done": false', page)
        finished = self.round(client, ratings={**partial, ids[0]: "got"}, **saved.json)[2]
        self.assertEqual(finished.status_code, 200)
        # A focused round needs only its own cards.
        focused = self.round(client, new=True, order=ids[1:3], index=1, practice=True, ratings=dict.fromkeys(ids[1:3], "got"), **finished.json)[2]
        self.assertEqual(focused.status_code, 200)

    def test_a_short_round_does_not_finish_the_set(self):
        with self.app.app_context():
            link = Assignment.query.filter(Assignment.title.like("%Measuring Area")).one()
            aid, deck = link.id, db.session.get(Edition, link.edition_id).snapshot
            Rating.query.delete()
            Study.query.delete()
            db.session.commit()
        client, teacher = self.client("river"), self.client("taylor")
        ids = [c["id"] for c in deck["cards"]]

        def send(order, practice, reply=None, status=200, **extra):
            state = dict(version=deck["version"], order=order, index=0, practice=practice, ratings=dict.fromkeys(order, "got"), done=True, **extra)
            payload = dict(state=state, **(dict(reply, new=True) if reply else {}))
            response = client.post(f"/study/{deck['id']}?resource={aid}", json=payload, headers={"X-CSRFToken": self.token(client)})
            self.assertEqual(response.status_code, status)
            return response.json
        finished = lambda: re.search(r"(\d+) students? completed", teacher.get("/classrooms/1?tab=cards").data.decode())
        first = send(ids[:1], True)
        self.assertEqual(finished()[1], "0")
        # Every card has a rating across two short rounds, so the set is finished.
        send(ids[1:], True, first)
        self.assertEqual(finished()[1], "1")

    def test_a_round_cannot_shrink(self):
        client = self.client("skye")
        deck, ids, response = self.round(client, ratings={}, done=False)
        for change in (dict(order=ids[:1], practice=True), dict(practice=True)):
            order = change.get("order", ids)
            self.assertEqual(self.round(client, **change, index=0, ratings=dict.fromkeys(order, "got"), **response.json)[2].status_code, 409)
        self.assertEqual(self.round(client, order=ids[::-1], ratings={}, done=False, **response.json)[2].status_code, 200)

    def test_rounds_finished_before_the_rule_stay_finished(self):
        with self.app.app_context():
            row = Study.query.filter(Study.completed.is_not(None)).first()
            deck, state = row.deck, dict(row.state, ratings={})
            row.state = state
            aid = row.assignment_id
            db.session.commit()
        client = self.client("river")
        self.assertEqual(client.get(f"/flashcards/{deck}?resource={aid}").status_code, 200)
        self.assertIn(b"Completed", client.get("/dashboard?view=history&tab=cards").data)

    def save(self, client, token, key, **changes):
        return client.post("/builder", headers={"X-Editor": "save"}, data=dict(csrf_token=token, action="save", draft_key=key,
                                                                             data=json.dumps(dict(sample(), title="Once", **changes))))

    def drafts(self):
        with self.app.app_context():
            return Definition.query.filter(Definition.title.like("%Once")).count()

    def test_repeating_a_first_save_makes_one_draft(self):
        client, key = self.client("taylor"), "a" * 32
        token = self.token(client)
        first, second = self.save(client, token, key), self.save(client, token, key, description="Later")
        self.assertEqual(first.json, second.json)
        self.assertEqual(self.drafts(), 1)
        with self.app.app_context():
            self.assertEqual(Definition.query.filter_by(origin=key).one().draft["description"], "Later")
        # A new page has a new key, and another teacher's key is separate.
        self.save(client, token, "b" * 32)
        other = self.client("ellis")
        self.save(other, self.token(other), key)
        self.assertEqual(self.drafts(), 3)
        self.assertEqual(self.save(client, token, "short").status_code, 400)

    @unittest.skipUnless(POSTGRES, "Needs real concurrency")
    def test_simultaneous_first_saves_make_one_draft(self):
        clients = [self.client("taylor") for _ in range(5)]
        tokens = [self.token(c) for c in clients]
        replies = together(*[lambda c=c, t=t: self.save(c, t, "c" * 32) for c, t in zip(clients, tokens)])
        self.assertEqual({r.status_code for r in replies}, {200})
        self.assertEqual(len({r.json["next"] for r in replies}), 1)
        self.assertEqual(self.drafts(), 1)

    def test_status_reports_what_was_saved_and_closes_on_time(self):
        client, path = self.begin("river")
        page = client.get(path).data
        token = re.search(rb'name="grade_csrf_token" value="([^"]+)"', page)[1].decode()
        draft = lambda revision: dict(grade_csrf_token=token, draft=json.dumps(dict(action="save", current="q01", generation=1, changes=[
            dict(id="q01", revision=revision, flagged=False, values={"q01.answer": [str(revision)]})])))
        client.post(path + "/drafts", data=draft(1))
        state = client.get(path + "/status").json
        self.assertEqual((state["complete"], state["saved"], state["generation"]), (False, {"q01": 1}, 1))
        self.change(lambda: Sitting.query.filter_by(token=path.split("/")[-1]), deadline=time() - 1)
        state = client.get(path + "/status").json
        self.assertEqual((state["complete"], state["expired"], state["saved"]), (True, True, {"q01": 1}))
        # An answer that arrives late is refused and never replaces the submitted one.
        self.assertTrue(client.post(path + "/drafts", data=draft(2)).json["complete"])
        self.assertEqual(client.get(path + "/status").json["saved"], {"q01": 1})
        self.assertEqual(self.client("skye").get(path + "/status").status_code, 404)

    def test_curly_and_straight_apostrophes_match(self):
        def marks(answer, given, **field):
            question = dict(id="q", fields=[dict(id="a", label="", kind="short", answer=answer, marks=1, **field)])
            return mark_question(question, {"q.a": given})[0]["marks"]
        for answer, given in (("the baker's oven", "the baker’s oven"), ("the baker’s oven", "the baker's oven"), ("don't", "don‘t")):
            self.assertEqual(marks(answer, given), 1)
            # When punctuation is what is being tested, the mark that was typed still counts.
            self.assertEqual(marks(answer, given, punctuation=True), 0)
            self.assertEqual(marks(answer, given, topic="5.l.punctuation"), 0)
        self.assertEqual(marks("bakers", "baker's"), 0)

    def test_scrubbing_old_records_shows_first_and_changes_second(self):
        with self.app.app_context():
            db.session.add_all([Audit(action="Released 5 {'q.a': 3}"), Audit(action="save marking 6 {'q.a': 1}"), Audit(action="Released 7"),
                                Event(user_id=self.person("river").id, message="Scored 3")])
            db.session.commit()
        run = lambda *args: self.app.test_cli_runner().invoke(args=["portal", "scrub", *args]).output
        # A search cannot find marks that the page hides.
        admin = self.client("platform")
        self.assertNotIn(b"Released 5", admin.get("/admin?view=audit&q=%27q.a%27").data)
        self.assertIn(b"Released 7", admin.get("/admin?view=audit&q=Released").data)
        self.assertIn("2 audit entries with marks and 1 old activity rows found", run())
        with self.app.app_context():
            self.assertEqual((Audit.query.filter(Audit.action.like("%q.a%")).count(), Event.query.count()), (2, 1))
        run("--apply")
        with self.app.app_context():
            self.assertEqual((Audit.query.filter(Audit.action.like("%q.a%")).count(), Event.query.count()), (0, 0))
            self.assertEqual(Audit.query.filter_by(action="Released 5").count(), 1)
        self.assertIn("0 audit entries", run())


class EmailQueue(IsolatedCase):
    """L20: messages survive faults, go out once and hold no usable link."""

    def queue(self, kind="reset", name="river"):
        with self.app.app_context():
            mail.queue(self.person(name), kind)
            db.session.commit()
            return Mail.query.order_by(Mail.id.desc()).first().id

    def job(self, number):
        with self.app.app_context():
            return db.session.get(Mail, number)

    def drain(self, effect=None):
        sent = []

        def transmit(message, link):
            if effect:
                raise effect
            sent.append((message["Message-ID"], link))
        with self.app.app_context(), patch("app.platform.mail.transmit", transmit):
            if effect:
                with self.assertLogs(self.app.logger):
                    mail.drain()
            else:
                mail.drain()
        return sent

    def test_faults_retry_with_growing_gaps_then_send_once(self):
        number = self.queue("verify")
        self.drain(ConnectionError("river@example.invalid"))
        job = self.job(number)
        self.assertEqual((job.status, job.attempts, job.error), ("pending", 1, "ConnectionError"))
        self.assertAlmostEqual(job.due - time(), 60, delta=5)
        self.assertEqual(self.drain(), [])
        self.change(lambda: Mail.query, due=time() - 1)
        self.drain(ConnectionError())
        self.assertAlmostEqual(self.job(number).due - time(), 300, delta=5)
        self.change(lambda: Mail.query, due=time() - 1)
        self.assertEqual(len(self.drain()), 1)
        job = self.job(number)
        self.assertEqual((job.status, job.recipient, job.seed), ("sent", None, None))
        self.assertEqual(self.drain(), [])

    def test_a_worker_that_stops_gives_the_message_back(self):
        number = self.queue()
        with self.app.app_context():
            first = mail.claim()
            self.assertIsNone(mail.claim())
        self.change(lambda: Mail.query, due=time() - 1)
        sent = self.drain()
        self.assertEqual(len(sent), 1)
        with self.app.app_context():
            self.assertEqual(sent[0][0], mail.compose(first)[0]["Message-ID"])
        self.assertEqual(self.job(number).attempts, 2)

    def test_refused_addresses_and_replaced_links_are_not_retried(self):
        number = self.queue()
        self.drain(smtplib.SMTPRecipientsRefused({"x": (550, b"unknown")}))
        self.assertEqual((self.job(number).status, self.job(number).recipient), ("failed", None))
        old, new = self.queue(), self.queue()
        self.assertEqual(len(self.drain()), 1)
        self.assertEqual((self.job(old).status, self.job(new).status), ("expired", "sent"))
        late = self.queue()
        self.change(lambda: Mail.query.filter_by(id=late), expires=time() - 1)
        self.assertEqual(self.drain(), [])
        self.assertEqual(self.job(late).status, "expired")

    def test_the_database_never_holds_a_working_link(self):
        number = self.queue()
        job = self.job(number)
        link = self.drain()[0][1]
        code = link.rsplit("/", 1)[1]
        with self.app.app_context():
            stored = [str(getattr(row, c.name)) for table in (Mail, Ticket) for row in table.query for c in table.__table__.columns] + [job.seed]
        self.assertFalse(any(code in value for value in stored))
        self.assertEqual(self.client().get(urlsplit(link).path).status_code, 200)

    def test_administrators_see_delivery_without_content(self):
        number = self.queue()
        self.drain(ConnectionError())
        admin = self.client("platform")
        page = admin.get("/admin?view=mail").data.decode()
        self.assertIn("Password reset", page)
        self.assertNotIn("river@example.invalid", page)
        self.assertNotIn(self.job(number).seed, page)
        self.post(self.client("principal"), "/admin?view=mail", 403, action="send", mail=number)
        self.post(admin, "/admin?view=mail", action="send", mail=number)
        self.assertEqual(self.job(number).status, "sent")
        self.post(admin, "/admin?view=mail", 409, action="send", mail=number)

    @unittest.skipUnless(POSTGRES, "Needs real row locks")
    def test_several_workers_send_each_message_once(self):
        with self.app.app_context():
            for user in Account.query:
                mail.queue(user, "reset")
            db.session.commit()
            total = Account.query.count()
        sent = []

        def work():
            with self.app.app_context():
                mail.drain()
                db.session.remove()
        with patch("app.platform.mail.transmit", lambda message, link: sent.append(link)):
            together(*[work] * 4)
        self.assertEqual((len(sent), len(set(sent))), (total, total))


class Assets(IsolatedCase):
    def test_pages_name_exact_versions_that_can_be_kept(self):
        client = self.client("river")
        for page in ("/dashboard", "/settings", "/game"):
            for address in re.findall(r'(?:src|href)="(/static/[^"]+)"', client.get(page).data.decode()):
                if not address.startswith("/static/games/"):
                    self.assertRegex(address, r"\?v=[0-9a-f]{12}$")
        address = re.search(r'/static/css/styles\.css\?v=\w+', client.get("/dashboard").data.decode())[0]
        self.assertIn("immutable", client.get(address).headers["Cache-Control"])
        for other in ("/static/css/styles.css", "/static/css/styles.css?v=000000000000", "/static/games/pep-space-race/index.html"):
            self.assertNotIn("immutable", client.get(other).headers.get("Cache-Control", ""))


if __name__ == "__main__":
    unittest.main()
