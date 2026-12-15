"""Publication checks for this draft or this exact media version. No network calls."""

import math
import re

from voice import load, sha

from .board import outline, width
from .post import plain
from .speech import dictionary, spoken


def report(board, safety=None, audio=None, *, term_error="", integrity=()):
    """Separate measured results, editorial suggestions and untested dimensions."""
    rows = []

    def add(label, summary, problems, pending=False):
        rows.append(
            {
                "label": label,
                "summary": summary,
                "issues": problems,
                "state": "review" if problems else "pending" if pending else "ok",
            }
        )

    def issue(text, beat=None, sub=None):
        return {"text": text, "line": beat["line"] if beat else None, "cue": sub}

    beats = board["beats"]
    captions = []
    terms = [issue(term_error)] if term_error else []
    tests = set()
    for b in beats:
        phrases = b["text"].splitlines()
        for i, (line, caption) in enumerate(zip(phrases, b["captions"]), 1):
            cue = f"{b['id']}.L{i}"
            flat = caption.replace("|", "")
            if len(caption.split("|")) > 2 or any(
                width(s) > 15.5 for s in caption.split("|")
            ):
                captions.append(issue(f"{cue} 字幕过宽，请拆句。", b, cue))
            # A replacement belongs only in synthesis, never in public copy.
            for _, word, sound in b.get("hits", []):
                if word not in line:
                    continue
                tests.add(word)
                if word not in flat:
                    terms.append(
                        issue(
                            f"{cue} 字幕缺少原词「{word}」，请核对缩写或读音替换。",
                            b,
                            cue,
                        )
                    )
            for token in (
                set(re.findall(r"\b[A-Z][A-Za-z0-9-]{1,}\b", line, re.ASCII)) - tests
            ):
                if token not in flat and token not in ("A", "I"):
                    terms.append(
                        issue(f"{cue} 字幕未保留「{token}」，请核对。", b, cue)
                    )
            numbers = lambda s: set(re.findall(r"(?<![A-Za-z0-9])\d+(?:\.\d+)?", s))
            if numbers(line) and numbers(flat) and numbers(line) != numbers(flat):
                terms.append(
                    issue(f"{cue} 旁白和字幕中的数字不同，请核对单位与取舍。", b, cue)
                )

    subs = board.get("subs", [])
    lookup = {b["id"]: b for b in beats}
    for i, sub in enumerate(subs):
        n = sub["end"] - sub["at"]
        b = lookup[sub["beat"]]
        if (
            n <= 0
            or sub["at"] != (subs[i - 1]["end"] if i else 0)
            or (i == len(subs) - 1 and sub["end"] != board["samples"])
        ):
            captions.append(
                issue(f"{sub['id']} 字幕边界不连续，请检查时间。", b, sub["id"])
            )
        elif n < 0.45 * 48000 or width(sub["text"].replace("|", "")) * 48000 / n > 10:
            captions.append(
                issue(
                    f"{sub['id']} 仅 {n / 48000:.2f} 秒，请精简或调整字幕。",
                    b,
                    sub["id"],
                )
            )
    add(
        "字幕",
        f"{len(subs)} 条 · 边界与阅读速度" if subs else "已查字宽，录音后检查时长",
        captions,
        not subs,
    )
    add("术语与数字", f"核对字幕原词与数字 · 词典命中 {len(tests)} 词", terms)
    sound = []
    if audio:
        lufs, peak = audio["lufs"], audio["true_peak"]
        if not math.isfinite(lufs) or not -19 <= lufs <= -13:
            sound.append(issue("综合响度偏离本项目 −16 LUFS 目标，建议重新混音。"))
        if not math.isfinite(peak) or peak > -1:
            sound.append(issue("真峰值超过 −1 dBTP，建议降低峰值。"))
        title = f"{audio['source']} · {lufs:.1f} LUFS / {peak:.1f} dBTP"
    else:
        title = "等待有效的音轨"
    add("音量", title, sound, not audio)

    risks = []
    if safety:
        for item in safety["risks"]:
            b = lookup[item["beat"]]
            risks.append(
                issue(
                    f"{item['frame'] / 30:.2f} 秒 · 「{item['text']}」{item['reason']}，请缩短或移位。",
                    b,
                    item["sub"],
                )
            )
            risks[-1]["frame"] = item["frame"]
    add(
        "画面遮挡",
        f"{safety['frames']} 个抽检帧 · 文字安全区与字幕重叠"
        if safety
        else "生成新版预览后抽检文字位置",
        risks,
        not safety,
    )
    post = board["post"]
    copy = [issue(note, beats[0]) for note in post["notes"]]
    if not beats[0].get("poster"):
        copy.append(issue("建议补充首镜封面，方便对照标题。", beats[0]))
    if len(post["title"]) > 20:
        copy.append(issue("标题超过本项目建议的 20 字，请查看信息流折行。"))
    for b in beats:
        if b["art"][0] == "仓库":
            repo = "/".join(b["art"][1:])
            if f"https://github.com/{repo}" not in post["body"].split():
                copy.append(
                    issue(f"画面中的 {repo} 和正文链接未对应，请核对仓库字段。", b)
                )
    for field in ["title", "body"]:
        if re.search(r"\{[^{}]*\}", post[field]):
            copy.append(issue("文案里仍有未展开的占位符，请核对。"))
    add("封面与文案", "标题、结果、仓库与占位符", copy)
    if integrity:
        add(
            "版本一致性",
            "当前文件与已检查版本不同",
            [issue(text) for text in integrity],
        )
    return {
        "checks": rows,
        "manual": "仍需听审术语与接缝，用手机核对实际遮挡、开场和发布文案。",
        "human": "PENDING_HUMAN",
    }


def preflight(script, raw, folder=None):
    if not folder:
        board = outline(script)
        try:
            spoken(board["beats"], dictionary(raw))
        except ValueError as e:
            return report(board, term_error=f"请检查发音词典。{e}")
        return report(board)
    preview = load(folder / "preview.json")
    if (folder / "episode.md").read_bytes() != script.encode() or (
        folder / "dictionary.json"
    ).read_bytes() != raw.encode():
        return preflight(script, raw)
    if preview.get("timeline") != sha(folder / "timeline.json"):
        raise ValueError("时间轴校验失败，请重新生成预览。")
    timeline = load(folder / "timeline.json")
    if not timeline.get("post"):
        raise ValueError("历史版本缺少发布文案，请先生成新版预览。")
    problems = []
    for name, expected in preview.get("files", {}).items():
        if name in (
            "cover.png",
            "cover-9x16.png",
            "captions.srt",
            "episode.md",
            "dictionary.json",
        ):
            path = folder / name
            if not path.is_file() or sha(path) != expected:
                problems.append(f"{name} 已更改，请重新生成预览。")
    if (
        not (folder / "post.txt").exists()
        or (folder / "post.txt").read_bytes() != plain(timeline["post"]).encode()
    ):
        problems.append("发布文案与时间轴未对应，请重新预览。")
    audio = preview.get("audio")
    wav = folder / "master.wav"
    if not wav.exists() or sha(wav) != timeline["audio"]:
        problems.append("主音轨已更改，请重新生成预览。")
        audio = None
    qa = load(folder / "qa.json", {})
    if qa:
        mp4 = folder / "video.mp4"
        if (
            not mp4.is_file()
            or sha(mp4) != qa.get("sha256")
            or qa.get("decode") != "PASS"
        ):
            problems.append("成片校验失败，请重新导出。")
            audio = None
        else:
            audio = {**qa, "source": "MP4"}
    return report(timeline, preview.get("safety"), audio, integrity=problems)
