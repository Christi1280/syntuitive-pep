import json
import os
import re
import unittest
from secrets import token_urlsafe
from time import time
from unittest.mock import patch
from urllib.parse import urlsplit
from app import create_app
from app.platform.commands import seed, sample, fixtures
from app.platform.models import Account, Audit, Definition, Edition, Assignment, Enrollment, Room, Sitting, Membership, Study, db
from app.data.activities import DECKS
from app.platform.activity import standing
from app.platform.builder import build
from app.platform.auth import issue_session
from app.assessment.scoring import normalize, summary

SECRET = "test only password"
URI = os.getenv("ACADEMY_TEST_URL", "sqlite://")


class Platform(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(dict(TESTING=True, SQLALCHEMY_DATABASE_URI=URI), local=True)
        with cls.app.app_context():
            seed(SECRET)

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():
            db.engine.dispose()

    def client(self, name=None):
        c = self.app.test_client()
        if name:
            with self.app.app_context():
                user = Account.query.filter_by(username=name).one()
                uid,nonce = user.get_id(),issue_session(user)
                db.session.commit()
            with c.session_transaction() as s:
                s["_user_id"],s["login_nonce"] = uid,nonce
        return c

    def post(self, c, path, status=303, **data):
        token = re.search(rb'name="csrf_token" value="([^"]+)"', c.get("/login").data)[1].decode()
        r = c.post(path, data=dict(csrf_token=token, **data))
        self.assertEqual(r.status_code, status, (path, r.data[:300]))
        return r

    def interrupt(self, client, path, **data):
        """Repeat an action after agreeing to close the unfinished work that the server lists."""
        question = self.post(client, path, 409, **data).data.decode()
        agreed = re.search(r'name="confirmed" value="([tc\d,]+)"', question)[1]
        return self.post(client, path, confirmed=agreed, **data)

    def test_academy_refresh(self):
        with self.app.app_context():
            before = (Definition.query.count(),Sitting.query.count(),Study.query.count())
            fixtures()
            self.assertEqual(before,(Definition.query.count(),Sitting.query.count(),Study.query.count()))
        c = self.client("river")
        self.assertIn(b"86.7%",c.get("/dashboard").data)
        self.assertIn(b"Measurement",c.get("/dashboard?view=analytics").data)
        self.assertIn(b"Awaiting marking",c.get("/dashboard?view=history&status=Awaiting+marking").data)
        self.assertIn(b"Grade 5 Mathematics",c.get("/practice",follow_redirects=True).data)
        self.assertIn(b"Measuring Area",c.get("/flashcards",follow_redirects=True).data)

    def test_multi_room(self):
        t,c = self.client("taylor"),self.client("independent")
        self.post(t,"/classrooms",title="Extra",grade=5)
        with self.app.app_context():
            room = Room.query.filter_by(title="Extra").one()
            rid,code = room.id,room.code
        data = json.dumps(dict(sample(),title="Units"))
        self.post(t,"/builder",data=data,room=[1,rid],action="publish")
        with self.app.app_context():
            links = Assignment.query.filter(Assignment.title.like("%Units")).all()
            self.assertEqual(len(links),2)
            url = "/resources/%s/start" % next(a.id for a in links if a.room_id==rid)
            did = db.session.get(Edition,links[0].edition_id).definition_id
        self.post(c,"/join",code=code)
        self.post(c,url,404)
        with self.app.app_context():
            member = Enrollment.query.filter_by(room_id=rid).one().id
        self.post(t,f"/classrooms/{rid}",action="approve",member=member)
        attempt = self.post(c,url,302).location
        self.assertEqual(c.get(attempt).status_code,200)
        self.interrupt(t,f"/builder/{did}",action="archive")
        self.post(c,url,404)
        self.assertEqual(c.get(attempt).status_code,404)

    def test_workspace_history(self):
        c = self.client("river")
        for kind,q in [("cards","Measuring"),("tests","Grade 5 Mathematics")]:
            result = c.get("/dashboard",query_string=dict(view="history",tab=kind,q=q,days=28))
            self.assertIn(b"Grade 5 Mathematics",result.data)
            self.assertNotIn(b"No activity here",result.data)
            self.assertIn(b"No activity here",c.get("/dashboard",query_string=dict(
                view="history",tab=kind,q="No matching title")).data)
        self.assertIn(b"Version ",c.get("/dashboard?view=history&tab=cards").data)
        self.assertNotIn(b"Version ",c.get("/dashboard?view=history&tab=cards&subject=literacy").data)
        self.assertIn(b"Review Answers",c.get("/dashboard?view=history&status=Completed").data)
        self.assertNotIn(b"Review Answers",c.get("/dashboard?view=history&status=In+progress").data)
        self.assertNotIn(b"Measuring Area",c.get("/dashboard?view=history&tab=cards&source=Syntech+Academy").data)

    def test_workspace_activity(self):
        from app.platform.activity import activity, decorate
        with self.app.app_context():
            uid = Account.query.filter_by(username="river").one().id
            tests,rounds = Sitting.query.filter_by(student_id=uid),Study.query.filter_by(student_id=uid)
            for span in ("4","12","all"):
                with self.app.test_request_context("/dashboard?span="+span):
                    entries = activity(tests,rounds)["periods"]
                    if span!="all":
                        self.assertEqual(len(entries),int(span))
                    self.assertEqual(sum(row[1] for row in entries),tests.filter(Sitting.completed.is_not(None)).count())
                    self.assertEqual(sum(row[2] for row in entries),rounds.filter(Study.completed.is_not(None)).count())
            link = Assignment.query.filter(Assignment.title.like("%Measuring Area")).first()
            deck = dict(db.session.get(Edition,link.edition_id).snapshot,link=link.id)
            self.assertEqual(decorate([deck],uid),dict(total=3,got=2,again=1))
        self.assertIn(b"No tests completed yet",self.client("kai4").get("/dashboard?view=analytics").data)

    def test_workspace_roles(self):
        c,t = self.client("river"),self.client("taylor")
        self.assertIn(b'id="account"',c.get("/dashboard").data)
        self.assertNotIn(b"Marking queue",c.get("/dashboard").data)
        self.assertIn(b"Marking queue",t.get("/dashboard").data)
        self.assertIn(b"River",t.get("/dashboard?view=marking&room=1").data)
        self.assertEqual(t.get("/dashboard?view=analytics&room=3").status_code,404)
        self.assertNotIn(b"River",self.client("ellis").get("/dashboard?view=marking").data)
        self.assertNotIn(b"River",t.get("/dashboard?view=analytics&subject=literacy").data)
        self.assertIn(b"space-race-frame",c.get("/game").data)
        self.assertNotIn(b"space-race-frame",c.get("/dashboard").data)
        self.assertEqual(c.post("/logout").status_code,400)

    def test_teacher_overview_scope(self):
        from app.platform.activity import marking_piles, register
        with self.app.app_context():
            room = db.session.get(Room,1)
            query = Sitting.query.join(Assignment,Assignment.id==Sitting.assignment_id).filter(Assignment.room_id==room.id)
            pending = [s for s in query if s.result and s.result["stats"]["pending"]]
            piles = marking_piles(query)
            self.assertTrue(pending)
            self.assertEqual(sum(p["count"] for p in piles),len(pending))
            self.assertEqual({p["room"] for p in piles},{room.id})
            self.assertIn(piles[0]["first"],{s.id for s in pending})
            others = [r.id for r in Room.query.filter(Room.id!=room.id)]
            rows = register([room.id])["rows"]
            self.assertEqual(list(rows),[room.id])
            self.assertEqual(len(rows[room.id]),14)
            self.assertGreater(sum(rows[room.id]),0)
            enrolled = Enrollment.query.filter_by(room_id=room.id).count()
            self.assertLessEqual(max(rows[room.id]),enrolled)
            self.assertEqual(register([])["rows"],{})
            self.assertNotIn(room.id,register(others)["rows"])
        self.assertNotIn(b"River",self.client("ellis").get("/dashboard").data)

    def test_student_directory(self):
        c = self.client("river")
        self.assertIn(b"My Classrooms",c.get("/dashboard").data)
        directory = c.get("/dashboard?view=rooms").data
        self.assertIn(b"Blue Bay Primary",directory)
        self.assertNotIn(b"Measuring Area",directory)
        self.assertIn(b"Measuring Area",c.get("/classrooms/1").data)
        self.assertNotIn(b"Measuring Area",c.get("/classrooms/1?tab=tests").data)
        self.assertIn("join=error",self.post(c,"/join",code="unknown").location)
        teacher = self.client("coach")
        self.post(teacher,"/classrooms",title="Second room",grade=5)
        with self.app.app_context():
            room = Room.query.filter_by(title="Second room").one()
            rid,code = room.id,room.code
        for _ in range(2):
            self.post(c,"/join",code=code)
        self.assertIn(b"Waiting for teacher approval",c.get("/dashboard?view=rooms").data)
        with self.app.app_context():
            mid = Enrollment.query.filter_by(room_id=rid).one().id
        self.post(teacher,f"/classrooms/{rid}",action="approve",member=mid)
        self.assertEqual(c.get("/dashboard?view=rooms").data.count(b"View Classroom"),2)
        self.assertIn(b"No",c.get("/dashboard?view=history&q=missing").data)

    def test_student_grade_and_history(self):
        c = self.client("river")
        self.assertIn(b"Measurement",c.get("/dashboard?view=analytics&grade=5").data)
        other = c.get("/dashboard?view=analytics&grade=4").data
        self.assertIn(b"Numeracy",other)
        self.assertNotIn(b"Measurement",other.split(b"Flashcard progress")[0])
        self.assertNotIn(b"Review Answers",c.get("/dashboard?view=history&status=Awaiting+marking").data)
        self.assertIn(b"No graded tests yet",self.client("independent").get("/dashboard").data)
        with self.app.app_context():
            from secrets import token_urlsafe
            account = Account(username="historytest",name="Test",role="student",grade=5,verified=True,password="disabled")
            db.session.add(account)
            db.session.flush()
            sample = Sitting.query.filter_by(assignment_id=1).first()
            for i in range(25):
                db.session.add(Sitting(student_id=account.id,edition_id=sample.edition_id,token=token_urlsafe(24),started=100+i))
            db.session.commit()
        history = self.client("historytest")
        url = "/dashboard?view=history&sort=old&subject=mathematics&status=In+progress"
        first,second = history.get(url).data, history.get(url+"&page=2").data
        self.assertIn(b"25 attempts", first)
        self.assertIn(b"sort=old",first)
        self.assertEqual(first.count(b"data-local="),20)
        self.assertEqual(second.count(b"data-local="),5)

    def test_accounts(self):
        c = self.client()
        self.assertEqual(c.post("/login").status_code,400)
        creds = dict(username="newstudent", password=SECRET)
        self.post(c,"/register",400,role="platform",**creds)
        self.post(c,"/register",role="student",name="Lee",email="guardian@example.org",grade=5,**creds)
        link = urlsplit(self.app.extensions["outbox"][-1][1]).path
        self.post(c,"/login",401,**creds)
        self.post(c,link,400)
        version = re.search(rb'name="version" value="([^"]+)"',c.get(link).data)[1].decode()
        self.post(c,link,400,consent="on",version=version)
        self.post(c,link,consent="on",version=version,guardian="Ana Lee",relationship="Parent")
        self.assertEqual(c.get(link).status_code,404)
        self.post(c,"/login",**creds)
        self.assertEqual(c.get("/dashboard").status_code,200)
        path = self.start(c)
        self.submit(c,path)
        cookie = c.get_cookie("session").value
        with c.session_transaction() as s:
            nonce = s["login_nonce"]
        self.assertEqual(c.get("/confirm/"+nonce).status_code,404)
        self.post(c,"/logout",302)
        replay = self.client()
        replay.set_cookie("session",cookie)
        self.assertEqual(replay.get("/dashboard").status_code,302)
        self.assertEqual(c.get(path+"/results").status_code,404)
        self.post(c,"/login",**creds)
        self.assertIn(path.encode(),c.get("/dashboard?view=history").data)
        self.assertEqual(c.get(path+"/results").status_code,200)
        other = self.client()
        self.post(other,"/recover",username="newstudent")
        reset = urlsplit(self.app.extensions["outbox"][-1][1]).path
        self.post(other,reset,password=SECRET+"2")
        self.assertEqual(c.get("/dashboard").status_code,302)
        self.post(other,"/login",401,**creds)
        self.post(other,"/login",username="newstudent",password=SECRET+"2")

    def test_boundaries(self):
        for name,path,status in [
            ("river","/admin",403),("river","/builder",403),("taylor","/school",403),
            ("ellis","/classrooms/1",404),("coach","/mark/1",404),
            ("independent","/classrooms/1",404),("principal","/mark/1",403)]:
            self.assertEqual(self.client(name).get(path).status_code,status,(name,path))
        self.post(self.client("independent"),"/resources/1/start",404)

    def test_cross_device(self):
        c = self.client("skye")
        path = self.start(c)
        self.assertEqual(c.get(path).status_code,200)
        with c.session_transaction() as session:
            csrf = session["grade_csrf_token"]
        change = dict(id="area",revision=1,flagged=True,values={"area.working":["Multiply the sides"]})
        payload = dict(action="save",current="area",changes=[change],generation=1)
        def save():
            return c.post(path+"/drafts",data=dict(grade_csrf_token=csrf,draft=json.dumps(payload)))
        self.assertEqual(save().status_code,200)
        other = self.client()
        self.post(other,"/login",username="skye",password=SECRET)
        page = other.get(path)
        self.assertIn(b'name="question" value="area"',page.data)
        self.assertIn(b"Multiply the sides",page.data)
        self.assertEqual(save().status_code,409)
        with self.app.app_context():
            row = Sitting.query.filter_by(token=path.split("/")[-1]).one()
            self.assertEqual(row.position,"area")
            self.assertTrue(row.answers[0].flagged)
        self.assertIn(b"Last 4 weeks",other.get("/dashboard?view=analytics").data)
        self.assertNotIn(b"Multiply the sides",self.client("ellis").get("/classrooms/3").data)

    def test_teacher_registration(self):
        c = self.client()
        creds = dict(username="newteacher",password=SECRET)
        self.post(c,"/register",role="teacher",name="<script>alert(1)</script>",email="teacher@example.org",**creds)
        link = urlsplit(self.app.extensions["outbox"][-1][1]).path
        self.post(c,link)
        self.post(c,"/login",**creds)
        page = c.get("/dashboard")
        self.assertIn(b"&lt;script&gt;",page.data)
        self.assertEqual(c.get("/classrooms/1").status_code,404)
        self.post(c,"/settings",action="security",confirm=SECRET+"modified",current=SECRET,password=SECRET+"modified")
        self.post(c,"/login",401,**creds)
        self.post(c,"/login",username="newteacher",password=SECRET+"modified")
        self.post(c,"/settings",action="deactivate",current=SECRET+"modified",deactivate="yes")
        self.post(c,"/login",401,username="newteacher",password=SECRET+"modified")

    def test_https_csrf(self):
        c = self.client()
        origin = "https://academy.example.org"
        response = c.get("/login",base_url=origin)
        self.assertEqual(response.headers["Referrer-Policy"], "strict-origin")
        token = re.search(rb'name="csrf_token" value="([^"]+)"', response.data)[1].decode()
        for referrer,status in [("https://other.example.org/",400),(origin+"/",303)]:
            r = c.post("/login",base_url=origin,headers={"Referer":referrer},
                       data=dict(username="river",password=SECRET,csrf_token=token))
            self.assertEqual(r.status_code,status)

    def start(self,c):
        c.get("/dashboard")
        with c.session_transaction() as s:
            token = s["grade_csrf_token"]
        return self.post(c,"/practice/papers/reading-garden-station/start",timer="on",grade_csrf_token=token).location

    def submit(self,c,path):
        self.assertEqual(c.get(path).status_code,200)
        with c.session_transaction() as s:
            token = s["grade_csrf_token"]
        for action in ["save","submit"]:
            changes = [dict(id="counts",revision=1,flagged=False,values={"counts.almond":["24"]})]
            payload = dict(action=action,current="counts",changes=changes if action=="save" else [],generation=1)
            r = c.post(path+"/drafts", data=dict(grade_csrf_token=token,draft=json.dumps(payload)))
            self.assertEqual(r.status_code,200)
        self.assertTrue(r.json["complete"])

    def test_school(self):
        p, t = self.client("principal"), self.client("coach")
        self.post(p,"/school",action="invite",username="coach")
        with self.app.app_context():
            mid = Membership.query.filter_by(status="invited").one().id
        self.post(self.client("ellis"),f"/membership/{mid}",404)
        self.assertIn(b"Accept invitation", t.get("/dashboard?view=rooms").data)
        self.post(t,f"/membership/{mid}")
        self.assertIn(b"Awaiting school approval", t.get("/dashboard?view=rooms").data)
        self.post(self.client("director"),"/school",404,action="approve",member=mid)
        self.post(p,"/school",action="approve",member=mid)
        self.post(t,"/classrooms",school=1,title="Private",grade=4)
        self.post(p,"/school",action="remove",member=mid)
        self.post(t,"/classrooms",403,school=1,title="Private",grade=4)
        self.post(p,"/school",404,action="archive",room=3)
        setup = self.post(p,"/school",200,action="provision",authority="yes",name="Alex",grade=4,username="alex4")
        link = re.search(rb'/confirm/[A-Za-z0-9_-]+',setup.data)[0].decode()
        managed = self.client()
        self.post(managed,link,password=SECRET)
        # The school picks the start of the username and the digits after it are added, so it cannot test for taken names.
        name = re.search(rb"Set password for (alex4-\d{4})<",setup.data)[1].decode()
        self.post(managed,"/login",username=name,password=SECRET)
        with self.app.app_context():
            uid = Account.query.filter_by(username=name).one().id
        self.post(self.client("director"),"/school",404,action="recover",student=uid)
        self.post(p,"/school",200,action="recover",student=uid)
        self.assertEqual(managed.get("/dashboard").status_code,302)
        admin = self.client("platform")
        self.post(admin,"/admin",action="toggle",user=uid)
        with self.app.app_context():
            self.assertFalse(db.session.get(Account,uid).enabled)

    def test_flashcards(self):
        c = self.client()
        self.post(c,"/login",username="river",password=SECRET)
        deck = DECKS["g5-mathematics-area"]
        ids = [i["id"] for i in deck["cards"]]
        with self.app.app_context():
            row = Study.query.filter_by(deck=deck["id"],assignment_id=None).one()
            body = dict(id=row.id,revision=row.revision,state=row.state)
        body["state"]["ratings"][ids[2]]="again"
        token = re.search(rb'name="csrf_token" value="([^"]+)"', c.get("/login").data)[1].decode()
        for expected in (200,409):
            r = c.post("/study/"+deck["id"],json=body,headers={"X-CSRFToken":token})
            self.assertEqual(r.status_code,expected)
        self.post(c,"/logout",302)
        self.post(c,"/login",username="river",password=SECRET)
        html = c.get("/continue/"+deck["id"],follow_redirects=True).data
        self.assertIn((json.dumps(ids[2])+': "again"').encode(),html)

    def test_teacher_cards(self):
        c,t = self.client("river"),self.client("taylor")
        data = dict(grade=5,subject="mathematics",title="Fractions",theme="Numbers",
                    questions=[dict(prompt="Half",answer="1/2")])
        draft = self.post(t,"/builder?kind=cards",data=json.dumps(data),action="save").location
        self.assertEqual(self.client("ellis").get(draft).status_code,404)
        self.assertEqual(c.get(draft).status_code,403)
        self.assertNotIn(b"Fractions",c.get("/classrooms/1").data)
        self.post(t,draft,400,data=json.dumps(data),room=3,action="publish")
        self.post(t,draft,data=json.dumps(data),room=1,action="publish")
        with self.app.app_context():
            aid,deck = db.session.query(Assignment.id,Edition.snapshot).join(Edition).filter(
                Assignment.title.like("%Fractions")).one()
        path = "/flashcards/"+deck["id"]+"?resource="+str(aid)
        self.assertEqual(c.get(path).status_code,200)
        for name in ("skye","kai4",None):
            self.assertEqual(self.client(name).get(path).status_code,404)
        token = re.search(rb'name="csrf_token" value="([^"]+)"', c.get("/login").data)[1].decode()
        ids = [i["id"] for i in deck["cards"]]
        state = dict(version=deck["version"],order=ids,index=0,done=True,practice=False,ratings=dict.fromkeys(ids,"got"))
        for expected in (200,409):
            r = c.post(path.replace("flashcards","study"),json=dict(state=state),headers={"X-CSRFToken":token})
            self.assertEqual(r.status_code,expected)
        self.assertIn(b"1 rated",t.get("/classrooms/1?tab=performance").data)
        data["questions"][0]["answer"]="one half"
        self.post(t,draft,data=json.dumps(data),room=1,action="publish")
        self.assertEqual(c.get(path).status_code,404)
        with self.app.app_context():
            link = Assignment.query.filter(Assignment.title.like("%Fractions"),Assignment.published.is_(True)).one()
            new = path.split("=")[0]+"="+str(link.id)
            self.assertNotEqual(db.session.get(Edition,link.edition_id).snapshot["version"],deck["version"])
            self.assertEqual(Study.query.filter_by(assignment_id=aid).count(),1)
        self.assertIn(b'"overall": {}',c.get(new).data)
        self.post(t,draft,action="archive")
        self.assertEqual(c.get(new).status_code,404)

    def test_concurrent_resource(self):
        t,c = self.client("taylor"),self.client("river")
        self.post(t,"/builder",data=json.dumps(dict(sample(),title="Geometry")),room=1,action="publish")
        with self.app.app_context():
            aid = Assignment.query.filter(Assignment.title.like("%Geometry")).one().id
        url = f"/resources/{aid}/start"
        if URI.startswith("postgresql"):
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(2) as pool:
                paths = list(pool.map(lambda client:self.post(client,url,302).location,
                                      [c,self.client("river")]))
            self.assertEqual(paths[0],paths[1])
        path = self.post(c,url,302).location
        self.assertEqual(path,self.post(c,url,302).location)
        self.post(self.client("skye"),url,404)

    def test_admin_and_notices(self):
        admin, c = self.client("platform"), self.client("river")
        self.assertIn(b"Service health",admin.get("/admin").data)
        username = "staffmember"
        self.post(c,"/register",role="teacher",username=username,password=SECRET,
                  name="Staff",email="staff@example.org")
        self.post(c,urlsplit(self.app.extensions["outbox"][-1][1]).path)
        self.post(admin,"/admin",action="appoint",username=username,school=1)
        self.post(c,"/login",username=username,password=SECRET)
        self.assertIn(b"Blue Bay Primary",c.get("/school").data)
        with self.app.app_context():
            uid = Account.query.filter_by(username=username).one().id
        self.post(admin,"/admin",action="revoke",user=uid)
        self.assertEqual(c.get("/school").status_code,302)
        self.post(c,"/login",username=username,password=SECRET)
        self.assertEqual(c.get("/school").status_code,403)
        student = self.client("river")
        self.assertEqual(student.get("/notifications").status_code,404)
        for status in (404,200):
            self.post(admin,"/admin",action="content",slug="g5-mathematics-area")
            self.assertEqual(student.get("/continue/g5-mathematics-area",follow_redirects=True).status_code,status)

    def test_builder_types(self):
        data = sample()
        types = [("choice","2",["2"]),("multiple","1,3",["1","3"]),("boolean","true",["true"]),
                 ("number","6",["6.0"]),("short","blue|red",["Red"]),("blank","test",["Test"])]
        written = data["questions"].pop()
        data["questions"] = [dict(data["questions"][0],kind=k,answer=a,choices="one\ntwo\nthree")
                             for k,a,_ in types]+[written]
        c = self.client("taylor")
        self.post(c,"/builder",200,data=json.dumps(data),action="preview")
        paper = build(data,"example")
        answers = {q["id"]+".answer":normalize(q["fields"][0],values)
                   for q,(_,_,values) in zip(paper["questions"],types)}
        answers["q07.answer"]="My reasoning"
        result = summary(paper,answers)
        self.assertEqual((result["marks"],result["pending"]),(6,2))
        data["questions"][0]["answer"]="8"
        self.post(c,"/builder",400,data=json.dumps(data),action="publish")

    def test_timer(self):
        c = self.client("robin")
        path = self.start(c)
        c.get(path)
        self.post(c,"/logout",302)
        with self.app.app_context():
            deadline = Sitting.query.filter_by(token=path.split("/")[-1]).one().deadline
        app = self.app
        if URI.startswith("postgresql"):
            app = create_app(dict(TESTING=True, SQLALCHEMY_DATABASE_URI=URI),local=True)
        other = app.test_client()
        self.post(other,"/login",username="robin",password=SECRET)
        store = app.extensions["assessment_attempts"]
        original = store.clock
        try:
            store.clock = lambda: deadline-1
            self.assertEqual(other.get(path).status_code,200)
            store.clock = lambda: deadline+1
            self.assertIn("/results",other.get(path).location)
            with app.app_context():
                row = Sitting.query.filter_by(token=path.split("/")[-1]).one()
                self.assertTrue(row.expired)
                self.assertEqual(row.deadline,deadline)
        finally:
            store.clock = original
            if app is not self.app:
                with app.app_context():
                    db.engine.dispose()

    def test_obsolete_routes(self):
        t,c = self.client("taylor"),self.client("river")
        self.post(t,"/classrooms/1/assign",404,action="publish")
        self.post(c,"/assignments/1/start",404)
        for view in ("home","history","analytics","tests","cards","rooms","games"):
            response = c.get("/dashboard?view="+view)
            self.assertEqual(response.status_code,200)
            self.assertNotIn(b"assignment",response.data.lower())
        self.post(c,"/settings",action="profile",grade=5,name="River")
        self.assertEqual(c.get("/dashboard").status_code,200)
        self.post(c,"/settings",400,action="deactivate",current=SECRET,deactivate="yes")

    def test_throttle(self):
        c = self.client()
        c.environ_base["REMOTE_ADDR"] = "192.0.2.4"
        for _ in range(15):
            self.post(c,"/recover",username="missing")
        self.post(c,"/recover",429,username="missing")
        self.post(c,"/recover",username="different")

    def test_membership(self):
        t, c = self.client("coach"), self.client("independent")
        self.post(t,"/classrooms",title="Club",grade=5)
        with self.app.app_context():
            room = Room.query.filter_by(title="Club").one()
            rid,code = room.id, room.code
        self.post(c,"/join",code=code)
        with self.app.app_context():
            member = Enrollment.query.filter_by(room_id=rid).one().id
        url = f"/classrooms/{rid}"
        for action,status in [("approve",200),("remove",404)]:
            self.post(t,url,action=action,member=member)
            self.assertEqual(c.get(url).status_code,status)

    def test_teacher_resource_headings(self):
        from app.platform.builder import heading
        data = dict(grade=6, subject="language-arts", title="")
        self.assertEqual(heading(data), "Grade 6 Language Arts Practice Test")
        self.assertEqual(heading(data, "cards"), "Grade 6 Language Arts Flashcard Set")
        for title in ("Poetry", "Grade 6 Language Arts — Poetry"):
            data["title"] = title
            self.assertEqual(heading(data, "cards"), "Grade 6 Language Arts — Poetry")

    def test_workspace_safety(self):
        t = self.client("taylor")
        self.post(t,"/settings",409,action="deactivate",current=SECRET,deactivate="yes")
        self.assertEqual(t.get("/dashboard").status_code,200)
        self.assertEqual(t.get("/settings?settings=Security").status_code,200)
        with self.app.app_context():
            row = Sitting.query.join(Assignment).filter(Assignment.room_id==1,
                Sitting.result["stats"]["pending"].as_integer()>0).first()
            url = f"/mark/{row.id}"
        self.assertNotIn(b"How many square metres",t.get(url).data)
        self.assertIn(b"How many square metres",t.get(url+"?review=1").data)
        self.assertEqual(self.client("ellis").get(url+"?review=1").status_code,404)
        self.assertEqual(self.client("river").get(url).status_code,403)
        self.assertEqual(t.get("/dashboard?view=marking&room=3").status_code,404)
        self.post(t,"/settings?settings=Security",400,action="security",current=SECRET,password="short",confirm="short")
        draft = dict(sample(),title="Staged revision")
        path = self.post(t,"/builder",action="save",data=json.dumps(draft)).location
        self.post(t,path,action="publish",room=1,data=json.dumps(draft))
        self.assertNotIn(b'data-status="Unpublished changes"',t.get("/dashboard?view=tests").data)
        draft["questions"][0]["prompt"]="Updated prompt"
        self.post(t,path,action="save",data=json.dumps(draft))
        self.assertIn(b'data-status="Unpublished changes"',t.get("/dashboard?view=tests").data)
        self.assertIn(b"Earlier version",t.get("/classrooms/1?tab=tests").data)
        self.assertEqual(self.client("ellis").get(path).status_code,404)

    def test_learning_indicator_thresholds(self):
        for scores,level in [([80]*3,"Performing well"),([79.9]*3,"Making progress"),([60]*3,"Making progress"),
                             ([59.9]*3,"Needs support"),([0]*3,"Needs support"),([100]*2,"Insufficient data"),([],"Insufficient data")]:
            with self.subTest(scores=scores):
                self.assertEqual(standing(sum(scores),len(scores))["level"],level)
        # The level agrees with the average on screen, which has one decimal.
        self.assertEqual(standing(239.9,3),dict(average=80.0,count=3,level="Performing well"))

    def indicator_room(self, name, tests):
        """Share new tests with a new student in a new classroom. Return the ids and a way to read the indicator."""
        t = self.client("taylor")
        self.post(t,"/classrooms",title=name,grade=5)
        with self.app.app_context():
            rid = Room.query.filter_by(title=name).one().id
            pupil = Account(username=name.lower(),name=name+" Pupil",role="student",grade=5,password="disabled",verified=True)
            db.session.add(pupil)
            db.session.flush()
            uid = pupil.id
            db.session.add(Enrollment(room_id=rid,student_id=uid,status="active"))
            db.session.commit()
        for title,subject in tests:
            self.share_test(t,rid,name+" "+title,subject)
        def row(query=""):
            html = t.get(f"/classrooms/{rid}?tab=performance{query}").get_data(as_text=True)
            return " ".join(re.sub(r"<[^>]+>"," ",re.search(r'<td class="n" data-label="Tests">.*?<td class="n rounds"',html,re.S)[0]+">").split())
        return t,rid,uid,row

    def share_test(self, t, rid, title, subject="mathematics", did=0, **changes):
        data = dict(sample(),title=title,subject=subject,**changes)
        for q in data["questions"]:
            q["topic"] = q["topic"] if subject=="mathematics" else ""
        self.post(t,f"/builder/{did}" if did else "/builder",action="publish",room=rid,data=json.dumps(data))

    def sit(self, uid, rid, title, score=None, pending=0, attempted=2, done=True, days=0):
        """Add an attempt at the version of a test that is shared now."""
        with self.app.app_context():
            link = Assignment.query.filter(Assignment.room_id==rid,Assignment.published.is_(True),
                                           Assignment.title.endswith(title)).one()
            stats = dict(score=score,pending=pending,attempted=attempted,earned=0,marked=0,count=2,counts={})
            end = time()-days*86400
            db.session.add(Sitting(token=token_urlsafe(),student_id=uid,edition_id=link.edition_id,assignment_id=link.id,
                started=end-60,completed=end if done else None,
                result=dict(stats=stats,strands=[],unclassified=dict(count=0)) if done else None))
            db.session.commit()

    def test_learning_indicators_need_different_tests(self):
        t,rid,uid,row = self.indicator_room("Distinct",[(x,"mathematics") for x in ("Alpha","Beta","Gamma")])
        for _ in range(3):
            self.sit(uid,rid,"Alpha",90,days=50)
        self.assertEqual(row(),"3 90% Insufficient data 1 of 3 different tests")
        # A new version is still the same test, and its result replaces the older one.
        with self.app.app_context():
            link = Assignment.query.filter_by(room_id=rid,published=True).filter(Assignment.title.endswith("Alpha")).one()
            did = db.session.get(Edition,link.edition_id).definition_id
        self.share_test(t,rid,"Distinct Alpha",did=did,minutes=30)
        with self.app.app_context():
            self.assertEqual(Edition.query.filter_by(definition_id=did).count(),2)
        self.sit(uid,rid,"Alpha",60,days=40)
        self.sit(uid,rid,"Beta",90,days=39)
        self.assertEqual(row(),"5 75% Insufficient data 2 of 3 different tests")
        # None of these is eligible: no answers, waiting for marks, or never submitted.
        self.sit(uid,rid,"Gamma",0,attempted=0,days=5)
        self.sit(uid,rid,"Gamma",None,pending=2,days=4)
        self.sit(uid,rid,"Gamma",done=False,days=3)
        self.assertIn("75% Insufficient data 2 of 3 different tests",row())
        self.sit(uid,rid,"Gamma",90,days=2)
        self.assertEqual(row(),"8 80% Performing well")
        # The latest eligible attempt is used, so later ineligible attempts change nothing.
        self.sit(uid,rid,"Beta",30,days=1)
        self.assertEqual(row(),"9 60% Making progress")
        self.sit(uid,rid,"Beta",None,pending=2)
        self.sit(uid,rid,"Beta",0,attempted=0)
        self.assertEqual(row(),"11 60% Making progress")
        # Filters choose the attempts first. Alpha falls outside the last four weeks.
        self.assertEqual(row("&span=4"),"6 60% Insufficient data 2 of 3 different tests")
        self.assertEqual(row("&span=4&subject=mathematics"),row("&span=4"))
        self.assertEqual(row("&span=12"),row())
        # Every attempt stays in the results.
        with self.app.app_context():
            self.assertEqual(Sitting.query.filter_by(student_id=uid).count(),12)
        one = t.get(f"/classrooms/{rid}?student={uid}").get_data(as_text=True)
        for score in ("90%","60%","30%"):
            self.assertIn(score,one[one.index('data-title="Results"'):])

    def test_learning_indicator_equal_times(self):
        _,rid,uid,row = self.indicator_room("Tied",[("Alpha","mathematics")])
        with patch(__name__+".time",return_value=time()):
            self.sit(uid,rid,"Alpha",20)
            self.sit(uid,rid,"Alpha",70)
        self.assertIn("70%",row())

    def test_learning_indicator_expiry_and_release(self):
        """Take real attempts through the routes: time runs out, then the teacher releases marks."""
        t,rid,uid,row = self.indicator_room("Expiry",[("Alpha","mathematics")])
        c = self.client("expiry")
        def run_out(answers):
            with self.app.app_context():
                aid = Assignment.query.filter_by(room_id=rid,published=True).one().id
            path = self.post(c,f"/resources/{aid}/start",302,timer="on").location
            token = path.split("/")[-1]
            c.get(path)
            with c.session_transaction() as s:
                csrf = s["grade_csrf_token"]
            changes = [dict(id=q,revision=1,flagged=True,values={q+".answer":[value]}) for q,value in answers.items()]
            draft = json.dumps(dict(action="save",current="q01",changes=changes,generation=1))
            self.assertEqual(c.post(path+"/drafts",data=dict(grade_csrf_token=csrf,draft=draft)).status_code,200)
            with self.app.app_context():
                sitting = Sitting.query.filter_by(token=token).one()
                sitting.started,sitting.deadline = time()-120,time()-60
                db.session.commit()
                return sitting.id
        # Flagged questions and empty boxes are not answers.
        blank = run_out({"q01":" ","q02":""})
        self.assertEqual(row(),"1 None yet Insufficient data 0 of 3 different tests")
        run_out({"q01":"6"})
        # One of three marks. The unanswered written question is not waiting for the teacher.
        self.assertEqual(row(),"2 33.3% Insufficient data 1 of 3 different tests")
        written = run_out({"q01":"6","q02":"Multiply the sides."})
        self.assertEqual(row(),"3 33.3% Insufficient data 1 of 3 different tests")
        self.post(t,f"/mark/{written}",action="finalize",comment="",**{"q02.answer":2})
        self.assertIn("33.3%",row())
        self.post(t,f"/mark/{written}",action="release",comment="",**{"q02.answer":2})
        self.assertEqual(row(),"3 100% Insufficient data 1 of 3 different tests")
        with self.app.app_context():
            self.assertTrue(all(db.session.get(Sitting,i).expired for i in (blank,written)))

    def test_learning_indicators_scope(self):
        t,rid,uid,row = self.indicator_room("Indicator",[(f"{x} {s}",s) for s in ("mathematics","language-arts")
                                                         for x in ("Alpha","Beta","Gamma")])
        for x in ("Alpha","Beta","Gamma"):
            self.sit(uid,rid,x+" mathematics",90)
        self.assertEqual(row(),"3 90% Performing well")
        for x in ("Alpha","Beta"):
            self.sit(uid,rid,x+" language-arts",40)
        # Three different tests in all, but only two in Language Arts.
        self.assertNotIn("Language Arts",row())
        self.assertIn("Insufficient data 2 of 3 different tests",row("&subject=language-arts"))
        self.sit(uid,rid,"Gamma language-arts",40)
        self.assertEqual(row(),"6 65% Making progress Language Arts 40%")
        self.assertIn("90% Performing well",row("&subject=mathematics"))
        self.assertIn("40% Needs support",row("&subject=language-arts"))
        page = f"/classrooms/{rid}?tab=performance"
        one = t.get(f"/classrooms/{rid}?student={uid}").get_data(as_text=True)
        table = re.search(r'<table class="records levels">.*?</table>',one,re.S)[0]
        self.assertEqual(re.findall(r'class="state [^"]+">([^<]+)',table),["Making progress","Needs support","Performing well"])
        self.assertIn("not an official PEP classification",one)
        # Only the classroom's own teacher can reach them.
        for other in ("ellis","principal","platform"):
            self.assertIn(self.client(other).get(page).status_code,(403,404))
        labels = ("Needs support","Making progress","Performing well","Insufficient data")
        views = {"indicator":[page,f"/classrooms/{rid}?student={uid}","/dashboard","/dashboard?view=analytics","/dashboard?view=history","/dashboard?view=tests"],
                 "principal":["/school"]+["/school?view="+v for v in ("teachers","classrooms","students")],
                 "platform":["/admin","/admin?view=accounts","/admin?view=classrooms"]}
        for name,paths in views.items():
            c = self.client(name)
            for path in paths:
                r = c.get(path)
                self.assertEqual(r.status_code,200,path)
                for label in labels:
                    self.assertNotIn(label.encode(),r.data,(name,path))

    def test_tests_start_untimed(self):
        t,c = self.client("taylor"),self.client("river")
        self.assertIn(b'<option value="optional">Optional timer</option><option value="timed">',t.get("/builder").data)
        def deadline(path):
            with self.app.app_context():
                return Sitting.query.filter_by(token=path.split("/")[-1]).one().deadline
        for choice,timed in [({},False),({"timer":"on"},True)]:
            self.post(t,"/builder",action="publish",room=1,data=json.dumps(dict(sample(),title=f"Timer {timed}")))
            with self.app.app_context():
                aid = Assignment.query.order_by(Assignment.id.desc()).first().id
            path = self.post(c,f"/resources/{aid}/start",302,**choice).location
            self.assertEqual(deadline(path) is not None,timed)

    def test_teacher_distribution_and_timing(self):
        t, c = self.client("taylor"), self.client("river")
        self.post(t,"/classrooms",title="Parallel room",grade=5)
        with self.app.app_context():
            rid = Room.query.filter_by(title="Parallel room").one().id
        other = f"/classrooms/{rid}?tab=tests"
        self.assertNotIn("timing",build(dict(sample(),timing="optional"),"legacy"))
        for timing in ("timed","untimed"):
            data = dict(sample(),timing=timing,title=timing)
            self.post(t,"/builder",action="publish",room=1,data=json.dumps(data))
            with self.app.app_context():
                link = Assignment.query.order_by(Assignment.id.desc()).first()
                did = db.session.get(Edition,link.edition_id).definition_id
                aid = link.id
            self.post(t,other,action="share",document=did)
            self.post(self.client("ellis"),"/classrooms/3",404,action="share",document=did)
            self.post(t,other,404,action="unshare",link=aid)
            path = self.post(c,f"/resources/{aid}/start",302,timer="on" if timing=="untimed" else "").location
            with self.app.app_context():
                self.assertEqual(Sitting.query.filter_by(token=path.split("/")[-1]).one().deadline is not None,timing=="timed")
            self.interrupt(t,"/classrooms/1",action="unshare",link=aid)
            self.post(c,f"/resources/{aid}/start",404)
            with self.app.app_context():
                self.assertTrue(Assignment.query.filter_by(room_id=rid,edition_id=db.session.get(Assignment,aid).edition_id,published=True).one())
                self.assertTrue(Sitting.query.filter_by(assignment_id=aid).one())
        self.post(t,"/builder",400,action="save",data=json.dumps(dict(sample(),timing="invalid")))
        self.assertIn(b"View Progress",t.get("/dashboard?view=analytics&room=1").data)
        self.assertEqual(t.get("/classrooms/1?student=9").status_code,404)

    def test_publication(self):
        t, c = self.client("taylor"), self.client("river")
        doc = sample()
        self.post(t,"/builder",data=json.dumps(doc),room=1,action="publish")
        with self.app.app_context():
            a = Assignment.query.order_by(Assignment.id.desc()).first()
            did = db.session.get(Edition,a.edition_id).definition_id
            url = f"/resources/{a.id}/start"
        path = self.post(c,url,302).location
        self.assertEqual(self.post(c,url,302).location,path)
        self.assertEqual(self.client("kai4").get(path).status_code,404)
        html = c.get(path).data
        self.assertIn(b"Grade 5 Mathematics",html)
        self.assertNotIn(b"Multiply the two side lengths",html)
        with c.session_transaction() as s:
            csrf = s["grade_csrf_token"]

        def send(action,gen,changes=[]):
            payload = dict(action=action,current="q01",changes=changes,generation=gen)
            return c.post(path+"/drafts",data=dict(grade_csrf_token=csrf,draft=json.dumps(payload)))
        changes = [dict(id=q,revision=1,flagged=True,values={q+".answer":[answer]})
                   for q,answer in [("q01","6"),("q02","Measure both sides")]]
        self.assertEqual(send("save",1,changes).status_code,200)
        self.assertIn(b"Measure both sides",c.get(path).data)
        self.assertEqual(send("submit",1).status_code,409)
        for _ in range(2):
            self.assertTrue(send("submit",2).json["complete"])
        self.assertNotEqual(path,self.post(c,url,302).location)
        with self.app.app_context():
            sid = Sitting.query.filter_by(token=path.split("/")[-1]).one().id
        marks = {"q02.answer":2,"comment":"Great reasoning"}
        self.post(t,f"/mark/{sid}",400,action="finalize",**{"q02.answer":3})
        for action,status in [("release",409),("save",303),("finalize",303),("release",303)]:
            self.assertEqual(c.get(path+"/review").status_code,403)
            self.assertNotIn(b"Review Answers",c.get(path+"/results").data)
            self.assertNotIn(b"Great reasoning",c.get(path+"/results").data)
            self.post(t,f"/mark/{sid}",status,action=action,**marks)
        self.assertIn(b"Great reasoning",c.get(path+"/results").data)
        self.assertEqual(c.get(path+"/review").status_code,200)
        self.assertIn(b"Class performance",t.get("/classrooms/1?tab=performance").data)
        doc["title"]="Second revision"
        self.interrupt(t,f"/builder/{did}",room=1,data=json.dumps(doc),action="publish")
        with patch("app.assessment.scoring.mark_question",side_effect=AssertionError("Regraded history")):
            self.assertIn(b"Grade 5 Mathematics",c.get(path+"/review").data)
        marks.update({"q02.answer":1,"comment":"Revised feedback"})
        self.post(t,f"/mark/{sid}",action="finalize",**marks)
        self.assertIn(b"Great reasoning",c.get(path+"/results").data)
        self.post(t,f"/mark/{sid}",action="release",**marks)
        self.assertIn(b"Revised feedback",c.get(path+"/results").data)
        with self.app.app_context():
            self.assertEqual(db.session.get(Sitting,sid).result["stats"]["earned"],2)

    def test_administration_sections(self):
        p,s = self.client("platform"),self.client("principal")
        for client,path,views in [(p,"/admin","schools resources classrooms accounts audit"),(s,"/school","teachers classrooms students profile")]:
            for view in ["home",*views.split()]:
                self.assertEqual(client.get(f"{path}?view={view}").status_code,200,(path,view))
            self.assertEqual(client.get(path+"?view=unknown").status_code,404)
            self.assertEqual(self.client("taylor").get(f"{path}?view={views.split()[0]}").status_code,403)
        found = p.get("/admin?view=accounts&q=RIVER&role=student").data
        self.assertIn(b"river",found)
        self.assertNotIn(b"kai4",found)
        self.assertNotIn(b"kai4",p.get("/admin?view=accounts&q=%25").data)

    def test_error_pages(self):
        c = self.client()
        page = c.get("/missing",headers={"Accept":"text/html"})
        self.assertEqual(page.status_code,404)
        self.assertIn(b"doesn\xe2\x80\x99t lead anywhere",page.data)
        page = self.post(c,"/register",400,username="new-person",role="student",name="Asha",email="wrong",grade=5,password="long enough password")
        self.assertIn(b"new-person",page.data)
        self.assertNotIn(b"long enough password",page.data)
        with self.app.app_context():
            self.assertFalse(Account.query.filter_by(username="new-person").first())
        with patch.dict(self.app.config,TESTING=False,PROPAGATE_EXCEPTIONS=False), \
             patch("app.platform.dashboards.student_view",side_effect=RuntimeError("private detail")), \
             self.assertLogs(self.app.logger,"ERROR"):
            page = self.client("river").get("/dashboard",headers={"Accept":"text/html"})
        self.assertEqual(page.status_code,500)
        self.assertNotIn(b"private detail",page.data)
        with self.app.app_context():
            entry = Audit.query.order_by(Audit.id.desc()).first()
            self.assertEqual(entry.action,"Server error in portal.dashboard")
            self.assertIsNone(entry.actor_id)
