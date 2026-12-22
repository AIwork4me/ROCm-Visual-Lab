"""Local, single-writer RVL storyboard workbench."""

import re
import time
import traceback
from threading import Lock, Thread

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from shorts import conversation
from shorts.assist import suggest
from shorts.board import outline
from shorts.compact import compact, delivery
from shorts.export import export, proof
from shorts.launch import KEY
from shorts.produce import build, load, read
from shorts.review import preflight
from shorts.speech import OUT, ROOT

UI = ROOT / "shorts"
OUT.mkdir(exist_ok=True, parents=True)
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)
lock = Lock()
status = {"checkout": KEY, "busy": False, "message": "", "error": ""}


@app.middleware("http")
async def local(request, call_next):
    if request.method == "POST" and request.headers.get("origin") != str(
        request.base_url
    ).rstrip("/"):
        return Response(status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'"
    )
    return response


class Request(BaseModel):
    script: str
    voice: str
    profile: str = "engineer-v1"
    dictionary: str
    previous: str = ""
    mode: str = "preview"
    beat: str = ""
    offsets: dict[str, int] = Field(default_factory=dict)


def folder(key):
    if (
        not re.fullmatch(r"\d{8}-\d{6}-[a-f0-9]{8}", key)
        or not (OUT / key / "preview.json").is_file()
    ):
        raise HTTPException(404, "找不到这个版本")
    return OUT / key


def info(d):
    timeline = load(d / "timeline.json")
    qa = load(d / "qa.json")
    return {
        "id": d.name,
        "script": (d / "episode.md").read_bytes().decode(),
        "profile": timeline.get("profile", "description"),
        "voice": (d / "description.txt").read_bytes().decode(),
        "dictionary": (d / "dictionary.json").read_bytes().decode(),
        "timeline": timeline,
        "verticalCover": (d / "cover-9x16.png").is_file(),
        "qa": qa,
        "delivery": delivery(d, qa),
        "hasReport": (d / "review.json").is_file(),
    }


@app.get("/")
def home():
    return FileResponse(UI / "index.html")


@app.get("/ui/{name}")
def assets(name: str):
    if name not in (
        "app.js",
        "creator.js",
        "creator.css",
        "release.js",
        "style.css",
        "art.js",
        "draw.js",
        "graph.js",
        "tour.js",
        "visual-lab.md",
        "hip-graph.md",
        "guide.md",
        "template.md",
        "EP02.md",
    ):
        raise HTTPException(404)
    if name == "guide.md":
        return PlainTextResponse((UI / name).read_text("utf-8-sig"))
    return FileResponse(
        UI
        / (
            "examples"
            if name in ("EP02.md", "template.md", "hip-graph.md", "visual-lab.md")
            else ""
        )
        / name
    )


@app.get("/media/{key}/{name}")
def media(key: str, name: str):
    d = folder(key)
    if name == "video-compact.mp4":
        available = delivery(d, load(d / "qa.json"))
        if not available or available.get("file") != name:
            raise HTTPException(404, "请重新生成小体积版")
        return FileResponse(d / name)
    if (
        name
        not in (
            "cover.png",
            "cover-9x16.png",
            "master.wav",
            "video.mp4",
            "captions.srt",
            "post.txt",
            "kit.zip",
            "episode.md",
            "qa.json",
            "review.json",
            "timeline.json",
        )
        or not (d / name).is_file()
    ):
        raise HTTPException(404)
    return FileResponse(d / name)


@app.get("/state")
def state():
    history = []
    for p in sorted(
        OUT.glob("20*/preview.json"), key=lambda p: p.stat().st_mtime_ns, reverse=True
    ):
        item = load(p.parent / "timeline.json")
        history.append(
            {
                "id": p.parent.name,
                "title": item["title"],
                "ep": item["ep"],
                "exported": (p.parent / "qa.json").exists(),
            }
        )
    if history:
        return {"history": history, "current": info(folder(history[0]["id"]))}
    raw = OUT / "dictionary.json"
    return {
        "history": [],
        "current": {
            "script": (UI / "examples/hip-graph.md").read_text("utf-8-sig"),
            "voice": conversation.NAME,
            "profile": "engineer-v1",
            "dictionary": raw.read_bytes().decode()
            if raw.is_file()
            else conversation.default_dictionary(),
            "id": "",
        },
    }


@app.get("/version/{key}")
def version(key: str):
    return info(folder(key))


@app.get("/status")
def poll():
    return status.copy()


class Draft(BaseModel):
    script: str


class Suggestion(Draft):
    text: str
    title: str = ""
    new: bool = False


@app.post("/suggest")
def assist(q: Suggestion):
    try:
        return suggest(q.text, q.title, q.script, q.new)
    except ValueError as e:
        raise HTTPException(422, str(e))


@app.post("/outline")
def draft(q: Draft):
    try:
        board = outline(q.script)
        return {**board, "beats": board["beats"][:1]}
    except ValueError as e:
        raise HTTPException(422, str(e))


@app.post("/preflight")
def review(q: Request):
    try:
        previous = folder(q.previous) if q.previous else None
        return preflight(q.script, q.dictionary, previous)
    except (ValueError, OSError) as e:
        raise HTTPException(422, str(e))


@app.post("/check")
def validate(q: Request):
    try:
        if q.profile not in ("engineer-v1", "description") or (
            q.profile == "engineer-v1" and q.voice != conversation.NAME
        ):
            raise ValueError("请重新选择定版声音")
        if not q.voice.strip():
            raise ValueError("请先设置声音描述")
        if not q.dictionary.strip():
            raise ValueError("请先导入已确认词典")
        return read(q.script, q.dictionary)
    except ValueError as e:
        raise HTTPException(422, str(e))


def progress(text):
    status["message"] = text


@app.post("/run")
def run(q: Request):
    prev = folder(q.previous) if q.previous else None
    if q.mode not in (
        "all",
        "repair",
        "line",
        "preview",
        "timing",
        "export",
        "compact",
    ) or (not prev and q.mode not in ("preview", "all")):
        raise HTTPException(422, "请先生成预览")
    if q.mode not in ("export", "compact"):
        validate(q)
    elif (
        any(
            (prev / k).read_bytes() != v.encode()
            for k, v in (
                ("episode.md", q.script),
                ("description.txt", q.voice),
                ("dictionary.json", q.dictionary),
            )
        )
        or load(prev / "timeline.json").get("profile", "description") != q.profile
        or load(prev / "timeline.json")["offsets"] != q.offsets
    ):
        raise HTTPException(422, "内容或对齐有变动，请先保存新版预览")
    if q.mode == "compact":
        qa = load(prev / "qa.json", {})
        if qa.get("decode") != "PASS" or not qa.get("sha256"):
            raise HTTPException(422, "请先导出并校验原片")
    if not lock.acquire(False):
        raise HTTPException(409, "已有任务正在运行")
    status.update(message="准备中", error="", busy=True, id="", start=time.time())

    def work():
        try:
            if q.mode == "compact":
                compact(prev / "video.mp4", expected=qa["sha256"], progress=progress)
                d = prev
            elif q.mode == "export":
                d = export(prev, progress)
            else:
                d = build(
                    q.script,
                    q.voice,
                    q.dictionary,
                    prev,
                    q.mode,
                    q.beat,
                    q.offsets if q.mode == "timing" else None,
                    progress,
                    profile=q.profile,
                )
                progress("检查事件与随机帧，生成封面")
                proof(d)
            status.update(id=d.name, message="已完成")
        except Exception as e:  # noqa: BLE001 - report any worker failure to the UI
            (OUT / "last_error.log").write_text(traceback.format_exc(), "utf8")
            status.update(
                error=str(e) or type(e).__name__, message="本次没有完成，旧版已保留"
            )
        finally:
            status["busy"] = False
            lock.release()

    Thread(target=work).start()
    return {"ok": True}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8793)
