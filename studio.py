"""Local synthetic voices. Only locally generated, content-checked references enter Base."""

import os
import re
import secrets
import subprocess
import time
from pathlib import Path

import accel
import media
from voice import RATE, VOICE, digest, gpu_model, load, pcm, rewrite, save, sha

HOME = Path(os.getenv("RVL_STUDIO", "studio")).resolve()
MODELS = {
    "VoiceDesign": "5ecdb67327fd37bb2e042aab12ff7391903235d3",
    "Base": "fd4b254389122332181a7c3db7f27e918eec64e3",
}
PARAMS = {k: v for k, v in VOICE.items() if k not in ("speaker", "instruct")} | {
    "language": "Chinese",
    "non_streaming_mode": True,
    "max_new_tokens": 560,
    "temperature": 0.75,
}
PRD = Path(__file__).with_name("PRD.md").read_text("utf8")
PRESETS = {
    line[2:5]: line.split("|")[2].strip()
    for line in PRD.splitlines()
    if re.match(r"\| [MF]\d\d ", line)
}
_demo = re.search("“(你有没有想过，为什么 GPU.*)”", PRD)
DEMO = _demo[1] if _demo else "你有没有想过，为什么 GPU 能算得这么快？"  # PRD 2.3.x no longer carries the quote
REFERENCE = "你有没有想过，为什么矩阵乘法能算得这么快？别急，我们一步一步看。"
TECH = "在 ROCm 里看 GEMM，16×16×16 对应 4096 MAC，也就是 8192 FLOPs。"
EXTRA = {
    "RDNA 3": "R D N A 三",
    "16×16×16": "十六乘十六乘十六",
    "4096 MAC": "四千零九十六次麦克",
    "8192 FLOPs": "八千一百九十二次浮点运算 FLOPs",
    "32": "三十二",
}


def terms(key=""):
    return EXTRA | load("terms.json") | load("local_terms.json", {}).get(key, {})


def model(kind):
    HOME.mkdir(exist_ok=True)
    return gpu_model(MODELS[kind], HOME / (kind + ".json"))


def record(path, samples, sr, spec, elapsed):
    import numpy as np
    import soundfile as sf
    import soxr
    import torch

    samples = soxr.resample(samples, sr, RATE)
    if (
        not np.isfinite(samples).all()
        or np.std(samples) < 0.001
        or not RATE * 0.35 < len(samples) < RATE * 44
    ):
        raise ValueError("无效或疑似截断的合成音频")
    tmp = path.with_suffix(".tmp")
    sf.write(tmp, samples, RATE, format="WAV", subtype="PCM_16")
    # Fixed integrated loudness for A/B. Linear gain and limiter preserve sample count.
    stats = subprocess.run(
        [media.ffmpeg_exe(), "-nostats", "-i", tmp, "-af", "ebur128", "-f", "null", "-"],
        capture_output=True,
        check=True,
    ).stderr
    loud = float(re.findall(rb"I:\s+([\d.-]+) LUFS", stats)[-1])
    subprocess.run(
        [
            media.FF([])[0],
            "-v",
            "error",
            "-y",
            "-i",
            tmp,
            "-af",
            f"volume={-18 - loud}dB,alimiter=limit=0.78:level=false:latency=true",
            path,
        ],
        check=True,
    )
    n = len(pcm(path)) // 2
    if n != len(samples):
        raise ValueError("PCM 长度改变")
    tmp.unlink()
    print(path, n / RATE, elapsed, flush=True)
    return {
        "path": path.as_posix(),
        "sha": sha(path),
        "spec": spec,
        "samples": n,
        "seconds": n / RATE,
        "source_rate": sr,
        "elapsed": elapsed,
        "peak_allocated": torch.cuda.max_memory_allocated(),
        "review": "PENDING_HUMAN",
    }


def profile(uid):
    if not re.fullmatch("[0-9a-f]{16}", uid):
        raise ValueError("声音 ID 无效")
    p = load(HOME / uid / "candidate.json")
    if not p:
        raise ValueError("声音不存在")
    return p


def design(descriptions, progress=print):
    progress("正在加载 VoiceDesign 模型")
    m = model("VoiceDesign")
    import torch

    seed_env = os.environ.get("RVL_TTS_SEED")
    seed = int(seed_env) if seed_env else secrets.randbits(31)
    torch.manual_seed(seed)
    progress(f"VoiceDesign 正在合成 {len(descriptions)} 条参考声音")
    start = time.perf_counter()
    with accel.accelerate(m) as acc:
        wavs, sr = m.generate_voice_design(
            text=[REFERENCE] * len(descriptions),
            instruct=list(descriptions.values()),
            **PARAMS,
        )
        acc.update(role="voice_design_reference")
    m.check_device()
    elapsed = time.perf_counter() - start
    profiles = []
    for (style, desc), wav in zip(descriptions.items(), wavs, strict=True):
        uid = secrets.token_hex(8)
        folder = HOME / uid
        folder.mkdir()
        spec = {
            "text": REFERENCE,
            "params": PARAMS,
            "seed": seed,
            "batch": list(descriptions),
        }
        ref = record(folder / "reference.wav", wav, sr, spec, elapsed)
        p = {
            "id": uid,
            "revision": time.time_ns() // 1000,
            "style": style,
            "description": desc,
            "ref_text": REFERENCE,
            "reference": ref,
            "backend": "Qwen3-TTS-12Hz-1.7B-VoiceDesign+Base",
            "models": MODELS,
            "params": PARAMS,
            "language": PARAMS["language"],
            "samples": [],
            "status": "PENDING_HUMAN",
        }
        save(folder / "candidate.json", p)
        profiles.append(p)
    return profiles


def prompt(m, p):
    if p["models"] != MODELS:
        raise ValueError("模型 revision 不匹配")
    path = HOME / p["id"] / "reference.wav"
    if sha(path) != p["reference"]["sha"]:
        raise ValueError("参考音频校验失败")
    return m.create_voice_clone_prompt(ref_audio=str(path), ref_text=p["ref_text"])


def spec(p, text, key="", variant="dict"):
    spoken, hits = rewrite(text, terms(key) if variant == "dict" else {})
    return {
        "display_text": text,
        "spoken_text": spoken,
        "replacements": hits,
        "variant": variant,
        "profile": p["id"],
        "revision": p["revision"],
        "ref_sha": p["reference"]["sha"],
        "ref_text": p["ref_text"],
        "models": p["models"],
        "params": p["params"],
        "dictionary_version": digest(hits),
    }


def synth(m, prompts, specs):
    import torch

    seed_env = os.environ.get("RVL_TTS_SEED")
    seed = int(seed_env) if seed_env else secrets.randbits(31)
    torch.manual_seed(seed)
    start = time.perf_counter()
    with accel.accelerate(m) as acc:
        wavs, sr = m.generate_voice_clone(
            text=[s["spoken_text"] for s in specs],
            voice_clone_prompt=prompts,
            **specs[0]["params"],
        )
    m.check_device()
    elapsed = time.perf_counter() - start
    for s in specs:
        s.update(seed=seed, batch_size=len(specs), tts_backend=acc.get("tts_backend"),
                 tts_backend_reason=acc.get("tts_backend_reason"),
                 tts_runtime_version=acc.get("tts_runtime_version"),
                 tts_fallback_count=acc.get("tts_fallback_count", 0))
    return wavs, sr, elapsed


def auditions(profiles, texts, progress=print):
    progress("正在加载 Base 模型")
    m = model("Base")
    progress("正在提取参考声音特征")
    prompts = [prompt(m, p)[0] for p in profiles]
    for i, (text, key, variant) in enumerate(texts, 1):
        progress(f"Base 正在合成第 {i} 段试听音频，共 {len(texts)} 段")
        specs = [spec(p, text, key, variant) for p in profiles]
        wavs, sr, elapsed = synth(m, prompts, specs)
        for p, s, wav in zip(profiles, specs, wavs, strict=True):
            folder = HOME / p["id"]
            row = record(folder / (secrets.token_hex(6) + ".wav"), wav, sr, s, elapsed)
            p["samples"].append(row)
            p["dictionary_version"] = digest(terms(key))
            save(folder / "candidate.json", p)


def produce(p, beats, force=None):
    from voice import AUDIO

    AUDIO.mkdir(exist_ok=True)
    index = load(AUDIO / "index.json", {})
    pending = {}
    for b in beats:
        for v in ("dict", "raw"):
            key = b["id"] + "." + v
            s = spec(p, b["text"], b["id"], v)
            old = index.get(key, {})
            if key == force or not (
                old
                and s.items() <= old["spec"].items()
                and Path(old["path"]).is_file()
                and sha(old["path"]) == old["sha"]
            ):
                pending[key] = s
    if force and force not in pending:
        raise ValueError("无此 Beat")
    if not pending:
        return
    batch_env = os.environ.get("RVL_TTS_BATCH")
    accel_serving = os.environ.get("RVL_TTS_RUNTIME") and os.environ.get("RVL_TTS_BACKEND", "auto") != "official"
    chunk = int(batch_env) if batch_env else (1 if accel_serving else 4)
    print("加载 Base · 共", len(pending), "条，批大小", chunk, flush=True)
    # The dedicated worker runs in a version folder. Initialize HIP and
    # the tokenizer in the same project context as the Voice Studio audition.
    folder = Path.cwd()
    try:
        os.chdir(Path(__file__).resolve().parent)
        m = model("Base")
        condition = prompt(m, p)
    finally:
        os.chdir(folder)
    for i in range(0, len(pending), chunk):
        keys = list(pending)[i : i + chunk]
        specs = [pending[k] for k in keys]
        print("生成旁白", *keys, flush=True)
        wavs, sr, elapsed = synth(m, condition, specs)
        for key, s, wav in zip(keys, specs, wavs, strict=True):
            path = AUDIO / (key + "-" + secrets.token_hex(8) + ".wav")
            row = record(path, wav, sr, s, elapsed)
            save(path.with_suffix(".json"), row)
            index[key] = row
        save(AUDIO / "index.json", index)


def freeze(uid, name, approved=False):
    p = profile(uid)
    if not name.strip() or len({s["spec"]["display_text"] for s in p["samples"]}) < 2:
        raise ValueError("请命名并先进行两段不同文本的 Base 试听")
    for row in [p["reference"], *p["samples"]]:
        if sha(row["path"]) != row["sha"]:
            raise ValueError("试听音频已改变")
    p.update(name=name.strip(), status="APPROVED" if approved else "PENDING_HUMAN")
    file = HOME / uid / ("approved.json" if approved else "draft.json")
    if file.exists():
        raise ValueError("已保存，原版本受保护")
    save(file, p)
    return p
