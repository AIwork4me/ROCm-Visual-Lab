"""Check one exported HIP Graph or Visual Lab short in Chrome and decode its AAC."""

import json
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
import soundfile as sf
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check(key):
    folder = ROOT / "output/shorts" / key
    timeline = json.loads((folder / "timeline.json").read_text("utf8"))
    master, rate = sf.read(folder / "master.wav")
    decoded = np.frombuffer(
        subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-i",
                folder / "video.mp4",
                "-vn",
                "-f",
                "f32le",
                "-",
            ]
        ),
        "<f4",
    )
    n = min(len(decoded), len(master))
    corr = np.corrcoef(master[:n], decoded[:n])[0, 1]
    assert (
        rate == 48000
        and len(master) == timeline["samples"] == timeline["frames"] * 1600
    )
    assert abs(len(decoded) - len(master)) < 1600 and corr > 0.98
    assert timeline["profile"] == "engineer-v1"
    assert timeline["subs"][-1]["end"] == len(master)
    for i, s in enumerate(timeline["subs"]):
        assert s["at"] < s["end"]
        assert s["at"] == (timeline["subs"][i - 1]["end"] if i else 0)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=["--disable-gpu"])
        p = browser.new_page(viewport={"width": 1440, "height": 1060})
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto("http://127.0.0.1:8793/?version=" + key)
        p.wait_for_selector(".shot")
        assert p.evaluate("version.id") == key and p.evaluate("!!version.qa")
        assert p.input_value("#profile") == "engineer-v1"
        p.evaluate("audio.muted=true")
        # Cover and first frame share all artwork above the subtitle. Keep the
        # grid and masthead fixed through the transition and on the feed cover.
        assert p.evaluate("""() => {
          const crop = height => c.getImageData(0, 0, cv.width, height).data;
          const same = (a, b) => a.length === b.length && a.every((v,i) => v === b[i]);
          renderAt(0, true);
          const poster = crop(1380);
          renderAt(0);
          if (!same(poster, crop(1380))) return false;
          renderAt(46);
          const header = crop(190);
          for (let f = 30; f <= 45; ++f) {
            renderAt(f);
            if (!same(header, crop(190))) return false;
          }
          const height = cv.height;
          cv.height = 1440;
          renderAt(20, true);
          const matches = same(header, crop(190));
          cv.height = height;
          renderAt(0);
          return matches;
        }"""), "cover and opening artwork diverged"
        # Compare actual pixels at the same time with each animation held back.
        differences = p.evaluate("""() => M.beats.flatMap(b => b.events.map(e => {
          const at = e.at, frame = Math.ceil(at/1600)+6;
          renderAt(frame);
          const expected = cv.toDataURL();
          e.at += 48000;
          renderAt(frame);
          const different = cv.toDataURL() !== expected;
          e.at = at;
          renderAt(frame);
          return [e.id, different && cv.toDataURL() === expected];
        }))""")
        assert all(ok for _, ok in differences), differences
        p.click("#edit")
        p.click("#check")
        p.wait_for_selector("#checklist button")
        assert p.locator("#checklist button").count() == len(timeline["beats"])
        p.locator("#checklist button").nth(2).click()
        assert timeline["beats"][2]["title"] in p.evaluate(
            "window.getSelection().toString()"
        )
        p.click("#inspect")
        p.locator(".shot").nth(5).click()
        p.click("#loop")
        p.select_option("#speed", "0.75")
        p.check("#safe")
        p.select_option("#cue", "S06.B01.E01")
        p.click("#jump")
        p.wait_for_timeout(600)
        assert p.evaluate(
            "!audio.paused && Math.abs(audio.currentTime-current().at/48000)<1.2"
        )
        for _ in range(60):
            if p.evaluate("audio.paused"):
                break
            p.wait_for_timeout(100)
        assert p.evaluate(
            "audio.paused && Math.abs(audio.currentTime-current().at/48000-1.6)<0.1"
        )
        p.click("#next")
        frame = p.evaluate("shown")
        p.click("#prev")
        assert p.evaluate("shown") == frame - 1
        p.click("#right")
        assert p.inner_text("#shift") == "100 ms"
        p.click("#undo")
        assert p.inner_text("#shift") == "0 ms"
        screenshot = folder / "inspector.png"
        if screenshot.exists():
            # Regressions against a previous delivery preserve its archived UI.
            screenshot = ROOT / "output" / f"inspector-{key}.png"
        p.screenshot(path=screenshot, full_page=True)
        p.click("#where")
        assert "E01" in p.evaluate("window.getSelection().toString()")
        p.click("#release")
        assert p.locator("#output a[href$='.png']").count() == 2
        p.eval_on_selector("video", "v => {v.muted=true;return v.play()}")
        p.wait_for_timeout(900)
        assert p.eval_on_selector("video", "v => v.currentTime > 0.4")
        if "post" in timeline:
            post = timeline["post"]
            assert p.inner_text("#headline") == post["title"]
            assert p.locator("#feed").evaluate(
                "img=>img.complete && img.naturalWidth===1080"
            )
            # Isolate clipboard writes from the user's desktop.
            p.evaluate("""() => {
              Object.defineProperty(navigator, 'clipboard', {value: {
                writeText: async text => { window.copiedText = text; }
              }});
            }""")
            for button, field in [("#copyTitle", "title"), ("#copyBody", "body")]:
                p.click(button)
                assert p.evaluate("window.copiedText") == post[field]
            p.click("#opening")
            for _ in range(120):
                p.wait_for_timeout(100)
                if p.eval_on_selector("video", "v => v.paused && v.currentTime >= 5"):
                    break
            assert p.eval_on_selector(
                "video", "v => v.paused && v.currentTime >= 5 && v.currentTime < 5.5"
            )
            with zipfile.ZipFile(folder / "kit.zip") as kit:
                assert kit.testzip() is None
                for name in kit.namelist():
                    assert kit.read(name) == (folder / name).read_bytes()
                assert (
                    kit.read("post.txt").decode()
                    == post["title"] + "\n\n" + post["body"] + "\n"
                )
            for width in (390, 768, 1360):
                p.set_viewport_size({"width": width, "height": 900})
                assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
            p.click("#editCover")
            result = timeline["beats"][0]["poster"][2]
            assert result in p.evaluate("window.getSelection().toString()")
            if timeline["ep"] == "05":
                script = p.input_value("#script")
                p.fill("#script", script.replace("1份稿", "这里确实写太长了"))
                p.locator("#draftAdvice").filter(has_text="结果」过长").wait_for()
                assert p.is_visible("#draftCover")
                p.click("#check")
                p.click("#notice button")
                assert "写太长" in p.evaluate("window.getSelection().toString()")
                p.fill("#script", script.replace("1份稿", "一份稿"))
                p.locator("#draftHeadline").filter(has_text="一份稿").wait_for()
                p.fill("#script", script)
                assert p.inner_text("#draftHeadline") == post["title"]
            p.select_option("#samples", "template")
            p.wait_for_selector("#draftCover:visible")
            assert "12 B" in p.inner_text("#draftHeadline")
            assert p.inner_text("#title") == p.evaluate("draft.title")
            for button, height in [("#compact", 1440), ("#vertical", 1920)]:
                p.click(button)
                p.wait_for_function(
                    "h=>document.getElementById('draftCover').naturalHeight===h",
                    arg=height,
                )
            p.click("#release")
            p.wait_for_selector("#record:visible")
            assert "12 B" in p.inner_text("#headline")
            assert "github.com" not in p.inner_text("#postText")
            assert not p.is_visible("#kit") and not p.is_visible("video")
            p.click("#revise")
            assert p.evaluate(
                "document.querySelector('#script').value.slice(document.querySelector('#script').selectionStart).startsWith('## 发布文案')"
            )
        assert not errors, errors
        browser.close()
    print(
        "PASS",
        len(differences),
        "events,",
        len(timeline["subs"]),
        "subtitles,",
        n,
        "samples, corr",
        corr,
    )


if __name__ == "__main__":
    check(sys.argv[1])
