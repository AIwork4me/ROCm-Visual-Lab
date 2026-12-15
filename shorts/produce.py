"""Build an immutable preview from a validated storyboard, then render it separately."""

import hashlib
import json
import re
import secrets
import subprocess
import time

import numpy as np
import soundfile as sf
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, resample_poly, sosfilt

from voice import load, save, sha

from . import conversation
from .board import align, read, weight
from .post import plain
from .speech import OUT, REV, record

RATE = 48000
FRAME = 1600


def assign(rows, r):
    samples, sr = sf.read(OUT / "takes" / (r["key"] + ".wav"))
    if sr != 24000:
        raise ValueError("录音采样率错误")
    phrases = [b["text"].splitlines() for b in rows]
    cuts = align(
        samples,
        [line for group in phrases for line in group],
        np.cumsum(list(map(len, phrases))),
    )
    j = 0
    for b, ls in zip(rows, phrases):
        b.update(take=r["key"], sha256=r["sha256"], cuts=cuts[j : j + len(ls) + 1])
        j += len(ls)


def phrase_text(row, index):
    """Slice the actual pronunciation replacements without changing word boundaries."""
    lines = row["text"].splitlines()
    if not 0 <= index < len(lines):
        raise ValueError("请选择本镜的一行旁白")
    start = sum(map(len, lines[:index]))
    text = lines[index]
    end = start + len(text)
    for pos, source, replacement in reversed(row["hits"]):
        if pos >= end or pos + len(source) <= start:
            continue
        if pos < start or pos + len(source) > end:
            raise ValueError("词典术语跨过这两行，请改用「只重录本镜」")
        left = pos - start
        text = text[:left] + replacement + text[left + len(source) :]
    return text


def read_take(key, expected):
    path = OUT / "takes" / (key + ".wav")
    if not path.is_file() or sha(path) != expected:
        raise ValueError("原录音已变动，请重新生成预览")
    samples, rate = sf.read(path)
    if rate != 24000 or samples.ndim != 1 or not np.isfinite(samples).all():
        raise ValueError("录音格式异常")
    return samples


def check_join(row, index):
    """Reject uncertain boundaries before loading the GPU or recording."""
    source = read_take(row["take"], row["sha256"])
    cuts = row["cuts"]
    left, right = cuts[index : index + 2]
    if not 0 <= cuts[0] <= left < right <= cuts[-1] <= len(source):
        raise ValueError("段落边界异常，请改用「只重录本镜」")
    # A text-based alignment may fall inside a spoken syllable. Don't cut it.
    for boundary in (left, right):
        if (
            cuts[0] < boundary < cuts[-1]
            and np.sqrt(np.mean(source[boundary - 120 : boundary + 120] ** 2)) > 0.025
        ):
            raise ValueError("段落之间没有清晰停顿，容易截断发音，请改用「只重录本镜」")
    return source


def splice(row, index, take, source):
    """Keep other phrases sample-exact. Only fade the edges of the new recording."""
    cache = OUT / "takes"
    cuts = row["cuts"]
    left, right = cuts[index : index + 2]
    audio = read_take(take["key"], take["sha256"])
    if len(audio) < 2400:
        raise ValueError("录音太短，请改用「只重录本镜」")
    edge = np.linspace(0, 1, 120)
    audio[:120] *= edge
    audio[-120:] *= edge[::-1]
    joined = np.concatenate((source[cuts[0] : left], audio, source[right : cuts[-1]]))
    delta = len(audio) - (right - left)
    new_cuts = [x - cuts[0] + (delta if i > index else 0) for i, x in enumerate(cuts)]
    # Use a distinct key space so speech inference can never read a splice as a raw take.
    spec = {
        "source": row["take"],
        "line": index + 1,
        "recording": take["key"],
        "cuts": cuts,
    }
    key = (
        "line-" + hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()
    )
    target = cache / (key + ".wav")
    if not target.exists():
        tmp = target.with_suffix(".tmp")
        sf.write(tmp, joined, 24000, format="WAV", subtype="DOUBLE")
        tmp.replace(target)
    row.update(take=key, sha256=sha(target), cuts=new_cuts, splice=spec)
    return spec


def assemble(board, offsets):
    parts = []
    subs = []
    cursor = 0
    beats = board["beats"]
    for b in beats:
        cuts = b["cuts"]
        src = OUT / "takes" / (b["take"] + ".wav")
        if sha(src) != b["sha256"]:
            raise ValueError("音频缓存已变动，请重新生成")
        clip, sr = sf.read(src, start=cuts[0], stop=cuts[-1])
        if sr != 24000:
            raise ValueError("音频采样率错误")
        y = resample_poly(clip, 2, 1)
        n = min(192, len(y) // 2)
        y[:n] *= np.linspace(0, 1, n)
        y[-n:] *= np.linspace(1, 0, n)
        parts.extend([y, np.zeros(b["pause"])])
        b["start"] = cursor
        b["end"] = cursor + len(y) + b["pause"]
        b["speechEnd"] = cursor + len(y)
        k = 0
        phrases = b["text"].splitlines()
        for i, (s, cap) in enumerate(zip(phrases, b["captions"])):
            at = cursor + (cuts[i] - cuts[0]) * 2
            end = cursor + (cuts[i + 1] - cuts[0]) * 2
            subid = b["id"] + ".L" + str(i + 1)
            start = at + offsets.get(subid, 0) * 48
            if not cursor <= start < b["speechEnd"] or (
                subs and start <= subs[-1]["at"]
            ):
                raise ValueError(f"{subid} 字幕不能越过前后句或镜头")
            subs.append(
                {"id": subid, "at": start, "base": at, "text": cap, "beat": b["id"]}
            )
            for e in b["events"]:
                nchar = e["char"] or 0
                if k <= nchar < k + len(s):
                    pos = weight(s[: nchar - k]) / max(1, weight(s))
                    anchor = at + round(pos * (end - at))
                    base = max(
                        cursor,
                        min(
                            end - 1,
                            anchor
                            + {
                                "anticipate": -7200,
                                "reinforce": 7200,
                                "synchronize": 0,
                            }[e["strategy"]],
                        ),
                    )
                    adjusted = base + 48 * offsets.get(e["id"], 0)
                    if not cursor <= adjusted < b["end"]:
                        raise ValueError(e["id"] + " 动画超出镜头")
                    e.update(anchor=anchor, base=base, at=adjusted, source="estimated")
            k += len(s) + 1
        cursor = b["end"]
    x = np.concatenate(parts)
    x = np.pad(x, (0, (-len(x)) % FRAME))
    beats[-1]["end"] = len(x)
    for i, sub in enumerate(subs):
        sub["end"] = subs[i + 1]["at"] if i + 1 < len(subs) else len(x)
    if subs[0]["at"] > RATE:
        raise ValueError("首条字幕延迟过长")
    # Keep the conversational track free of synthetic cue tones.
    x = sosfilt(butter(2, 65, fs=RATE, btype="highpass", output="sos"), x)
    for b in beats if board.get("profile") != "engineer-v1" else ():
        for e in b["events"]:
            at = e["at"]
            w = x[at : at + 16800]
            u = np.arange(len(w)) / RATE
            hz = {"boundary": 523, "reveal": 659, "result": 880}[e["action"]]
            w += (
                0.028
                * np.sin(2 * np.pi * hz * u)
                * np.minimum(u * 200, 1)
                * np.exp(-20 * u)
            )
    if offsets.keys() - (
        {s["id"] for s in subs}
        | {e["id"] for b in beats for e in b["events"] if e["action"] != "boundary"}
    ):
        raise ValueError("未知的字幕或事件")
    board.update(
        samples=len(x),
        rate=RATE,
        frames=len(x) // FRAME,
        dur=len(x) / RATE,
        subs=subs,
        offsets=offsets,
        review="PENDING_HUMAN",
    )
    return x


def loudness(path):
    p = subprocess.run(
        [
            "ffmpeg",
            "-nostats",
            "-i",
            path,
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        check=True,
    )
    log = p.stderr.decode("utf8", "replace")
    return [
        float(re.findall(s, log)[-1])
        for s in (r"I:\s+([-\d.]+) LUFS", r"Peak:\s+([-\d.]+) dBFS")
    ]


def master(x, path):
    sf.write(path, x, RATE, subtype="FLOAT")
    lufs, _ = loudness(path)
    y = x * 10 ** ((-16 - lufs) / 20)
    gain = np.minimum(
        1, 0.805 / np.maximum(0.000001, maximum_filter1d(np.abs(y), 1101))
    )
    y *= uniform_filter1d(gain, 461)
    sf.write(path, y, RATE, subtype="PCM_24")
    return (
        np.clip((np.sqrt((y.reshape(-1, FRAME) ** 2).mean(1)) / 0.19) ** 0.63, 0, 1)
        .round(3)
        .tolist()
    )


def illustrate(board, wave):
    """Freeze cross-shot inputs so the export cache follows the worked example."""
    first = board["beats"][0]
    boxes = next(
        (
            b
            for b in board["beats"]
            if b["art"][0] == "格子"
            and any(e["action"] == "reveal" for e in b["events"])
        ),
        None,
    )
    for b in board["beats"]:
        kind = b["art"][0]
        if kind in ("声轨", "微调") and boxes:
            cue = next((e for e in boxes["events"] if e["action"] == "reveal"), None)
            start, end = boxes["start"] // FRAME, boxes["end"] // FRAME
            if cue and start < end:
                b["illustration"] = {
                    "cue": cue["id"],
                    "from": start,
                    "peaks": wave[start:end],
                    "marker": (cue["at"] / FRAME - start) / (end - start),
                }
        if kind in ("双封面", "发帖"):
            b["illustration"] = {"poster": first.get("poster")}
            if kind == "双封面":
                b["illustration"]["opening"] = first["art"]
            if kind == "发帖":
                post = board["post"]
                b["illustration"]["headline"] = post["title"]
                link = re.search(r"https://github\.com/([\w.-]+/[\w.-]+)", post["body"])
                b["illustration"]["repo"] = link[1] if link else ""


def stamp(n):
    ms = round(n / 48)
    return (
        f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    )


def timing_inputs(row):
    """Moving source lines or changing cover art must not discard saved cue edits."""
    return (
        row["text"],
        row["spoken"],
        row["captions"],
        row["pause"],
        row["art"],
        [
            tuple(e.get(k) for k in ("id", "cue", "action", "strategy", "char"))
            for e in row["events"]
        ],
    )


def build(
    md,
    voice,
    raw,
    previous=None,
    mode="preview",
    beat=None,
    offsets=None,
    progress=print,
    profile=None,
):
    start = time.perf_counter()
    b = read(md, raw)
    if profile is None:
        profile = "engineer-v1" if voice == conversation.NAME else "description"
    fixed = profile == "engineer-v1"
    if profile not in ("engineer-v1", "description"):
        raise ValueError("声音配置无效")
    if fixed and voice != conversation.NAME:
        raise ValueError("请重新选择定版声音")
    b["profile"] = profile
    model = conversation.BASE if fixed else REV
    if not voice.strip():
        raise ValueError("请导入已确认声音描述")
    prev = load(previous / "timeline.json", {}) if previous else {}
    current = hashlib.sha256(voice.encode()).hexdigest()
    same = (
        prev.get("profile", "description") == profile
        and prev.get("model", REV) == model
        and (not fixed or prev.get("reference") == conversation.REFERENCE)
        and prev.get("voice") == current
        and prev.get("ep") == b["ep"]
    )
    rows = b["beats"]
    old = {v["id"]: v for v in prev.get("beats", [])} if same else {}
    if mode in ("repair", "timing", "line") and (
        not same
        or (previous / "episode.md").read_bytes() != md.encode()
        or (previous / "dictionary.json").read_bytes() != raw.encode()
    ):
        raise ValueError("稿件或声音已变，请先生成预览")
    if mode == "repair" and beat not in old:
        raise ValueError("请先选择分镜")
    changed = []
    used = []
    for row in rows:
        row["fieldsKey"] = hashlib.sha256(
            json.dumps(row, sort_keys=True).encode()
        ).hexdigest()
        p = old.get(row["id"])
        if (
            mode == "all"
            or not p
            or p["spoken"] != row["spoken"]
            or (mode == "repair" and row["id"] == beat)
        ):
            changed.append(row)
        else:
            row.update({k: p[k] for k in ("take", "sha256", "cuts")})
            if "splice" in p:
                row["splice"] = p["splice"]
            if row["text"] != p["text"]:
                # Reflow a caption within an identical spoken take. Keep adjacent audio untouched.
                left, right = p["cuts"][0], p["cuts"][-1]
                samples, _ = sf.read(
                    OUT / "takes" / (p["take"] + ".wav"), start=left, stop=right
                )
                row["cuts"] = [
                    left + n for n in align(samples, row["text"].splitlines(), [])
                ]
    if mode == "line":
        match = re.fullmatch(r"(S\d+\.B\d+)\.L([1-9]\d*)", beat or "")
        if not match or match[1] not in old or changed:
            raise ValueError("请选择已保存的旁白段落")
        row = next(r for r in rows if r["id"] == match[1])
        index = int(match[2]) - 1
        request = [(phrase_text(row, index), secrets.randbits(30))]
        source = check_join(row, index)
        used = (
            conversation.record(request, OUT / "takes", progress)
            if fixed
            else record(request, voice, progress)
        )
        progress("拼接新段落，保留其他录音")
        splice(row, index, used[0], source)
        b["retake"] = beat
    if mode == "timing" and changed:
        raise ValueError("原预览不可用")
    if changed:
        groups = (
            [rows]
            if not fixed and len(changed) == len(rows)
            else [[row] for row in changed]
        )
        requests = [
            (
                "\n\n".join(row["spoken"] for row in group),
                (97 if fixed else 123) if mode == "preview" else secrets.randbits(30),
            )
            for group in groups
        ]
        if fixed:
            used = conversation.record(requests, OUT / "takes", progress)
        else:
            used = record(requests, voice, progress)
        for group, take in zip(groups, used):
            assign(group, take)
    if offsets is None:
        stable = {
            r["id"]
            for r in rows
            if r not in changed
            and timing_inputs(r) == timing_inputs(old[r["id"]])
            and not (mode == "line" and r["id"] == match[1])
        }
        offsets = {
            k: v
            for k, v in prev.get("offsets", {}).items()
            if k.rsplit(".", 1)[0] in stable
        }
    progress("根据实际停顿对齐字幕与动画")
    x = assemble(b, offsets)
    folder = OUT / (time.strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(4))
    folder.mkdir(parents=True)
    for name, content in [
        ("episode.md", md),
        ("post.txt", plain(b["post"])),
        ("description.txt", voice),
        ("dictionary.json", raw),
    ]:
        (folder / name).write_bytes(content.encode())
    wav = folder / "master.wav"
    wave = master(x, wav)
    illustrate(b, wave)
    b.update(
        wave=wave,
        voice=current,
        model=model,
        reference=conversation.REFERENCE if fixed else None,
        dictionary=sha(folder / "dictionary.json"),
        audio=sha(wav),
        id=folder.name,
        parent=prev.get("id"),
        changed=[match[1]] if mode == "line" else [x["id"] for x in changed],
        takes=used,
        buildSeconds=time.perf_counter() - start,
    )
    (folder / "captions.srt").write_bytes(
        "\n\n".join(
            f"{i + 1}\n{stamp(s['at'])} --> {stamp(s['end'])}\n"
            + s["text"].replace("|", "\n")
            for i, s in enumerate(b["subs"])
        ).encode("utf-8-sig")
    )
    save(folder / "timeline.json", b)
    return folder
