"""Optional, local H.264 review copy. Run with python -m shorts.compact INPUT.mp4."""

import argparse
import json
import os
import re
import subprocess as sp
import tempfile
import time
from pathlib import Path

from voice import digest, load, save, sha

DEFAULT_MB = 17  # decimal MB, before MIME wrapping
PROFILE = "x264-slow-2pass-v1"
MIN_SCORE = {"VMAF": 95.0, "SSIM": 0.98}


def mime_bytes(size):
    """Base64 plus CRLF after each 76-character line. Excludes message headers/body."""
    chars = 4 * ((size + 2) // 3)
    return chars + 2 * ((chars + 75) // 76)


def bitrate(limit, audio_bytes, frames):
    # Leave room for MP4 tables and two-pass rate control. Round down to 10 kb/s.
    payload = limit * 97 // 100 - 100_000 - audio_bytes
    kbps = payload * 8 * 30 // (frames * 10_000) * 10
    if kbps < 10:
        raise ValueError("音轨和封装已占满预算，请提高大小上限或使用原片。")
    return min(kbps, 6600)


def _run(args, cwd=None):
    proc = sp.run(
        args,
        cwd=cwd,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode:
        raise ValueError(f"{args[0]} 处理失败。{proc.stderr.strip()[-500:]}")
    return proc


def _probe(path):
    probe = ["ffprobe", "-v", "error", "-of", "json"]
    streams = json.loads(_run([*probe, "-show_streams", path]).stdout)["streams"]
    if len(streams) != 2:
        raise ValueError("需要一条视频和一条 AAC 音轨，请使用已导出的竖屏 MP4。")
    v, a = streams
    frames = int(v.get("nb_frames", 0))
    if not (
        frames > 0
        and v["codec_name"] == "h264"
        and a["codec_name"] == "aac"
        and (v["width"], v["height"], v["pix_fmt"]) == (1080, 1920, "yuv420p")
        and v["avg_frame_rate"] == v["r_frame_rate"] == "30/1"
        and a["sample_rate"] == "48000"
        and all(
            abs(float(s.get("duration", -1)) - frames / 30) <= 1 / 30 for s in streams
        )
    ):
        raise ValueError("请使用 1080 × 1920、30 fps 的 H.264 MP4 和 48 kHz AAC 音频。")
    packets = json.loads(
        _run(
            [
                *probe,
                "-select_streams",
                "a:0",
                "-show_packets",
                "-show_data_hash",
                "sha256",
                "-show_entries",
                "packet=pts,duration,size,data_hash",
                path,
            ]
        ).stdout
    )["packets"]
    if not packets or not all(p.get("data_hash") for p in packets):
        raise ValueError("无法核验 AAC 音轨，请检查原片和 FFprobe。")
    return {
        "frames": frames,
        "audioBytes": sum(int(p["size"]) for p in packets),
        "audioHash": digest([a["time_base"], packets]),
        "start": [s.get("start_time") for s in streams],
    }


def _encode(source, tmp, kbps, progress):
    # Private cwd keeps x264 pass logs isolated, even for Unicode paths on Windows.
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-y",
        "-xerror",
        "-threads",
        "4",
        "-i",
        source,
        "-map",
        "0:v:0",
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-threads:v",
        str(min(10, os.cpu_count() or 2)),
        "-profile:v",
        "high",
        "-level:v",
        "4.1",
        "-pix_fmt",
        "yuv420p",
        "-b:v",
        f"{kbps}k",
        "-maxrate:v",
        "6600k",
        "-bufsize:v",
        "11200k",
        "-g",
        "180",
        "-x264-params",
        "aq-mode=3:aq-strength=0.9:rc-lookahead=64:bframes=5:ref=4",
    ]
    progress("第 1 遍 · 分析画面复杂度")
    _run([*cmd, "-pass", "1", "-an", "-f", "null", "-"], tmp)
    progress(f"第 2 遍 · 编码视频 {kbps} kb/s，原样复制声音")
    _run(
        [
            *cmd,
            "-pass",
            "2",
            "-map",
            "0:a:0",
            "-c:a",
            "copy",
            "-map_metadata",
            "0",
            "-movflags",
            "+faststart",
            "copy.mp4",
        ],
        tmp,
    )


def _compare(source, tmp, frames):
    # Score decoded frames, including burnt-in captions. Both inputs have the same clock.
    has_vmaf = "libvmaf" in _run(["ffmpeg", "-hide_banner", "-filters"]).stdout
    metric = "VMAF" if has_vmaf else "SSIM"
    compare = (
        "libvmaf=log_path=quality.json:log_fmt=json:n_threads=8:n_subsample=3"
        if has_vmaf
        else "ssim"
    )
    proc = _run(
        [
            "ffmpeg",
            "-nostdin",
            "-nostats",
            "-xerror",
            "-progress",
            "pipe:1",
            "-threads",
            "3",
            "-i",
            "copy.mp4",
            "-threads",
            "3",
            "-i",
            source,
            "-filter_complex",
            f"[0:v][1:v]{compare}[video]",
            "-map",
            "[video]",
            "-map",
            "0:a:0",
            "-f",
            "null",
            "-",
        ],
        tmp,
    )
    counts = re.findall(r"^frame=(\d+)", proc.stdout, re.MULTILINE)
    if not counts or int(counts[-1]) != frames:
        raise ValueError("小体积版解码帧数与原片不一致。")
    if has_vmaf:
        score = load(tmp / "quality.json")["pooled_metrics"]["vmaf"]["mean"]
    else:
        result = re.search(r"All:([\d.]+)", proc.stderr)
        if not result:
            raise ValueError("FFmpeg 未返回 SSIM 画质分数，已保留原片。")
        score = float(result[1])
    if not score >= MIN_SCORE[metric]:
        raise ValueError(
            f"画质检查未通过（{metric} {score:.4g}）。请用原片或提高大小上限。"
        )
    return {"metric": metric, "score": score}


def _target(source, mb):
    suffix = "" if mb == DEFAULT_MB else f"-{mb}MB"
    return source.with_name(f"{source.stem}-compact{suffix}.mp4")


def _record(path):
    try:
        info = load(path.with_suffix(".json"))
    except (ValueError, OSError):
        return {}
    return info if isinstance(info, dict) else {}


def _cached(path, original, limit):
    info = _record(path)
    if (
        info.get("profile") == PROFILE
        and info.get("original") == original
        and info.get("decode") == "PASS"
        and path.is_file()
        and path.stat().st_size == info.get("bytes") <= limit
        and info.get("sha256") == sha(path)
    ):
        return info
    return None


def delivery(folder, qa):
    """Offer only a verified original or a copy bound to its exact source."""
    source = folder / "video.mp4"
    if not qa or qa.get("decode") != "PASS" or not source.is_file():
        return None
    size = source.stat().st_size
    if sha(source) != qa.get("sha256"):
        return None
    limit = DEFAULT_MB * 1_000_000
    result = {"originalBytes": size, "limitMB": DEFAULT_MB}
    if size <= limit:
        return dict(result, file=source.name, bytes=size, mimeBytes=mime_bytes(size))
    path = _target(source, DEFAULT_MB)
    cached = _cached(path, qa["sha256"], limit)
    if cached:
        result.update(
            file=path.name, bytes=cached["bytes"], mimeBytes=mime_bytes(cached["bytes"])
        )
    return result


def compact(source, *, mb=DEFAULT_MB, expected=None, progress=print):
    source = Path(source).resolve()
    if source.suffix.lower() != ".mp4" or not source.is_file() or mb <= 0:
        raise ValueError("请提供本地 MP4 文件和正整数 MB 上限。")
    original = sha(source)
    if expected is not None and original != expected:
        raise ValueError("原片校验失败，请重新导出。")
    limit = mb * 1_000_000
    if source.stat().st_size <= limit:
        if expected is None:
            _probe(source)
            _run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-nostdin",
                    "-xerror",
                    "-i",
                    source,
                    "-f",
                    "null",
                    "-",
                ]
            )
        progress("原片已在预算内，直接使用原片。")
        return source
    path = _target(source, mb)
    if _cached(path, original, limit):
        progress("已校验并复用小体积版。")
        return path
    previous = _record(path)
    if (path.exists() or path.with_suffix(".json").exists()) and (
        previous.get("profile") != PROFILE
        or (path.is_file() and previous.get("sha256") != sha(path))
    ):
        raise ValueError("同名文件已存在，无法确认来源，请先移开该文件。")
    start = time.perf_counter()
    progress("核对原片和音轨，计算视频码率")
    data = _probe(source)
    kbps = bitrate(limit, data["audioBytes"], data["frames"])
    with tempfile.TemporaryDirectory(dir=source.parent) as work:
        tmp = Path(work)
        candidate = tmp / "copy.mp4"
        _encode(source, tmp, kbps, progress)
        size = candidate.stat().st_size
        if size > limit:
            raise ValueError("实际文件超过大小上限，请放宽预算或使用原片。")
        progress("全片解码 · 比对画质、帧数和原始音轨")
        if _probe(candidate) != data:
            raise ValueError("音轨、起始时间或总帧数改变，已保留原片。")
        quality = _compare(source, tmp, data["frames"])
        if sha(source) != original:
            raise ValueError("处理期间原片已变化，请重新选择版本。")
        report = dict(
            data,
            **quality,
            original=original,
            originalBytes=source.stat().st_size,
            profile=PROFILE,
            limitMB=mb,
            kbps=kbps,
            bytes=size,
            mimeBytes=mime_bytes(size),
            sha256=sha(candidate),
            seconds=round(time.perf_counter() - start, 2),
            decode="PASS",
            human="PENDING_HUMAN",
        )
        save(tmp / "copy.json", report)
        candidate.replace(path)
        (tmp / "copy.json").replace(path.with_suffix(".json"))
    return path


def main():
    parser = argparse.ArgumentParser(description="从已有竖屏 MP4 生成本地小体积副本")
    parser.add_argument("source", type=Path)
    parser.add_argument(
        "--max-mb", type=int, default=DEFAULT_MB, help="文件大小上限，默认 17 MB"
    )
    args = parser.parse_args()
    try:
        out = compact(args.source, mb=args.max_mb)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    size = out.stat().st_size
    print(
        f"{out} · {size / 1e6:.2f} MB · 邮件附件编码后约 {mime_bytes(size) / 1e6:.2f} MB"
    )


if __name__ == "__main__":
    main()
