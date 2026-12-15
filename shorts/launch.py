"""Double-click entry. Only open a service running this checkout."""

import hashlib
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

URL = "http://127.0.0.1:8793/"
ROOT = Path(__file__).resolve().parents[1]
KEY = hashlib.sha256(str(ROOT).lower().encode()).hexdigest()


def check():
    """Inspect the default Studio path without loading a model or modifying it."""
    from importlib.util import find_spec
    from shutil import which

    from .conversation import BASE, LOCAL, REFERENCE, STUDIO

    models = Path(
        os.environ.get("VDS_MODELS", os.getenv("RVL_MODELS", LOCAL / "models"))
    )
    sample = STUDIO / "voice-gallery/engineer-conversation/sample.wav"
    missing = [
        m
        for m in (
            "fastapi",
            "uvicorn",
            "numpy",
            "scipy",
            "soundfile",
            "playwright",
            "torch",
            "qwen_tts",
        )
        if not find_spec(m)
    ]
    checks = {
        f"Python packages {', '.join(missing)}": not missing,
        f"VoiceDesignStudio (RVL_STUDIO) {STUDIO}": (
            STUDIO / "studio/gallery.py"
        ).is_file(),
        "Studio reference voice": sample.is_file()
        and hashlib.sha256(sample.read_bytes()).hexdigest() == REFERENCE,
        f"Base (VDS_MODELS) {models / BASE}": all(
            (models / BASE / name).is_file()
            for name in (
                "config.json",
                "model.safetensors",
                "speech_tokenizer/model.safetensors",
            )
        ),
        "FFmpeg with libx264": bool(which("ffmpeg"))
        and b"libx264"
        in subprocess.check_output(
            ["ffmpeg", "-hide_banner", "-encoders"], stderr=subprocess.STDOUT
        ),
        "FFprobe": bool(which("ffprobe")),
    }
    checks["Chrome"] = False
    if "playwright" not in missing:
        from playwright.sync_api import Error, sync_playwright

        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel="chrome", args=["--disable-gpu"])
                browser.close()
                checks["Chrome"] = True
        except Error as exc:
            print(str(exc).splitlines()[0])
    for name, ok in checks.items():
        print("OK  " if ok else "MISS", name)
    if not all(checks.values()):
        raise SystemExit("See shorts/guide.md for setup steps.")
    print("Tools and voice files found. GPU inference is checked when you record.")


def launch():
    log = ROOT / "output/shorts/server.log"
    log.parent.mkdir(exist_ok=True, parents=True)
    process = None
    for _ in range(80):
        if process is None:
            with socket.socket() as sock:
                if sock.connect_ex(("127.0.0.1", 8793)):
                    with log.open("ab") as file:
                        process = subprocess.Popen(
                            [sys.executable, "shortlab.py"],
                            cwd=ROOT,
                            stdin=subprocess.DEVNULL,
                            stdout=file,
                            stderr=file,
                            creationflags=subprocess.CREATE_NO_WINDOW,
                        )
        if process and process.poll() is not None:
            break
        try:
            with urllib.request.urlopen(URL + "status", timeout=1) as response:
                if json.load(response).get("checkout") != KEY:
                    raise SystemExit("Port 8793 is already used by another service.")
            if "--test" not in sys.argv:
                os.startfile(URL)
            return
        except OSError:
            time.sleep(0.25)
    raise SystemExit(f"Startup failed. Check port 8793 and {log}")


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        launch()
