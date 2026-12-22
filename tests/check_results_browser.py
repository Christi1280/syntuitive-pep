"""Run with python -m tests.check_results_browser after installing Playwright and Chrome."""
import logging
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from app import create_app
from app.assessment.catalog import PAPERS


def run(browser):
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    app = create_app(local=True)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    store = app.extensions["assessment_attempts"]
    out = Path("docs/results")
    out.mkdir(exist_ok=True)
    for i, paper in enumerate(PAPERS.values()):
        client = app.test_client()
        client.get("/")
        with client.session_transaction() as session:
            owner = session["grade_csrf_token"]
        page.context.add_cookies([dict(name="session", value=client.get_cookie("session").value, url=base)])
        token = store.start(owner, paper["id"], timed=False, minutes=10)
        path = base + "/practice/attempts/" + token
        page.set_viewport_size(dict(width=1920, height=1080))
        assert page.goto(path).ok
        for width, height in [(1920,1080),(1440,768),(1366,768),(1280,720),(1024,768),(768,900),(390,844),(320,720)]:
            page.set_viewport_size(dict(width=width, height=height))
            if width > 768:
                assert page.locator(".paper-legend").is_visible()
                assert page.locator(".paper-nav-grid").bounding_box()["height"] >= 40
                button = page.locator(".paper-sidebar button[data-dialog='finish-dialog']").bounding_box()
                assert button["y"] + button["height"] <= height, (i, width, button)
                assert page.locator(".paper-sidebar").evaluate("el=>el.scrollHeight<=el.clientHeight+1")
            if i == 4 and width == 1366:
                page.screenshot(path=out / "active.png")
            if page.evaluate("document.documentElement.scrollWidth > innerWidth"):
                errors.append((i, "active", width))
        with store.access(token, owner) as (state, now):
            state.started -= 854
            state.completed = now
            for j, q in enumerate(paper["questions"]):
                for field in q["fields"]:
                    key = q["id"] + "." + field["id"]
                    if field["kind"] == "choice" and j % 5 != 2:
                        state.responses[key] = (next(k for k, _ in field["choices"] if k != field["answer"])
                                                if j % 5 == 1 else field["answer"])
            if i == 1:
                state.responses.update({"counts.almond": "24", "counts.cedar": "14", "area.working": "I multiplied the two lengths."})
            if i == 0:
                state.responses["essay.essay"] = "Use a second desk to shorten the queue."
        for view in ("results", "review"):
            assert page.goto(path + "/" + view).ok
            page.evaluate("document.fonts.ready")
            for width in (1920, 1440, 1024, 768, 390, 320):
                page.set_viewport_size(dict(width=width, height=940))
                if view == "results":
                    page.evaluate("window.scrollTo(0,0)")
                    if i == 4 and width == 390:
                        page.screenshot(path=out / "results-mobile.png")
                    if width == 1920:
                        link = page.locator(".topic-group[open] .topic-row").first
                        href = link.get_attribute("href")
                        link.click()
                        page.wait_for_load_state("load")
                        assert page.input_value("#topic") == href.split("topic=")[1]
                        page.go_back()
                    if i == 4 and width == 1440:
                        page.screenshot(path=out / "overview.png")
                        group = page.locator(".topic-group").first
                        group.evaluate("node => node.open=true")
                        group.screenshot(path=out / "topics.png")
                else:
                    page.evaluate("window.navigationCheck = true")
                    page.locator('.outcomes button[value=""]').click()
                    page.locator("#topic").select_option("")
                    page.locator(".review-nav").evaluate("node => node.open=true")
                    page.locator(".review-nav button").first.click()
                    assert page.locator("article[data-refs]:visible").count() == 1
                    assert not page.locator("article input, article textarea, article select").count()
                    if width == 1440 and i in (1, 5):
                        page.screenshot(path=out / ("review.png" if i == 5 else "task.png"))
                    if width == 390 and i == 3:
                        page.screenshot(path=out / "mobile.png")
                    if i == 5 and width in (320, 768, 1024, 1920):
                        page.screenshot(path=out / f"review-{width}.png")
                    page.locator("#next").click()
                    if i >= 2:
                        assert page.locator("article[data-refs]:visible [data-result=Incorrect]").count() == 2
                        page.locator("#next").click()
                        assert "did not answer" in page.locator("article[data-refs]:visible").inner_text()
                    if i == 1:
                        page.locator('.outcomes button[value="Awaiting review"]').click()
                        assert "multiplied" in page.locator("article[data-refs]:visible").inner_text()
                    if i == 5 and width == 1440:
                        page.locator('.outcomes button[value="Incorrect"]').click()
                        page.locator("#next").click()
                        assert page.locator('[aria-current="true"]').get_attribute('data-id') == 'q07'
                        page.screenshot(path=out / "filtered.png")
                        page.go_back()
                        assert page.locator('[aria-current="true"]').get_attribute('data-id') == 'q02'
                    page.select_option("#topic", index=1)
                    page.locator('.outcomes button[value="Incorrect"]').click()
                    assert page.evaluate("""() => {
                        const topic = document.querySelector('#topic').value;
                        const buttons = [...document.querySelectorAll('nav button')].filter(
                          b => b.dataset.topics.split(' ').includes(topic));
                        return [...document.querySelectorAll('.outcomes button')].every(tab =>
                          Number(tab.querySelector('span').textContent) ===
                            buttons.filter(b => !tab.value || tab.value === b.dataset.result).length);
                    }""")
                    assert page.evaluate("window.navigationCheck")
                    assert page.evaluate("""() => {
                        const topic = document.querySelector('#topic').value;
                        return [...document.querySelectorAll('nav button')].every(b =>
                          b.hidden !== (b.dataset.result === 'Incorrect' && b.dataset.topics.split(' ').includes(topic)));
                    }""")
                    if not page.locator("article[data-refs]:visible").count():
                        assert page.is_visible("#no-match")
                if page.evaluate("document.documentElement.scrollWidth > innerWidth"):
                    errors.append((i, view, width))
        if i == 4:
            for mode, score in (("blank", "0%"), ("correct", "100%"), ("wrong", "0%")):
                other = store.start(owner, paper["id"], timed=False, minutes=10)
                with store.access(other, owner) as (attempt, now):
                    if mode != "blank":
                        for q in paper["questions"]:
                            f = q["fields"][0]
                            attempt.responses[q["id"]+".answer"] = (f["answer"] if mode == "correct"
                                else next(k for k, _ in f["choices"] if k != f["answer"]))
                    attempt.completed = now
                page.goto(base + "/practice/attempts/" + other + "/results")
                assert page.locator(".score-ring strong").inner_text() == score
                assert page.locator(".topic-group[open]").count() == int(mode != "blank")
        print(paper["id"], flush=True)
    server.shutdown()
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as playwright:
        with playwright.chromium.launch(channel="chrome") as chrome:
            run(chrome)
