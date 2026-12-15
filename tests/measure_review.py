"""Chrome click to next animation frame, including forced layout, on a submitted CBT."""
import logging
from statistics import median
from threading import Thread

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from app import create_app


def measure(browser):
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    app = create_app(local=True)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    client = app.test_client()
    client.get("/")
    with client.session_transaction() as session:
        owner = session["grade_csrf_token"]
    store = app.extensions["assessment_attempts"]
    token = store.start(owner, "pep-2027-grade-6-language-arts", timed=False, minutes=10)
    with store.access(token, owner) as (state, now):
        state.completed = now
    page = browser.new_page(viewport={"width": 1440, "height": 768})
    page.context.add_cookies([dict(name="session", value=client.get_cookie("session").value, url=base)])
    page.goto(base + "/practice/attempts/" + token + "/review")
    page.evaluate("document.fonts.ready")
    cdp = page.context.new_cdp_session(page)
    cdp.send("Network.enable")
    requests = []
    page.on("request", lambda request: requests.append(request.url))
    print(browser.version)
    for latency in (0, 300):
        cdp.send("Network.emulateNetworkConditions", dict(offline=False, latency=latency,
                 downloadThroughput=-1, uploadThroughput=-1))
        times = page.evaluate("""async () => {
          const frame = () => new Promise(resolve => requestAnimationFrame(resolve));
          const samples = [];
          await frame();
          for (let i=0; i<44; i++) {
            const start = performance.now();
            document.querySelector(i%2 ? '#previous' : '#next').click();
            const panel = document.querySelector('article[data-refs]:not([hidden])');
            if (panel.querySelector('h2').textContent.trim() !== 'Question ' + (i%2 ? 1 : 2))
              throw Error('Navigation did not update');
            panel.getBoundingClientRect();
            const layout = performance.now() - start;
            await frame();
            if (i>=4) samples.push([layout, performance.now() - start]);
          }
          return samples;
        }""")
        print(latency, "ms latency, median layout and frame (ms)", [round(median(t), 2) for t in zip(*times)])
    print("requests", len(requests))
    server.shutdown()


if __name__ == "__main__":
    with sync_playwright() as playwright:
        with playwright.chromium.launch(channel="chrome") as chrome:
            measure(chrome)
