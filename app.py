"""One local project, no uploaded or remote code."""

import threading
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from starlette.middleware.trustedhost import TrustedHostMiddleware

from timeline import MD, assemble, load, prepare, save, sha
from voice import AUDIO, digest

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
lock = threading.Lock()
movie = Path("output/S06.mp4")


def inputs():
    return digest(
        [
            sha(f) if Path(f).exists() else None
            for f in (
                MD,
                "animation.js",
                "timeline.json",
                "overrides.json",
                "terms.json",
                "local_terms.json",
                "audio/master.wav",
                "audio/index.json",
            )
        ]
    )


@app.middleware("http")
async def local(request: Request, call_next):
    if request.method == "POST" and request.headers.get("origin") != str(request.base_url).rstrip("/"):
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
    build = load("build.json", {})
    valid = movie.exists() and build.get("input") == inputs() and build.get("sha") == sha(movie)
    tl = load("timeline.json")
    return {
        "t": tl,
        "wave": load(AUDIO / "wave.json"),
        "o": load("overrides.json", {}),
        "revision": inputs(),
        "status": "MP4 草稿" if valid else "STALE" if movie.exists() else "未导出",
        "locations": {
            e["action"]: next(
                (
                    i
                    for i, s in enumerate(Path("animation.js").read_text("utf8").splitlines(), 1)
                    if "'" + e["action"] + "'" in s
                ),
                None,
            )
            for b in tl["beats"]
            for e in b["events"]
        },
    }


@app.post("/project/{action}")
def change(action: str, payload: dict):
    if not lock.acquire(False):
        raise HTTPException(409, "项目忙")
    try:
        if payload["revision"] != inputs():
            raise HTTPException(409, "内容已更新，请刷新")
        o = payload["o"]
        if action == "preview":
            return assemble(o)
        if action == "save":
            assemble(o, True)
            save("overrides.json", o)
        elif action == "regenerate":
            prepare(payload["name"])
        elif action == "export":
            from render import export

            export()
        else:
            raise HTTPException(404)
        return data()
    except (ValueError, KeyError, RuntimeError, OSError) as ex:
        raise HTTPException(400, str(ex)) from ex
    finally:
        lock.release()


@app.get("/audio/{name}")
def audio(name: str):
    if name == "master.wav" or "audio/" + name in {
        r["path"] for r in load(AUDIO / "index.json").values()
    }:
        return FileResponse(AUDIO / name)
    raise HTTPException(404)


@app.get("/{name}")
def asset(name: str):
    if name in ["animation.js", "inspector.js", "style.css", "episode.md"]:
        return FileResponse(name, media_type="text/javascript" if name.endswith(".js") else None)
    if name == "movie" and movie.exists():
        return FileResponse(movie)
    raise HTTPException(404)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8765)
