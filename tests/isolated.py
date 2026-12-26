"""A fresh fictional cohort for each test, on SQLite or on a disposable PostgreSQL database."""
import os
import re
import unittest
from time import time
from unittest.mock import patch

from sqlalchemy import create_engine, text

from app import create_app
from app.platform import auth
from app.platform.commands import seed
from app.platform.models import Account, Assignment, db

PASSWORD = "test only password"
HASH = auth.generate_password_hash(PASSWORD)
URI = os.getenv("ACADEMY_TEST_URL", "sqlite://")
POSTGRES = URI.startswith("postgresql")


class IsolatedCase(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.uri = URI
        cls.schema = "checks_" + cls.__name__.lower()
        if POSTGRES:
            # A schema of its own keeps these checks apart from other modules in the same database.
            cls.admin = create_engine(URI, isolation_level="AUTOCOMMIT")
            cls.uri += ("&" if "?" in URI else "?") + f"options=-csearch_path%3D{cls.schema}"

    @classmethod
    def tearDownClass(cls):
        if POSTGRES:
            with cls.admin.connect() as connection:
                connection.execute(text(f"DROP SCHEMA IF EXISTS {cls.schema} CASCADE"))
            cls.admin.dispose()

    def setUp(self):
        if POSTGRES:
            with self.admin.connect() as connection:
                connection.execute(text(f"DROP SCHEMA IF EXISTS {self.schema} CASCADE"))
                connection.execute(text(f"CREATE SCHEMA {self.schema}"))
        self.app = create_app(dict(TESTING=True, PROPAGATE_EXCEPTIONS=False,
                                   SQLALCHEMY_DATABASE_URI=self.uri), local=True)
        # Hashing dominates the seed. The cohort shares one real hash.
        with self.app.app_context(), patch("app.platform.commands.generate_password_hash", return_value=HASH):
            db.create_all()
            seed(PASSWORD)
            self.link = Assignment.query.filter_by(title="Grade 5 Mathematics — Area").one().id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()

    def client(self, name=None):
        client = self.app.test_client()
        if name:
            with self.app.app_context():
                user = Account.query.filter_by(username=name).one()
                uid, nonce = user.get_id(), auth.issue_session(user)
                db.session.commit()
            with client.session_transaction() as session:
                session["_user_id"], session["login_nonce"] = uid, nonce
        return client

    def token(self, client):
        return re.search(rb'name="csrf_token" value="([^"]+)"', client.get("/login").data)[1].decode()

    def post(self, client, path, status=303, address="127.0.0.1", **data):
        response = client.post(path, data=dict(csrf_token=self.token(client), **data),
                               environ_base={"REMOTE_ADDR": address})
        self.assertEqual(response.status_code, status, (path, response.data[:300]))
        return response

    def interrupt(self, client, path, **data):
        """Repeat an action after agreeing to close the unfinished work that the server lists."""
        question = self.post(client, path, 409, **data).data.decode()
        agreed = re.search(r'name="confirmed" value="([tc\d,]+)"', question)[1]
        return self.post(client, path, confirmed=agreed, **data)

    def hold_clock(self):
        """Keep the limits in one ten-minute window, so a slow machine cannot start a new count halfway through a test."""
        now = time()
        clock = patch("app.platform.core.time", lambda: now)
        clock.start()
        self.addCleanup(clock.stop)

    def change(self, query, **values):
        with self.app.app_context():
            query().update(values)
            db.session.commit()

    def person(self, name):
        return Account.query.filter_by(username=name).one()

    def begin(self, name):
        client = self.client(name)
        return client, self.post(client, f"/resources/{self.link}/start", 302).location
