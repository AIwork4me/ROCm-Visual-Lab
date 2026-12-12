"""UI-only regression. Replay job states, never launch TTS or modify the library."""

import os
import time

from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 1366, "height": 768})
    submitted = []
    job = {"state": "idle", "action": "audition", "mode": "one", "start": 1, "steps": 6}

    def accept(route):
        submitted.append(route.request.post_data_json)
        job.update(state="running", step=1, elapsed=0, message="加载模型")
        route.fulfill(json={"started": True})

    def wait(expr):
        end = time.monotonic() + 8
        while not page.evaluate(expr):
            if time.monotonic() > end:
                raise AssertionError((expr, page.inner_text("#voiceStatus")))
            page.wait_for_timeout(80)

    page.route("**/project/audition", accept)
    page.route("**/job", lambda r: r.fulfill(json=job))
    page.goto(os.getenv("RVL_URL", "http://127.0.0.1:8771"))
    page.click("#voices")
    page.click("#presets button:first-child")
    page.fill("#desc", "M40 交互测试")
    page.click("#one")
    page.evaluate("$('one').click()")
    wait(
        "busy && $('one').disabled && $('four').disabled && $('one').getAttribute('aria-busy')==='true'"
    )
    assert len(submitted) == 1 and submitted[0]["description"] == "M40 交互测试"
    job.update(step=2, message="合成参考声音", elapsed=72)
    page.reload()
    page.click("#voices")
    wait("$('voiceBar').value===1 && $('one').disabled")
    assert page.input_value("#desc") == "M40 交互测试"
    job.update(state="failed", message="测试失败提示", gpu_error=True)
    wait(
        "!busy && !$('one').disabled && $('voiceNote').textContent.includes('测试失败提示')"
    )
    assert "可重新生成" not in page.inner_text("#voiceNote")
    assert "可重试" not in page.inner_text("#task")
    page.click("#one")
    wait("busy && $('one').disabled && $('voiceBar').position===-1")
    job.update(step=6, elapsed=183, message="合成第二段")
    wait("$('voiceBar').value===5 && $('voiceElapsed').textContent.includes('3 分')")
    job.update(state="done", results=[page.evaluate("lib.candidates[0].id")])
    wait("!busy && $('voiceBar').position===1 && !$('listenNew').hidden")
    assert not page.is_disabled("#one") and len(submitted) == 2
    page.click("#listenNew")
    wait("document.querySelector('article.fresh audio').currentTime>0")
    print(
        "PASS: busy, duplicate suppression, refresh, failure, retry, completion, playback"
    )
    browser.close()
