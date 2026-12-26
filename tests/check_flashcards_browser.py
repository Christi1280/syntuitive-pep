"""Local browser verification. Run python -m tests.check_flashcards_browser."""
import logging
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from app import create_app

OUT = Path("docs/flashcards")
SIZES = [(1920,1080), (1440,900), (1366,768), (1024,768), (768,900), (390,844), (320,720)]


def run(browser):
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    server = make_server("127.0.0.1", 0, create_app(local=True), threaded=True)
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    OUT.mkdir(exist_ok=True)
    page = browser.new_page()
    errors, requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: requests.append(request.url))

    def capture(name, full=False):
        page.screenshot(path=OUT / (name + ".png"), full_page=full, animations="disabled")

    def check_width():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.viewport_size

    page.goto(base + "/flashcards")
    page.evaluate("document.fonts.ready")
    for width, height in SIZES:
        page.set_viewport_size(dict(width=width, height=height))
        check_width()
        assert page.locator(".decks article").count() == 12
        capture(f"library-{width}")
    page.set_viewport_size(dict(width=1366, height=768))
    page.click('.library-grades [value="4"]')
    page.click('a[href="/flashcards?subject=numeracy"]')
    assert page.locator(".decks article").count() == 6
    capture("filtered", True)
    page.fill("#topic-search", "missing")
    assert page.is_visible("#no-sets")
    page.fill("#topic-search", "fraction")
    assert page.locator(".decks article:visible").count() == 1
    page.click(".decks a:visible")
    page.wait_for_selector("#flashcard")
    page.evaluate("document.fonts.load('700 16px \"Plus Jakarta Sans\"')")
    page.evaluate("document.fonts.ready")
    requests.clear()
    for width, height in SIZES:
        page.set_viewport_size(dict(width=width, height=height))
        check_width()
        rect = page.locator("#flashcard").bounding_box()
        if width >= 1024:
            assert page.locator("#flash-next").bounding_box()["y"] + 44 <= height
        capture(f"study-{width}")
        page.click("#flashcard")
        assert page.locator("#flashcard").bounding_box()["height"] == rect["height"]
        check_width()
        if width == 1366:
            capture("answer")
        page.click("#flashcard")
    page.set_viewport_size(dict(width=1366, height=768))
    page.keyboard.press("Space")
    assert page.is_enabled("#again")
    page.click("#again")
    page.keyboard.press("ArrowRight")
    page.keyboard.press("ArrowLeft")
    assert page.inner_text("#position") == "Card 2 of 10"
    assert page.is_disabled("#again")
    page.click("#flashcard")
    page.click("#got")
    page.click("#flash-previous")
    page.click("#flashcard")
    page.click("#again")
    assert page.inner_text("#practice") == "2" and page.inner_text("#known") == "0"
    page.click("#flash-next")
    page.click("#flashcard")
    page.click("#got")
    capture("progress")
    assert page.inner_text("#unrated") == "7"
    assert not requests, requests
    page.reload()
    assert page.inner_text("#position") == "Card 5 of 10"
    assert page.inner_text("#practice") == "2"
    for _ in range(6):
        page.click("#flash-next")
    # Every card needs a rating before the round is finished. The end leads back to the first one without.
    assert not page.is_visible("#complete") and page.inner_text("#position") == "Card 3 of 10"
    assert "7 cards still need a rating" in page.inner_text("#round-note")
    for left in range(7, 0, -1):
        assert page.inner_text("#unrated") == str(left) and not page.is_visible("#complete")
        page.click("#flashcard")
        page.click("#got")
    assert page.is_visible("#complete") and page.inner_text("#unrated") == "0"
    capture("complete")
    page.click("#difficult")
    assert page.inner_text("#unrated") == "2"
    page.click("#flashcard")
    page.click("#got")
    page.reload()
    assert page.inner_text("#position") == "Practice round, card 2 of 2"
    capture("practice")
    page.click("#flashcard")
    page.click("#got")
    assert not page.is_visible("#difficult")
    page.click("#repeat")
    page.click("#shuffle")
    order = page.evaluate("JSON.parse(sessionStorage.getItem('study:'+document.body.dataset.deck)).order")
    assert len(set(order)) == len(order) == 10
    page.reload()
    assert page.evaluate("JSON.parse(sessionStorage.getItem('study:'+document.body.dataset.deck)).order") == order
    page.click("#restart")
    assert page.inner_text("#unrated") == "10"
    for bad in ["{", '{"version":"stale"}']:
        page.evaluate("bad=>sessionStorage.setItem('study:'+document.body.dataset.deck,bad)", bad)
        page.reload()
        assert page.inner_text("#position") == "Card 1 of 10"
    page.wait_for_selector("#flashcard")
    page.evaluate("document.fonts.load('700 16px \"Plus Jakarta Sans\"')")
    page.evaluate("document.fonts.ready")
    requests.clear()
    print(browser.version, page.evaluate("""async () => {
        const click = id => document.getElementById(id).click();
        const data = {flip:[], next:[], rate:[]};
        for(let i=0;i<44;i++) {
            await new Promise(resolve=>requestAnimationFrame(resolve));
            for(const [name, id] of [['flip','flashcard'],['rate','got'],['next','flash-next']]) {
                const start = performance.now();
                click(id);
                document.getElementById('flashcard').getBoundingClientRect();
                if(i>=4) data[name].push(performance.now()-start);
            }
            click('restart');
        }
        return Object.fromEntries(Object.entries(data).map(([name, times])=>{
            times.sort((a,b)=>a-b);
            return [name, ((times[19]+times[20])/2).toFixed(2)];
        }));
    }"""))
    assert not requests, requests
    page.set_viewport_size(dict(width=320, height=720))
    for grade in (4, 5, 6):
        page.goto(base + "/flashcards")
        page.click(f'.library-grades [value="{grade}"]')
        for url in page.locator(".decks a").evaluate_all("links=>links.map(a=>a.href)"):
            page.goto(url)
            page.click("#restart")
            page.evaluate("document.fonts.ready")
            assert page.evaluate("""() => {
                const button = document.querySelector('#flashcard');
                for (let i=0;i<10;i++) {
                    const height = button.offsetHeight;
                    button.click();
                    if (height !== button.offsetHeight || button.scrollWidth > button.clientWidth ||
                        button.scrollHeight > button.clientHeight || document.documentElement.scrollWidth>innerWidth)
                        return false;
                    document.querySelector('#flash-next').click();
                }
                return true;
            }"""), url
    page.goto(base + "/flashcards/g6-mathematics-ratio")
    page.add_init_script("Object.defineProperty(window,'sessionStorage',{get(){throw Error('disabled')}})")
    page.reload()
    page.click("#flash-next")
    assert page.inner_text("#position") == "Card 2 of 10"
    assert not errors, errors
    server.shutdown()


if __name__ == "__main__":
    with sync_playwright() as pw:
        with pw.chromium.launch(channel="chrome") as chrome:
            run(chrome)
