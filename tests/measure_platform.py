"""Exercise real requests against an empty, disposable local PostgreSQL database."""
import os
import secrets
from statistics import median
from time import perf_counter, time

from sqlalchemy import event
from sqlalchemy.engine import make_url
from app import create_app
from app.platform.commands import seed
from app.platform.auth import issue_session
from app.platform.models import Account, Assignment, Enrollment, Sitting, Response, db
from app.platform.storage import calculate, restore, answers

uri = os.environ["ACADEMY_TEST_URL"]
url = make_url(uri)
if url.host not in ("localhost", "127.0.0.1") or not url.database.startswith("academy_test_"):
    raise RuntimeError("Use an empty local academy_test_ database")
app = create_app(dict(TESTING=True,SQLALCHEMY_DATABASE_URI=uri),local=True)
queries = []


def count(*args):
    queries.append(1)


with app.app_context():
    seed(secrets.token_urlsafe())
    users = {u.username:(u.get_id(),issue_session(u)) for u in Account.query.all()}
    river = Account.query.filter_by(username="river").one()
    edition = Sitting.query.filter_by(assignment_id=1).first().edition
    paper = restore(edition)
    secret = river.password
    learners = [river]
    for i in range(29):
        user = Account(username=f"fiction{i}",name=f"Learner {i}",role="student",
                       password=secret,grade=5,verified=True)
        db.session.add(user)
        db.session.flush()
        db.session.add(Enrollment(room_id=1,student_id=user.id,status="active"))
        learners.append(user)
    for i in range(12):
        start = time() - (i+1)*86400
        a = Assignment(room_id=1,edition_id=edition.id,title=f"Practice {i}",starts=start,published=True)
        db.session.add(a)
        db.session.flush()
        for j, user in enumerate(learners):
            row = Sitting(student_id=user.id,assignment_id=a.id,edition_id=edition.id,
                          token=secrets.token_urlsafe(),started=start+60*j,completed=start+60*j+600)
            row.answers=[Response(question="q01",values_map={"q01.answer":str(5+(j+i)%3)},
                                  flagged=False,revision=1)]
            calculate(row,paper,answers(row))
            db.session.add(row)
    db.session.commit()
    event.listen(db.engine,"before_cursor_execute",count)

for name,path in [("river","/dashboard"),("river","/dashboard?view=analytics"),
                  ("taylor","/dashboard"),("taylor","/classrooms/1"),("principal","/school")]:
    client = app.test_client()
    with client.session_transaction() as s:
        s["_user_id"],s["login_nonce"]=users[name]
    times = []
    for i in range(11):
        queries.clear()
        start = perf_counter()
        response = client.get(path)
        assert response.status_code==200, response.status_code
        times.append((perf_counter()-start)*1000)
    print(name,path,"median ms",round(median(times[1:]),1),"max ms",round(max(times[1:]),1),"queries",len(queries))
