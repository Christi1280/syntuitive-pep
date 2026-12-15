import json
import os
import re
import unittest
from urllib.parse import urlsplit
from app import create_app
from app.platform.commands import seed, sample
from app.platform.models import Account, Edition, Assignment, Enrollment, Room, Sitting, Membership, Study, db
from app.data.activities import DECKS

SECRET = "test only password"
URI = os.getenv("ACADEMY_TEST_URL", "sqlite://")


class Platform(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(dict(TESTING=True, SQLALCHEMY_DATABASE_URI=URI), local=True)
        with cls.app.app_context():
            seed(SECRET)
            cls.users = {u.username:u.get_id() for u in Account.query.all()}

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():
            db.engine.dispose()

    def client(self, name=None):
        c = self.app.test_client()
        if name:
            with c.session_transaction() as s:
                s["_user_id"] = self.users[name]
        return c

    def post(self, c, path, status=303, **data):
        token = re.search(rb'name="csrf_token" value="([^"]+)"', c.get("/login").data)[1].decode()
        r = c.post(path, data=dict(csrf_token=token, **data))
        self.assertEqual(r.status_code, status, (path, r.data[:300]))
        return r

    def test_accounts(self):
        c = self.client()
        self.assertEqual(c.post("/login").status_code,400)
        creds = dict(username="newstudent", password=SECRET)
        self.post(c,"/register",400,role="platform",**creds)
        self.post(c,"/register",role="student",name="Lee",email="guardian@example.org",grade=5,**creds)
        link = urlsplit(self.app.extensions["outbox"][-1][1]).path
        self.post(c,"/login",401,**creds)
        self.post(c,link,400)
        self.post(c,link,consent="on")
        self.assertEqual(c.get(link).status_code,404)
        self.post(c,"/login",**creds)
        self.assertEqual(c.get("/dashboard").status_code,200)
        path = self.start(c)
        self.submit(c,path)
        self.post(c,"/logout",302)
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
        self.post(self.client("independent"),"/assignments/2/start",404)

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
        self.post(t,f"/membership/{mid}")
        self.post(self.client("director"),"/school",404,action="approve",member=mid)
        self.post(p,"/school",action="approve",member=mid)
        self.post(t,"/classrooms",school=1,title="Private",grade=4)
        self.post(p,"/school",action="remove",member=mid)
        self.post(t,"/classrooms",403,school=1,title="Private",grade=4)
        self.post(p,"/school",404,action="archive",room=3)
        self.post(p,"/school",200,action="provision",authority="yes",name="Alex",grade=4,username="alex4")
        with self.app.app_context():
            uid = Account.query.filter_by(username="alex4").one().id
        self.post(self.client("director"),"/school",404,action="recover",student=uid)
        admin = self.client("platform")
        self.post(admin,"/admin",action="toggle",user=uid)
        with self.app.app_context():
            self.assertFalse(db.session.get(Account,uid).enabled)

    def test_flashcards(self):
        c = self.client("river")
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

    def test_assigned_cards(self):
        c,t = self.client("river"),self.client("taylor")
        key = "g5-mathematics-area"
        self.post(t,"/classrooms/1/assign",resource="cards:"+key,title="Area",attempts=1,action="publish")
        with self.app.app_context():
            aid = Assignment.query.filter_by(title="Area").one().id
        self.post(c,f"/assignments/{aid}/start",302)
        token = re.search(rb'name="csrf_token" value="([^"]+)"', c.get("/login").data)[1].decode()
        deck = DECKS[key]
        ids = [i["id"] for i in deck["cards"]]
        state = dict(version=deck["version"],order=ids,index=0,done=True,practice=False,ratings={})
        body = dict(state=state)
        for expected in (400,200,409):
            r = c.post(f"/study/{key}?assignment={aid}",json=body,headers={"X-CSRFToken":token})
            self.assertEqual(r.status_code,expected)
            state["ratings"] = dict.fromkeys(ids,"got")
            if expected==200:
                self.assertFalse(r.json["can_repeat"])
                body.update(r.json,new=True)
        self.assertIn(b"1 submitted",t.get("/classrooms/1").data)

    def test_existing_assignment(self):
        t,c = self.client("taylor"),self.client("river")
        self.post(t,"/classrooms/1/assign",resource="paper:reading-garden-station",title="Read",attempts=1,action="publish")
        with self.app.app_context():
            aid = Assignment.query.filter_by(title="Read").one().id
        url = f"/assignments/{aid}/start"
        if URI.startswith("postgresql"):
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(2) as pool:
                paths = list(pool.map(lambda client:self.post(client,url,302).location,
                                      [c,self.client("river")]))
            self.assertEqual(paths[0],paths[1])
        path = self.post(c,url,302).location
        self.submit(c,path)
        self.assertIn(b"24", c.get(path+"/review").data)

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

    def test_throttle(self):
        c = self.client()
        c.environ_base["REMOTE_ADDR"] = "192.0.2.4"
        for _ in range(15):
            self.post(c,"/recover",username="missing")
        self.post(c,"/recover",429,username="missing")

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

    def test_assignment(self):
        t, c = self.client("taylor"), self.client("river")
        with self.app.app_context():
            a = db.session.get(Assignment,2)
            version = a.edition_id
            did = db.session.get(Edition,version).definition_id
        doc = sample()
        doc["title"] = "Revised task"
        self.post(t,f"/builder/{did}",data=json.dumps(doc),action="publish")
        self.post(t,"/classrooms/1/assign",resource=f"version:{version}",action="publish",title="Older version",attempts=1)
        path = self.post(c,"/assignments/2/start",302).location
        self.assertEqual(self.post(c,"/assignments/2/start",302).location,path)
        self.assertEqual(self.client("kai4").get(path).status_code,404)
        html = c.get(path).data
        self.assertIn(b"Garden planning",html)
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
        self.post(c,"/assignments/2/start",409)
        with self.app.app_context():
            sid = Sitting.query.filter_by(assignment_id=2).one().id
        marks = {"q02.answer":2,"comment":"Great reasoning"}
        for action,status in [("release",409),("save",303),("finalize",303),("release",303)]:
            self.assertNotIn(b"Great reasoning",c.get(path+"/results").data)
            self.post(t,f"/mark/{sid}",status,action=action,**marks)
        self.assertIn(b"Great reasoning",c.get(path+"/results").data)
        self.assertEqual(c.get(path+"/review").status_code,200)
        self.assertIn(b"100.0% average",t.get("/classrooms/1").data)
        doc["title"]="Second revision"
        self.post(t,f"/builder/{did}",data=json.dumps(doc),action="publish")
        self.assertIn(b"Garden planning",c.get(path+"/review").data)
