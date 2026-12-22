"""Fast export regressions. Native Windows media and browser checks are separate."""

import base64
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from shorts import compact as c
from voice import load, save, sha


class CompactTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.source = self.folder / "video.mp4"
        self.source.write_bytes(b"source")
        self.qa = {"decode": "PASS", "sha256": sha(self.source)}
        self.out = self.folder / "video-compact.mp4"

    def test_budget_and_mime_wrapping(self):
        for n in (0, 1, 2, 3, 56, 57, 58, 1024):
            actual = base64.encodebytes(b"a" * n).replace(b"\n", b"\r\n")
            self.assertEqual(c.mime_bytes(n), len(actual))
        self.assertEqual(c.bitrate(17_000_000, 2_529_756, 2700), 1230)
        self.assertLess(c.bitrate(17_000_000, 2_529_756, 3600), 1230)
        self.assertLess(c.bitrate(17_000_000, 3_000_000, 2700), 1230)
        self.assertLess(c.mime_bytes(17_000_000), 23_500_000)
        with self.assertRaises(ValueError):
            c.bitrate(1_000_000, 990_000, 2700)

    def test_small_verified_original_and_stale_version(self):
        self.assertEqual(c.delivery(self.folder, self.qa)["file"], "video.mp4")
        self.assertEqual(c.compact(self.source, expected=sha(self.source)), self.source)
        self.assertFalse(self.out.exists())
        self.assertIsNone(c.delivery(self.folder, None))
        self.source.write_bytes(b"modified")
        self.assertIsNone(c.delivery(self.folder, self.qa))
        with self.assertRaisesRegex(ValueError, "原片校验失败"):
            c.compact(self.source, expected=self.qa["sha256"])

    def test_cache_and_unrelated_files(self):
        with self.source.open("ab") as f:
            f.truncate(17_000_001)
        original = sha(self.source)
        self.qa["sha256"] = original
        self.out.write_bytes(b"review")
        record = self.out.with_suffix(".json")
        save(
            record,
            {
                "profile": c.PROFILE,
                "original": original,
                "sha256": sha(self.out),
                "bytes": 6,
                "decode": "PASS",
            },
        )
        self.assertEqual(c.compact(self.source), self.out)
        self.assertEqual(c.delivery(self.folder, self.qa)["file"], self.out.name)
        self.out.write_bytes(b"edited")
        self.assertNotIn("file", c.delivery(self.folder, self.qa))
        with self.assertRaisesRegex(ValueError, "同名文件"):
            c.compact(self.source)
        self.assertEqual(self.out.read_bytes(), b"edited")
        record.write_text("{", encoding="utf-8")
        self.assertNotIn("file", c.delivery(self.folder, self.qa))

    def test_rejected_candidate_does_not_replace_existing_copy(self):
        with self.source.open("ab") as f:
            f.truncate(17_000_001)
        self.out.write_bytes(b"previous")
        record = self.out.with_suffix(".json")
        save(record, {"profile": c.PROFILE, "original": "old", "sha256": sha(self.out)})
        data = {"audioBytes": 20_000, "frames": 90, "audioHash": "ok"}

        def encode(source, tmp, kbps, progress):
            with (tmp / "copy.mp4").open("wb") as f:
                f.truncate(size)

        for problem, size, check in [
            ("超过", 17_000_001, data),
            ("音轨", 128, dict(data, audioHash="other")),
            ("画质", 128, data),
        ]:
            with (
                self.subTest(problem),
                patch.object(c, "_encode", side_effect=encode),
                patch.object(c, "_probe", side_effect=[data, check]),
                patch.object(c, "_compare", side_effect=ValueError("画质")),
                self.assertRaisesRegex(ValueError, problem),
            ):
                c.compact(self.source, progress=lambda _: None)
            self.assertEqual(self.out.read_bytes(), b"previous")
            self.assertEqual(load(record)["original"], "old")
            self.assertEqual(len(list(self.folder.iterdir())), 3)

    def test_quality_checks_score_and_decoded_frames(self):
        def measure(has_vmaf, frames=30):
            filters = SimpleNamespace(stdout="libvmaf" if has_vmaf else "ssim")
            stats = SimpleNamespace(stdout=f"frame={frames}\n", stderr="All:0.995")
            with patch.object(c, "_run", side_effect=[filters, stats]):
                return c._compare(self.source, self.folder, 30)

        self.assertEqual(measure(False)["metric"], "SSIM")
        with self.assertRaisesRegex(ValueError, "帧数"):
            measure(False, 29)
        save(self.folder / "quality.json", {"pooled_metrics": {"vmaf": {"mean": 85.0}}})
        with self.assertRaisesRegex(ValueError, "画质"):
            measure(True)
