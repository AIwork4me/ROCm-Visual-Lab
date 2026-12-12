"""RVL Markdown → sample intervals. All intervals are [start, end)."""

import hashlib
import re
import wave
from array import array
from pathlib import Path

from voice import AUDIO, FRAME, RATE, digest, generate, load, pcm, save, sha

MD = Path("episode.md")


def parse(md):
    beats, ids = [], set()
    scene = beat = field = None

    def fail(line, msg):
        raise ValueError(f"episode.md:{line} {msg}")

    for num, line in enumerate(md.splitlines(), 1):
        h = re.fullmatch(r"(#{1,6})\s+(.+)", line.strip())
        if h:
            level, title = len(h[1]), h[2].strip()
            field = None
            if level <= 2:
                scene = beat = None
            if level == 3:
                beat = None
            if (level == 2 and title.startswith("S")) or (
                level == 3 and title.startswith("B")
            ):
                m = re.fullmatch(r"([SB]\d+)\s*[：:]\s*(.+)", title)
                if not m or (level == 3 and not scene):
                    fail(num, "缺少场景、ID 或标题")
                key, title = m.groups()
                uid = key if level == 2 else scene["id"] + "." + key
                if uid in ids:
                    fail(num, "重复 ID " + uid)
                ids.add(uid)
                item = {"id": uid, "title": title, "line": num}
                if level == 2:
                    scene = item
                else:
                    beat = dict(**item, scene=scene, fields={})
                    beats.append(beat)
            elif level == 4 and beat:
                field = beat["fields"].setdefault(title, [])
        elif field is not None and line.strip():
            field.append([num, line.strip()])
    if not beats:
        fail(1, "缺少 Scene/Beat")
    for b in beats:
        fields = b["fields"]

        def content(key, fields=fields):
            return "\n".join(v for _, v in fields.get(key, []))

        for label in ["旁白", "动画"]:
            if not content(label):
                fail(b["line"], "缺少" + label)
        text = content("旁白")
        pause = content("观察停顿") or "0"
        if not re.fullmatch(r"\d+(\.\d+)?\s*秒?", pause):
            fail(fields["观察停顿"][0][0], "停顿格式错误")
        caps = content("字幕").splitlines() or re.findall(
            r".{1,16}(?:[，。！？]|$)|.{1,16}", text
        )
        events = []
        for line, raw in fields.get("事件", []):
            parts = [v.strip() for v in raw.lstrip("-* ").split("|")]
            if len(parts) != 4 or not all(parts) or not re.fullmatch(r"E\d+", parts[0]):
                fail(line, "事件格式错误")
            eid, cue, action, strategy = parts
            uid = b["id"] + "." + eid
            if uid in ids:
                fail(line, "重复 ID " + uid)
            ids.add(uid)
            if strategy not in ("anticipate", "reinforce", "synchronize"):
                fail(line, "未知策略")
            matches = re.fullmatch(r"(.+?)(?:#(\d+))?", cue)
            word = matches[1]
            positions = [m.start() for m in re.finditer(re.escape(word), text)]
            nth = int(matches[2] or 1)
            if not 1 <= nth <= len(positions):
                fail(line, "未找到锚点 " + cue)
            events.append(
                {
                    "id": uid,
                    "cue": cue,
                    "action": action,
                    "strategy": strategy,
                    "line": line,
                    "char": positions[nth - 1],
                }
            )
        if not events:
            events = [
                {
                    "id": b["id"] + ".boundary",
                    "cue": "Beat",
                    "action": "boundary",
                    "strategy": "synchronize",
                    "line": b["line"],
                    "char": None,
                }
            ]
        b.update(
            text=text,
            captions=caps,
            pause=round(float(pause.rstrip("秒")) * RATE),
            events=events,
        )
    return beats


def ms(sample):
    return round(sample * 1000 / RATE)


def stamp(sample):
    t = ms(sample)
    return f"{t // 3600000:02}:{t // 60000 % 60:02}:{t // 1000 % 60:02},{t % 1000:03}"


def clause_breaks(data, captions):
    """Seek low-energy gaps near phrase boundaries. Estimates always require listening."""
    import numpy as np

    samples = np.frombuffer(data, "<i2").astype(float)
    n = len(samples)
    weights = [len(re.sub("[A-Za-z0-9]+", "词词", c)) for c in captions]
    bounds = [0]
    energy = np.cumsum(np.r_[0, samples * samples])
    for j in range(1, len(weights)):
        target = int(n * sum(weights[:j]) / sum(weights))
        lo = max(bounds[-1] + 1, target - n // 5, 2400)
        hi = min(n - 2400, target + n // 5, n - (len(weights) - j))
        choices = np.arange(lo, hi, 480)
        if len(choices):
            power = (energy[choices + 2400] - energy[choices - 2400]) / 4800
            target = int(
                choices[np.argmin(np.log1p(power) + 10 * abs(choices - target) / n)]
            )
        bounds.append(target)
    return bounds


def assemble(overrides, write=False):
    index = load(AUDIO / "index.json")
    beats = parse(MD.read_text("utf8"))
    track = bytearray()
    issues = []
    srt = []

    def apply(item, base, signature):
        edit = overrides.get(item["id"], {})
        item["binding"] = digest([signature, base])
        if edit and edit.get("binding") != item["binding"]:
            issues.append(item["id"] + " 调整已过期，请重审")
            edit = {}
        item["base"] = base
        item.update(base)
        for k in base:
            if k in edit:
                if type(edit[k]) != int:
                    raise ValueError(k)
                item[k] = edit[k]

    for i, b in enumerate(beats):
        start = len(track) // 2
        if not i or beats[i - 1]["scene"]["id"] != b["scene"]["id"]:
            origin = start
        variants = {v: index[b["id"] + "." + v] for v in ("dict", "raw")}
        row = variants[overrides.get(b["id"], {}).get("variant", "dict")]
        if row["spec"]["display_text"] != b["text"] or sha(row["path"]) != row["sha"]:
            raise ValueError("语音已过期 " + b["id"])
        if Path("holds.json").exists():
            # Leave time to follow the calculation and regroup before the next phrase.
            b["pause"] = max(b["pause"], load("holds.json", {}).get(b["id"], 16800))
        data = pcm(row["path"])
        track.extend(data)
        stop = len(track) // 2
        track.extend(bytes(2 * b["pause"]))
        end = len(track) // 2
        if i + 1 == len(beats) or beats[i + 1]["scene"]["id"] != b["scene"]["id"]:
            track.extend(bytes(2 * (-end % FRAME)))
        b.update(
            start=start,
            voiceEnd=stop,
            end=end,
            sceneStart=origin,
            pad=len(track) // 2 - end,
            sha=row["sha"],
            variants=variants,
            variant=row["spec"]["variant"],
        )
        for e in b["events"]:
            off = {"anticipate": -9600, "reinforce": 9600, "synchronize": 0}[
                e["strategy"]
            ]
            estimate = round((stop - start) * (e["char"] or 0) / len(b["text"]))
            apply(
                e,
                {"anchor": estimate, "offset": off, "duration": 38400},
                [b["sha"], e.copy(), b["pause"]],
            )
            e["source"] = "beat_boundary" if e["char"] is None else "estimated"
            if (
                overrides.get(e["id"], {}).get("verified")
                and overrides[e["id"]].get("binding") == e["binding"]
            ):
                e["source"] = "manual_verified"
            cue = start + e["anchor"]
            e.update(expected=off, cueSample=cue, trigger=cue + e["offset"])
            if e["source"] == "estimated":
                issues.append(e["id"] + " 语义待确认")
            if abs(e["offset"] - off) > 14400:
                issues.append(e["id"] + " 偏离预期")
            if not (
                start <= cue < stop
                and start <= e["trigger"] < e["trigger"] + e["duration"] <= end
            ):
                issues.append(e["id"] + " 事件越界")
        b["subs"] = []
        bounds = clause_breaks(data, b["captions"]) + [end - start]
        for j, caption in enumerate(b["captions"]):
            sub = {"id": f"{b['id']}.C{j}", "text": caption}
            apply(
                sub,
                {
                    "at": bounds[j],
                    "until": bounds[j + 1],
                },
                [b["sha"], b["captions"], b["pause"]],
            )
            sub.update(
                start=start + sub["at"],
                end=start + sub["until"],
                source="estimated" if len(bounds) > 2 else "beat_boundary",
            )
            if not start <= sub["start"] < sub["end"] <= end:
                issues.append(sub["id"] + " 字幕越界")
            if j and sub["start"] < b["subs"][-1]["end"]:
                issues.append(sub["id"] + " 字幕重叠")
            b["subs"].append(sub)
            srt.append(
                f"{len(srt) + 1}\n{stamp(sub['start'])} --> {stamp(sub['end'])}\n{caption}\n"
            )
    result = {
        "beats": beats,
        "issues": issues,
        "samples": len(track) // 2,
        "rate": RATE,
        "frame": FRAME,
        "review": "PENDING_HUMAN",
        "pcm_sha256": hashlib.sha256(track).hexdigest(),
    }
    if write:
        tmp = AUDIO / "master.tmp"
        with wave.open(str(tmp), "wb") as w:
            w.setparams((1, 2, RATE, 0, "NONE", "NONE"))
            w.writeframes(track)
        assert pcm(tmp) == track
        tmp.replace(AUDIO / "master.wav")
        a = array("h", track)
        save(
            AUDIO / "wave.json",
            [[min(a[i : i + 480]), max(a[i : i + 480])] for i in range(0, len(a), 480)],
        )
        Path("output").mkdir(exist_ok=True)
        Path("output/S06.srt").write_text("\n".join(srt), "utf8")
        save("timeline.json", result)
    return result


def prepare(force=None):
    beats = parse(MD.read_text("utf8"))
    if Path("profile.json").exists():
        from studio import produce

        produce(load("profile.json"), beats, force)
    else:
        generate({b["id"]: b["text"] for b in beats}, force=force)
    return assemble(load("overrides.json", {}), True)


if __name__ == "__main__":
    prepare()
