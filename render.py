"""Offline export of the trusted local S06 slice. No wall-clock capture."""

import base64
import json
import subprocess as sp
import time
from hashlib import sha256
from pathlib import Path

from playwright.sync_api import sync_playwright

from app import inputs, movie
from timeline import FRAME, assemble, digest, load, save, sha
from voice import AUDIO, pcm

FPS = 30
CODEC = [
    "-an",
    "-c:v",
    "libx264",
    "-pix_fmt",
    "yuv420p",
    "-crf",
    "19",
    "-preset",
    "veryfast",
    "-r",
    "30",
]
MASTER = AUDIO / "master.wav"
import media

FF = None  # resolved per call via media.FF() — ffmpeg may be configured through env


def probe(path):
    return media.probe(path)


def screenshotter(browser, tl):
    page = browser.new_page(viewport={"width": 1080, "height": 1920})
    page.set_content("""<!doctype html><style>body{margin:0}svg{display:block;font-family:"Microsoft YaHei",sans-serif}</style>
        <svg id="frame" viewBox="0 0 1080 1920" width="1080" height="1920"></svg>""")
    page.add_script_tag(path="animation.js")
    page.evaluate("t=>{window.timeline=t;renderAt(0)}", tl)
    page.evaluate("document.fonts.ready")
    session = page.context.new_cdp_session(page)

    def frame(i):
        state = page.evaluate(
            """i=>{
            const state=renderAt(i/30)
            const over=[...document.querySelectorAll('text')].some(el=>{
                const b=el.getBoundingClientRect()
                return b.left<76||b.right>950||b.bottom>1574||b.top<115
            })
            return {...state,over}
        }""",
            i,
        )
        if state["over"]:
            raise ValueError(f"Text outside frame {i}")
        png = base64.b64decode(
            session.send(
                "Page.captureScreenshot", {"format": "png", "optimizeForSpeed": True}
            )["data"]
        )
        return png, state

    return frame


def encode(browser, tl, clip):
    frame = screenshotter(browser, tl)
    frames = tl["samples"] // FRAME
    events = {
        e["id"]: (e["trigger"] + FRAME - 1) // FRAME
        for b in tl["beats"]
        for e in b["events"]
    }
    first = {}
    checks = sorted(
        {
            0,
            frames - 1,
            *[
                n + k
                for n in events.values()
                for k in (-1, 0, 12)
                if 0 <= n + k < frames
            ],
        }
    )
    hashes = {}
    tmp = clip.with_suffix(".part.mp4")
    with sp.Popen(
        media.FF([])
        + ["-f", "image2pipe", "-framerate", "30", "-vcodec", "png", "-i", "-"]
        + CODEC
        + [tmp],
        stdin=sp.PIPE,
    ) as proc:
        for i in range(frames):
            picture, state = frame(i)
            for k, v in state["states"].items():
                if v == "visible":
                    first.setdefault(k, i)
            if i in checks:
                hashes[i] = sha256(picture).hexdigest()
                if i == events["S06.B03.E01"] + 12:
                    Path("output/cover.png").write_bytes(picture)
            if i % 90 == 0:
                print("渲染", i, "/", frames, flush=True)
            proc.stdin.write(picture)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("H.264 failed")
    if first != events:
        raise ValueError((first, events))
    for i in checks[1::2] + checks[::2][::-1] + checks[:3]:
        if sha256(frame(i)[0]).hexdigest() != hashes[i]:
            raise ValueError(f"Non-deterministic F{i}")
    assert int(probe(tmp)[0]["nb_frames"]) == frames
    tmp.replace(clip)
    return {"observed": first, "frames": frames, "repeat_png_sha256": hashes}


def export():
    start = time.perf_counter()
    tl = load("timeline.json")
    if (
        assemble(load("overrides.json", {})) != tl
        or sha256(pcm(MASTER)).hexdigest() != tl["pcm_sha256"]
    ):
        raise RuntimeError("Stale timeline, run python timeline.py")
    if any("待确认" not in x and "过期" not in x for x in tl["issues"]):
        raise RuntimeError(str(tl["issues"]))
    revision = inputs()
    build = load("build.json", {})
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception:  # bundled browser missing -> system Edge/Chrome
            for channel in ("msedge", "chrome"):
                try:
                    browser = pw.chromium.launch(channel=channel)
                    break
                except Exception:
                    continue
            else:
                raise
        env = {
            "chromium": browser.version,
            "fonts": [sha("C:/Windows/Fonts/" + f) for f in ("msyh.ttc", "msyhbd.ttc")],
            "ffmpeg": sp.check_output([media.ffmpeg_exe(), "-version"], text=True).splitlines()[
                0
            ],
            "codec": CODEC,
            "svg": sha("animation.js"),
            "exporter": sha(__file__),
        }
        key = digest([env, tl])
        clip = Path("scenes") / f"S06-{key}.mp4"
        clip.parent.mkdir(exist_ok=True)
        if clip.exists() and build.get("clip_sha") == sha(clip):
            if (
                movie.exists()
                and build.get("input") == revision
                and build.get("sha") == sha(movie)
            ):
                print("cache hit", time.perf_counter() - start)
                return
            qa = build["qa"]
        else:
            qa = encode(browser, tl, clip)
        browser.close()
    print("合成 H.264 + AAC", flush=True)
    tmp = movie.with_suffix(".part.mp4")
    sp.run(
        media.FF([])
        + [
            "-i",
            clip,
            "-i",
            MASTER,
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-af",
            "volume=2.4dB,alimiter=limit=0.80:level=false:latency=true"
            if Path("profile.json").exists()
            else "volume=5.2dB,alimiter=limit=0.80:level=false:latency=true",
            "-ar",
            "48000",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            tmp,
        ],
        check=True,
    )
    print("验证 · 完整解码、音轨与帧数", flush=True)
    sp.run(media.FF(["-xerror", "-i", tmp, "-f", "null", "-"]), check=True)
    video, audio = probe(tmp)
    assert (
        int(video["nb_frames"]) == tl["samples"] // FRAME
        and audio["codec_name"] == "aac"
    )
    assert abs(float(audio["duration"]) - tl["samples"] / 48000) < 1 / FPS
    import numpy as np

    raw = sp.check_output(media.FF(["-i", tmp, "-vn", "-f", "s16le", "-"]))
    a, b = np.frombuffer(pcm(MASTER), "<i2"), np.frombuffer(raw, "<i2")
    count = min(len(a), len(b))
    correlation = float(np.corrcoef(a[:count], b[:count])[0, 1])
    if abs(len(a) - len(b)) > FRAME or not correlation > 0.98:
        raise ValueError("音轨与主 WAV 不符")
    qa["correlation"] = correlation
    if revision != inputs():
        raise RuntimeError("Inputs changed during export")
    tmp.replace(movie)
    save(
        "build.json",
        {
            "input": revision,
            "environment": env,
            "clip_sha": sha(clip),
            "sha": sha(movie),
            "qa": qa,
            "elapsed": time.perf_counter() - start,
            "review": "PENDING_HUMAN",
        },
    )
    print(movie, sha(movie), time.perf_counter() - start)


if __name__ == "__main__":
    export()
