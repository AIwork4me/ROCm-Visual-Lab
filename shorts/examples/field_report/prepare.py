"""Prepare a Studio script or a draft cut list from an RVL storyboard, offline."""

import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf

from shorts.board import align, outline
from timeline import stamp
from voice import FRAME, RATE, sha

EXAMPLE = Path(__file__).with_name("r9700.md")
FPS = RATE // FRAME
STUDIO_RATE = 24000


def paragraph(beat):
    return "".join(beat["text"].splitlines())


def cut_list(beats, folder):
    """Studio part positions refer to the finished 24 kHz mix, including trims."""
    mix = json.loads((folder / "mix.json").read_text("utf-8-sig"))
    parts = mix["parts"]
    if len(parts) != len(beats) or mix["rate"] != STUDIO_RATE:
        raise ValueError("需要同一份分镜逐段生成的 24 kHz Series 混音")
    wav = folder / "narration.wav"
    video = folder / "video-48k.wav"
    if sha(wav) != mix["sha256"] or sha(video) != mix["video_sha256"]:
        raise ValueError("WAV 与 mix.json 的校验值不同，请使用同次输出")
    samples, rate = sf.read(wav, dtype="float32")
    track = sf.info(video)
    if (
        rate != STUDIO_RATE
        or samples.ndim != 1
        or len(samples) != mix["samples"]
        or not np.isfinite(samples).all()
        or track.samplerate != RATE
        or track.channels != 1
        or track.frames != len(samples) * 2
        or track.frames % FRAME
    ):
        raise ValueError("请检查两份 WAV 的采样率、声道、总采样数与整帧时长")

    frames = track.frames // FRAME
    cuts = [0]
    previous = 0
    for i, (beat, part) in enumerate(zip(beats, parts, strict=True)):
        start, end = part["start"], part["end"]
        if part["text"] != paragraph(beat):
            raise ValueError(f"{beat['id']} 与混音文稿不同，请先更新录音")
        if not (
            type(start) is int
            and type(end) is int
            and previous <= start < end <= len(samples)
        ):
            raise ValueError(f"{beat['id']} 采样区间无效")
        if i:
            # (previous + start) / 2 at 24 kHz is previous + start at 48 kHz.
            cuts.append(round((previous + start) / FRAME))
        previous = end
    cuts.append(frames)

    cues = []
    for i, (beat, part) in enumerate(zip(beats, parts, strict=True)):
        start = part["start"]
        clip = samples[start : part["end"]]
        lines = beat["text"].splitlines()
        if len(clip) < 240 * 16 * len(lines) or not np.any(clip):
            raise ValueError(f"{beat['id']} 录音太短或静音，请核对混音")
        # Locate sentence breaks inside this take, never across a chapter change.
        inside = align(clip, lines, [])[1:-1]
        boundaries = [
            cuts[i],
            *(round((start + x) * 2 / FRAME) for x in inside),
            cuts[i + 1],
        ]
        for j, cap in enumerate(beat["captions"]):
            a, b = boundaries[j : j + 2]
            if a >= b:
                raise ValueError(f"{beat['id']} 的字幕区间无效")
            cues.append(
                {
                    "id": f"{beat['id']}.L{j + 1}",
                    "start": a,
                    "end": b,
                    "text": cap.replace("|", "\n"),
                }
            )
    return {
        "fps": FPS,
        "frames": frames,
        "video_wav_sha256": mix["video_sha256"],
        "review": "PENDING_HUMAN",
        "caption_source": "estimated",
        "cut_frames": cuts,
        "captions": cues,
    }


def srt(cues):
    return "".join(
        f"{i}\n{stamp(c['start'] * FRAME)} --> {stamp(c['end'] * FRAME)}\n{c['text']}\n\n"
        for i, c in enumerate(cues, 1)
    )


def prepare(board, out, mix=None):
    beats = outline(board.read_text("utf-8-sig"))["beats"]
    for beat in beats:
        if len(paragraph(beat)) > 165:
            raise ValueError(
                f"{beat['id']} 超过 Series 每段 165 字符上限，请拆成两个 Beat"
            )
        if beat["pause"]:
            raise ValueError(
                f"{beat['id']} 含观察停顿，请用工作台保留它，或另行编排 Series 停顿"
            )
    script = "".join(paragraph(b) + "\n" for b in beats)
    files = {"script.txt": script}
    if mix:
        edit = cut_list(beats, mix)
        files["edit.json"] = json.dumps(edit, ensure_ascii=False, indent=2) + "\n"
        files["draft.srt"] = srt(edit["captions"])
    out.mkdir(parents=True, exist_ok=False)
    for name, body in files.items():
        (out / name).write_text(body, encoding="utf-8", newline="\n")
    return len(beats), sum(len(b["captions"]) for b in beats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--board", type=Path, default=EXAMPLE, help="RVL Markdown 分镜")
    parser.add_argument("--out", type=Path, required=True, help="新的本地输出目录")
    parser.add_argument(
        "--mix", type=Path, help="含 mix.json 和两份 WAV 的 Series 目录"
    )
    args = parser.parse_args()
    try:
        count, captions = prepare(**vars(args))
    except (OSError, ValueError, KeyError, TypeError, sf.LibsndfileError) as exc:
        parser.error(str(exc))
    print(f"{count} 段，{captions} 条字幕，已写入 {args.out}")
    if args.mix:
        print("字幕时机为估算值，按新录音复听后再定稿。")
