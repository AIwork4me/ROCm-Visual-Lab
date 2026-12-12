"""Decode final streams and compare encoded frames against independently sought SVG."""

import subprocess as sp
from pathlib import Path

import numpy as np
from playwright.sync_api import sync_playwright

from render import FF, MASTER, movie, probe, screenshotter
from timeline import FRAME, MD, RATE, assemble, load, parse, pcm, save, sha
from voice import rewrite


def verify_input():
    md = MD.read_text("utf8")
    beats = parse(md)
    assert len(beats) == 4 and "寄存器" in beats[0]["text"]
    for fragment, change in [("B02：", "B01："), ("#### 旁白", "#### 无"), ("#### 动画", "#### 无")]:
        try:
            parse(md.replace(fragment, change, 1))
        except ValueError as error:
            assert "episode.md:" in str(error)
        else:
            raise AssertionError(fragment)
    assert rewrite("GPU GPU2 myGPU GPU Pro gpu", {"GPU": "G", "GPU Pro": "X"})[0] == "G GPU2 myGPU X gpu"
    tl = load("timeline.json")
    assert tl == assemble(load("overrides.json"))
    assert all("语义待确认" in m for m in tl["issues"])
    master = pcm(MASTER)
    pos = 0
    for b in tl["beats"]:
        assert b["start"] == pos
        data = pcm(b["variants"][b["variant"]]["path"])
        assert data == master[pos * 2 : b["voiceEnd"] * 2]
        pos = b["end"] + b["pad"]
        assert not any(master[b["voiceEnd"] * 2 : pos * 2])
        assert b["pad"] < FRAME
        assert b["subs"][0]["start"] == b["start"] and b["subs"][-1]["end"] == b["end"]
        for e in b["events"]:
            assert e["offset"] == e["expected"]
    assert tl["samples"] == pos == len(master) // 2 and pos % FRAME == 0
    return tl


def verify_media(tl):
    video, audio = probe(movie)
    assert (
        video["width"],
        video["height"],
        video["pix_fmt"],
        video["codec_name"],
        video["avg_frame_rate"],
    ) == (1080, 1920, "yuv420p", "h264", "30/1")
    assert audio["codec_name"] == "aac" and int(audio["sample_rate"]) == RATE
    for stream in [video, audio]:
        assert abs(float(stream["duration"]) * RATE - tl["samples"]) <= FRAME
    log = sp.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-xerror",
            "-i",
            movie,
            "-vf",
            "blackdetect=d=0.02:pix_th=0.02",
            "-af",
            "ebur128=peak=true:framelog=verbose",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stderr
    assert "black_start:" not in log and "I:         -inf" not in log
    summary = log[log.rfind("Integrated loudness:") :]
    assert "True peak" in summary
    print(summary)
    raw = sp.check_output(FF + ["-i", movie, "-vn", "-f", "s16le", "-"])
    a = np.frombuffer(pcm(MASTER), "<i2")
    b = np.frombuffer(raw, "<i2")
    assert abs(len(a) - len(b)) <= FRAME
    n = min(len(a), len(b))
    corr = float(np.corrcoef(a[:n], b[:n])[0, 1])
    assert corr > 0.98
    frames = load("build.json")["qa"]["observed"]
    indices = sorted(
        {i + k for i in frames.values() for k in [-1, 0, 12]} | {0, tl["samples"] // FRAME - 1}
    )

    def pixels(buf):
        return np.frombuffer(buf, "uint8").reshape((-1, 1920, 1080, 3))

    actual = pixels(
        sp.check_output(
            FF
            + [
                "-i",
                movie,
                "-vf",
                "select=" + "+".join(f"eq(n\\,{i})" for i in indices),
                "-fps_mode",
                "passthrough",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-",
            ]
        )
    )
    assert len(actual) == len(indices)
    errors = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        frame = screenshotter(browser, tl)
        for i, pic in zip(indices, actual):
            png, state = frame(i)
            ref = pixels(
                sp.check_output(FF + ["-i", "-", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], input=png)
            )[0]
            error = np.abs(pic.astype(np.int16) - ref)
            errors[i] = [round(float(error.mean()), 3), round(float(error[1410:1564].mean()), 3)]
            assert max(errors[i]) < 10, (i, errors[i])
            assert state["subtitle"] or i*FRAME>=tl["beats"][-1]["end"]
        browser.close()
    save(
        "evidence/media.json",
        {
            "streams": [video, audio],
            "loudness": summary,
            "blackdetect": 0,
            "correlation": corr,
            "frame_and_subtitle_rgb_mae": errors,
            "review": "PENDING_HUMAN",
        },
    )
    files = [
        MASTER,
        movie,
        Path("output/cover.png"),
        Path("output/S06.srt"),
        Path("timeline.json"),
        Path("overrides.json"),
    ]
    files.extend(Path(r["path"]) for r in load("audio/index.json").values())
    save("evidence/hashes.json", {f.as_posix(): sha(f) for f in files})


if __name__ == "__main__":
    verify_media(verify_input())
