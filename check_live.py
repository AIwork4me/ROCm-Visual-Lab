"""Exercise localhost using real browser controls. Run on the draft, then --restart."""

import os
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from voice import load, save, sha

ev = "S06.B03.E01"
restart = "--restart" in sys.argv
record = Path("evidence/live.json")
log = load(record, []) if restart else []


def note(**kw):
    log.append(kw)
    print(kw, flush=True)
    save(record, log)


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    p = browser.new_page(viewport={"width": 1520, "height": 1000})
    p.on("pageerror", lambda e: print(e))

    def wait(code, arg=None):
        for _ in range(100):
            if p.evaluate(code, arg):
                return
            p.wait_for_timeout(60)
        raise RuntimeError(code + " " + p.inner_text("#progress"))

    p.goto(os.getenv("RVL_URL", "http://127.0.0.1:8765"))
    wait("window.timeline && document.querySelector('audio').readyState>1")

    def click(id):
        p.click("#" + id)

    def modify(n):
        p.fill("#offset", str(n))
        p.press("#offset", "Tab")
        wait("n=>!busy && selected().offset===n*48", arg=n)

    def persist():
        click("save")
        wait("!busy && $('progress').textContent.startsWith('save')")

    def inspect(label, offset):
        p.select_option("#events", ev)
        assert p.input_value("#offset") == str(offset)
        p.screenshot(path=f"evidence/{label}.png")
        start = p.evaluate("Math.ceil(selected().cueSample/1600)")
        assert int(start) == start
        observed = p.evaluate(
            """([f,id])=>{
          for(let i=f-1;i<f+50;i++){
            if(renderAt(i/30).states[id]==='visible')return i
          }}""",
            [start, ev],
        )
        note(
            stage=label,
            frame=start,
            svg=p.inner_text("#observed"),
            first_visible=observed,
            master=p.evaluate("T.pcm_sha256"),
            sha=sha(f"evidence/{label}.png"),
        )
        assert observed - start == offset * 30 / 1000
        p.evaluate("update()")

    if restart:
        inspect("restart", 0)
    else:
        p.select_option("#events", ev)
        click("next")
        n = p.evaluate("now()")
        click("prev")
        assert n - p.evaluate("now()") == 1600
        click("safe")
        assert p.is_visible("#zone")
        click("safe")
        click("zoomBeat")
        assert p.evaluate("$('rail').clientWidth>$('scroll').clientWidth")
        click("fit")
        for rate in ["0.5", "0.75", "1.25", "1.5", "1"]:
            p.select_option("#rate", rate)
            assert p.evaluate("A.playbackRate") == float(rate)
        click("loop")
        p.evaluate("seek(current().end-7000)")
        click("play")
        wait("!A.paused && now()<owner().start+48000")
        note(
            loop=p.evaluate("A.currentTime"),
            rate=p.evaluate("A.playbackRate"),
            wav=p.evaluate("A.currentSrc"),
            decoded=p.evaluate("A.duration"),
            step=1600,
            zone=True,
            zoom=True,
        )
        click("play")
        click("loop")
        modify(1200)
        persist()
        p.reload()
        p.wait_for_selector(".bad")
        t = time.perf_counter()
        p.click(".bad")
        assert p.input_value("#events") == ev
        inspect("delayed", 1200)
        modify(0)
        inspect("corrected", 0)
        persist()
        note(automated_fix_seconds=time.perf_counter() - t)
    browser.close()
