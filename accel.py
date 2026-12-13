"""accel.py — optional accelerated TTS backend for the narration pipeline (RVL integration of
QTT-GRAPH-1.1 / QGC14).

Consumes the qualified graph runtime (Qwen3-TTS-ROCm `runtime/qtt_runtime`) through the
stable contract in reports/QTT-GRAPH-1.1/PRODUCTION_BACKEND_CONTRACT.md:

  RVL_TTS_RUNTIME   path to Qwen3-TTS-ROCm/runtime (unset -> official path, no changes)
  RVL_TTS_BACKEND   auto (default) | official | rocm_graph | hybrid_graph

Behaviour:
  * wraps ONE loaded model for the duration of a generation block, instance-level and
    revocable; the official generate calls are untouched;
  * on an unverified platform (or when the runtime is unavailable) the official path
    runs — never an unqualified graph;
  * selection info (backend, reason, runtime version, fallback count) is returned for
    the audio row evidence and printed once per worker for process.log;
  * also makes SDPA runnable on platforms where the fused backends are broken
    (official PyTorch switches, worker-process scope).
"""
from __future__ import annotations

import contextlib
import os
import sys


def _fused_sdpa_broken() -> bool:
    """Minimal probe (same semantics as qtt_runtime.fused_sdpa_usable): can the dispatcher
    run a fused (flash / mem-efficient) kernel on a bf16 GQA-shaped tensor here?"""
    import torch
    import torch.nn.functional as F

    dev = torch.device("cuda", torch.cuda.current_device())
    g = torch.Generator(device=dev)          # RNG-safe probe: never touch the default
    g.manual_seed(20261213)                  # generator (same-seed callers keep stream)
    q = torch.randn(1, 16, 4, 128, device=dev, dtype=torch.bfloat16, generator=g)
    k = torch.randn(1, 8, 4, 128, device=dev, dtype=torch.bfloat16, generator=g)
    try:
        o = F.scaled_dot_product_attention(q, k, k, is_causal=True, enable_gqa=True)
        torch.cuda.synchronize(dev)
        return not bool(torch.isfinite(o).all())
    except Exception:  # noqa: BLE001 - a broken fused kernel is exactly what we probe for
        try:
            torch.cuda.synchronize(dev)
        except Exception:  # noqa: BLE001
            pass
        return True


def prepare_attention() -> None:
    """Disable fused SDPA backends that are measurably broken on this platform so BOTH the
    official path and the graph path run on MATH (needed before any SDPA self-test).
    Works with or without the qtt_runtime package (official PyTorch switches only)."""
    try:
        import torch
    except ImportError:
        return
    rt_dir = os.environ.get("RVL_TTS_RUNTIME")
    if rt_dir and rt_dir not in sys.path:
        sys.path.insert(0, rt_dir)
    try:
        from qtt_runtime import ensure_runnable_attention
        info = ensure_runnable_attention()
    except Exception:  # noqa: BLE001 - runtime unavailable: inline the same official switches
        if _fused_sdpa_broken():
            torch.backends.cuda.enable_flash_sdp(False)
            torch.backends.cuda.enable_mem_efficient_sdp(False)
            info = {"fused_disabled": True}
        else:
            info = {"fused_disabled": False}
    if info.get("fused_disabled"):
        print("TTS attention: fused SDPA backends disabled on this platform (official MATH path)", flush=True)


@contextlib.contextmanager
def accelerate(tts):
    """Wrap a loaded model with the configured backend; yields an evidence dict that the
    caller finalizes (fallbacks/replays counters are read AFTER the generation)."""
    info = {"tts_backend": "official", "tts_backend_reason": "runtime not configured"}
    rt_dir = os.environ.get("RVL_TTS_RUNTIME")
    backend = os.environ.get("RVL_TTS_BACKEND", "auto")
    if not rt_dir:
        info["tts_backend_reason"] = "RVL_TTS_RUNTIME unset -> official path"
        yield info
        return
    if rt_dir not in sys.path:
        sys.path.insert(0, rt_dir)
    try:
        from qtt_runtime import UnsupportedPlatform, graph_backend
        import qtt_runtime
    except Exception as exc:  # noqa: BLE001
        info["tts_backend_reason"] = f"runtime import failed ({type(exc).__name__}: {exc})"
        print("TTS backend:", info["tts_backend"], "-", info["tts_backend_reason"], flush=True)
        yield info
        return
    try:
        cm = graph_backend(tts, backend=backend)
    except UnsupportedPlatform as exc:
        info["tts_backend_reason"] = f"unverified platform -> official ({exc})"
        print("TTS backend:", info["tts_backend"], "-", info["tts_backend_reason"], flush=True)
        yield info
        return
    with cm as sel:
        info.update(tts_backend=sel.backend, tts_backend_reason=sel.reason,
                    tts_runtime_version=qtt_runtime.__version__,
                    tts_runtime_source=qtt_runtime.SOURCE_REPO)
        print(f"TTS backend: {sel.backend} [{qtt_runtime.__version__}] ({sel.reason[:100]})", flush=True)
        try:
            yield info
        finally:
            stats = getattr(sel, "stats", {}) or {}
            info["tts_fallbacks"] = list(stats.get("fallbacks", []))
            info["tts_fallback_count"] = len(info["tts_fallbacks"])
            info["tts_replays"] = stats.get("replays")
            info["tts_captures_ms"] = dict(stats.get("capture_ms", {}))
            if info["tts_fallbacks"]:
                print("TTS fallbacks:", info["tts_fallbacks"], flush=True)
