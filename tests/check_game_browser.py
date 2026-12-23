"""Smoke test the exported WebGL player without changing the build."""
import logging
from threading import Thread
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from app import create_app

logging.getLogger("werkzeug").setLevel(logging.ERROR)
server = make_server("127.0.0.1", 0, create_app({"SQLALCHEMY_DATABASE_URI":"sqlite://"},local=True))
Thread(target=server.serve_forever,daemon=True).start()
errors = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome",args=["--enable-unsafe-swiftshader"])
    page = browser.new_page()
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.on("dialog",lambda d:(errors.append(d.message),d.dismiss()))
    page.goto(f"http://127.0.0.1:{server.server_port}/game")
    frame = page.locator("#space-race-frame").element_handle().content_frame()
    frame.wait_for_function("typeof document.querySelector('#unity-fullscreen-button').onclick === 'function'", timeout=60000)
    assert frame.locator("#unity-canvas").is_visible()
    assert not frame.locator("#unity-loading-container").is_visible()
    for width in (1920,1440,1024,768,390,320):
        page.set_viewport_size(dict(width=width,height=900))
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
    assert not errors, errors
    print("Unity initialized and game container fits six widths")
    browser.close()
server.shutdown()
