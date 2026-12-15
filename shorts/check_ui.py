"""Replay a saved EP02. Writes two new versions, never requests speech."""

import sys

from playwright.sync_api import sync_playwright


def run(p, version):
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto("http://127.0.0.1:8793/?version=" + version)
    p.wait_for_selector(".shot", timeout=10000)
    p.evaluate("audio.muted=true")
    assert p.evaluate("version.id") == version and p.evaluate("M.ep") == "02"
    assert p.evaluate("Object.keys(M.offsets).length") == 0
    initial = p.evaluate("M.audio")

    def task(action):
        p.click("#" + action)
        p.wait_for_selector("#edit:enabled", timeout=300000)
        assert not p.is_visible(".bad"), p.inner_text("#notice")
        print(p.evaluate("[version.id,M.changed,version.qa]"))
        assert not p.evaluate("M.changed.length")

    p.click("#edit")
    p.click("#check")
    p.wait_for_selector("#checklist:not(:empty)")
    p.click("#inspect")
    for num, action in enumerate(["right", "reset"]):
        p.locator(".shot").nth(2).click()
        p.select_option("#cue", "S01.B03.E01")
        p.wait_for_timeout(180)
        assert p.input_value("#cue") == "S01.B03.E01"
        p.click("#loop")
        p.select_option("#speed", "0.75")
        p.check("#safe")
        p.click("#jump")
        p.wait_for_timeout(1250)
        p.click("#next")
        frame = p.evaluate("shown")
        p.click("#prev")
        assert p.evaluate("shown") == frame - 1
        p.click("#" + action)
        assert p.inner_text("#shift") == ("100 ms" if num == 0 else "0 ms")
        task("save")
        p.reload()
        p.wait_for_selector(".shot")
        p.evaluate("audio.muted=true")
        assert p.evaluate("M.offsets['S01.B03.E01']||0") == (100 if num == 0 else 0)
        assert (p.evaluate("M.audio") == initial) == bool(num)
        p.click("#release")
        task("render")
        p.wait_for_selector("video")
        if num == 1:
            assert p.evaluate("version.qa.reusedShots.length") == 8
        p.click("#inspect")
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=["--disable-gpu"])
        run(browser.new_page(viewport={"width": 1440, "height": 1000}), sys.argv[1])
        browser.close()
