"""Teacher volume, keyboard and layout checks. Uses an isolated in-memory database."""
import logging
from pathlib import Path
from secrets import token_urlsafe
from threading import Thread
from time import perf_counter, time

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from app import create_app
from app.platform.commands import sample, seed
from app.platform.builder import build, build_cards
from app.platform.models import Account, Definition, Room, Enrollment, Sitting, db

out = Path("docs/platform/portal-qa")
folders = {1440: "Desktop", 768: "Tablet", 390: "Mobile"}
review = {"overview", "directory", "test_editor", "set_editor", "progress", "grading"}
for folder in (*folders.values(), "Empty States", "review"):
    (out / folder).mkdir(parents=True, exist_ok=True)
app = create_app(dict(TESTING=True,SQLALCHEMY_DATABASE_URI="sqlite://"),local=True)
secret = token_urlsafe()
with app.app_context():
    seed(secret)
    teacher = Account.query.filter_by(username="taylor").one()
    pending = Sitting.query.filter(Sitting.result["stats"]["pending"].as_integer()>0).first()
    marker = pending.id
    for i in range(32):
        user = Account(username=f"example{i}",role="student",grade=5,name=f"Learner {i+1:02}",password="disabled")
        db.session.add(user)
        db.session.flush()
        db.session.add(Enrollment(room_id=1,student_id=user.id,status="active"))
        for attempt in range(3):
            stamp = time()-(i+attempt)*86400
            db.session.add(Sitting(token=token_urlsafe(),student_id=user.id,edition_id=pending.edition_id,
                assignment_id=pending.assignment_id,started=stamp-120,completed=stamp,result=pending.result))
    for i in range(22):
        db.session.add(Room(owner_id=teacher.id,title=f"Math group {i+1}",grade=5))
    for i in range(30):
        data = sample()
        data.update(title=f"School garden · Area and units {i+1}",updated=time()-i*86400)
        if not i:
            for k in range(2,30):
                data["questions"].append(dict(data["questions"][0],
                    prompt=f"A rectangular plot measures {k+1} m by 4 m. Find its area in square metres.",
                    answer=str((k+1)*4)))
        cards = dict(grade=5,subject="mathematics",theme="Measurement",title=f"Rectangle area · Round {i+1}",updated=time()-i*86400,
            questions=[dict(prompt=f"What is the area of a {k+2} m by 3 m rectangle?",answer=f"{(k+2)*3} square metres") for k in range(24 if not i else 3)])
        for kind,raw,fn in [("custom",data,build),("deck",cards,build_cards)]:
            slug = kind+"-volume-"+str(i)
            doc = Definition(slug=slug,owner_id=teacher.id,draft=raw,title=fn(raw,slug)["title"])
            db.session.add(doc)
            db.session.flush()
            if not i:
                if kind=="custom":
                    paper=doc.id
                else:
                    deck=doc.id
    db.session.commit()

logging.getLogger("werkzeug").setLevel(logging.ERROR)
server = make_server("127.0.0.1",0,app)
Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
views = dict(overview="/dashboard",directory="/dashboard?view=rooms",tests="/dashboard?view=tests",
    sets="/dashboard?view=cards",progress="/dashboard?view=analytics",queue="/dashboard?view=marking",
    test_editor=f"/builder/{paper}",set_editor=f"/builder/{deck}",grading=f"/mark/{marker}",
    students="/classrooms/1",papers="/classrooms/1?tab=tests",cards="/classrooms/1?tab=cards",
    classroom="/classrooms/1?tab=performance",individual="/classrooms/1?student=7",
    profile="/settings",security="/settings?settings=Security",account="/settings?settings=Account")
errors=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome")
    page=browser.new_page(viewport=dict(width=1440,height=900))
    page.set_default_timeout(7000)
    page.on("pageerror",lambda e:errors.append(str(e)))
    for user in ["coach","taylor"]:
        page.goto(base+"/login")
        page.fill("[name=username]",user)
        page.fill("[name=password]",secret)
        page.click(".identity button")
        if user=="coach":
            for name in ("overview","directory","tests","sets","queue","progress"):
                page.goto(base+views[name])
                page.screenshot(path=out/"Empty States"/f"empty-{name}.png")
                page.set_viewport_size(dict(width=390,height=900))
                page.screenshot(path=out/"Empty States"/f"empty-{name}-390.png")
                page.set_viewport_size(dict(width=1440,height=900))
            page.goto(base+"/builder?kind=cards")
            assert page.inner_text("#suggestion").endswith("Flashcard Set")
            page.fill("[name=title]","Fractions")
            page.select_option("[name=grade]","4")
            page.select_option("[name=subject]","numeracy")
            assert page.inner_text("#suggestion")=="Grade 4 Numeracy — Fractions"
            page.click("[data-open=publish]")
            assert page.inner_text("#publication-title")==page.inner_text("#suggestion")
            assert page.is_disabled("[value=publish]")
            page.keyboard.press("Escape")
            page.once("dialog",lambda d:d.accept())
            page.goto(base+"/builder")
            assert page.inner_text("#suggestion").endswith("Practice Test")
            page.click("#account summary")
            page.click("#account button")
    for name,path in views.items():
        start=perf_counter()
        response=page.goto(base+path)
        print(name,response.status,round(1000*(perf_counter()-start)),flush=True)
        if not response.ok:
            errors.append(name)
            continue
        page.evaluate("document.fonts.ready")
        for width in (1920,1440,1280,1024,768,390,320):
            page.set_viewport_size(dict(width=width,height=900))
            if page.evaluate("document.documentElement.scrollWidth>innerWidth"):
                errors.append((name,width))
            if name == "progress":
                # A wrapped y-axis can be unreadable without causing document overflow.
                page.click(".section-choice button:has-text('Trends')")
                assert page.locator(".axis span").evaluate_all("""ticks =>
                    ticks.some(t=>t.textContent.length>1) &&
                    ticks.every(t=>t.clientHeight<=parseFloat(getComputedStyle(t).lineHeight)+1)"""), width
                page.click(".section-choice button:has-text('Students')")
            if width <= 390 and name in ("tests","sets","directory"):
                search = page.locator(".filters [type=search]").bounding_box()
                reset = page.locator(".filters [type=reset]").bounding_box()
                assert abs(search["y"]-reset["y"]) < 2 and search["x"]+search["width"] < reset["x"]
            if width in (1440,390) or (width==768 and name in ("grading","test_editor","individual")):
                page.screenshot(path=out/folders[width]/f"volume-{name}-{width}.png")
        page.set_viewport_size(dict(width=1440,height=900))
    print("layout",errors,flush=True)
    page.set_viewport_size(dict(width=375,height=800))
    page.goto(base+views["directory"])
    page.focus("#drawer")
    page.keyboard.press("Enter")
    assert page.locator("#rail a:focus").count()==1
    page.keyboard.press("Escape")
    assert page.locator("#drawer:focus").count()==1
    page.fill("[data-directory] [name=q]","Math group 22")
    assert page.inner_text("#room-count")=="1 active classroom"
    page.click("[data-directory] [type=reset]")
    assert page.locator("#rooms article:visible").count()==20
    page.click("#more-rooms")
    assert page.locator("#rooms article:visible").count()==24
    page.click("[data-open=create]")
    page.fill("#create [name=title]", "   ")
    assert not page.locator("#create form").evaluate("form=>form.checkValidity()")
    page.keyboard.press("Escape")
    for tab in ("papers","cards"):
        page.goto(base+views[tab])
        page.fill("#draft-search","no matching drafts")
        assert page.is_visible("#draft-none")
        page.fill("#draft-search","")
        assert page.locator("#available form:visible").count()==8
        page.click("#draft-more")
        assert page.locator("#available form:visible").count()==16
        page.click(".share-tools a")
        assert page.input_value("#builder [name=grade]")=="5"
        # The grade is server-rendered. The deferred builder script fills the heading.
        expect(page.locator("#suggestion")).to_contain_text(
            "Flashcard Set" if tab=="cards" else "Practice Test"
        )
    page.goto(base+views["queue"]+"&page=7")
    assert page.locator(".records tbody tr").count()==17
    page.goto(base+views["queue"]+"&learner=7&subject=literacy")
    assert page.input_value("[name=learner]")=="7"
    assert not page.locator(".records tbody tr").count()
    page.get_by_text("Reset filters",exact=True).click()
    assert page.locator(".records tbody tr").count()==20
    page.set_viewport_size(dict(width=1440,height=900))
    page.goto(base+views["progress"])
    page.fill("#find-student","learner 31")
    assert page.locator("[data-learner]:visible").count()==1
    page.select_option("[name=room]","1")
    page.wait_for_url("**/*room=1*")
    page.select_option("[name=subject]","mathematics")
    page.wait_for_url("**/*subject=mathematics*")
    page.click(".section-choice button:has-text('Flashcards')")
    page.select_option("[name=span]","4")
    page.wait_for_url("**/*span=4*")
    page.reload()
    assert page.input_value("[name=subject]")=="mathematics"
    assert page.is_visible("[data-title=Flashcards]")
    page.click(".section-choice button:has-text('Students')")
    page.fill("#find-student","river")
    page.locator(".roster tr:visible a").click()
    assert page.input_value("[name=subject]")=="mathematics"
    assert page.input_value("[name=span]")=="4"
    page.click("[data-return]")
    assert "room=1" in page.url and "span=4" in page.url
    page.goto(base+views["queue"])
    page.select_option("[name=status]","released")
    page.wait_for_url("**/*status=released*")
    assert page.locator("tr:has-text('Released')").count()>0
    page.goto(base+views["test_editor"])
    assert page.locator("#outline button").count()==30
    page.click("[data-open=publish]")
    page.fill("#room-search","group 22")
    assert page.locator("[name=room]:visible").count()==1
    page.check("[name=room]:visible")
    page.fill("#room-search","other room")
    assert page.is_visible("#room-no-match")
    assert page.locator("[name=room]:checked:enabled").count()==1
    page.click("#publish .actions [data-close]")
    page.click("[data-open=publish]")
    assert not page.input_value("#room-search")
    assert page.is_disabled("[value=publish]")
    page.keyboard.press("Escape")
    page.click("#outline button:nth-child(3)")
    assert page.inner_text("#save-status")=="Saved draft"
    page.fill("#questions section:visible [name=prompt]", "  ")
    page.click("#outline button:nth-child(5)")
    page.click("[value=save]")
    assert page.inner_text("#questions section:visible h2")=="Question 3"
    assert page.locator("[name=prompt]:focus").count()==1
    page.fill("#questions section:visible [name=prompt]", "Find the area of a garden measuring 3 m by 4 m.")
    page.locator("#outline button").last.focus()
    page.keyboard.press("Enter")
    assert page.locator("#questions section:visible h2").inner_text()=="Question 30"
    page.click("#questions section:visible [data-op=duplicate]")
    assert page.locator("#outline button").count()==31
    page.once("dialog",lambda d:d.accept())
    page.click("#questions section:visible [data-op=remove]")
    with page.expect_navigation():
        page.click("[value=save]")
    assert page.locator("#outline button").count()==30
    assert page.inner_text("#questions section:visible h2")=="Question 30"
    assert not page.locator("#builder").evaluate("form=>form.inert")
    assert page.url==base+views["test_editor"]
    page.goto(base+views["set_editor"])
    page.click("#questions section:visible [data-op=down]")
    assert page.locator("#questions section:visible").count()==24
    assert page.input_value("#questions section:visible [name=prompt]")=="What is the area of a 3 m by 3 m rectangle?"
    with page.expect_navigation():
        page.click("[value=save]")
    assert page.locator("#questions section").count()==24
    assert page.input_value("#jump")=="1"
    assert page.input_value("#questions section:first-child [name=prompt]")=="What is the area of a 3 m by 3 m rectangle?"
    page.click("#append-card")
    page.fill("#questions section:last-child [name=answer]","Test")
    page.fill("#questions section:visible [name=prompt]","Preserve on error")
    page.fill("#questions section:last-child [name=prompt]","Last card")
    page.route("**/builder/*",lambda route:route.abort())
    page.click("[value=save]")
    page.wait_for_selector("#save-status:has-text('Not confirmed')")
    assert page.input_value("#questions section:visible [name=prompt]")=="Preserve on error"
    page.once("dialog",lambda d:d.dismiss())
    page.click("a[href*=dashboard]:visible")
    assert page.url.endswith(views["set_editor"])
    browser.close()
server.shutdown()
assert not errors,errors

# Refresh the shortlist only after the full run passes.
shortlist = {f"volume-{name}-1440.png" for name in review}
for filename in shortlist:
    (out / "review" / filename).write_bytes((out / "Desktop" / filename).read_bytes())
for old in (out / "review").glob("volume-*.png"):
    if old.name not in shortlist:
        old.unlink()
