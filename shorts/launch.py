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
    launch()
