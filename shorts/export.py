"""One renderer for local preview and frame-addressed MP4s."""

import base64
import concurrent.futures
import json
import os
import re
import shutil
import subprocess as sp
import tempfile
import time
import zipfile
from pathlib import Path

from playwright.sync_api import sync_playwright

from voice import digest, load, save, sha

from .post import plain
from .produce import loudness

HERE = Path(__file__).parent
RENDERER = ("art.js", "graph.js", "tour.js", "draw.js")


def page(pw, timeline):
    b = pw.chromium.launch(channel="chrome", args=["--disable-gpu"])
    p = b.new_page()
    p.set_content("<canvas id=art width=1080 height=1920></canvas>")
    for name in RENDERER:
        p.add_script_tag(path=HERE / name)
    p.evaluate("m=>{M=m}", timeline)
    return b, p


def image(p, n, cover=False):
    info, b64 = p.evaluate(
        """([n,cover])=>{
 const r=renderAt(n,cover);
 return [r,cv.toDataURL(cover?'image/png':'image/jpeg',.974).split(',')[1]]
 }""",
        [n, cover],
    )
    return info, base64.b64decode(b64)


def proof(folder):
    tl = load(folder / "timeline.json")
    with sync_playwright() as pw:
        b, p = page(pw, tl)
        times = {0, tl["frames"] - 1}
        if tl["beats"][0].get("poster"):
            # Include the opening transition in the reverse-seek comparison.
            times.update(range(30, min(47, tl["frames"])))
        for beat in tl["beats"]:
            times.add((beat["start"] + beat["end"]) // 3200)
            for e in beat["events"]:
                f = (e["at"] + 1599) // 1600
                if f * 1600 >= beat["end"]:
                    raise ValueError("事件太晚，无法显示 " + e["id"])
                for k in (f - 1, f, f + 4):
                    if 0 <= k < tl["frames"]:
                        times.add(k)
        state = {n: image(p, n) for n in sorted(times)}
        for info, _ in state.values():
            if info["err"]:
                raise ValueError("画面文字过长，请精简 " + str(info["err"]))
        for n in sorted(times, reverse=True):
            if image(p, n) != state[n]:
                raise ValueError("画面重复绘制不一致")
        for beat in tl["beats"]:
            for e in beat["events"]:
                f = (e["at"] + 1599) // 1600
                if e["id"] not in state[f][0]["seen"] or (
                    f and e["id"] in state[f - 1][0]["seen"]
                ):
                    raise ValueError("未观察到事件 " + e["id"])
        if tl["beats"][0].get("poster"):
            _, vertical = image(p, 0, True)
            (folder / "cover-9x16.png").write_bytes(vertical)
        p.evaluate("cv.height=1440")
        _, png = image(p, 20, True)
        (folder / "cover.png").write_bytes(png)
        save(
            folder / "preview.json",
            {
                "chrome": b.version,
                "timeline": sha(folder / "timeline.json"),
                "renderer": [sha(HERE / x) for x in RENDERER],
                "frames": {k: v[0] for k, v in state.items()},
            },
        )
        b.close()


def check(path, tl):
    data = sp.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-count_frames",
            "-show_streams",
            "-of",
            "json",
            path,
        ]
    )
    v, a = json.loads(data)["streams"]
    if not (
        v["width"] == 1080
        and v["height"] == 1920
        and v["pix_fmt"] == "yuv420p"
        and v["codec_name"] == "h264"
        and v["r_frame_rate"] == "30/1"
        and int(v["nb_read_frames"]) == tl["frames"]
        and a["codec_name"] == "aac"
        and a["sample_rate"] == "48000"
        and abs(float(a["duration"]) - tl["dur"]) <= 1 / 30
    ):
        raise ValueError("媒体格式或时长异常")
    sp.run(
        ["ffmpeg", "-v", "error", "-xerror", "-i", path, "-f", "null", "-"], check=True
    )
    l, pk = loudness(path)
    return {
        "sha256": sha(path),
        "frames": tl["frames"],
        "duration": tl["dur"],
        "lufs": l,
        "true_peak": pk,
        "decode": "PASS",
        "human": "PENDING_HUMAN",
    }


def frame_key(tl, i, proof):
    """The progress bar depends on total duration. Grid morphs need the previous shot."""
    b = tl["beats"][i]
    prev = tl["beats"][i - 1]["art"] if i else []
    captions = [c for c in tl["subs"] if c["at"] < b["end"] and c["end"] > b["start"]]
    return digest(
        [
            1,
            proof["chrome"],
            proof["renderer"],
            tl["ep"],
            tl["dur"],
            i,
            prev,
            b.get("pair"),
            b.get("poster"),
            b.get("illustration"),
            {k: b[k] for k in ("start", "end", "scene", "title", "art", "events")},
            captions,
        ]
    )


def frames(tl, i, proof, tmp, cache):
    beat = tl["beats"][i]
    key = frame_key(tl, i, proof)
    archive = cache / (key + ".zip")
    part = range((beat["start"] + 1599) // 1600, (beat["end"] + 1599) // 1600)
    if archive.exists():
        try:
            with zipfile.ZipFile(archive) as z:
                for n in part:
                    name = f"{n:05d}.jpg"
                    (tmp / name).write_bytes(z.read(name))
            return beat["id"]
        except (zipfile.BadZipFile, KeyError, EOFError):
            pass
    work = tmp / (key + ".zip")
    with sync_playwright() as pw, zipfile.ZipFile(work, "w") as z:
        browser, page_obj = page(pw, tl)
        if browser.version != proof["chrome"]:
            raise ValueError("浏览器版本已变，请重新预览")
        for n in part:
            r, jpg = image(page_obj, n)
            if r["err"]:
                raise ValueError("画面文字过长，请精简 " + str(r["err"]))
            name = f"{n:05d}.jpg"
            (tmp / name).write_bytes(jpg)
            z.writestr(name, jpg)
        browser.close()
    work.replace(archive)


def same_movie(folder, tl, preview):
    """A post-only edit can reuse an intact MP4, including manually tuned timing."""
    key = tl.get("parent") or ""
    if not re.fullmatch(r"\d{8}-\d{6}-[a-f0-9]{8}", key):
        return None
    parent = folder.parent / key
    source = parent / "video.mp4"
    qa = load(parent / "qa.json", {})
    if (
        qa.get("decode") != "PASS"
        or not source.is_file()
        or sha(source) != qa.get("sha256")
    ):
        return None
    before = load(parent / "preview.json", {})
    path = parent / "timeline.json"
    if not path.is_file() or before.get("timeline") != sha(path):
        return None
    old = load(path)
    if tl["audio"] != old["audio"] or len(tl["beats"]) != len(old["beats"]):
        return None
    if all(
        frame_key(tl, i, preview) == frame_key(old, i, before)
        for i in range(len(tl["beats"]))
    ):
        return source
    return None


def export(folder, progress=print):
    start = time.perf_counter()
    tl = load(folder / "timeline.json")
    if load(folder / "preview.json").get(
        "timeline", sha(folder / "timeline.json")
    ) != sha(folder / "timeline.json"):
        raise ValueError("时间轴已发生变化，请重新预览")
    if sha(folder / "master.wav") != tl["audio"]:
        raise ValueError("声音校验失败")
    if load(folder / "preview.json")["renderer"] != [sha(HERE / x) for x in RENDERER]:
        raise ValueError("画面引擎已升级，请先重新生成预览")
    if (
        "post" in tl
        and (folder / "post.txt").read_bytes() != plain(tl["post"]).encode()
    ):
        raise ValueError("发布文案已变，请在分镜中修改并重新预览")
    if (folder / "qa.json").exists() and sha(folder / "video.mp4") == load(
        folder / "qa.json"
    )["sha256"]:
        return folder
    count = tl["frames"]
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)

        cache = folder.parent / "frames"
        cache.mkdir(exist_ok=True)
        preview = load(folder / "preview.json")
        source = same_movie(folder, tl, preview)
        if source:
            progress("画面和音轨未变，沿用原片")
            shutil.copyfile(source, tmp / "video.mp4")
            reused = [b["id"] for b in tl["beats"]]
        else:
            groups = min(6, max(1, (os.cpu_count() or 2) // 3))
            progress(f"绘制 {count} 帧 · 1080 × 1920")
            with concurrent.futures.ThreadPoolExecutor(groups) as pool:
                reused = list(
                    filter(
                        None,
                        pool.map(
                            lambda i: frames(tl, i, preview, tmp, cache),
                            range(len(tl["beats"])),
                        ),
                    )
                )
            progress("合成画面和旁白")
            sp.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-y",
                    "-framerate",
                    "30",
                    "-i",
                    tmp / "%05d.jpg",
                    "-i",
                    folder / "master.wav",
                    "-vf",
                    "scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p",
                    "-colorspace",
                    "bt709",
                    "-color_primaries",
                    "bt709",
                    "-color_trc",
                    "bt709",
                    "-c:v",
                    "libx264",
                    "-crf",
                    "18",
                    "-preset",
                    "veryfast",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    "-movflags",
                    "+faststart",
                    tmp / "video.mp4",
                ],
                check=True,
            )
        progress("全片解码 · 检查音量与帧数")
        qa = check(tmp / "video.mp4", tl)
        (tmp / "video.mp4").replace(folder / "video.mp4")
        with zipfile.ZipFile(
            tmp / "kit.zip", "w", compression=zipfile.ZIP_DEFLATED
        ) as z:
            for k in (
                "video.mp4",
                "cover.png",
                *(["cover-9x16.png"] if (folder / "cover-9x16.png").is_file() else []),
                "captions.srt",
                *(["post.txt"] if "post" in tl else []),
                "master.wav",
                "episode.md",
                "timeline.json",
            ):
                z.write(folder / k, k)
        (tmp / "kit.zip").replace(folder / "kit.zip")
        save(
            folder / "qa.json",
            dict(
                qa,
                reusedShots=reused,
                reusedVideo=bool(source),
                renderSeconds=time.perf_counter() - start,
            ),
        )
    return folder
