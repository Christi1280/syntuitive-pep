"""Consent, access, export, erasure and retention. All accounts are fictional and every database is disposable."""
import io
import json
import re
import tempfile
import unittest
import zipfile
from pathlib import Path
from threading import Barrier, Thread
from time import time
from unittest.mock import patch
from urllib.parse import urlsplit

from sqlalchemy import Text, inspect

from app.platform import policies
from app.platform.privacy import redact
from app.platform.models import (Account, Assignment, Audit, Consent, Definition, Edition, Enrollment, Erasure, Event, Heartbeat, Mail, Mark,
                                 Membership, PrivacyRequest, Response, Room, Sitting, Study, Ticket, db)
from tests.isolated import HASH, PASSWORD, POSTGRES, IsolatedCase

DAY = 86400


class PrivacyCase(IsolatedCase):
    def setUp(self):
        super().setUp()
        with self.app.app_context():
            # The form refuses reserved domains such as the seed's example.invalid.
            for user in Account.query:
                user.email = user.username + "@example.org"
            db.session.commit()

    def outbox(self):
        return self.app.extensions["outbox"]

    def last_link(self):
        return urlsplit(self.outbox()[-1][1]).path

    def ask(self, kind, username="river", email=None, status=200):
        return self.post(self.client(), "/privacy/request", status, kind=kind, username=username,
                         email=email or f"{username}@example.org")

    def case(self):
        with self.app.app_context():
            return PrivacyRequest.query.order_by(PrivacyRequest.id.desc()).first()

    def verified(self, kind, username="river"):
        """A request that an administrator recorded and checked."""
        admin = self.client("platform")
        self.post(admin, "/admin/privacy", username=username, kind=kind, source="person")
        rid = self.case().id
        self.post(admin, f"/admin/privacy/{rid}", action="verify", identity="document", authority="yes")
        return admin, f"/admin/privacy/{rid}"

    def agree(self, client, path, status=303, **changes):
        fields = dict(consent="on", version=policies.CONSENT, guardian="Ana Lee", relationship="Parent")
        return self.post(client, path, status, **{**fields, **changes})


class ConsentChecks(PrivacyCase):
    def register(self, username="newchild"):
        self.post(self.client(), "/register", role="student", username=username, name="Lee", grade=5, email="ana@example.org",
                  password=PASSWORD)
        return self.last_link()

    def test_agreement_records_what_was_agreed(self):
        path = self.register()
        page = self.client().get(path).data.decode()
        self.assertIn(policies.WORDING[policies.CONSENT][:60], page)
        for missing in (dict(consent=""), dict(version="2026-12-15"), dict(relationship="Friend"), dict(guardian=" ")):
            self.agree(self.client(), path, 400, **missing)
        with self.app.app_context():
            self.assertFalse(self.person("newchild").verified)
        self.agree(self.client(), path)
        with self.app.app_context():
            user = self.person("newchild")
            row = Consent.query.filter_by(user_id=user.id).one()
            self.assertEqual((row.version, row.notice, row.guardian, row.relationship, row.contact, row.method, row.review, row.withdrawn),
                             (policies.CONSENT, policies.NOTICE, "Ana Lee", "Parent", "ana@example.org", "email", "pending", None))
        # The link worked once.
        self.agree(self.client(), path, 404)

    def test_policy_can_hold_accounts_until_a_guardian_is_reviewed(self):
        self.app.config["GUARDIAN_REVIEW_REQUIRED"] = True
        self.agree(self.client(), self.register())
        creds = dict(username="newchild", password=PASSWORD)
        self.assertIn(b"paused until", self.post(self.client(), "/login", 403, **creds).data)
        admin = self.client("platform")
        with self.app.app_context():
            uid = self.person("newchild").id
            consent = Consent.query.filter_by(user_id=uid).one().id
        page = f"/admin/privacy/consent/{uid}"
        # Accepting needs the administrator's password, a named method and the agreement that was on the page.
        for bad in (dict(password="wrong"), dict(checked=""), dict(consent=consent + 1)):
            self.post(admin, page, 400, **{**dict(action="accept", consent=consent, checked="call", password=PASSWORD), **bad})
            self.post(self.client(), "/login", 403, **creds)
        self.post(admin, page, action="accept", consent=consent, checked="call", password=PASSWORD)
        self.post(self.client(), "/login", **creds)

    def test_a_mistyped_address_is_corrected_only_by_the_person_who_signed_up(self):
        old = self.register()
        fix = dict(username="newchild", email="right@example.org")
        self.post(self.client(), "/contact-email", password="not the password", **fix)
        self.assertEqual(self.outbox()[-1][0], "ana@example.org")
        self.post(self.client(), "/contact-email", password=PASSWORD, **fix)
        self.assertEqual(self.outbox()[-1][0], "right@example.org")
        self.agree(self.client(), old, 404)
        self.agree(self.client(), self.last_link())
        # A confirmed account cannot be redirected this way.
        sent = len(self.outbox())
        self.post(self.client(), "/contact-email", password=PASSWORD, username="newchild", email="thief@example.org")
        with self.app.app_context():
            self.assertEqual(self.person("newchild").email, "right@example.org")
        self.assertEqual(len(self.outbox()), sent)

    def test_correcting_a_guardian_ends_the_old_agreement_and_every_session(self):
        self.agree(self.client(), self.register())
        child, admin = self.client("newchild"), self.client("platform")
        with self.app.app_context():
            uid = self.person("newchild").id
        page = f"/admin/privacy/consent/{uid}"
        change = dict(action="correct", email="right@example.org", password=PASSWORD, identity="call", authority="yes")
        for missing in (dict(password="wrong"), dict(identity=""), dict(authority="")):
            self.post(admin, page, 400, **{**change, **missing})
        self.assertEqual(child.get("/dashboard").status_code, 200)
        self.post(admin, page, **change)
        self.assertEqual(child.get("/dashboard").status_code, 302)
        self.post(self.client(), "/login", 403, username="newchild", password=PASSWORD)
        # Recovery cannot open a paused account.
        sent = len(self.outbox())
        self.post(self.client(), "/recover", username="newchild")
        self.assertEqual(len(self.outbox()), sent)
        first = self.last_link()
        self.post(admin, page, action="resend")
        self.agree(self.client(), first, 404)
        self.agree(self.client(), self.last_link(), guardian="Bo Lee")
        # An address alone does not reopen an account that was paused.
        self.post(self.client(), "/login", 403, username="newchild", password=PASSWORD)
        self.accept(admin, "newchild")
        self.post(self.client(), "/login", username="newchild", password=PASSWORD)
        with self.app.app_context():
            old, new = Consent.query.filter_by(user_id=uid).order_by(Consent.id)
            self.assertEqual((old.reason, old.withdrawn is not None), ("Contact address corrected", True))
            self.assertEqual((new.guardian, new.contact, new.withdrawn), ("Bo Lee", "right@example.org", None))

    def accept(self, admin, name):
        with self.app.app_context():
            uid = self.person(name).id
            latest = Consent.query.filter_by(user_id=uid).order_by(Consent.id.desc()).first().id
        self.assertIn(b"Needs review", admin.get(f"/admin/privacy/consent/{uid}").data)
        self.post(admin, f"/admin/privacy/consent/{uid}", action="accept", consent=latest, checked="document", password=PASSWORD)

    def test_a_declined_guardian_cannot_reopen_the_account(self):
        self.agree(self.client(), self.register())
        admin = self.client("platform")
        with self.app.app_context():
            uid = self.person("newchild").id
            consent = Consent.query.filter_by(user_id=uid).one().id
        page = f"/admin/privacy/consent/{uid}"
        self.post(admin, page, action="decline", consent=consent, password=PASSWORD)
        self.post(admin, page, action="resend")
        self.agree(self.client(), self.last_link())
        self.post(self.client(), "/login", 403, username="newchild", password=PASSWORD)
        self.assertIn(b"newchild", admin.get("/admin/privacy?tab=consent&status=Needs+review").data)

    def test_a_withdrawal_ends_agreements_and_links_on_a_paused_account(self):
        self.agree(self.client(), self.register())
        admin = self.client("platform")
        with self.app.app_context():
            uid = self.person("newchild").id
        self.post(admin, f"/admin/privacy/consent/{uid}", action="correct", email="right@example.org", password=PASSWORD,
                  identity="call", authority="yes")
        waiting = self.last_link()
        admin, page = self.verified("withdrawal", "newchild")
        self.post(admin, page, action="withdraw", password=PASSWORD)
        self.agree(self.client(), waiting, 404)
        # The same when an agreement is waiting for review.
        self.post(admin, f"/admin/privacy/consent/{uid}", action="resend")
        self.agree(self.client(), self.last_link())
        admin, page = self.verified("withdrawal", "newchild")
        self.post(admin, page, action="withdraw", password=PASSWORD)
        with self.app.app_context():
            self.assertEqual(Consent.query.filter_by(user_id=uid, withdrawn=None).count(), 0)

    def test_a_child_cannot_undo_or_cancel_a_withdrawal(self):
        self.register()
        self.ask("withdrawal", "newchild", "ana@example.org")
        self.post(self.client(), self.last_link(), 200)
        sent = len(self.outbox())
        self.post(self.client(), "/contact-email", username="newchild", password=PASSWORD, email="friend@example.org")
        self.assertEqual(len(self.outbox()), sent)
        # Nor by changing the password while the guardian's link is on its way.
        self.ask("withdrawal")
        link = self.last_link()
        self.post(self.client("river"), "/settings", action="security", current=PASSWORD, password="changed in settings",
                  confirm="changed in settings")
        self.post(self.client(), link, 200)
        with self.app.app_context():
            self.assertTrue(self.person("river").hold)

    def test_a_corrected_address_ends_links_sent_to_the_old_one(self):
        self.register()
        admin, page = self.verified("export", "newchild")
        self.post(admin, page, action="email", password=PASSWORD)
        stranger = self.last_link()
        self.post(self.client(), "/contact-email", username="newchild", password=PASSWORD, email="right@example.org")
        self.post(self.client(), stranger, 404)
        admin, page = self.verified("correction", "taylor")
        self.post(admin, page, action="correct", name="Taylor", email="new@example.org", password=PASSWORD)
        with self.app.app_context():
            self.assertEqual(self.person("taylor").email, "new@example.org")

    def test_a_school_renews_an_agreement_for_a_paused_student(self):
        self.change(lambda: Account.query.filter_by(username="river"), managed_by=1)
        with self.app.app_context():
            uid = self.person("river").id
        admin, page = self.verified("withdrawal")
        self.post(admin, page, action="withdraw", password=PASSWORD)
        head = self.client("principal")
        self.assertIn(b"Renew Agreement", head.get("/school?view=students").data)
        self.post(head, "/school", 400, action="attest", student=uid)
        self.post(self.client("director"), "/school", 404, action="attest", student=uid, authority="yes")
        self.post(head, "/school", action="attest", student=uid, authority="yes")
        self.assertIn(b"Waiting for review", head.get("/school?view=students").data)
        self.post(self.client(), "/login", 403, username="river", password=PASSWORD)
        self.accept(admin, "river")
        self.post(self.client(), "/login", username="river", password=PASSWORD)

    def test_deleting_before_a_copy_is_handed_over_has_to_be_deliberate(self):
        self.verified("export")
        admin, page = self.verified("deletion")
        act = dict(action="erase", confirm="river", password=PASSWORD)
        self.assertIn(b"Nothing was deleted", self.post(admin, page, 400, **act).data)
        with self.app.app_context():
            self.assertTrue(self.person("river"))
        self.assertIn(b"Delete without finishing PR-", admin.get(page).data)
        self.post(admin, page, unfinished="yes", **act)
        with self.app.app_context():
            self.assertIsNone(Account.query.filter_by(username="river").first())

    def test_expired_links_do_nothing(self):
        path = self.register()
        self.change(lambda: Ticket.query.filter_by(purpose="verify"), expires=time() - 1)
        self.agree(self.client(), path, 410)
        with self.app.app_context():
            self.assertEqual(Consent.query.join(Account).filter(Account.username == "newchild").count(), 0)

    def test_withdrawal_from_the_contact_email_pauses_at_once(self):
        child = self.client("river")
        self.ask("withdrawal")
        link = self.last_link()
        self.assertEqual(self.client().get(link).status_code, 200)
        self.assertEqual(child.get("/dashboard").status_code, 200)
        self.post(self.client(), link, 200)
        self.assertEqual(child.get("/dashboard").status_code, 302)
        self.post(self.client(), "/login", 403, username="river", password=PASSWORD)
        self.post(self.client(), link, 404)
        with self.app.app_context():
            uid = self.person("river").id
            self.assertGreater(Sitting.query.filter_by(student_id=uid).count(), 5)
            self.assertEqual(Enrollment.query.filter_by(student_id=uid, status="active").count(), 1)


class RequestChecks(PrivacyCase):
    def test_replies_never_show_whether_an_account_matched(self):
        pages = [re.sub(r"PR-[A-Z0-9]{8}", "PR", self.ask("access", name, address).data.decode().split("<main")[1].split("</main")[0])
                 for name, address in (("river", None), ("river", "other@example.org"), ("nobody", None))]
        self.assertEqual(len(set(pages)), 1)
        self.assertEqual(len(self.outbox()), 1)
        self.ask("everything", status=400)
        self.ask("access", email="not an address", status=400)

    def test_requests_are_limited(self):
        self.hold_clock()
        client = self.client()
        fields = dict(kind="access", username="river", email="x@example.org")
        for _ in range(5):
            self.post(client, "/privacy/request", 200, **fields)
        self.post(client, "/privacy/request", 429, **fields)

    def test_only_platform_administrators_reach_requests(self):
        self.ask("deletion")
        rid = self.case().id
        for name in ("river", "taylor", "principal"):
            client = self.client(name)
            for path in ("/admin/privacy", "/admin/privacy?tab=consent", f"/admin/privacy/{rid}", "/admin/privacy/consent/6"):
                self.assertEqual(client.get(path).status_code, 403)
                self.post(client, path, 403, action="erase", password=PASSWORD)
        self.assertEqual(self.client().get("/admin/privacy").status_code, 302)

    def test_nothing_happens_before_the_identity_check(self):
        admin = self.client("platform")
        self.ask("deletion")
        rid = self.case().id
        page = f"/admin/privacy/{rid}"
        act = dict(action="erase", confirm="river", password=PASSWORD)
        self.post(admin, page, 409, **act)
        # Control of the email address is not enough for a student's account.
        self.post(self.client(), self.last_link(), 200)
        self.post(admin, page, 400, action="verify", identity="account", authority="yes")
        self.post(admin, page, 400, action="verify", identity="document")
        self.assertEqual(self.case().status, "open")
        self.post(admin, page, action="verify", identity="document", authority="yes")
        for wrong in (dict(password="wrong"), dict(confirm="kai4")):
            reply = self.post(admin, page, 400, **{**act, **wrong}).data
            self.assertIn(b'class="form-error" role="alert"', reply)
            self.assertNotIn(PASSWORD.encode(), reply)
            with self.app.app_context():
                self.assertTrue(self.person("river"))
        # A deletion request cannot be used for something else.
        self.post(admin, page, 400, action="download", password=PASSWORD)
        self.assertEqual(self.case().status, "verified")

    def test_password_guesses_are_limited(self):
        self.hold_clock()
        admin, page = self.verified("export")
        for _ in range(15):
            self.post(admin, page, 400, action="download", password="wrong")
        self.post(admin, page, 429, action="download", password=PASSWORD)

    def test_declining_clears_what_was_typed(self):
        admin = self.client("platform")
        self.ask("correction", "nobody")
        page = f"/admin/privacy/{self.case().id}"
        self.assertIn(b"No account has this username", admin.get(page).data)
        self.post(admin, page, 400, action="verify", identity="document", authority="yes")
        self.assertEqual(self.case().status, "new")
        self.post(admin, page, action="decline", reason="identity")
        case = self.case()
        self.assertEqual((case.status, case.username, case.contact, case.details), ("declined", None, None, None))
        self.post(admin, page, 409, action="decline", reason="identity")

    def test_correction(self):
        admin, page = self.verified("correction")
        self.post(admin, page, action="correct", name="Rivera", grade=6, password=PASSWORD)
        with self.app.app_context():
            self.assertEqual((self.person("river").name, self.person("river").grade), ("Rivera", 6))
            self.assertNotIn("Rivera", " ".join(a.action for a in Audit.query))


class ExportChecks(PrivacyCase):
    def unpack(self, response):
        self.assertIn("no-store", response.headers["Cache-Control"])
        with zipfile.ZipFile(io.BytesIO(response.data)) as files:
            self.assertEqual(sorted(files.namelist()), ["data.json", "read-me-first.html"])
            return json.loads(files.read("data.json")), files.read("read-me-first.html").decode()

    def test_a_student_export_is_complete_and_private(self):
        admin, page = self.verified("export")
        data, readable = self.unpack(self.post(admin, page, 200, action="download", password=PASSWORD))
        with self.app.app_context():
            uid = self.person("river").id
            self.assertEqual(len(data["practice_tests"]), Sitting.query.filter_by(student_id=uid).count())
            self.assertEqual(len(data["flashcard_rounds"]), Study.query.filter_by(student_id=uid).count())
        self.assertEqual(data["account"]["username"], "river")
        self.assertEqual(data["classrooms"][0]["school"], "Blue Bay Primary")
        self.assertIn("Measure both sides in metres and multiply.", json.dumps(data))
        waiting = [t for t in data["practice_tests"] if t.get("marks") == "Waiting for the teacher to release marks"]
        self.assertEqual(len(waiting), 1)
        self.assertNotIn("marks", waiting[0]["answers"][0]["parts"][0])
        # Other people, coded passwords and working links stay out, in both files.
        for text in (json.dumps(data), readable):
            for secret in ("taylor", "Taylor", "kai4", "Skye", HASH, "scrypt", "password", "digest", "token"):
                self.assertNotIn(secret, text)
        self.assertIn("How many square metres", readable)
        case = self.case()
        self.assertEqual((case.status, case.username, case.contact), ("completed", None, None))
        self.post(admin, page, 409, action="download", password=PASSWORD)

    def test_other_people_are_left_out_of_text_a_teacher_wrote(self):
        with self.app.app_context():
            self.person("taylor").name = "Taylor Brown"
            child, mate = self.person("river"), self.person("robin")
            mate.name = "Morgan Reid"
            db.session.add(Enrollment(room_id=1, student_id=mate.id, status="active"))
            db.session.get(Room, 1).title = "Ms Taylor Brown’s class"
            row = next(s for s in Sitting.query.filter_by(student_id=child.id) if s.marking and s.marking.released)
            row.marking.released = dict(row.marking.released, comment="Better than Morgan. Good area work. Ms Brown")
            db.session.add_all([
                Consent(user_id=child.id, basis="x", method="email", guardian="Wrong Person", contact="wrong@example.org", withdrawn=time()),
                Consent(user_id=child.id, basis="x", method="email", guardian="Gita Lee", contact="river@example.org")])
            db.session.commit()
        admin, page = self.verified("export")
        data, readable = self.unpack(self.post(admin, page, 200, action="download", password=PASSWORD))
        for text in (json.dumps(data, ensure_ascii=False), readable):
            for name in ("Taylor", "Brown", "Morgan", "Reid", "Wrong Person", "wrong@example.org"):
                self.assertNotIn(name, text)
            self.assertIn("Gita Lee", text)
            self.assertIn("Better than [name removed]. Good area work. Ms [name removed]", text)
        self.assertEqual(len(data["privacy_requests"]), 1)

    def test_short_and_lowercase_names_are_removed_too(self):
        text = "Better than Jo and Kai today. Zara helped. The kai plant can jog."
        self.assertEqual(redact(text, {"Jo", "kai brown", "Zara Lee"}),
                         "Better than [name removed] and [name removed] today. [name removed] helped. The kai plant can jog.")
        self.assertEqual(redact("River saw a river", {"River", "river"}, words=False), "[name removed] saw a river")

    def test_an_emailed_link_works_once_for_the_right_request(self):
        admin, page = self.verified("export")
        self.post(admin, page, action="email", password=PASSWORD)
        first = self.last_link()
        self.post(admin, page, action="email", password=PASSWORD)
        second = self.last_link()
        stranger = self.client()
        self.assertEqual(stranger.get(first).status_code, 404)
        self.assertNotIn(b"practice_tests", stranger.get(second).data)
        self.unpack(self.post(stranger, second, 200))
        self.post(stranger, second, 404)
        # An export link is not a login or password link.
        self.assertEqual(stranger.get(second.replace("/privacy/export/", "/confirm/")).status_code, 404)

    def test_export_links_stop_when_the_request_closes(self):
        admin, page = self.verified("export")
        self.post(admin, page, action="email", password=PASSWORD)
        self.post(admin, page, action="decline", reason="cancelled")
        self.assertEqual(self.client().get(self.last_link()).status_code, 404)

    def test_a_teacher_export_names_no_students(self):
        admin, page = self.verified("access", "taylor")
        data, readable = self.unpack(self.post(admin, page, 200, action="download", password=PASSWORD))
        self.assertGreater(len(data["resources"]), 2)
        self.assertEqual(data["submissions_marked"], 5)
        for name in ("River", "river", "Kai4"):
            self.assertNotIn(name, json.dumps(data) + readable)


class ErasureChecks(PrivacyCase):
    def erase(self, username, status=303, **extra):
        admin, page = self.verified("deletion", username)
        self.post(admin, page, status, action="erase", confirm=username, password=PASSWORD, **extra)
        return admin, page

    def traces(self, uid, *words):
        """Every column in every table that still points at the account or holds one of the words."""
        found = []
        for mapper in db.Model.registry.mappers:
            table = mapper.local_table
            if table.name == "erasure":
                continue
            for column in table.columns:
                if any(key.column.table.name == "account" for key in column.foreign_keys) or (table.name, column.name) == ("account", "id"):
                    found += [(table.name, column.name)] * db.session.scalar(db.select(db.func.count()).select_from(table).where(column == uid))
                elif isinstance(column.type, Text) or column.type.__class__.__name__ == "JSON":
                    for value, in db.session.execute(db.select(column).where(column.is_not(None))):
                        found += [(table.name, column.name, word) for word in words if word in json.dumps(value, ensure_ascii=False)]
        return found

    def test_erasing_a_student_leaves_no_trace(self):
        child = self.client("river")
        with self.app.app_context():
            uid = self.person("river").id
            self.person("river").name = "Riverine Unique"
            token = Sitting.query.filter_by(student_id=uid).first().token
            result = Sitting.query.filter_by(student_id=uid).first().id
            other = Sitting.query.filter(Sitting.student_id != uid).count()
            db.session.add_all([Event(user_id=uid, message="Riverine Unique finished"), Audit(actor_id=uid, action="Signed in"),
                Consent(user_id=uid, basis="test", guardian="Gita Unique", contact="river@example.org"),
                Membership(school_id=2, invitee="river")])
            # A link made for one student by an earlier version.
            db.session.add(Assignment(room_id=1, student_id=uid, deck="g5-mathematics-area", title="For Riverine Unique"))
            db.session.commit()
            self.assertGreater(len(self.traces(uid, "Riverine Unique")), 10)
        self.ask("access")
        # A mistyped username, with the same address.
        self.ask("access", "rivre", "river@example.org")
        self.erase("river", unfinished="yes")
        with self.app.app_context():
            self.assertEqual(self.traces(uid, "Riverine Unique", "Gita Unique", "river@example.org", '"river"'), [])
            self.assertEqual(Sitting.query.count(), other)
            self.assertEqual(Response.query.filter(~Response.sitting_id.in_(db.select(Sitting.id))).count(), 0)
            self.assertEqual(Erasure.query.one().subject, uid)
        # Old sessions and addresses lead nowhere.
        self.assertEqual(child.get("/dashboard").status_code, 302)
        self.assertEqual(child.get(f"/practice/attempts/{token}/results").status_code, 404)
        self.assertEqual(self.client("taylor").get(f"/mark/{result}").status_code, 404)
        self.assertEqual(self.client("taylor").get(f"/classrooms/1?student={uid}").status_code, 404)
        self.post(self.client(), "/login", 401, username="river", password=PASSWORD)
        self.assertNotIn(b"Riverine", self.client("platform").get("/admin?view=audit").data)
        self.assertEqual(self.client("taylor").get("/dashboard").status_code, 200)

    def test_every_link_to_an_account_is_covered(self):
        """A new table that refers to accounts has to be added to `erase` and to this list."""
        with self.app.app_context():
            links = {(t, c) for t in inspect(db.engine).get_table_names() for key in inspect(db.engine).get_foreign_keys(t)
                     if key["referred_table"] == "account" for c in key["constrained_columns"]}
        self.assertEqual(links, {("assignment", "student_id"), ("audit", "actor_id"), ("consent", "user_id"), ("definition", "owner_id"),
            ("enrollment", "student_id"), ("event", "user_id"), ("mail", "user_id"), ("mark", "teacher_id"), ("membership", "user_id"),
            ("privacy_request", "user_id"), ("privacy_request", "handler_id"), ("room", "owner_id"), ("sitting", "student_id"),
            ("study", "student_id"), ("ticket", "user_id")})

    def test_erasing_a_student_clears_the_name_from_a_classmates_feedback(self):
        with self.app.app_context():
            uid, mate = self.person("river").id, self.person("robin")
            other = Sitting.query.filter_by(assignment_id=self.link).first()
            comment = dict(scores={}, comment="Work with River next time. Draw the river.")
            row = Sitting(student_id=mate.id, token="mate", edition_id=other.edition_id, assignment_id=self.link, completed=time(),
                          result=other.result)
            row.marking = Mark(teacher_id=self.person("taylor").id, draft=comment, released=comment)
            db.session.add(row)
            db.session.commit()
        self.erase("river")
        with self.app.app_context():
            mark = Sitting.query.filter_by(token="mate").one().marking
            self.assertEqual({mark.draft["comment"], mark.released["comment"]}, {"Work with [name removed] next time. Draw the river."})
            self.assertEqual(self.traces(uid, "River"), [])

    def test_erasing_a_teacher_keeps_students_records(self):
        with self.app.app_context():
            uid = self.person("taylor").id
            self.person("taylor").name = "Taylor Brown"
            Room.query.filter_by(id=1).one().title = "Ms Taylor's class"
            paper = db.session.get(Edition, Assignment.query.filter_by(id=self.link).one().edition_id)
            paper.snapshot = dict(paper.snapshot, title="Area with Ms Brown", description="Ask taylor brown for help.")
            db.session.get(Definition, paper.definition_id).title = Assignment.query.filter_by(id=self.link).one().title = "Area with Ms Brown"
            for mark in Mark.query.filter_by(teacher_id=uid):
                mark.draft = dict(mark.draft or {}, comment="Draft by Taylor")
                mark.released = dict(mark.released, comment="Well done. Ms Brown") if mark.released else None
            db.session.add_all([Audit(action=f"User {uid} enabled=True"), Audit(action=f"User {uid}9 enabled=True")])
            db.session.commit()
            before = {s.token: s.result for s in Sitting.query.filter_by(student_id=self.person("river").id)}
            released = next(s.token for s in Sitting.query.filter_by(assignment_id=self.link) if not s.result["stats"]["pending"])
        self.erase("taylor")
        with self.app.app_context():
            self.assertEqual(self.traces(uid, "Taylor", "taylor", "Brown"), [])
            self.assertEqual({a.action for a in Audit.query.filter(Audit.action.like("User %"))},
                             {"User an erased account enabled=True", f"User {uid}9 enabled=True"})
            self.assertEqual({s.token: s.result for s in Sitting.query.filter_by(student_id=self.person("river").id)}, before)
            self.assertTrue(all(r.archived and not r.code for r in Room.query.filter_by(owner_id=None)))
            self.assertIsNone(Definition.query.filter_by(slug="mvp-draft-v1").first())
        child = self.client("river")
        self.assertEqual(child.get(f"/practice/attempts/{released}/review").status_code, 200)
        for path in ("/dashboard", "/dashboard?view=rooms", "/dashboard?view=history", "/dashboard?view=history&tab=cards"):
            self.assertEqual(child.get(path).status_code, 200)
        self.assertEqual(child.get("/classrooms/1").status_code, 404)
        self.assertEqual(self.client("principal").get("/school?view=classrooms").status_code, 200)
        self.assertEqual(self.client("platform").get("/admin?view=classrooms").status_code, 200)

    def test_platform_administrators_are_not_erased(self):
        admin = self.client("platform")
        self.post(admin, "/admin/privacy", username="platform", kind="deletion", source="person")
        page = f"/admin/privacy/{self.case().id}"
        self.post(admin, page, 400, action="verify", identity="document", authority="yes")
        with self.app.app_context():
            self.assertTrue(self.person("platform"))
            self.assertEqual(self.case().status, "open")

    def test_staff_can_remove_students_but_not_delete_them(self):
        self.change(lambda: Account.query.filter_by(username="river"), managed_by=1)
        with self.app.app_context():
            uid = self.person("river").id
            work = Sitting.query.filter_by(student_id=uid).count()
        self.post(self.client("director"), "/school", 404, action="release", student=uid)
        self.post(self.client("principal"), "/school", action="release", student=uid)
        with self.app.app_context():
            user = self.person("river")
            self.assertEqual((user.managed_by, user.hold, user.enabled), (None, True, True))
            self.assertEqual(Sitting.query.filter_by(student_id=uid).count(), work)
            self.assertEqual(Enrollment.query.filter_by(student_id=uid, status="active").count(), 0)
        self.post(self.client("principal"), "/school", 404, action="recover", student=uid)

    def test_restored_backups_are_corrected_from_the_ledger(self):
        with tempfile.TemporaryDirectory() as folder:
            self.app.config["ERASURE_LEDGER"] = path = str(Path(folder) / "erased.jsonl")
            run = lambda *args: self.app.test_cli_runner().invoke(args=["portal", *(args or ("maintenance",))])
            # A missing list is a fault, not an empty list.
            self.assertNotEqual(run().exit_code, 0)
            self.assertFalse(Path(path).exists())
            self.assertEqual(run("erasures", path).exit_code, 0)
            with self.app.app_context():
                user = self.person("river")
                saved = {c.name: getattr(user, c.name) for c in Account.__table__.columns}
            self.erase("river")
            lines = Path(path).read_text("utf8")
            for word in ("river", "River", "example.invalid"):
                self.assertNotIn(word, lines)
            with self.app.app_context():
                # A backup from before the deletion holds the account and has no record that it was erased.
                Erasure.query.delete()
                db.session.add(Account(**saved))
                db.session.commit()
            result = run()
            self.assertEqual(result.exit_code, 0, result.output)
            with self.app.app_context():
                self.assertIsNone(Account.query.filter_by(username="river").first())
                self.assertEqual(Erasure.query.count(), 1)
                # Someone else with the same number is left alone.
                db.session.add(Account(**{**saved, "username": "newperson", "created": time()}))
                db.session.commit()
            run()
            with self.app.app_context():
                self.assertTrue(Account.query.filter_by(username="newperson").one())
            # A damaged list stops the step and is reported.
            Path(path).write_text("{broken", "utf8")
            self.assertNotEqual(run().exit_code, 0)

    @unittest.skipUnless(POSTGRES, "Needs real row locks")
    def test_two_administrators_erase_once(self):
        admin, page = self.verified("deletion")
        second = self.client("platform")
        tokens, barrier, seen = [self.token(admin), self.token(second)], Barrier(2), []

        def go(client, token):
            barrier.wait()
            seen.append(client.post(page, data=dict(csrf_token=token, action="erase", confirm="river", password=PASSWORD)).status_code)
        threads = [Thread(target=go, args=pair) for pair in zip((admin, second), tokens)]
        [t.start() for t in threads]
        [t.join(30) for t in threads]
        self.assertEqual(sorted(seen), [303, 409])
        with self.app.app_context():
            self.assertEqual((Erasure.query.count(), Account.query.filter_by(username="river").count()), (1, 0))

    @unittest.skipUnless(POSTGRES, "Needs real row locks")
    def test_saving_while_being_erased_leaves_nothing_behind(self):
        child = self.client("river")
        with self.app.app_context():
            uid = self.person("river").id
        admin, page = self.verified("deletion")
        token, own, barrier = self.token(admin), self.token(child), Barrier(2)
        seen = []

        def work():
            barrier.wait()
            for _ in range(6):
                seen.append(child.post(f"/resources/{self.link}/start", data=dict(csrf_token=own)).status_code)

        def remove():
            barrier.wait()
            seen.append(admin.post(page, data=dict(csrf_token=token, action="erase", confirm="river", password=PASSWORD)).status_code)
        threads = [Thread(target=work), Thread(target=remove)]
        [t.start() for t in threads]
        [t.join(30) for t in threads]
        with self.app.app_context():
            if Account.query.filter_by(id=uid).first():
                # A foreign key refused the first try. Nothing was half deleted, and the next try finishes.
                self.assertEqual(self.case().status, "verified")
                self.post(admin, page, action="erase", confirm="river", password=PASSWORD)
            self.assertEqual(self.traces(uid, "River"), [])
        self.assertNotIn(500, seen)


class RetentionChecks(PrivacyCase):
    def maintain(self):
        result = self.app.test_cli_runner().invoke(args=["portal", "maintenance"])
        self.assertEqual(result.exit_code, 0, result.output)

    def prepare(self):
        old = time() - 400 * DAY
        with self.app.app_context():
            uid = self.person("kai4").id
            stale = Account(username="stale", name="Stale", password="x", role="student", grade=4, email="s@example.org", created=time()-8*DAY)
            fresh = Account(username="fresh", name="Fresh", password="x", role="student", grade=4, email="f@example.org", created=time()-6*DAY)
            waiting = Account(username="waiting", name="Waiting", password="x", role="student", grade=4, email="w@example.org", created=time()-8*DAY)
            worked = Account(username="worked", name="Worked", password="x", role="student", grade=4, email="k@example.org", created=time()-8*DAY)
            db.session.add_all([stale, fresh, waiting, worked])
            db.session.flush()
            ticket = Ticket(user_id=stale.id, digest="t", purpose="verify", expires=time()-60)
            db.session.add_all([ticket, Ticket(user_id=waiting.id, digest="w", purpose="verify", expires=time()+60),
                                Enrollment(room_id=1, student_id=worked.id, status="removed")])
            db.session.flush()
            db.session.add_all([Mail(kind="verify", user_id=stale.id, ticket_id=ticket.id, recipient="s@example.org", seed="s", expires=time()+60,
                                     due=time()+50),
                Mail(kind="reset", user_id=uid, status="sent", created=old, finished=old, expires=old),
                PrivacyRequest(reference="PR-A", kind="access", status="new", username="kai4", contact="k@example.org", details="d", created=time()-31*DAY),
                PrivacyRequest(reference="PR-B", kind="deletion", status="completed", closed=old, created=old),
                PrivacyRequest(reference="PR-C", kind="deletion", status="completed", closed=time()-DAY, created=old),
                Erasure(subject=999, digest="old", created=time()-38*DAY), Erasure(subject=998, digest="new", created=time()-36*DAY),
                Audit(actor_id=uid, action="Signed in", created=old), Audit(actor_id=uid, action="Password changed", created=old),
                Ticket(user_id=uid, digest="idle", purpose="session", expires=time()+9999, seen=time()-3600)])
            db.session.commit()

    def test_each_policy_removes_only_what_is_due(self):
        self.app.config["RETENTION_CLEANUP"] = True
        self.prepare()
        self.maintain()
        self.maintain()
        with self.app.app_context():
            self.assertIsNone(Account.query.filter_by(username="stale").first())
            # Someone who can still open a link, or who has any work, is never cleaned up.
            self.assertTrue(self.person("fresh") and self.person("kai4") and self.person("waiting") and self.person("worked"))
            self.assertEqual(Mail.query.count(), 0)
            rows = {r.reference: (r.status, r.contact, r.details) for r in PrivacyRequest.query}
            self.assertEqual(rows, {"PR-A": ("expired", None, None), "PR-C": ("completed", None, None)})
            self.assertEqual([e.digest for e in Erasure.query], ["new"])
            self.assertEqual({a.action for a in Audit.query.filter(Audit.created < time()-300*DAY)}, {"Password changed"})
            self.assertEqual(Ticket.query.filter_by(digest="idle").count(), 0)
            self.assertTrue(db.session.get(Heartbeat, "maintenance"))

    def test_development_data_is_not_removed_by_age(self):
        self.prepare()
        self.maintain()
        with self.app.app_context():
            self.assertTrue(self.person("stale"))
            self.assertEqual(PrivacyRequest.query.filter_by(reference="PR-A").one().status, "new")
        page = self.client("platform").get("/admin/privacy?tab=retention").data
        self.assertIn(b"Cleanup by age is off here", page)
        self.assertIn(b"draft that still needs legal approval", page)

    def test_one_failing_step_does_not_stop_the_others(self):
        with patch("app.platform.privacy.clean", side_effect=ValueError("private detail")), self.assertLogs(self.app.logger) as logs:
            result = self.app.test_cli_runner().invoke(args=["portal", "maintenance"])
        self.assertNotEqual(result.exit_code, 0)
        self.assertNotIn("private detail", str(logs.output) + result.output)
        with self.app.app_context():
            self.assertIsNone(db.session.get(Heartbeat, "maintenance"))
            self.assertEqual(db.session.get(Heartbeat, "maintenance-failed").detail, ["cleaned"])

    def test_notice_is_marked_as_a_draft_without_an_invented_contact(self):
        page = self.client().get("/privacy").data
        self.assertIn(b"This is a draft", page)
        self.assertIn(b"A privacy contact will be published here before launch", page)
        self.app.config["PRIVACY_CONTACT"] = "privacy@example.org"
        self.assertIn(b"privacy@example.org", self.client().get("/privacy").data)


if __name__ == "__main__":
    unittest.main()
