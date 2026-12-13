"""Local CustomVoice. No inference on CPU and no remote inference."""

import hashlib
import json
import os
import platform
import re
import time
import wave
from pathlib import Path

RATE = 48000
FRAME = 1600
REV = "0c0e3051f131929182e2c023b9537f8b1c68adfe"
VOICE = {
    "speaker": "Vivian",
    "language": "Auto",
    "instruct": "用清晰自然的普通话讲解科技知识，语气亲切，语速适中，英文缩写读清楚。",
    "temperature": 0.7,
    "top_k": 50,
    "top_p": 1.0,
    "do_sample": True,
    "repetition_penalty": 1.05,
    "subtalker_dosample": True,
    "subtalker_temperature": 0.9,
    "subtalker_top_p": 1.0,
    "subtalker_top_k": 50,
    "max_new_tokens": 300,
}
AUDIO = Path("audio")


def load(path, default=None):
    p = Path(path)
    return json.loads(p.read_text("utf8")) if p.exists() else default


def save(path, obj):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8")
    tmp.replace(path)


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def rewrite(text, terms):
    if not terms:
        return text, []
    pattern = "|".join(map(re.escape, sorted(terms, key=len, reverse=True)))
    hits = []

    def replace(m):
        hits.append([m.start(), m[0], terms[m[0]]])
        return terms[m[0]]

    return re.sub(
        r"(?<![A-Za-z0-9_])(?:" + pattern + r")(?![A-Za-z0-9_])", replace, text
    ), hits


def gpu_model(revision=REV, report=AUDIO / "host.json"):
    os.environ["HF_HUB_OFFLINE"] = "1"
    from importlib.metadata import version

    import torch
    from qwen_tts import Qwen3TTSModel

    import accel

    accel.prepare_attention()

    if not torch.version.hip or not torch.cuda.is_available():
        raise RuntimeError("ROCm unavailable, no CPU fallback")
    props = torch.cuda.get_device_properties(0)
    binary_rope = (
        platform.system() == "Windows"
        and props.gcnArchName.split(":")[0] == "gfx1151"
        and torch.__version__ == "2.14.0+rocm10.2.0"
        and version("qwen-tts") == "0.1.1"
    )
    if binary_rope:
        # Exercise the actual mask conversion and scan before loading weights.
        try:
            mask = torch.ones((1, 143), device="cuda:0", dtype=torch.long)
            positions = mask.ne(0).float().cumsum(-1)
            if positions.tolist()[0] != list(range(1, 144)):
                raise RuntimeError("incorrect positions")
        except RuntimeError as exc:
            raise RuntimeError("GPU RoPE self-test failed") from exc
    x = torch.ones((1, 2, 64, 64), device="cuda:0", dtype=torch.bfloat16)

    def check_device():
        for i in range(512):
            output = x @ x
            if not torch.all(output == 64).item():
                raise RuntimeError(
                    f"GPU BF16 matmul #{i + 1}: expected 64, mean={output.mean().item()}"
                )
        y = torch.nn.functional.scaled_dot_product_attention(x, x, x)
        if not y.is_cuda or not torch.all(y == 1).item():
            raise RuntimeError("GPU SDPA self-test failed")
        return y, output.mean().item()

    y, mean = check_device()
    info = {
        "os": platform.platform(),
        "python": platform.python_version(),
        "torch": torch.__version__,
        "hip": torch.version.hip,
        "rocm": version("rocm"),
        "qwen": version("qwen-tts"),
        "gpu": props.name,
        "arch": props.gcnArchName,
        "memory": props.total_memory,
        "sdpa": str(y.dtype),
        "matmul": mean,
        "binary_rope": binary_rope,
    }
    print(info, flush=True)
    start = time.perf_counter()
    model = Qwen3TTSModel.from_pretrained(
        str(Path(os.environ.get("RVL_MODELS", ".models"), revision).resolve()),
        device_map="cuda:0",
        dtype=torch.bfloat16,
        attn_implementation="sdpa",
    )
    assert all(p.is_cuda for p in model.model.parameters())
    if binary_rope:
        # Qwen's 0/1 mask is long. Avoid the failing HIP long -> float copy
        # only at RoPE entry. Keep Qwen's positions, deltas and SDPA unchanged.
        from weakref import WeakMethod

        talker = model.model.talker
        # Do not keep VoiceDesign weights alive when loading Base.
        original = WeakMethod(talker.get_rope_index)

        def rope_index(attention_mask):
            return original()(attention_mask.ne(0))

        talker.get_rope_index = rope_index
    info.update(
        load_s=time.perf_counter() - start,
        device=str(model.device),
        speakers=model.get_supported_speakers(),
        languages=model.get_supported_languages(),
    )
    info["revision"] = revision
    model.check_device = check_device
    save(report, info)
    return model


def pcm(path):
    with wave.open(str(path), "rb") as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (RATE, 1, 2)
        data = w.readframes(w.getnframes())
        assert len(data) == w.getnframes() * 2 and any(data)
        return data


def generate(items, variants=("dict", "raw"), force=None):
    AUDIO.mkdir(exist_ok=True)
    index = load(AUDIO / "index.json", {})
    model = None
    for variant in variants:
        for key, text in items.items():
            terms = load("terms.json") | load("local_terms.json", {}).get(key, {})
            spoken, hits = rewrite(text, terms if variant == "dict" else {})
            spec = {
                "display_text": text,
                "spoken_text": spoken,
                "replacements": hits,
                "revision": REV,
                "voice": VOICE,
                "variant": variant,
                "dictionary_version": digest(hits),
                "seed": 42,
            }
            name = key + "." + variant
            old = index.get(name, {})
            if (
                name != force
                and old.get("spec") == spec
                and Path(old["path"]).exists()
                and sha(old["path"]) == old["sha"]
            ):
                continue
            if model is None:
                model = gpu_model()
            import numpy as np
            import soundfile as sf
            import soxr
            import torch

            start = time.perf_counter()
            torch.manual_seed(spec["seed"])
            print(name, spoken, flush=True)
            wavs, sr = model.generate_custom_voice(text=spoken, **VOICE)
            model.check_device()
            samples = soxr.resample(wavs[0], sr, RATE)
            if (
                not np.isfinite(samples).all()
                or np.std(samples) < 0.001
                or len(samples) > 23 * RATE
            ):
                raise ValueError("Invalid synthesis " + name)
            tmp = AUDIO / "next.tmp"
            sf.write(tmp, samples, RATE, format="WAV", subtype="PCM_16")
            n = len(pcm(tmp)) // 2
            h = sha(tmp)
            out = AUDIO / f"{name}-{h[:16]}.wav"
            tmp.replace(out)
            row = {
                "spec": spec,
                "path": out.as_posix(),
                "sha": h,
                "samples": n,
                "source_rate": sr,
                "conversion": "soxr HQ to PCM16/48000",
                "seconds": n / RATE,
                "elapsed": time.perf_counter() - start,
                "review": "PENDING_HUMAN",
                "peak_allocated": torch.cuda.max_memory_allocated(),
            }
            print(out, row["seconds"], row["elapsed"], flush=True)
            save(out.with_suffix(".json"), row)
            index[name] = row
            save(AUDIO / "index.json", index)


if __name__ == "__main__":
    md = Path("episode.md").read_text("utf8")
    smoke = {
        "S06." + b: t for b, t in re.findall(r"### (B\d+)：.*\n#### 旁白\n(.+)", md)
    }
    smoke["probe"] = "在 AMD 的 RX 7900 XTX 上，用 ROCm 让 GPU 执行 GEMM。"
    generate(smoke)
