"""Exercise the production cache against the real WAVs in a disposable project."""

import os
import shutil
import tempfile
import time
from pathlib import Path

from timeline import assemble, load, prepare, save

root = Path.cwd()
repo = Path(__file__).resolve().parent
os.environ["RVL_MODELS"] = str(repo / ".models")
os.environ["RVL_STUDIO"] = str(repo / "studio")


def hashes():
    return {k: r["sha"] for k, r in load("audio/index.json").items()}


def run():
    before = hashes()
    original = load("timeline.json")
    assert assemble(load("overrides.json")) == original
    t = time.perf_counter()
    assert prepare() == original
    cached = time.perf_counter() - t
    assert before == hashes()
    t = time.perf_counter()
    # Change only the pronunciation of one term in one Beat, not the narration.
    save("local_terms.json", {"S06.B01": {"BF16": "B F sixteen"}})
    new = prepare()
    elapsed = time.perf_counter() - t
    after = hashes()
    changed = [k for k in before if before[k] != after[k]]
    assert changed == ["S06.B01.dict"]
    assert any("过期" in msg for msg in new["issues"])
    assert new["beats"][1]["start"] == new["beats"][0]["end"]
    assert (
        new["beats"][1]["events"] == original["beats"][1]["events"]
        or new["beats"][1]["start"] != original["beats"][1]["start"]
    )
    save(
        root / "evidence/local.json",
        {
            "before": before,
            "after": after,
            "changed": changed,
            "cache_s": cached,
            "regenerate_s": elapsed,
            "issues": new["issues"],
            "new_samples": new["samples"],
        },
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=repo / ".tools") as test:
        folder = Path(test).resolve()
        shutil.copytree("audio", folder / "audio")
        for p in ["episode.md", "terms.json", "timeline.json", "overrides.json"]:
            shutil.copy(p, folder)
        for p in ["profile.json", "holds.json"]:
            if Path(p).exists():
                shutil.copy(p, folder)
        os.chdir(folder)
        try:
            run()
        finally:
            os.chdir(root)
