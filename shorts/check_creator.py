"""Exercise the EP05 editing path against a local, exported version. Never record or publish."""

import hashlib
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import soundfile as sf
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/shorts"


def read(path):
    return json.loads(path.read_text("utf8"))


def verify_join(key):
    board = read(OUT / key / "timeline.json")
    previous = read(OUT / board["parent"] / "timeline.json")
    assert board["changed"] == [board["retake"].rsplit(".", 1)[0]]
    assert len(board["takes"]) == 1
    for b, old in zip(board["beats"], previous["beats"], strict=True):
        if b["id"] not in board["changed"]:
            assert (b["sha256"], b["cuts"]) == (old["sha256"], old["cuts"])
            continue
        join = b["splice"]
        assert (
            join["source"] == old["take"]
            and join["recording"] == board["takes"][0]["key"]
        )
        j = join["line"] - 1

        def pcm(row):
            wav = OUT / "takes" / (row["take"] + ".wav")
            assert hashlib.sha256(wav.read_bytes()).hexdigest() == row["sha256"]
            return sf.read(wav)[0]

        a, c = pcm(old), pcm(b)
        np.testing.assert_array_equal(
            a[old["cuts"][0] : old["cuts"][j]], c[: b["cuts"][j]]
        )
        np.testing.assert_array_equal(
            a[old["cuts"][j + 1] : old["cuts"][-1]], c[b["cuts"][j + 1] :]
        )
    print("PASS only", board["retake"], "replaced, surrounding PCM identical")


def check(key, retake=None):
    d = OUT / key
    with zipfile.ZipFile(d / "kit.zip") as kit:
        report = read(d / "review.json")
        assert kit.read("review.json") == (d / "review.json").read_bytes()
        assert report["mp4"] == hashlib.sha256(kit.read("video.mp4")).hexdigest()
        assert report["human"] == "PENDING_HUMAN" and len(report["checks"]) == 5
    url = "http://127.0.0.1:8793/?version="
    with sync_playwright() as pw:
        br = pw.chromium.launch(channel="chrome", args=["--disable-gpu"])
        p = br.new_page(viewport={"width": 1280, "height": 960})
        p.set_default_timeout(8500)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        if retake:
            verify_join(retake)
            p.goto(url + retake)
            p.wait_for_selector(".shot")
            p.evaluate("audio.muted=true;previousAudio.muted=true")
            p.locator(".shot").nth(7).click()
            p.select_option("#cue", "S08.B01.L3")
            p.click("#listenOld")
            p.wait_for_timeout(550)
            assert p.evaluate("!previousAudio.paused && audio.paused")
            p.click("#listenJoin")
            p.wait_for_timeout(480)
            assert p.evaluate("previousAudio.paused && !audio.paused")
            p.wait_for_timeout(3400)
            assert p.evaluate(
                "audio.paused && Math.abs(audio.currentTime-phraseWindow(M,current().id,0.65)[1])<0.06"
            )
            p.click("#returnOld")
            p.wait_for_function(
                "id=>version.id===id",
                arg=read(OUT / retake / "timeline.json")["parent"],
            )
            assert p.input_value("#cue") == "S08.B01.L3"
        p.goto(url + key)
        p.wait_for_selector(".shot")
        p.click("#edit")
        original = p.input_value("#script")
        p.click("#assist")
        p.click("#tryWords")
        p.click("#propose")
        p.click("#useProposal")
        p.wait_for_selector("#restoreDraft")
        md = p.input_value("#script")
        assert md.index("## S12") < md.index("## 发布文案")
        p.click("#restoreDraft")
        assert p.input_value("#script") == original
        p.click("#assist")
        p.select_option("#placement", "new")
        p.fill("#projectName", "我的第一期")
        p.click("#propose")
        p.click("#useProposal")
        p.wait_for_selector("#restoreDraft")
        assert p.input_value("#script").startswith("# EP06：我的第一期")
        p.click("#restoreDraft")
        assert p.input_value("#script") == original
        p.click("#pick")
        p.wait_for_selector("#choices button")
        assert p.locator("#choices button").count() == 3
        assert p.evaluate(
            "new Set([...$('choices').querySelectorAll('img')].map(img=>img.src)).size===3"
        )
        p.locator("#choices button").last.click()
        p.fill("#titlePattern", "{结果}做视频，怎么写分镜？")
        p.locator("#choices button[aria-pressed=true] strong").filter(
            has_text="1份稿做视频"
        ).wait_for()
        p.locator("#covers").screenshot(path=ROOT / "output/cover-choice.png")
        p.click("#candidateFeed")
        p.click("#openTile")
        assert p.is_visible("#phoneVertical") and not p.is_visible("#phoneMovie")
        p.click("#mobile [data-close]")
        p.click("#useCover")
        p.wait_for_selector("#restoreDraft")
        assert "珊瑚红" in p.input_value("#script")
        p.click("#restoreDraft")
        p.click("#release")
        p.click("#audit")
        p.wait_for_selector("#reviewPanel details[open]")
        assert p.locator(".auditRow").count() == 5
        assert "MP4" in p.inner_text("#reviewPanel")
        p.click("#feedView")
        p.evaluate("$('phoneMovie').muted=true")
        p.locator("#mobile").screenshot(path=ROOT / "output/feed-preview.png")
        p.click("#openTile")
        p.wait_for_timeout(900)
        assert p.evaluate("$('phoneMovie').currentTime>0.35")
        p.click("#toFeed")
        assert p.evaluate("$('phoneMovie').paused")
        p.click("#mobile [data-close]")
        for width in (360, 390, 768, 1280):
            p.set_viewport_size({"width": width, "height": 844})
            for action, box in [("choose", "covers"), ("feedView", "mobile")]:
                p.click("#" + action)
                p.wait_for_selector("#" + box + ":visible")
                assert p.evaluate(
                    "id=>$(id).scrollWidth<=$(id).clientWidth && document.documentElement.scrollWidth<=innerWidth",
                    box,
                )
                p.click("#" + box + " [data-close]")
        p.click("#edit")
        p.fill(
            "#script",
            original.replace(
                "仓库 | AIwork4me/ROCm-Visual-Lab", "仓库 | author/mismatch"
            ),
        )
        p.click("#release")
        p.locator(".auditRow.review button").filter(has_text="仓库字段").click()
        assert "从一镜开始" in p.evaluate("window.getSelection().toString()")
        assert not errors, errors
        br.close()
    print("PASS authoring, covers, mobile simulation, draft checks and release report")


if __name__ == "__main__":
    check(*sys.argv[1:])
