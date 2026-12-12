"""Draft timing notes from audition of this exact take. Never mark as verified."""

from timeline import assemble, load, save

if __name__ == "__main__":
    if load("overrides.json") is not None:
        raise SystemExit("Already edited")
    o = {k: {"variant": "raw"} for k in ("S06.B02", "S06.B03")}
    tl = assemble(o)
    for b, (prefix, times) in zip(
        tl["beats"],
        [
            ("ec0c622f294bb2df", [1040, 4510]),
            ("d656c80007093713", [900, 5260]),
            ("afc3e0f34d05c3bc", [2080]),
            ("e3466916cbf81a32", [600, 3200]),
        ],
        strict=True,
    ):
        if not b["sha"].startswith(prefix):
            raise ValueError("Different take")
        for e, t in zip(b["events"], times, strict=True):
            o[e["id"]] = {"binding": e["binding"], "anchor": t * 48}
        if len(b["subs"]) == 2:
            for s, key in zip(b["subs"], ["until", "at"]):
                o[s["id"]] = {"binding": s["binding"], key: 2560 * 48}
    assemble(o, True)
    save("overrides.json", o)
