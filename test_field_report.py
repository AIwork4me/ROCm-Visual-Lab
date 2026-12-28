"""Offline example checks. Synthetic samples exercise timing only."""

import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from shorts.board import outline
from shorts.examples.field_report.prepare import EXAMPLE, prepare
from voice import sha


class FieldReportTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "本地 demo"
        self.root.mkdir()
        self.out = self.root / "draft"

    def test_board_and_old_examples(self):
        count, captions = prepare(EXAMPLE, self.out)
        self.assertEqual((count, captions), (7, 56))
        lines = (self.out / "script.txt").read_text("utf8").splitlines()
        self.assertEqual(len(lines), count)
        self.assertIn("两百二十八个 token", lines[4])
        self.assertNotIn("348.1", lines[4])
        self.assertFalse((self.out / "draft.srt").exists())
        with self.assertRaises(FileExistsError):
            prepare(EXAMPLE, self.out)
        for name in ("template.md", "hip-graph.md", "visual-lab.md"):
            self.assertTrue(
                outline((EXAMPLE.parent.parent / name).read_text("utf8"))["beats"]
            )

    def example(self, frames=90, tail=1800):
        board = self.root / "notes.md"
        board.write_text(
            "# EP21：为什么\n## S01：对照\n"
            "### B01：一\n#### 旁白\n前一段。\n再接一句。\n"
            "#### 字幕\n第一行\n第二行\n#### 动画\n提问 | 一个 | 示例\n"
            "### B02：二\n#### 旁白\n后一段。\n#### 动画\n提问 | 一次 | 核对\n",
            encoding="utf8",
        )
        data = np.zeros(frames * 800, dtype=np.float32)
        last = len(data) - tail
        data[2400:13000] = 0.15
        data[16300:27600] = 0.15
        data[32400:last] = 0.15
        wav = self.root / "narration.wav"
        video = self.root / "video-48k.wav"
        sf.write(wav, data, 24000)
        sf.write(video, np.repeat(data, 2), 48000, subtype="PCM_24")
        meta = {
            "samples": len(data),
            "rate": 24000,
            "sha256": sha(wav),
            "video_sha256": sha(video),
            "parts": [
                {"text": "前一段。再接一句。", "start": 2400, "end": 27600},
                {"text": "后一段。", "start": 32400, "end": last},
            ],
        }
        (self.root / "mix.json").write_text(json.dumps(meta), encoding="utf8")
        return board, meta

    def test_sample_clock(self):
        board, meta = self.example()
        self.assertEqual(prepare(board, self.out, self.root), (2, 3))
        edit = json.loads((self.out / "edit.json").read_text("utf8"))
        self.assertEqual(edit["cut_frames"], [0, 38, 90])
        self.assertEqual(edit["review"], "PENDING_HUMAN")
        self.assertEqual(edit["video_wav_sha256"], meta["video_sha256"])
        cues = edit["captions"]
        self.assertEqual(cues[0]["start"], 0)
        self.assertEqual(cues[0]["end"], cues[1]["start"])
        self.assertEqual(cues[1]["end"], cues[2]["start"])
        self.assertEqual(cues[2]["start"], 38)
        self.assertEqual(cues[-1]["end"], 90)
        srt = (self.out / "draft.srt").read_text("utf8")
        self.assertIn("第一行", srt)
        self.assertIn("00:00:01,267 --> 00:00:03,000", srt)

    def test_cut_and_final_caption_follow_actual_mix(self):
        for frames, timecode in ((2317, "00:01:17,233"), (3105, "00:01:43,500")):
            with self.subTest(frames=frames):
                board, meta = self.example(frames, tail=14400)
                out = self.root / str(frames)
                prepare(board, out, self.root)
                edit = json.loads((out / "edit.json").read_text("utf8"))
                self.assertEqual(edit["cut_frames"], [0, 38, frames])
                self.assertEqual(edit["frames"], frames)
                self.assertEqual(edit["captions"][-1]["end"], frames)
                self.assertEqual(frames * 800 - meta["parts"][-1]["end"], 14400)
                srt = (out / "draft.srt").read_text("utf8").rstrip()
                self.assertTrue(srt.endswith(f"--> {timecode}\n后一段"))

    def test_reject_stale_text_wave_and_overlapping_parts(self):
        board, meta = self.example()
        part = meta["parts"][1]
        for key, value, reason in (
            ("text", "改稿", "文稿"),
            ("start", 25000, "采样区间"),
        ):
            with self.subTest(reason=reason):
                changed = {**meta, "parts": [meta["parts"][0], {**part, key: value}]}
                (self.root / "mix.json").write_text(
                    json.dumps(changed), encoding="utf8"
                )
                with self.assertRaisesRegex(ValueError, reason):
                    prepare(board, self.out, self.root)
                self.assertFalse(self.out.exists())
        (self.root / "mix.json").write_text(json.dumps(meta), encoding="utf8")
        (self.root / "video-48k.wav").write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError, "校验值"):
            prepare(board, self.out, self.root)
        self.assertFalse(self.out.exists())
