"""Work must survive slow typing, lost connections, expired sessions and double clicks. Takes no screenshots.

Run every check with `python -m tests.check_reliability_browser`, or name some to split them between processes.
"""
import logging
import re
import secrets
import sys
import threading
from time import sleep, time

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from app import create_app
from app.platform.auth import issue_session
from app.platform.commands import seed
from app.platform.models import Account, Assignment, Definition, Edition, Room, Sitting, db

logging.getLogger("werkzeug").setLevel(logging.ERROR)
app = create_app(dict(TESTING=True, SQLALCHEMY_DATABASE_URI="sqlite://"), local=True)
secret = secrets.token_urlsafe()
with app.app_context():
    seed(secret)
    link = Assignment.query.filter_by(title="Grade 5 Mathematics — Area").one().id
server = make_server("127.0.0.1", 0, app)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}"
signer = app.session_interface.get_signing_serializer(app)
problems = []


def visit(browser, name=None, **options):
    context = browser.new_context(**{"viewport": dict(width=1280, height=850), **options})
    if name:
        with app.app_context():
            user = Account.query.filter_by(username=name).one()
            values = dict(_user_id=user.get_id(), login_nonce=issue_session(user), grade_csrf_token=secrets.token_urlsafe())
            db.session.commit()
        context.add_cookies([dict(name="session", value=signer.dumps(values), url=base)])
    page = context.new_page()
    # Chrome reports blocked resources as console errors, so this also proves the security policy.
    page.on("console", lambda m: problems.append(m.text) if "Content Security Policy" in m.text else None)
    page.on("pageerror", lambda e: problems.append(str(e)))
    return page


def begin(page, name="river"):
    """Start the shared test on its written question."""
    page.goto(f"{base}/classrooms/1?tab=tests")
    token = page.locator("[name=csrf_token]").first.input_value()
    page.context.request.post(f"{base}/resources/{link}/start", form=dict(csrf_token=token), max_redirects=0)
    path = sitting().token
    page.goto(f"{base}/practice/attempts/{path}")
    return path


def sitting(token=None):
    with app.app_context():
        query = Sitting.query.filter_by(assignment_id=link).order_by(Sitting.id.desc())
        return (query.filter_by(token=token) if token else query.filter_by(completed=None)).first()


def stored(token):
    return {k: v for a in sitting(token).answers for k, v in a.values_map.items()}


def typing(browser):
    """Enter stays put, unreadable numbers are not called saved, and steady typing is saved as it happens."""
    page = visit(browser, "river")
    token = begin(page)
    number = page.locator("#paper-response input[type=number]")
    number.press_sequentially("1e")
    page.wait_for_selector(".save-status:has-text('Enter a valid number')")
    number.fill("6")
    page.wait_for_selector(".save-status:has-text('All changes saved')")
    page.locator(".question-next").click()
    page.locator(".question-previous").click()
    number.press("Enter")
    assert "Garden beds" in page.inner_text(".section-name")
    page.locator(".question-next").click()
    box = page.locator("#paper-response textarea")
    saves = []
    page.on("request", lambda r: saves.append(r) if r.url.endswith("/drafts") else None)
    box.press_sequentially("I would measure both sides in metres", delay=120)
    assert saves, "nothing was saved while typing"
    assert "measure" in stored(token)["q02.answer"]
    # The clock runs out in the middle of a sentence.
    with app.app_context():
        Sitting.query.filter_by(token=token).update({"deadline": time() + 6})
        db.session.commit()
    page.wait_for_selector(".save-status:has-text('All changes saved')")
    page.reload()
    box.press("Control+End")
    box.press_sequentially(" and then multiply them together to find the whole area", delay=120)
    # Typing past the end is not counted, and the page says so instead of moving on silently.
    page.wait_for_selector("#ended-dialog[open]", timeout=15000)
    assert "last changes to Question 2 did not reach us in time" in page.inner_text("#ended-answers")
    page.click("#ended-results")
    page.wait_for_url("**/results")
    answer = stored(token)["q02.answer"]
    assert sitting(token).expired and " and then multiply" in answer, answer


def connection(browser):
    """Answers wait out a lost connection, and an ended session is named."""
    page = visit(browser, "river")
    token = begin(page)
    page.context.set_offline(True)
    page.locator("#paper-response input[type=number]").fill("6")
    page.wait_for_selector(".save-status:has-text('Unable to save')")
    page.context.set_offline(False)
    page.wait_for_selector(".save-status:has-text('All changes saved')")
    assert stored(token) == {"q01.answer": "6"}
    page.context.clear_cookies()
    page.locator("#paper-response input[type=number]").fill("7")
    page.wait_for_selector(".save-status:has-text('Session ended')")
    page.click("[data-dialog=finish-dialog]")
    page.click("#paper-final-submit")
    page.wait_for_selector("#finish-dialog .dialog-save-status:has-text('logged out')")
    assert stored(token) == {"q01.answer": "6"}


def deadline(browser):
    """Time runs out while the connection is down. Nothing is claimed until the server has answered."""
    page = visit(browser, "river")
    token = begin(page)
    page.locator("#paper-response input[type=number]").fill("6")
    page.wait_for_selector(".save-status:has-text('All changes saved')")
    with app.app_context():
        Sitting.query.filter_by(token=token).update({"deadline": time() + 4})
        db.session.commit()
    page.reload()
    page.context.set_offline(True)
    page.locator(".question-next").click()
    page.locator("#paper-response textarea").fill("Typed while offline")
    page.wait_for_selector("#ended-dialog[open]")
    assert "don’t know yet whether your last changes to Question 2 were saved" in page.inner_text("#ended-answers")
    assert "Reconnecting" in page.inner_text("#ended-next") and not page.is_visible("#ended-results")
    page.keyboard.press("Escape")
    assert page.is_visible("#ended-dialog")
    sent = []
    page.on("request", lambda r: sent.append(r.url) if r.method == "POST" else None)
    page.context.set_offline(False)
    page.wait_for_selector("#ended-results:visible")
    assert "Every answer saved before that was submitted" in page.inner_text("#ended-answers")
    page.click("#ended-results")
    page.wait_for_url("**/results")
    assert not sent and stored(token) == {"q01.answer": "6"}
    # With everything saved, the page goes straight to the results.
    token = begin(page)
    page.locator("#paper-response input[type=number]").fill("6")
    page.wait_for_selector(".save-status:has-text('All changes saved')")
    with app.app_context():
        Sitting.query.filter_by(token=token).update({"deadline": time() + 3})
        db.session.commit()
    page.reload()
    page.wait_for_url("**/results", timeout=15000)


def idle(browser):
    """The warning appears, the button keeps the session, and typing that was never saved stays on the page."""
    try:
        app.config["SESSION_IDLE_MINUTES"] = 1.5
        page = visit(browser, "taylor")
        page.goto(base + "/builder")
        page.fill("#builder [name=title]", "Unsaved title")
        page.wait_for_selector("dialog.session-dialog[open]")
        assert "Are you still there?" in page.inner_text("dialog.session-dialog")
        app.config["SESSION_IDLE_MINUTES"] = 30
        page.click("text=Stay Logged In")
        page.wait_for_selector("dialog.session-dialog", state="hidden")
        sleep(2)
        assert not page.is_visible("dialog.session-dialog")
        app.config["SESSION_IDLE_MINUTES"] = .1
        other = visit(browser, "skye")
        other.goto(base + "/dashboard")
        other.wait_for_url("**/login?ended=idle", timeout=20000)
        assert "logged out" in other.inner_text("main")
        page = visit(browser, "taylor")
        page.goto(base + "/builder")
        page.fill("#builder [name=title]", "Unsaved title")
        page.wait_for_selector("dialog.session-dialog:has-text('You have been logged out')", timeout=20000)
        page.click("text=Stay on This Page")
        assert page.input_value("#builder [name=title]") == "Unsaved title"
    finally:
        app.config["SESSION_IDLE_MINUTES"] = 30


def drafts(browser):
    """A first save whose reply is lost makes one draft, and sharing over unfinished work asks first."""
    global link
    page = visit(browser, "taylor")
    page.goto(base + "/builder?kind=cards")
    page.select_option("#builder [name=grade]", "5")
    page.select_option("#builder [name=subject]", "mathematics")
    page.fill("#builder [name=title]", "Lost reply")
    page.fill("#builder [name=theme]", "Adding")
    page.fill("#questions section:visible [name=prompt]", "2 + 2")
    page.fill("#questions section:visible [name=answer]", "4")
    lost = []

    def lose(route):
        if route.request.method == "POST" and not lost:
            lost.append(route.fetch().status)
            return route.abort()
        route.continue_()
    page.route("**/builder*", lose)
    page.locator("[value=save]").first.click()
    page.wait_for_selector("#save-status:has-text('Not confirmed')")
    page.locator("[value=save]").first.click()
    page.wait_for_url(re.compile(r"/builder/\d+"))
    with app.app_context():
        assert lost == [200] and Definition.query.filter(Definition.title.like("%Lost reply")).count() == 1
        test = Assignment.query.filter_by(id=link).one()
        doc = db.session.get(Edition, test.edition_id).definition_id
    begin(visit(browser, "river"))
    page.goto(f"{base}/builder/{doc}")
    page.fill("#builder [name=title]", "Area again")
    for answer in ("cancel", "go"):
        page.click("[data-open=publish]")
        page.click("[value=publish]")
        page.wait_for_selector("#closing[open]")
        assert re.search(r"1 student has unfinished work: \d+ test", page.inner_text("#closing-count"))
        page.click(f"#closing [value={answer}]" if answer == "go" else "#closing [value=keep]")
        if answer == "cancel":
            page.wait_for_selector("#save-status:has-text('Unsaved changes')")
            assert page.input_value("#builder [name=title]") == "Area again"
            with app.app_context():
                assert db.session.get(Assignment, link).published
            if page.is_visible("#publish [data-close]"):
                page.click("#publish [data-close]")
    page.wait_for_url(lambda url: "/builder/" not in url)
    with app.app_context():
        assert not db.session.get(Assignment, link).published
        # The old link is retired, so later checks use the one that replaced it.
        link = Assignment.query.join(Edition, Assignment.edition_id == Edition.id).filter(
            Edition.definition_id == doc, Assignment.published.is_(True)).one().id


def leaving(browser):
    """A student reads what leaving means, can cancel, and then loses access but not history."""
    page = visit(browser, "skye")
    page.goto(base + "/classrooms/3")
    page.click("[data-open=leave]")
    assert "Finished work stays in your History" in page.inner_text("#leave")
    page.click("#leave [data-close]")
    page.reload()
    page.click("[data-open=leave]")
    page.click("#leave .button:not([data-close])")
    page.wait_for_url("**/dashboard**")
    assert page.goto(base + "/classrooms/3").status == 404


def privacy(browser):
    """An administrator checks a request and downloads an export. Then a deletion ends the student's session."""
    page, child = visit(browser, "platform"), visit(browser, "kai4")
    child.goto(base + "/dashboard")
    for kind in ("export", "deletion"):
        page.goto(base + "/admin/privacy")
        page.click("[data-open=record-request]")
        form = page.locator("#record-request form")
        form.locator("[name=username]").fill("kai4")
        form.locator("[name=kind]").select_option(kind)
        form.locator("button:not([type=button])").last.click()
        page.wait_for_url(re.compile(r"/admin/privacy/\d+"))
        page.check("[name=identity][value=document]")
        page.check("[name=authority]")
        page.click("[value=verify]")
        page.wait_for_selector("[name=password]")
        if kind == "export":
            page.locator("form:has([value=download]) [name=password]").fill(secret)
            with page.expect_download() as download:
                page.click("[value=download]")
            assert download.value.suggested_filename.endswith(".zip")
        else:
            page.fill("[name=confirm]", "kai4")
            page.locator("form:has([value=erase]) [name=password]").fill(secret)
            page.click("[value=erase]")
            page.wait_for_selector("text=Completed")
    child.goto(base + "/dashboard")
    assert "/login" in child.url
    with app.app_context():
        assert not Account.query.filter_by(username="kai4").count()


def cards(browser):
    """Flashcard ratings made offline reach the account later."""
    page = visit(browser, "kai4")
    page.goto(f"{base}/dashboard?view=cards")
    page.goto(base + page.locator("a[href*='/flashcards/'], a[href*='/continue/']").first.get_attribute("href"))

    def rate():
        page.click("#flashcard")
        page.click("#got")
    rate()
    page.wait_for_selector("#sync-status:has-text('Self-ratings saved')")
    page.context.set_offline(True)
    rate()
    page.wait_for_selector("#sync-status:has-text('Not saved yet')")
    rate()
    page.context.set_offline(False)
    page.wait_for_selector("#sync-status:has-text('Self-ratings saved')")
    page.reload()
    assert page.inner_text("#reviewed").startswith("3 of")


def clicks(browser):
    """A double click creates one classroom, and Cancel on a confirmation does not block the next try."""
    page = visit(browser, "taylor")
    page.goto(f"{base}/dashboard?view=rooms#create")
    form = page.locator("form[action='/classrooms']")
    form.locator("[name=title]").fill("Double click")

    def slowly(route):
        sleep(.6)
        route.continue_()
    page.route("**/classrooms", slowly)
    form.evaluate("f => { const b=f.querySelector('button:not([type=button])'); f.requestSubmit(b); setTimeout(() => f.requestSubmit(b), 200); }")
    page.wait_for_url(re.compile(r"/classrooms/\d+"))
    sleep(.5)
    with app.app_context():
        assert Room.query.filter_by(title="Double click").count() == 1


def layout(browser):
    """Results for an unmarked class test fit a phone, and pages load without policy violations."""
    page = visit(browser, "river", viewport=dict(width=390, height=844))
    begin(page)
    page.locator(".question-next").click()
    page.locator("#paper-response textarea").fill("Measure both sides")
    page.wait_for_selector(".save-status:has-text('All changes saved')")
    page.click("[data-dialog=finish-dialog]")
    page.click("#paper-final-submit")
    page.wait_for_url("**/results")
    assert page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0
    for name, paths in {None: ["/", "/login", "/register", "/practice", "/flashcards", "/nowhere", "/practice/papers/pep-2027-grade-6-mathematics"],
                        "river": ["/dashboard", "/dashboard?view=analytics", "/dashboard?view=history", "/dashboard?view=cards", "/admin"],
                        "taylor": ["/dashboard", "/dashboard?view=analytics", "/dashboard?view=marking", "/builder", "/classrooms/1?tab=performance"],
                        "principal": ["/school"], "platform": ["/admin", "/admin?view=accounts"]}.items():
        page = visit(browser, name)
        for path in paths:
            page.goto(base + path)
            if path == "/login":
                page.fill("[name=password]", "example")
                page.check("#show-password")
                assert page.get_attribute("[name=password]", "type") == "text"
            if (name, path) == ("river", "/admin"):
                assert page.is_visible("#back")


def game(browser):
    """The player loads under its policy, keeps the academy toolbar, and Tab can leave it."""
    page = visit(browser)
    page.goto(base + "/game")
    frame = page.frame_locator("#space-race-frame")
    # wait_for_function needs eval, which the policy forbids.
    page.wait_for_selector("#fullscreen-status:empty", state="attached", timeout=60000)
    button = frame.locator("#unity-fullscreen-button")
    assert button.evaluate("e => getComputedStyle(e).height") == "44px"
    sleep(2)
    button.focus()
    for _ in range(4):
        page.keyboard.press("Tab")
        if page.evaluate("document.activeElement.id") != "space-race-frame":
            break
    else:
        raise AssertionError("Tab cannot leave the game")


if __name__ == "__main__":
    checks = {f.__name__: f for f in (typing, connection, deadline, cards, drafts, clicks, leaving, idle, layout, game, privacy)}
    with sync_playwright() as runner:
        browser = runner.chromium.launch(channel="chrome")
        for name in sys.argv[1:] or checks:
            checks[name](browser)
            assert not problems, problems
            print(name, "passed", flush=True)
        browser.close()
    server.shutdown()
