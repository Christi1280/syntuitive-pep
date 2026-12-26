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
    # wait_for_function needs eval. check_reliability_browser covers the security policy.
    page = browser.new_page(bypass_csp=True)
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.on("dialog",lambda d:(errors.append(d.message),d.dismiss()))
    page.goto(f"http://127.0.0.1:{server.server_port}/game")
    frame = page.locator("#space-race-frame").element_handle().content_frame()
    frame.wait_for_function("typeof document.querySelector('#unity-fullscreen-button').onclick === 'function'", timeout=60000)
    assert frame.locator("#unity-canvas").is_visible()
    assert not frame.locator("#unity-loading-container").is_visible()
    for width,height,share in ((1920,1080,.73),(1440,900,.73),(1366,650,.55),(1024,768,.8),(768,900,.9),(390,900,.87),(320,900,.87)):
        page.set_viewport_size(dict(width=width,height=height))
        page.wait_for_timeout(200)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        canvas = frame.locator("#unity-canvas").bounding_box()
        assert abs(canvas["width"]/canvas["height"]-1.6) < .02 and canvas["width"] >= share*width, (width,canvas)
        assert canvas["y"]+canvas["height"] <= height, (width,canvas)
        assert frame.locator("#unity-fullscreen-button").bounding_box()["y"] >= 0
    page.set_viewport_size(dict(width=1440,height=900))
    # Fullscreen by keyboard, then back with the game still the same shape.
    frame.locator("#unity-fullscreen-button").focus()
    page.keyboard.press("Enter")
    frame.wait_for_function("document.fullscreenElement?.id === 'unity-fullscreen-container'")
    page.evaluate("document.exitFullscreen()")
    frame.wait_for_function("!document.fullscreenElement")
    page.wait_for_timeout(300)
    canvas = frame.locator("#unity-canvas").bounding_box()
    assert abs(canvas["width"]/canvas["height"]-1.6) < .02, canvas
    assert not errors, errors
    print("Unity initialized, the game fits seven sizes at 8:5 and fullscreen works")
    browser.close()
server.shutdown()
