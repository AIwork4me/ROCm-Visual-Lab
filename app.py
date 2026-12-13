"""One local project. Publish a version pointer only after full media verification."""

import json
import os
import shutil
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from starlette.middleware.trustedhost import TrustedHostMiddleware

import studio as voices
from timeline import MD, load, parse, save, sha
from voice import digest, rewrite

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
root = Path.cwd()
versions = root / "versions"
pointer = versions / "current.json"
selection = voices.HOME / "selection.json"
movie = Path("output/S06.mp4")
lock = threading.Lock()
job = {"state": "idle"}
stage = None


def inputs(folder=Path(".")):
    return digest(
        [
            sha(folder / f) if (folder / f).exists() else None
            for f in (
                MD,
                "animation.js",
                "timeline.json",
                "overrides.json",
                "terms.json",
                "local_terms.json",
                "audio/master.wav",
                "audio/index.json",
                "profile.json",
                "holds.json",
            )
        ]
    )


def current():
    return versions / load(pointer) if pointer.exists() else root


def working():
    return stage or current()


def history():
    return {"original": root} | {
        p.parent.name: p.parent for p in versions.glob("*/complete.json")
    }


def selected():
    return load(selection, {})


def project_status(folder):
    build = load(folder / "build.json", {})
    if not (folder / movie).exists():
        return "未导出"
    if build.get("input") == inputs(folder) and build.get("sha") == sha(folder / movie):
        return "MP4 草稿"
    return "STALE"


def run(folder, code, payload=None):
    env = os.environ | {
        "RVL_MODELS": os.environ.get("RVL_MODELS", str(root / ".models")),
        "RVL_STUDIO": str(voices.HOME),
        "PYTHONUTF8": "1",
        "PYTHONPATH": str(Path(__file__).resolve().parent),
    }
    with subprocess.Popen(
        [sys.executable, "-u", "-c", code],
        cwd=folder,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf8",
        errors="replace",
    ) as proc:
        proc.stdin.write(json.dumps(payload))
        proc.stdin.close()
        tail = []
        gpu_error = False
        gpu_markers = (
            "hipError",
            "rocBLAS error",
            "CUDA error",
            "HIP error",
            "GPU BF16 matmul",
            "GPU SDPA self-test",
            "GPU RoPE self-test",
        )
        with (folder / "process.log").open("a", encoding="utf8") as log:
            for line in proc.stdout:
                log.write(line)
                tail = (tail + [line])[-10:]
                # HIP cleanup can bury the first error well beyond the tail.
                gpu_error = gpu_error or any(marker in line for marker in gpu_markers)
                if line.startswith("RVL_STEP "):
                    job.update(step=job["step"] + 1, message=line[9:].strip())
                elif line.startswith("RVL_RESULT "):
                    job.update(results=json.loads(line[11:]))
                elif line.startswith(("加载", "生成", "重建", "渲染", "合成", "验证")):
                    job.update(message=line.strip())
        if proc.wait():
            if gpu_error:
                job.update(gpu_error=True)
                raise RuntimeError(
                    "ROCm GPU 计算失败。请查看 process.log。若反复失败，请保存工作后重启 Windows。"
                )
            if job.get("action") == "audition":
                reason = next(
                    (s.strip() for s in reversed(tail) if s.strip()),
                    f"进程退出 {proc.returncode}",
                )
                raise RuntimeError(reason)
            raise ValueError("".join(tail)[-1000:])


def fork(src, full=False):
    dst = versions / time.strftime("%Y%m%d-%H%M%S")
    dst = dst.with_name(dst.name + "-" + os.urandom(3).hex())
    dst.mkdir(parents=True)
    for f in (
        MD,
        "terms.json",
        "local_terms.json",
        "animation.js",
        "holds.json",
        "profile.json",
        "overrides.json",
    ):
        origin = root if full and f not in ("overrides.json", "profile.json") else src
        if (origin / f).exists():
            shutil.copy2(origin / f, dst / f)
    if not full or load(src / "profile.json", {}).get("id") == selected().get("id"):
        shutil.copytree(src / "audio", dst / "audio")
    elif full:
        # A failed render or an interrupted run can still have valid Beat audio.
        # produce() validates each spec, model, reference and WAV before reuse.
        for cache in sorted(
            versions.glob("*/audio/index.json"),
            key=lambda f: f.stat().st_mtime,
            reverse=True,
        ):
            other = cache.parents[1]
            if load(other / "profile.json", {}).get("id") == selected().get("id"):
                shutil.copytree(other / "audio", dst / "audio")
                break
    if (src / "overrides.json").exists():
        shutil.copy2(src / "overrides.json", dst / "prior.json")
    return dst


def update(message):
    job.update(message=message)


def background(fn, action, payload):
    job.clear()
    job.update(state="running", start=time.time(), message="准备中", action=action)
    if action == "audition":
        uid = payload.get("uid")
        job.update(
            mode="reuse" if uid else "four" if payload.get("all") else "one",
            uid=uid,
            step=0,
            steps=3 if uid else 6,
        )

    def worker():
        try:
            fn()
            job.update(state="done", message="已完成")
        except Exception as ex:  # noqa: BLE001 - record worker failures in the UI
            traceback.print_exc()
            job.update(state="failed", message=str(ex) or type(ex).__name__)
        finally:
            job.update(end=time.time())
            lock.release()

    threading.Thread(target=worker, daemon=True).start()


def rebuild(full, force=None):
    global stage
    src = working()
    folder = fork(src, full)
    if full:
        p = selected()
        if not p:
            raise ValueError("请先保存声音")
        save(folder / "profile.json", p)
        old_profile = load(src / "profile.json", {})
        same = old_profile.get("id") == p["id"]
        choices = {
            k: v
            for k, v in load(src / "overrides.json", {}).items()
            if same and "variant" in v
        }
        save(folder / "overrides.json", choices)
    update("准备真实旁白")
    run(
        folder,
        "import sys,json,timeline;timeline.prepare(json.load(sys.stdin));print('重建时间轴与波形')",
        force,
    )
    if full:
        # Carry only still-bound edits. The original review is always archived.
        tl = load(folder / "timeline.json")
        old = load(folder / "prior.json", {})
        valid = {
            e["id"]: old[e["id"]]
            for b in tl["beats"]
            for e in b["events"] + b["subs"]
            if old.get(e["id"], {}).get("binding") == e["binding"]
        }
        if valid:
            write_edits(folder, choices | valid, True)
    stage = folder


def write_edits(folder, o, commit):
    run(
        folder,
        """import sys,json,timeline as t
o,commit=json.load(sys.stdin)
tl=t.assemble(o,commit)
if commit:t.save('overrides.json',o)
else:t.save('preview.tmp',tl)""",
        [o, commit],
    )
    if not commit:
        return load(folder / "preview.tmp")


def publish():
    global stage
    folder = stage
    update("渲染 · 检查时间轴")
    run(folder, "from render import export;export()")
    if project_status(folder) != "MP4 草稿":
        raise ValueError("媒体不完整")
    save(
        folder / "complete.json",
        {
            "sha": sha(folder / movie),
            "profile": load(folder / "profile.json", {}).get("id"),
        },
    )
    save(pointer, folder.name)
    stage = None


def audition(q):
    def stage(message):
        print("RVL_STEP", message, flush=True)

    text = q["text"].strip()
    if not 1 <= len(text) <= 260:
        raise ValueError("试听稿应为 1–260 字")
    if q.get("uid"):
        items = [voices.profile(q["uid"])]
    else:
        desc = q["description"]
        # A Voice Description is an approved asset, not a short audition script.
        # Validate emptiness without modifying or imposing an arbitrary length on it.
        if not isinstance(desc, str) or not desc.strip():
            raise ValueError("Voice Description 必须是非空文本")
        styles = voices.PRESETS if q.get("all") else {q["style"]: desc}
        items = voices.design(styles, stage)
    texts = [(text, q.get("beat", ""), "dict" if q.get("dict") else "raw")]
    if not q.get("uid"):
        extra = voices.TECH if text != voices.TECH else voices.DEMO
        if extra:
            texts.append((extra, "", "dict"))
    voices.auditions(items, texts, stage)
    print("RVL_RESULT", json.dumps([p["id"] for p in items]), flush=True)


@app.middleware("http")
async def local(request: Request, call_next):
    if request.method == "POST" and request.headers.get("origin") != str(
        request.base_url
    ).rstrip("/"):
        return Response(status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
    )
    return response


@app.get("/")
def home():
    return FileResponse("index.html")


@app.get("/data")
def data():
    folder = working()
    tl = load(folder / "timeline.json")
    script = (folder / "animation.js").read_text("utf8").splitlines()
    return {
        "t": tl,
        "wave": load(folder / "audio/wave.json"),
        "o": load(folder / "overrides.json", {}),
        "revision": inputs(folder),
        "status": project_status(folder),
        "stage": stage is not None,
        "version": folder.name if folder != root else "original",
        "previous": list(history()),
        "selected": selected(),
        "profile": load(folder / "profile.json", {}),
        "stale": list(
            set(load(folder / "prior.json", {}))
            - set(load(folder / "overrides.json", {}))
        ),
        "locations": {
            e["action"]: next(
                (i for i, s in enumerate(script, 1) if "'" + e["action"] + "'" in s),
                None,
            )
            for b in tl["beats"]
            for e in b["events"]
        },
    }


@app.get("/voices")
def library():
    files = sorted(
        voices.HOME.glob("*/candidate.json"),
        key=lambda p: p.parent.stat().st_ctime,
        reverse=True,
    )
    return {
        "presets": voices.PRESETS,
        "text": voices.DEMO,
        "candidates": [load(f) for f in files],
        "profiles": [
            load(f)
            for name in ("approved", "draft")
            for f in voices.HOME.glob("*/" + name + ".json")
        ],
        "selected": selected(),
        "beats": {b["id"]: b["text"] for b in parse(MD.read_text("utf8"))},
    }


@app.get("/sample/{uid}/{name}")
def sample(uid: str, name: str):
    p = voices.profile(uid)
    for r in [p["reference"], *p["samples"]]:
        if Path(r["path"]).name == name:
            return FileResponse(voices.HOME / uid / name)
    raise HTTPException(404)


@app.get("/job")
def progress():
    return job | {
        "elapsed": round(job.get("end", time.time()) - job.get("start", time.time()), 1)
    }


@app.post("/project/{action}")
def change(action: str, payload: dict):
    global stage
    if action == "spoken":
        return rewrite(payload["text"], voices.terms(payload.get("beat", "")))
    if not lock.acquire(False):
        raise HTTPException(409, "项目忙")
    async_job = False
    try:
        src = working()
        if payload["revision"] != inputs(src):
            raise HTTPException(409, "内容已更新，请刷新")
        if action == "freeze":
            voices.HOME.mkdir(exist_ok=True)
            save(
                selection,
                voices.freeze(
                    payload["uid"], payload["name"], payload.get("approved") is True
                ),
            )
        elif action == "select":
            uid = voices.profile(payload["uid"])["id"]
            p = load(
                voices.HOME
                / uid
                / ("approved.json" if payload.get("approved") else "draft.json")
            )
            if not p:
                raise ValueError("请先保存声音")
            save(selection, p)
        elif action == "restore":
            dest = history()[payload["version"]]
            if not (dest / movie).is_file():
                raise ValueError("无可用成片")
            if dest == root:
                pointer.unlink(missing_ok=True)
            elif sha(dest / movie) == load(dest / "complete.json")["sha"]:
                save(pointer, dest.name)
            else:
                raise ValueError("成片校验失败")
            stage = None
            (versions / "editing.json").unlink(missing_ok=True)
        elif action == "preview":
            return write_edits(src, payload["o"], False)
        elif action == "save":
            dst = stage or fork(src)
            write_edits(dst, payload["o"], True)
            stage = dst
            save(versions / "editing.json", dst.name)
        elif action in ("audition", "full", "regenerate", "export"):
            if action == "export" and not stage:
                if project_status(src) == "MP4 草稿":
                    return data()
                dst = fork(src)
                write_edits(dst, load(src / "overrides.json", {}), True)
                stage = dst

            def task():
                if action == "audition":
                    # A native ROCm abort must not take down polling or the workbench.
                    run(
                        root,
                        "import sys,json,app; app.audition(json.load(sys.stdin))",
                        payload,
                    )
                    if not job.get("results"):
                        raise RuntimeError("声音生成中断，未收到完成记录")
                elif action == "export":
                    publish()
                    (versions / "editing.json").unlink(missing_ok=True)
                else:
                    rebuild(action == "full", payload.get("name"))
                    save(versions / "editing.json", stage.name)

            background(task, action, payload)
            async_job = True
            return {"started": True}
        else:
            raise HTTPException(404)
        return data()
    except (ValueError, KeyError, RuntimeError, OSError) as ex:
        raise HTTPException(400, str(ex)) from ex
    finally:
        if not async_job:
            lock.release()


@app.get("/audio/{name}")
def audio(name: str):
    folder = working()
    if name == "master.wav" or "audio/" + name in {
        r["path"] for r in load(folder / "audio/index.json").values()
    }:
        return FileResponse(folder / "audio" / name)
    raise HTTPException(404)


@app.get("/movie/{version}")
def previous(version: str):
    if version in history():
        return FileResponse(history()[version] / movie)
    raise HTTPException(404)


@app.get("/{name}")
def asset(name: str):
    if name in ["animation.js", "inspector.js", "studio.js", "style.css", "episode.md"]:
        folder = working() if name in ("animation.js", "episode.md") else root
        return FileResponse(
            folder / name,
            media_type="text/javascript" if name.endswith(".js") else None,
        )
    if name == "movie" and (current() / movie).exists():
        return FileResponse(current() / movie)
    raise HTTPException(404)


if (versions / "editing.json").exists():
    editing = versions / load(versions / "editing.json")
    if (editing / "timeline.json").exists() and not (
        editing / "complete.json"
    ).exists():
        stage = editing

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8765)
