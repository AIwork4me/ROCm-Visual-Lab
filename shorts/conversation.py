"""Use the published VoiceDesignStudio prompt in a separate ROCm worker."""

import hashlib
import json
import os
import shutil
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path

NAME = "女工程师 · 像同事聊天"
REFERENCE = "862494f3283eb13c1872aec3a79396c9a477d6c2139a29b278b70fe98f83d65a"
BASE = "fd4b254389122332181a7c3db7f27e918eec64e3"
STUDIO = Path(
    os.environ.get(
        "RVL_STUDIO", Path(__file__).resolve().parents[2] / "VoiceDesignStudio"
    )
)
LOCAL = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "VoiceDesignStudio"


def default_dictionary():
    path = STUDIO / "studio/example.json"
    if not path.is_file():
        return ""
    return json.dumps(
        json.loads(path.read_text("utf8"))["dictionary"], ensure_ascii=False, indent=2
    )


def worker(cache, requests, work):
    # Do not open the user's Studio history or shadow it with the old studio.py.
    os.environ["VDS_HOME"] = str(work)
    os.environ.setdefault("VDS_MODELS", os.getenv("RVL_MODELS", str(LOCAL / "models")))
    sys.path.insert(0, str(STUDIO))
    from studio import engine, gallery, runtime

    if gallery.DIGEST != REFERENCE or engine.REVS["Base"] != BASE:
        raise ValueError("定版样音或 Base 版本不符，请检查 VoiceDesignStudio 版本")
    draft = gallery.draft()
    ref = draft["candidates"][0] | {"transcript": gallery.TRANSCRIPT}
    settings = {
        "model": BASE,
        "reference": REFERENCE,
        "transcript": engine.hash_text(gallery.TRANSCRIPT),
        "params": draft["params"],
        "backend": runtime.acceleration_mode(),
        "engine": engine.sha(STUDIO / "studio/engine.py"),
        "runtime": engine.sha(STUDIO / "studio/runtime.py"),
    }
    result = []
    cache.mkdir(exist_ok=True, parents=True)
    with ExitStack() as stack:
        model = None
        for i, (text, seed) in enumerate(requests):
            spec = dict(settings, text=text, seed=seed)
            key = hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()
            wav = cache / (key + ".wav")
            meta = wav.with_suffix(".json")
            old = engine.load(meta, {})
            if (
                wav.exists()
                and old.get("sha256") == engine.sha(wav)
                and old.get("spec") == spec
            ):
                result.append(dict(old, reused=True))
                continue
            print(f"像同事聊天 · 正在录制 {i + 1}/{len(requests)}", flush=True)
            if model is None:
                model = stack.enter_context(engine.engine_session("Base", ref))
            rec = model.generate(
                {"spoken_text": text, "params": draft["params"], "seed": seed}
            )
            if rec["rate"] != 24000 or not rec["trace"]["eos"]:
                raise ValueError("旁白采样率或结束标记异常")
            tmp = wav.with_suffix(".tmp")
            shutil.copyfile(engine.verify(rec), tmp)
            tmp.replace(wav)
            item = {
                "key": key,
                "spec": spec,
                "gpu": rec["host"],
                "trace": rec["trace"],
                "samples": rec["samples"],
                "seconds": rec["elapsed"],
                "sha256": rec["sha256"],
            }
            engine.save(meta, item)
            result.append(dict(item, reused=False))
    return result


def record(requests, cache, progress):
    import subprocess

    if not (STUDIO / "studio/gallery.py").is_file():
        raise ValueError("找不到 VoiceDesignStudio，请在相邻目录安装或设置 RVL_STUDIO")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "requests.json").write_text(json.dumps(requests), "utf8")
        proc = subprocess.Popen(
            [sys.executable, "-I", "-X", "utf8", __file__, str(cache.resolve()), tmp],
            stderr=subprocess.STDOUT,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf8",
            errors="replace",
        )
        last = ""
        with proc, proc.stdout:
            for line in proc.stdout:
                if line.startswith("像同事聊天"):
                    progress(line.strip())
                elif line.strip():
                    last = line.strip()
                    print(line, end="", flush=True)
        if proc.returncode:
            raise RuntimeError(
                "定版读稿失败，请检查本机 Base 模型及运行环境。" + last[:300]
            )
        return json.loads((work / "result.json").read_text("utf8"))


if __name__ == "__main__":
    folder = Path(sys.argv[2])
    takes = worker(
        Path(sys.argv[1]),
        json.loads((folder / "requests.json").read_text("utf8")),
        folder,
    )
    (folder / "result.json").write_text(json.dumps(takes), "utf8")
