"""运行 python -B -m unittest test_delivery。不调用外部工具，不写素材或报告。"""
import base64
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import delivery as d


class DeliveryTests(unittest.TestCase):
    def test_mime_including_crlf(self):
        for n in (0, 1, 3, 56, 57, 58, 1000):
            self.assertEqual(d.mime_bytes(n), len(base64.encodebytes(bytes(n)).replace(b"\n", b"\r\n")))

    def test_faststart_skips_payload_and_reads_extended_box(self):
        mdat = b"\0\0\0\x0cmdatmoov"
        moov = b"\0\0\0\x01moov" + (16).to_bytes(8, "big")
        self.assertTrue(d.faststart(io.BytesIO(moov + mdat), 28))
        self.assertFalse(d.faststart(io.BytesIO(mdat + moov), 28))
        with self.assertRaises(ValueError):
            d.faststart(io.BytesIO(moov + mdat[:-1]), 27)

    def test_packet_and_clock_are_checked_independently(self):
        packet = dict(size="2", data_hash="SHA256:" + "a0"*32, pts=-1024, dts=-1024, duration=1024)
        first = d.aac_hashes([packet], "1/48000")
        moved = d.aac_hashes([dict(packet, pts=-1000)], "1/48000")
        changed = d.aac_hashes([dict(packet, data_hash="SHA256:" + "aa"*32)], "1/48000")
        self.assertEqual(first["audio_packets_sha256"], moved["audio_packets_sha256"])
        self.assertNotEqual(first["audio_timing_sha256"], moved["audio_timing_sha256"])
        self.assertNotEqual(first["audio_packets_sha256"], changed["audio_packets_sha256"])
        self.assertNotEqual(first, d.aac_hashes([packet], "1/44100"))
        with self.assertRaises(ValueError):
            d.aac_hashes([], "1/48000")

    def test_decode_requires_all_frames(self):
        partial = SimpleNamespace(stdout="frame=2\nprogress=end\n", stderr="")
        with patch.object(d, "run", return_value=partial), self.assertRaises(ValueError):
            d.ffmpeg([Path("测试 文件.mp4")], [], 3)

    def test_vmaf_reference_order_and_score(self):
        master, mail = Path("master"), Path("mail")
        with patch.object(d, "ffmpeg", return_value="VMAF score: 94.905000") as check:
            self.assertEqual(d.sample_vmaf(master, mail, 42), 94.905)
            self.assertEqual(check.call_args.args[0], [mail, master])

    def command(self, options, *, score=95.0, changes=None):
        rec = dict(frames=300, duration=10, video_duration=10, audio_duration=10,
                   video_start=0, audio_start=0, fps="30", nominal_fps="30",
                   width=1080, height=1920, faststart=True, within_budget=True,
                   sample_rate=48000, channels=1, audio_codec="aac", audio_config="cfg",
                   audio_packets=470, audio_bytes=200, audio_packets_sha256="packets",
                   audio_timing_sha256="timing")
        output = io.StringIO()
        with patch.object(d, "inspect_file", side_effect=[rec, dict(rec, **(changes or {}))]), \
             patch.object(d, "sample_vmaf", return_value=score), \
             redirect_stdout(output), redirect_stderr(io.StringIO()):
            code = d.main(["原片.mp4", "--mail", "邮件.mp4", *options])
        return code, json.loads(output.getvalue())

    def test_unmeasured_is_explicit(self):
        code, report = self.command([])
        self.assertEqual(code, 0)
        self.assertIsNone(report["vmaf"]["score"])
        self.assertIn("vmaf", report["unchecked"])
        self.assertIn("decode", report["unchecked"])

    def test_quality_threshold_is_distinct_from_hard_failures(self):
        code, report = self.command(["--vmaf"], score=94.99)
        self.assertEqual((code, report["status"]), (3, "review"))
        self.assertTrue(report["risks"])
        self.assertFalse(report["errors"])
        self.assertEqual(self.command(["--vmaf"], score=95)[0], 0)

    def test_hard_failures(self):
        for changes in (dict(frames=299), dict(within_budget=False), dict(faststart=False),
                        dict(audio_timing_sha256="shift"), dict(audio_packets_sha256="other")):
            with self.subTest(changes=changes):
                code, report = self.command(["--vmaf"], changes=changes)
                self.assertEqual((code, report["status"]), (2, "error"))
                self.assertTrue(report["errors"])
                self.assertIn("vmaf", report["unchecked"])

    def test_invalid_cli_or_existing_report_rejected_before_probe(self):
        for options in (["--vmaf"], ["--max-mb", "nan"], ["--json", __file__]):
            with patch.object(d, "audit") as audit, redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                d.main(["原片.mp4", *options])
            audit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
