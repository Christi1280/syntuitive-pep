import logging
import os
import secrets
import threading
from pathlib import Path
from time import perf_counter
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright
from app import create_app
from app.platform.commands import seed

out = Path("docs/platform")
out.mkdir(parents=True, exist_ok=True)
app = create_app(dict(TESTING=True, SQLALCHEMY_DATABASE_URI="sqlite://"), local=True)
secret = secrets.token_urlsafe()
with app.app_context():
    seed(secret)
logging.getLogger("werkzeug").setLevel(logging.ERROR)
server = make_server("127.0.0.1", 0, app)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}"
errors = []


def shot(name, path=""):
    if path:
        start = perf_counter()
        response = page.goto(base + path)
        assert response.ok, (name, response.status)
        print(name, round(1000*(perf_counter()-start)), flush=True)
    page.evaluate("document.fonts.ready")
    if page.evaluate("document.documentElement.scrollWidth > innerWidth"):
        errors.append(name)
    page.screenshot(path=out / (name+".png"), full_page=True)
    original = page.viewport_size
    for width in (1920,1440,1024,768,390,320):
        page.set_viewport_size(dict(width=width,height=900))
        if page.evaluate("document.documentElement.scrollWidth > innerWidth"):
            errors.append((name,width))
    page.set_viewport_size(original)


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("PEP_TEST_BROWSER"))
    for username in ("river", "taylor", "principal", "platform"):
        page = browser.new_page(viewport=dict(width=1440, height=900))
        page.on("pageerror", lambda e: errors.append(str(e)))
        if username=="river":
            shot("registration", "/register")
            shot("login", "/login")
        else:
            page.goto(base+"/login")
        page.fill("[name=username]", username)
        page.fill("[name=password]", secret)
        page.click(".identity button")
        page.wait_for_load_state("load")
        assert "/login" not in page.url
        print(username, "dashboard", page.evaluate("Math.round(performance.getEntriesByType('navigation')[0].duration)"), flush=True)
        if username=="river":
            shot("student")
            shot("history", "/dashboard?view=history")
            shot("analytics", "/dashboard?view=analytics")
            shot("student-class", "/classrooms/1")
            shot("flashcards", "/continue/g5-mathematics-area")
            page.click("#flashcard")
            page.click("#got")
            page.wait_for_selector("#sync-status:has-text('Self-ratings saved')", timeout=5000)
            page.set_viewport_size(dict(width=375,height=812))
            shot("mobile-student","/dashboard")
        elif username=="taylor":
            shot("teacher")
            draft = page.locator('a[href^="/builder/"]').first.get_attribute("href",timeout=3000)
            shot("teacher-class","/classrooms/1")
            shot("class-analytics","/classrooms/1?student=7")
            assert "River" in page.locator(".hub section h2").first.inner_text()
            shot("assignment","/classrooms/1/assign")
            shot("marking","/mark/1")
            shot("builder",draft)
            page.click('[value=preview]',timeout=4000)
            page.wait_for_selector("h1:has-text('preview'), a[href^='/builder/']",timeout=4000)
            shot("preview")
            page.set_viewport_size(dict(width=375,height=812))
            shot("mobile-class","/classrooms/1")
            shot("mobile-builder",draft)
        else:
            shot(username,"/school" if username=="principal" else "/admin")
        page.close()
    browser.close()
server.shutdown()
assert not errors, errors
