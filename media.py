"""media.py — ffmpeg/ffprobe resolution with a pure-python ffprobe fallback.

Some clean Windows machines have neither ffmpeg nor ffprobe on PATH. Resolution order:
  ffmpeg:  RVL_FFMPEG env -> PATH -> imageio_ffmpeg wheel binary (if installed)
  ffprobe: real binary if on PATH; otherwise a python fallback built on ffmpeg
           (-show_streams-compatible subset: codec_type/codec_name/nb_frames/duration).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess as sp

_FFMPEG = None


def ffmpeg_exe() -> str:
    global _FFMPEG
    if _FFMPEG:
        return _FFMPEG
    cand = os.environ.get("RVL_FFMPEG") or shutil.which("ffmpeg")
    if not cand:
        try:
            from imageio_ffmpeg import get_ffmpeg_exe
            cand = get_ffmpeg_exe()
        except Exception:  # noqa: BLE001
            raise RuntimeError("ffmpeg not found: install it, set RVL_FFMPEG, or pip install imageio-ffmpeg")
    _FFMPEG = cand
    return _FFMPEG


def FF(args):
    return [ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y", *args]


def _ffprobe_fallback(path: str) -> list[dict]:
    def stderr(args):
        return sp.run([ffmpeg_exe(), "-hide_banner", *args], capture_output=True, text=True).stderr

    info = stderr(["-i", path])
    streams = []
    video = re.search(r"Stream #0:\d+.*Video: (\w+)", info)
    audio = re.search(r"Stream #0:\d+.*Audio: (\w+)", info)
    if video:
        dec = stderr(["-i", path, "-map", "0:v:0", "-f", "null", "-"])
        m = re.findall(r"frame=\s*(\d+)", dec)
        streams.append({"codec_type": "video", "codec_name": video.group(1),
                        "nb_frames": m[-1] if m else None})
    if audio:
        dec = sp.run([ffmpeg_exe(), "-hide_banner", "-i", path, "-map", "0:a:0", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
        m = re.findall(r"time=(\d+):(\d+):(\d+\.?\d*)", dec)
        dur = int(m[-1][0]) * 3600 + int(m[-1][1]) * 60 + float(m[-1][2]) if m else 0.0
        streams.append({"codec_type": "audio", "codec_name": audio.group(1), "duration": f"{dur:.6f}"})
    if not streams:
        raise RuntimeError("ffprobe fallback: no streams found\n" + info[-400:])
    return streams


def probe(path: str) -> list[dict]:
    """-show_streams equivalent (subset) for render.py verification."""
    if shutil.which("ffprobe"):
        return json.loads(sp.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", path]))["streams"]
    return _ffprobe_fallback(path)
