"""Run every migration on an empty, disposable PostgreSQL database: up from old data, down, up again, and against the models.

Set ACADEMY_TEST_URL and run `python -m tests.check_migrations`. It leaves an empty database at the latest revision, ready
for the test suite. A database that already holds tables is refused.
"""
import os

from flask_migrate import check, downgrade, upgrade
from sqlalchemy import inspect, text

from app import create_app
from app.platform.models import db

OLD = "beb2ec387363"
# One of each row that a migration has to carry over, as an earlier version of the site wrote it.
ROWS = """
insert into account (id, username, name, password, role, grade, email, managed_by, verified, enabled, epoch, created) values
  (1, 'child', 'Child', 'x', 'student', 4, 'family@example.org', null, true, true, 1, 1),
  (2, 'teacher', 'Teacher', 'x', 'teacher', null, 't@example.org', null, true, true, 1, 1);
insert into school (id, name, description, active) values (1, 'School', '', true);
insert into membership (school_id, user_id, status) values (1, 2, 'active');
insert into consent (user_id, basis, created) values
  (1, 'Guardian confirmed via email', 1), (1, 'School authority attested by 2', 1);
insert into definition (owner_id, slug, title, archived) values (2, 'custom-a', 'A', false), (2, 'custom-b', 'B', false);
"""


def run(url):
    if not url.startswith("postgresql"):
        raise SystemExit("Set ACADEMY_TEST_URL to an empty, disposable PostgreSQL database.")
    app = create_app(dict(TESTING=True, SQLALCHEMY_DATABASE_URI=url), local=True)
    with app.app_context():
        if inspect(db.engine).get_table_names():
            raise SystemExit("This database already holds tables. Use an empty one.")

        def execute(sql):
            with db.engine.begin() as connection:
                result = connection.execute(text(sql))
                return result.all() if result.returns_rows else None

        upgrade(revision=OLD)
        for statement in ROWS.split(";\n"):
            if statement.strip():
                execute(statement)
        upgrade()
        check()
        assert execute("select method from consent order by id") == [("email",), ("school",)]
        assert execute("select count(*) from account where hold") == [(0,)]
        downgrade(revision=OLD)
        assert execute("select count(*) from consent") == [(2,)]
        upgrade()
        check()
        # Going back would lose these rows, so the downgrade has to refuse.
        execute("insert into membership (school_id, invitee, status) values (1, 'someone', 'invited')")
        try:
            downgrade(revision=OLD)
        except (RuntimeError, SystemExit):  # Flask-Migrate reports the refusal and exits.
            pass
        else:
            raise AssertionError("The downgrade dropped an invitation")
        for table in ("membership", "consent", "definition", "school", "account"):
            execute(f"delete from {table}")
        for table in ("membership", "consent", "definition", "school", "account"):
            execute(f"select setval(pg_get_serial_sequence('{table}', 'id'), 1, false)")
        db.engine.dispose()
    print("Migrations ran up, down and up again and match the models.")


if __name__ == "__main__":
    run(os.getenv("ACADEMY_TEST_URL", ""))
