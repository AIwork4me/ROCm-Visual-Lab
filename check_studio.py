"""Cold UI test. Run after real auditions and a CustomVoice baseline. No human approval."""

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import sync_playwright

from voice import load, save, sha

root = Path.cwd()
url = "http://127.0.0.1:18871"
test = root / ".tools" / ("cold-" + str(time.time_ns()))
test.mkdir()
for name in (
    "episode.md",
    "terms.json",
    "holds.json",
    "overrides.json",
    "timeline.json",
    "build.json",
    "index.html",
    "style.css",
    "studio.js",
    "inspector.js",
    "animation.js",
):
    shutil.copy(root / name, test)
for name in ("output", "audio"):
    shutil.copytree(root / name, test / name)
candidate = next(
    f
    for f in Path("studio").glob("*/candidate.json")
    if load(f)["style"] == "M25" and len(load(f)["samples"]) >= 2
)
uid = candidate.parent.name
folder = test / "studio" / uid
folder.mkdir(parents=True)
profile = load(candidate)
for row in [profile["reference"], *profile["samples"]]:
    target = folder / Path(row["path"]).name
    shutil.copy(row["path"], target)
    row["path"] = target.as_posix()
save(folder / "candidate.json", profile)
print(test, flush=True)
env = os.environ | {
    "RVL_MODELS": str(root / ".models"),
    "PYTHONPATH": str(root),
    "RVL_STUDIO": str(test / "studio"),
    "PYTHONUTF8": "1",
}


@contextmanager
def server():
    with (test / "server.log").open("a", encoding="utf8") as log:
        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app:app",
                "--port",
                "18871",
                "--host",
                "127.0.0.1",
            ],
            cwd=test,
            env=env,
            stdout=log,
            stderr=log,
        )
        try:
            for _ in range(60):
                if proc.poll() is not None:
                    raise RuntimeError("server exited")
                try:
                    with urllib.request.urlopen(url + "/voices", timeout=2) as r:
                        if json.load(r)["candidates"][0]["id"] == uid:
                            break
                except OSError:
                    time.sleep(0.5)
            else:
                raise RuntimeError("server unavailable")
            yield
        finally:
            proc.terminate()
            proc.wait()


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 1550, "height": 1100})

    def wait(expr, timeout=60):
        deadline = time.monotonic() + timeout
        message = ""
        while not page.evaluate(expr):
            current = page.inner_text("#task")
            if "重试" in current or time.monotonic() > deadline:
                raise RuntimeError(current, page.inner_text("#progress"))
            if current != message:
                message = current
                print(message, flush=True)
            page.wait_for_timeout(1000)

    old = sha(test / "output/S06.mp4")
    with server():
        page.goto(url)
        wait("window.timeline && A.readyState>1")
        page.click("#voices")
        page.fill("article input", "M25 冷启动测试")
        page.get_by_text("存为候选").click()
        wait("D.selected.id && !busy")
        assert not (test / "versions").exists()
        page.goto("about:blank")
    with server():
        page.goto(url)
        wait("window.timeline && A.readyState>1")
        assert page.input_value("#profiles") == uid + "PENDING_HUMAN"
        page.click("#full")
        wait("D.stage && !busy", 1800)
        assert sha(test / "output/S06.mp4") == old
        page.screenshot(path=test / "fresh.png")
        wait("D.status==='MP4 草稿' && !busy", 1800)
        dest = test / "versions" / load(test / "versions/current.json")
        tl = load(dest / "timeline.json")
        assert all(
            b["variants"][b["variant"]]["spec"]["profile"] == uid for b in tl["beats"]
        )
        assert all(e["source"] == "estimated" for b in tl["beats"] for e in b["events"])
        assert sha(dest / "output/S06.mp4") != old
        page.click("#movie")
        wait("document.querySelector('video').currentTime>1")
        page.click("#close")
        page.on("dialog", lambda d: d.accept())
        for version in ["original", dest.name]:
            page.select_option("#versions", version)
            with page.expect_navigation():
                page.click("#restore")
            wait("window.timeline && A.readyState>1")
            assert page.evaluate("D.version") == version
        print(dest, sha(dest / "output/S06.mp4"), flush=True)
    browser.close()
