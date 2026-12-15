"""Rebuild display data from the public Qwen3-TTS-ROCm evidence. No GPU needed."""

import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = "c584405f81f9e7f9e7db048f471f438e2ac85cb9"
ROOT = HERE.parents[2] / "Qwen3-TTS-ROCm"
DATA = ROOT / "education/qwen3-tts-hip-graph-article/gfx1100"


def load(name):
    return json.loads((DATA / "data" / (name + ".json")).read_text("utf8"))


def verified():
    results = load("formal_performance")
    matrix = load("bit_exact_formal_matrix")["pairs"]
    assert len(matrix) == 60 and sum(not r["is_cold_record"] for r in matrix) == 55
    assert all(
        r["official_codes_sha256"] == r["graph_codes_sha256"]
        and r["official_pcm_sha256"] == r["graph_pcm_sha256"]
        and r["sr_match"]
        and r["frames_match"]
        for r in matrix
    )
    scenarios = results["scenarios"]
    ratios = [
        statistics.median(scenarios[k]["pair_ratios"]) for k in ("vd_short", "vd_tech")
    ]
    mean = round(math.prod(ratios) ** 0.5, 4)
    assert mean == results["geomean_vd"]
    tech = scenarios["vd_tech"]
    md = (HERE / "hip-graph.md").read_text("utf8")
    assert f"计时 | {tech['official_gen_s_median']} | {tech['f4_gen_s_median']}" in md
    assert f"测速 | {ratios[0]:.3f} | {ratios[1]:.3f}" in md
    assert "校验 | 60 | 60" in md and f"| {mean:.2f}x |" in md
    frame = load("codec_frame_execution")
    assert frame["one_codec_frame"]["model_forwards"] == 16
    assert frame["frame_rates"]["audio_per_frame_s"] == 0.08
    report = (ROOT / "research/QTT-GRAPH-1.1-S/FINAL_REPORT.md").read_text("utf8")
    assert "2470→2476" in report and "边界 | 2,470 | 2,476" in md
    # This independent demonstration pair illustrates the check, not the speedup.
    demo = load("pcm_difference")
    record = {"commit": SOURCE, "mean": mean}
    for key, file in (("tokens", "codec_tokens"), ("pcm", "native_pcm")):
        official, graph = [
            np.load(DATA / "arrays" / f"{side}_{file}.npy", allow_pickle=False)
            for side in ("official", "graph")
        ]
        assert official.dtype == graph.dtype and official.shape == graph.shape
        assert official.tobytes() == graph.tobytes()
        digest = hashlib.sha256(official.tobytes()).hexdigest()
        field = "pcm" if key == "pcm" else "codes"
        assert digest == matrix[0][f"official_{field}_sha256"]
        for side in ("official", "graph"):
            raw = (DATA / "arrays" / f"{side}_{file}.npy").read_bytes()
            assert hashlib.sha256(raw).hexdigest() == demo[f"{side}_{key}_sha256"]
        record[key + "Sha"] = digest
        if key == "tokens":
            record["tokens"] = official[48].tolist()
        else:
            # Plot a peak envelope of the verified demo, never the narration or a fake sine.
            record["count"] = int(official.size)
            peaks = np.abs(official).reshape(217, 1920).max(axis=1)
            record["peaks"] = np.rint(100 * peaks / peaks.max()).astype(int).tolist()
    return record


if __name__ == "__main__":
    path = HERE / "verified-pair.json"
    data = verified()
    if "--write" in sys.argv:
        path.write_text(json.dumps(data, separators=(",", ":")) + "\n", "utf8")
    assert data == json.loads(path.read_text("utf8"))
    print("PASS", data["mean"], "60/60 pairs, demo PCM samples", data["count"])
