"""Standalone single-user Voice Design Studio. No import of the video UI."""

import os
import sys
import shutil
import subprocess
import threading
import time
import webbrowser
import urllib.request
import socket
import secrets
import re
from copy import deepcopy

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from vds_engine import (
    HERE,
    ROOT,
    MODELS,
    REVS,
    IDS,
    EXAMPLE,
    DICT,
    TERMS,
    uid,
    path,
    require,
    label,
    parse,
    rules,
    defaults,
    spec,
    verify,
    load,
    save,
)

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
PORT = int(os.getenv("VDS_PORT", "8786"))
URL = f"http://127.0.0.1:{PORT}"
ROOT.mkdir(exist_ok=True, parents=True)
STATE = ROOT / "workspace.json"
LOCK = threading.RLock()
DEFAULTS = defaults() or dict(
    temperature=0.9,
    top_k=50,
    top_p=1.0,
    do_sample=True,
    repetition_penalty=1.05,
    subtalker_dosample=True,
    subtalker_temperature=0.9,
    subtalker_top_k=50,
    subtalker_top_p=1.0,
    max_new_tokens=8192,
)


def blank():
    return dict(
        id=uid(),
        revision=1,
        name="F01",
        status="DRAFT",
        step=1,
        description="",
        text=EXAMPLE["text"],
        dictionary=DICT,
        params=DEFAULTS | dict(language="Auto", non_streaming_mode=True),
        count=3,
        seed=None,
        candidates=[],
        feedback={},
        tests=EXAMPLE["tests"].copy(),
        results={},
        reviews={},
        history=[],
        checks=[],
        scores=[],
        notes="",
        purpose="科技讲解",
        transcript="",
        repairs={},
    )


def workspace():
    p = blank()
    return dict(active=p["id"], voices={p["id"]: p}, job={})


state = load(STATE) or workspace()


def active():
    return state["voices"][state["active"]]


def put(p):
    state["active"] = p["id"]
    state["voices"][p["id"]] = p
    state["job"] = {}


def persist():
    save(STATE, state)


def available(k):
    return all(
        (MODELS / REVS[k] / f).is_file()
        for f in [
            "model.safetensors",
            "config.json",
            "generation_config.json",
            "speech_tokenizer/model.safetensors",
            "tokenizer_config.json",
            "vocab.json",
        ]
    )


def check_params(p):
    c = p["params"]
    require(
        c.keys() == DEFAULTS.keys() | {"language", "non_streaming_mode"}
        and c["non_streaming_mode"] is True,
        "采样配置字段不匹配",
    )
    require(
        c["language"].lower()
        in "auto chinese english japanese french german italian korean portuguese russian spanish".split(),
        "语言不可用",
    )
    for k in DEFAULTS:
        x = c[k]
        if k in ("do_sample", "subtalker_dosample"):
            require(type(x) == bool, k + " 必须为开关")
        elif k.endswith("top_k"):
            require(type(x) == int and 0 <= x <= 2048, "Top-k 应为 0–2048 的整数")
        elif k == "max_new_tokens":
            require(x == DEFAULTS[k], "生成预算不匹配")
        else:
            require(
                type(x) in (int, float) and 0 < x <= (1 if k.endswith("top_p") else 10),
                k + " 超出范围",
            )
    require(type(p["count"]) == int and 1 <= p["count"] <= 5, "候选数量为 1–5")
    require(
        p["seed"] is None or type(p["seed"]) == int and 0 <= p["seed"] < 2**32,
        "Seed 请填 0 到 4294967295 的整数",
    )


def pick(p, id=None):
    r = next((r for r in p["candidates"] if r["id"] == (id or p.get("selected"))), None)
    require(r, "请先选择候选")
    verify(r)
    return r


def reference(p):
    return pick(p) | dict(transcript=label(p["transcript"]))


def jobdir(j):
    return ROOT / "jobs" / j["id"]


def collect():
    j = state["job"]
    if j.get("state") != "RUNNING":
        return
    folder = jobdir(j)
    p = active()
    while j["done"] < len(j["keys"]):
        i = j["done"]
        r = load(folder / f"{i}.json")
        if not r:
            break
        k = j["keys"][i]
        if k == "design":
            p["candidates"].append(r)
            if not p.get("selected"):
                p.update(status="CANDIDATES_READY")
        elif k in ("before", "after"):
            p["repairs"][k] = r
        elif k == "extra":
            p.setdefault("extras", []).append(r)
        else:
            if k in p["results"]:
                stale(p, k)
            p["results"][k] = r
            p.update(
                step=4,
                status="IDENTITY_READY"
                if k == "0" and len(p["results"]) == 1
                else "REVIEW_PENDING",
            )
        j["done"] += 1
        persist()
    j.update(load(folder / "progress.json", {}))
    end = load(folder / "end.json")
    if end:
        j.update(end, elapsed=time.time() - j["start"])
        persist()


def run(folder):
    try:
        with (folder / "run.log").open("wb") as log:
            proc = subprocess.Popen(
                [sys.executable, "-u", str(HERE / "vds_engine.py"), str(folder)],
                stdout=log,
                stderr=log,
                env=os.environ | {"PYTHONUTF8": "1"},
            )
            save(folder / "pid.json", proc.pid)
            proc.wait()
    finally:
        with LOCK:
            if not (folder / "end.json").exists():
                save(
                    folder / "end.json",
                    dict(
                        state="FAILED",
                        message="推理进程退出，请检查驱动、可用内存和日志后重试",
                    ),
                )
            collect()


def submit(kind, items, keys, title, ref=None, download=False):
    require(
        available(kind) or download,
        kind + " 尚未准备，请点击准备模型，已完成的声音仍在。",
    )
    j = dict(
        id=uid(),
        keys=keys,
        start=time.time(),
        done=0,
        state="RUNNING",
        message="正在准备",
        seeds=[s["seed"] for s in items],
    )
    folder = jobdir(j)
    folder.mkdir(parents=True)
    save(
        folder / "request.json",
        dict(kind=kind, items=items, title=title, ref=ref, download=download),
    )
    state["job"] = j
    persist()
    threading.Thread(target=run, args=(folder,), daemon=True).start()


def design(p, q):
    check_params(p)
    description = label(p["description"])
    s = spec(p["text"], p["dictionary"]) | dict(
        description=description, params=p["params"]
    )
    n = p["count"]
    seed = p["seed"]
    if q["action"] == "more" or seed is None:
        used = {r["seed"] for r in p["candidates"]}
        while True:
            seed = secrets.randbits(32)
            if not any((seed + i) % 2**32 in used for i in range(n)):
                break
    seeds = [(seed + i) % 2**32 for i in range(n)]
    if q["action"] == "repeat":
        r = pick(p, q["id"])
        require(r["host"]["revision"] == REVS["VoiceDesign"], "模型版本已变化")
        seeds = [r["seed"]]
        s = {k: r[k] for k in s}
    p["step"] = 2
    submit(
        "VoiceDesign",
        [s | dict(seed=x) for x in seeds],
        ["design"] * len(seeds),
        "候选",
    )


def edit(p, fields):
    for k, v in fields.items():
        if k in (
            "description",
            "text",
            "name",
            "transcript",
            "purpose",
            "notes",
            "custom",
        ):
            require(isinstance(v, str), "请填写文字")
        elif k == "dictionary":
            rules(v)
        elif k == "tests":
            require(len(v) == 3 and all(isinstance(t, str) for t in v), "需要三篇文案")
        elif k not in ("params", "count", "seed", "feedback", "scores", "checks"):
            raise ValueError("未知输入")
        p[k] = v
    check_params(p)


def action(q):
    a = q["action"]
    p = active()
    j = state["job"]
    if a == "cancel" and j.get("state") == "RUNNING":
        (jobdir(j) / "cancel").touch()
        return
    require(j.get("state") != "RUNNING", "已有任务运行中")
    if a == "new":
        return put(blank())
    if a == "open":
        require(q["id"] in state["voices"], "不存在")
        return put(state["voices"][q["id"]])
    if a == "archive":
        p["archived"] = not p.get("archived")
        return
    if a == "prepare":
        require(q["kind"] in REVS, "未知模型")
        return submit(q["kind"], [], [], "下载", download=True)
    if a == "folder":
        os.startfile(str(ROOT / p.get("folder", "")))
        return
    if a == "copy":
        return fork(p)
    require(p["status"] != "APPROVED", "正式版本不可修改。请创建新版本")
    if a == "edit":
        fields = q["fields"]
        changed = {k for k, v in fields.items() if p.get(k) != v}
        if p["candidates"] and changed & {
            "description",
            "text",
            "params",
            "dictionary",
        }:
            fresh = blank()
            fresh.update(
                {
                    k: p[k]
                    for k in (
                        "description",
                        "text",
                        "params",
                        "dictionary",
                        "seed",
                        "count",
                        "name",
                    )
                }
            )
            fresh.update(parent=p["id"], revision=p["revision"] + 1)
            put(fresh)
            p = fresh
        if p.get("confirmed") and "transcript" in changed:
            invalidate(p)
        if "tests" in changed:
            for i, t in enumerate(fields["tests"]):
                if t != p["tests"][i]:
                    stale(p, str(i))
        return edit(p, fields)
    if a == "step":
        n = q["step"]
        require(
            1 <= n <= 5
            and (n == 1 or p["candidates"])
            and (n < 3 or p.get("selected"))
            and (n < 4 or p.get("confirmed") and p.get("identity")),
            "请先完成前面的步骤",
        )
        p["step"] = n
    elif a in ("design", "more", "repeat"):
        design(p, q)
    elif a == "retry":
        require(j.get("state") in ("FAILED", "CANCELLED"), "没有可重试任务")
        req = load(jobdir(j) / "request.json")
        i = j["done"]
        req["items"] = req["items"][i : i + 1]
        submit(**req, keys=j["keys"][i : i + 1])
    elif a == "choose":
        r = pick(p, q["id"])
        if p.get("selected") != r["id"]:
            invalidate(p)
            p.update(
                selected=r["id"], transcript=r["spoken_text"], status="CAST_SELECTED"
            )
        p.update(step=3)
    else:
        identity_action(p, q)


@app.middleware("http")
async def local(req, call_next):
    if (
        req.headers.get("host") != URL[7:]
        or req.headers.get("origin", URL) != URL
        or req.method == "POST"
        and req.headers.get("x-vds") != "1"
    ):
        return JSONResponse({"error": "仅允许本机应用访问"}, 403)
    res = await call_next(req)
    res.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"
    )
    res.headers["Cache-Control"] = "no-store"
    return res


@app.get("/")
def home():
    return FileResponse(HERE / "vds.html")


@app.get("/ui/{name}")
def ui(name: str):
    if name in ("vds.js", "vds.css"):
        return FileResponse(HERE / name)
    return JSONResponse({}, 404)


@app.get("/audio/{id}")
def audio(id: str, listen: bool = False):
    p = path(id, ".listen.wav" if listen else ".wav")
    if not p.exists():
        return JSONResponse({}, 404)
    return FileResponse(p, media_type="audio/wav")


@app.get("/state")
def view():
    with LOCK:
        collect()
        p = active()
        j = state["job"].copy()
        if j.get("state") == "RUNNING":
            j["elapsed"] = time.time() - j["start"]
        if j:
            log = jobdir(j) / "run.log"
            j["log"] = (
                log.read_text("utf8", errors="replace")[-4000:] if log.exists() else ""
            )
        lib = [
            {
                k: v.get(k)
                for k in (
                    "id",
                    "name",
                    "status",
                    "step",
                    "revision",
                    "selected",
                    "archived",
                )
            }
            for v in state["voices"].values()
        ]
        return deepcopy(
            dict(
                p=p,
                lib=lib,
                job=j,
                example=EXAMPLE,
                defaults=DEFAULTS,
                terms=TERMS,
                models={k: available(k) for k in REVS},
                revs=REVS,
                hardware=load(ROOT / "VoiceDesign.json"),
                root=str(ROOT),
                cache=str(MODELS),
                free=shutil.disk_usage(ROOT).free,
                preview=spec(p["text"], p["dictionary"])["spoken_text"]
                if p["text"].strip()
                else "",
                **summary(p),
            )
        )


@app.post("/do")
async def change(req: Request):
    global state
    body = await req.body()
    with LOCK:
        collect()
        old = deepcopy(state)
        try:
            q = parse(body.decode())
            require(
                q.get("voice", state["active"]) == state["active"],
                "工作区已切换，请刷新",
            )
            if q["action"] == "dictionary":
                q = dict(action="edit", fields=dict(dictionary=parse(q["raw"])))
            action(q)
            persist()
            return {"ok": True}
        except Exception as e:
            state = old
            return JSONResponse(dict(error=str(e)), 400)


def startup():
    import uvicorn
    import psutil

    j = state["job"]
    if j.get("state") == "RUNNING":
        folder = jobdir(j)
        if (
            not psutil.pid_exists(load(folder / "pid.json", -1))
            and not (folder / "end.json").exists()
        ):
            save(
                folder / "end.json",
                dict(state="FAILED", message="上次任务中断，已保留完成的音频"),
            )
        collect()
    uvicorn.run(app, host="127.0.0.1", port=PORT, access_log=False)


def launch():
    with socket.socket() as sock:
        if sock.connect_ex(("127.0.0.1", PORT)):
            log = open(ROOT / "service.log", "ab")
            subprocess.Popen(
                [sys.executable, str(HERE / "voice_design.py")],
                stdout=log,
                stderr=log,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
    for i in range(80):
        try:
            with urllib.request.urlopen(URL + "/state", timeout=1) as r:
                require(b'"revs"' in r.read(), "端口被占用")
            return webbrowser.open(URL)
        except OSError:
            time.sleep(0.25)
    raise RuntimeError("本地服务未启动，请查看 voice_assets/service.log")


def summary(p):
    return {}


if __name__ == "__main__":
    launch() if "--open" in sys.argv else startup()
