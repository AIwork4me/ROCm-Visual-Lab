"""从逐段 PCM 实录和本段采样点标记生成旁白、字幕、镜头表，或复核一次导出。"""
import argparse
import hashlib
import json
import re
import sys
import wave
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(n, label):
    require(type(n) is int and n >= 0, f"{label} 需要非负整数")
    return n


def read_audio(path):
    with wave.open(str(path), "rb") as f:
        fmt = (f.getnchannels(), f.getsampwidth(), f.getframerate())
        count = f.getnframes()
        pcm = f.readframes(count)
    require(count > 0 and len(pcm) == count * fmt[0] * fmt[1], f"{path.name} 为空或尾部截断")
    # 只绑定声音和采样格式，重写文件标签不影响校时。
    digest = hashlib.sha256(str(fmt).encode("ascii") + pcm).hexdigest()
    return fmt, count, digest, pcm


def words(s):
    # 允许断行处省略中文标点。保留小数点、千位分隔符、单位、大小写。
    return re.sub(r"[\s，。！？；、：]", "", s)


def compile_plan(path):
    plan = json.loads(path.read_text(encoding="utf-8-sig"))
    fps = number(plan.get("fps", 30), "fps")
    require(0 < fps <= 1000 and plan["takes"], "帧率须为 1–1000，录音表不能为空")
    shots, blocks, receipt = [], [], []
    cursor = 0
    for i, take in enumerate(plan["takes"], 1):
        fmt, count, digest, pcm = read_audio(path.parent / take["wav"])
        if not blocks:
            output_fmt = fmt
        require(fmt == output_fmt, f"第 {i} 段的声道、位深或采样率不同")
        require(take["sha256"] == digest, f"第 {i} 段录音已更换，请重听并重标后再更新指纹")
        channels, width, rate = fmt
        require(rate >= fps, "采样率不得小于帧率")
        silence = (b"\x80" if width == 1 else bytes(width)) * channels

        def frame(sample):
            # 所有定位均从绝对采样点向上取整，确保标记前的画面不会泄题。
            return (sample * fps + rate - 1) // rate

        def ms(value):
            return (number(value, "毫秒") * rate + 500) // 1000

        def at(key):
            pos = number(take["marks"][key], f"第 {i} 段 {key}")
            require(pos < count, f"第 {i} 段标记 {key} 超出录音")
            return frame(cursor + pos)

        require(take["shots"], f"第 {i} 段缺镜头")
        for row in take["shots"]:
            n = len(shots) + 1
            trigger = at(row["trigger"])
            cues = []
            for key, text in row["cues"]:
                start = at(key)
                require(words(text) and len(text.splitlines()) == 1 and not text.endswith(("\r", "\n")),
                        f"镜 {n} 需要单行有效字幕")
                if cues:
                    require(start > cues[-1]["start"], f"镜 {n} 字幕逆序或落在同一帧")
                    cues[-1]["end"] = start
                cues.append(dict(start=start, end=None, text=text))
            require(cues and words(row["vo"]) == words("".join(c["text"] for c in cues)),
                    f"镜 {n} 的口播与字幕不符")
            if "reveal" in row:
                answer = words(row["reveal"])
                joined = "".join(words(c["text"]) for c in cues[:-1])
                require(answer and cues[-1]["start"] == trigger and
                        words(cues[-1]["text"]).startswith(answer) and answer not in joined,
                        f"镜 {n} 揭晓须在触发帧单独起行，前文不可泄题")
            start = cues[0]["start"]
            if shots:
                prev = shots[-1]
                prev["end"] = start
                if prev["cues"][-1]["end"] is None:
                    prev["cues"][-1]["end"] = start
            shots.append(dict(id=n, start=start if shots else 0, end=None, trigger=trigger, cues=cues))

        gap = number(take["gap_ms"], "gap_ms")
        visible = number(take.get("visible_ms", gap), "visible_ms")
        extra = number(take.get("extra_ms", 0), "extra_ms")
        require(visible <= gap, f"第 {i} 段 visible_ms 不能超过 gap_ms")
        require(not extra or "reveal" in take["shots"][-1], f"第 {i} 段额外停留应放在揭晓之后")
        shots[-1]["cues"][-1]["end"] = frame(cursor + count + ms(visible + extra))
        receipt.append(dict(start_sample=cursor, samples=count, sha256=digest,
                            silence_samples=ms(gap + extra)))
        blocks.extend((pcm, silence * ms(gap + extra)))
        cursor += count + ms(gap + extra)

    total = frame(cursor)
    shots[-1]["end"] = total
    # 只补静音到整帧，原录的最后一个采样也保留。
    samples = total * rate // fps
    blocks.append(silence * (samples - cursor))
    for shot in shots:
        cues = shot["cues"]
        require(shot["start"] <= cues[0]["start"] <= shot["trigger"] < shot["end"] and
                cues[-1]["start"] < cues[-1]["end"] <= shot["end"],
                f"镜 {shot['id']} 触发或字幕越界，检查切点和实录标记")
    info = dict(fps=fps, frames=total, rate=rate, samples=samples,
                pad_samples=samples - cursor, takes=receipt)
    return shots, info, output_fmt, blocks


def srt(shots, fps):
    def stamp(frame):
        seconds, millis = divmod((frame*1000 + fps//2)//fps, 1000)
        hours, rem = divmod(seconds, 3600)
        minutes, seconds = divmod(rem, 60)
        return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"

    cues = (cue for shot in shots for cue in shot["cues"])
    return "\n\n".join(f"{n}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}"
                       for n, c in enumerate(cues, 1)) + "\n"


def run(plan, folder, check=False):
    shots, info, fmt, blocks = compile_plan(plan)
    audio = folder / "旁白.wav"
    documents = {
        "timeline.json": json.dumps(shots, ensure_ascii=False, indent=2) + "\n",
        "voice_qa.json": json.dumps(info, ensure_ascii=False, indent=2) + "\n",
        "旁白.srt": srt(shots, info["fps"]),
    }
    if check:
        actual, count, _, pcm = read_audio(audio)
        require(actual == fmt and count == info["samples"], "输出音轨格式或长度与计划不符")
        view = memoryview(pcm)
        for block in blocks:
            require(view[:len(block)] == block, "输出人声或留白发生变化")
            view = view[len(block):]
        for name, expected in documents.items():
            require((folder/name).read_text(encoding="utf-8-sig") == expected, f"{name} 与当前计划不一致")
    else:
        folder.mkdir(parents=True, exist_ok=False)
        with wave.open(str(audio), "wb") as f:
            f.setparams((*fmt, info["samples"], "NONE", "not compressed"))
            for block in blocks:
                f.writeframesraw(block)
        for name, text in documents.items():
            (folder/name).write_text(text, encoding="utf-8")
    return info


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path, help="计划 JSON，或 --probe 对应的 WAV")
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path, help="新建目录，拒绝覆盖")
    group.add_argument("--check", type=Path, help="只读逐样本、逐帧、逐字幕复核")
    group.add_argument("--probe", action="store_true", help="读取单段 WAV 的采样格式、长度、指纹")
    args = cli.parse_args()
    if args.probe:
        (channels, width, rate), count, digest, _ = read_audio(args.source)
        print(json.dumps(dict(channels=channels, bits=width*8, rate=rate, samples=count, sha256=digest)))
    else:
        info = run(args.source, args.out or args.check, check=args.check is not None)
        print(f"{'复核一致' if args.check else '已生成'}，{info['frames']} 帧，{info['samples']} 个采样")


if __name__ == "__main__":
    try:
        main()
    except (OSError, EOFError, wave.Error, ValueError, KeyError, TypeError, AttributeError) as exc:
        sys.exit(f"处理未完成。{exc}")
