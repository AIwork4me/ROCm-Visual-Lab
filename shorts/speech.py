"""VoiceDesign only. Cache complete narration takes by effective inputs."""

import hashlib
import json
import random
import time
from pathlib import Path

import numpy as np
import soundfile as sf

from voice import digest, gpu_model, load, rewrite, save, sha

REV = "5ecdb67327fd37bb2e042aab12ff7391903235d3"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "shorts"
VOICE = ROOT / "docs/research/f01/voice_description.txt"


def dictionary(raw):
    def unique(pairs):
        if len(dict(pairs)) != len(pairs):
            raise ValueError("词典存在重复键")
        return dict(pairs)

    obj = json.loads(raw.removeprefix("\ufeff"), object_pairs_hook=unique)
    if not isinstance(obj, dict):
        raise ValueError("词典应为 JSON 对象")  # noqa: TRY004 - malformed JSON payload
    if isinstance(obj.get("replacements"), dict):
        if obj.get("version") != "1.8.0":
            raise ValueError("仅支持已验证的 1.8.0 或平面词典")
        terms = obj["replacements"]
    else:
        terms = obj
    if not terms or not all(
        k.strip() and isinstance(v, str) and v.strip() for k, v in terms.items()
    ):
        raise ValueError("请检查词典键和值")
    return terms


def spoken(beats, terms):
    for b in beats:
        b["spoken"], b["hits"] = rewrite("".join(b["text"].splitlines()), terms)
    return "\n\n".join(b["spoken"] for b in beats)


def record(requests, description, progress=print):
    import torch

    model = None
    if not description.strip():
        raise ValueError("声音描述为空")
    cache = OUT / "takes"
    cache.mkdir(parents=True, exist_ok=True)
    result = []
    for i, (text, seed) in enumerate(requests):
        spec = {
            "text": text,
            "seed": seed,
            "revision": REV,
            "instruct": hashlib.sha256(description.encode()).hexdigest(),
            "language": "Auto",
            "non_streaming_mode": True,
            "torch": torch.__version__,
        }
        key = digest(spec)
        p = cache / (key + ".wav")
        js = p.with_suffix(".json")
        old = load(js, {})
        if p.exists() and old.get("sha256") == sha(p):
            result.append(dict(old, reused=True))
            continue
        if model is None:
            progress("加载本机 VoiceDesign 模型")
            model = gpu_model(REV, cache / "gpu.json")
            if not all(p.is_cuda for p in model.model.parameters()):
                raise RuntimeError("模型未完整加载到 GPU")
        progress(f"录制第 {i + 1} / {len(requests)} 段 · AMD GPU")
        device = {}
        codec = model.model.speech_tokenizer.model
        original = codec.decode

        def traced(codes, *args, device=device, original=original, **kwargs):
            device["codes"] = str(codes.device)
            y = original(codes, *args, **kwargs)
            device["output"] = str(y.audio_values[0].device)
            return y

        torch.manual_seed(seed)
        random.seed(seed)
        np.random.seed(seed)
        start = time.perf_counter()
        codec.decode = traced
        try:
            waves, rate = model.generate_voice_design(
                text=text,
                instruct=description,
                language="Auto",
                non_streaming_mode=True,
            )
            torch.cuda.synchronize()
        finally:
            codec.decode = original
        audio = waves[0]
        if (
            device != {"codes": "cuda:0", "output": "cuda:0"}
            or rate != 24000
            or not np.isfinite(audio).all()
            or np.std(audio) < 0.001
            or len(audio) >= 8191 * 1920
        ):
            raise ValueError("检查 GPU 设备、音频或模型长度限制，请按语义分幕")
        tmp = p.with_suffix(".tmp")
        sf.write(tmp, audio, rate, format="WAV", subtype="FLOAT")
        tmp.replace(p)
        info = {
            "key": key,
            "spec": spec,
            "sampling": model._merge_generate_kwargs(),
            "gpu": load(cache / "gpu.json"),
            "device": device,
            "samples": len(audio),
            "seconds": time.perf_counter() - start,
            "sha256": sha(p),
        }
        save(js, info)
        result.append(dict(info, reused=False))
    return result
