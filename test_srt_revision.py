"""Regression tests for the SRT-first revision planner (pure Python, no media)."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from shorts import srt_revision as sr


def block(number, start, end, text):
    return f"{number}\n{start} --> {end}\n{text}"


class SrtRevisionTest(unittest.TestCase):
    def setUp(self):
        self.old = "\n\n".join(
            [
                block(1, "00:00:00,000", "00:00:01,000", "第一句"),
                block(2, "00:00:01,000", "00:00:02,000", "旧句"),
                block(3, "00:00:02,000", "00:00:03,000", "第三句"),
            ]
        )

    def test_parse_bom_crlf_multiline_and_number_labels(self):
        cues = sr.parse_srt("\ufeff7\r\n00:00:00,000 --> 00:00:01,500\r\n第一行\r\n第二行\r\n\r\n")
        self.assertEqual((cues[0].number, cues[0].start_ms, cues[0].end_ms), (7, 0, 1500))
        self.assertEqual(cues[0].text, "第一行\n第二行")

    def test_rejects_bad_time_and_overlap(self):
        with self.assertRaisesRegex(ValueError, "时间格式"):
            sr.parse_srt(block(1, "00:00:00.000", "00:00:01,000", "甲"))
        bad = self.old.replace("00:00:01,000 --> 00:00:02,000", "00:00:00,500 --> 00:00:02,000")
        with self.assertRaisesRegex(ValueError, "重叠"):
            sr.parse_srt(bad)
        with self.assertRaisesRegex(ValueError, "不晚于"):
            sr.parse_srt(block(1, "00:00:02,000", "00:00:01,000", "甲"))

    def test_text_only_change_uses_stable_time_and_reports_one_edit(self):
        new = self.old.replace("旧句", "新句")
        plan = sr.analyze(self.old, new, duration_s=3)
        self.assertEqual(plan["summary"], {"unchanged": 2, "text": 1, "timing": 0, "text_and_timing": 0, "deleted": 0, "inserted": 0})
        self.assertEqual(plan["changes"][0]["action"], "text")
        self.assertEqual(plan["changes"][0]["oldNumber"], 2)
        self.assertEqual(plan["changes"][0]["newText"], "新句")
        self.assertEqual(plan["coverage"]["gaps"], [])
        self.assertIn("不是声音", "\n".join(plan["warnings"]))

    def test_delete_last_cue_is_not_reported_as_a_retimed_caption(self):
        new = "\n\n".join(self.old.split("\n\n")[:2])
        plan = sr.analyze(self.old, new, duration_s=3)
        self.assertEqual(plan["summary"]["unchanged"], 2)
        self.assertEqual(plan["summary"]["deleted"], 1)
        self.assertEqual([c["action"] for c in plan["changes"]], ["delete"])
        self.assertEqual(plan["changes"][0]["oldNumber"], 3)
        self.assertEqual(plan["coverage"]["gaps"], [{"startMs": 2000, "endMs": 3000}])
        self.assertEqual(plan["coverage"]["gapMs"], 1000)

    def test_insert_and_retime_are_distinct_operations(self):
        new = "\n\n".join(
            [
                block(1, "00:00:00,000", "00:00:01,000", "第一句"),
                block(2, "00:00:01,250", "00:00:01,900", "旧句"),
                block(3, "00:00:01,900", "00:00:02,700", "第三句"),
                block(4, "00:00:02,700", "00:00:03,000", "新增句"),
            ]
        )
        plan = sr.analyze(self.old, new, duration_s=3)
        self.assertEqual(plan["summary"], {"unchanged": 1, "text": 0, "timing": 2, "text_and_timing": 0, "deleted": 0, "inserted": 1})
        self.assertEqual(plan["changes"][-1]["action"], "insert")
        self.assertEqual(plan["coverage"]["gapMs"], 250)
        self.assertEqual(plan["coverage"]["gaps"], [{"startMs": 1000, "endMs": 1250}])

    def test_timeline_maps_beat_and_sub_id_and_validates_baseline(self):
        timeline = {
            "dur": 3.0,
            "subs": [
                {"id": "S01.B01.L1", "beat": "S01.B01", "at": 0, "end": 48000, "text": "第一句"},
                {"id": "S01.B01.L2", "beat": "S01.B01", "at": 48000, "end": 96000, "text": "旧句"},
                {"id": "S01.B01.L3", "beat": "S01.B01", "at": 96000, "end": 144000, "text": "第三句"},
            ],
        }
        plan = sr.analyze(self.old, self.old.replace("旧句", "新句"), timeline=timeline)
        self.assertEqual(plan["changes"][0]["subId"], "S01.B01.L2")
        self.assertEqual(plan["changes"][0]["beat"], "S01.B01")
        self.assertEqual(plan["affectedBeatIds"], ["S01.B01"])
        self.assertEqual(plan["coverage"]["durationMs"], 3000)
        with self.assertRaisesRegex(ValueError, "不一致"):
            sr.analyze(self.old.replace("旧句", "别句"), self.old, timeline=timeline)

    def test_timeline_pipe_is_the_exported_line_break(self):
        timeline = {"dur": 3.0, "subs": [
            {"id": "A", "beat": "S01", "at": 0, "end": 48000, "text": "第一|行"},
            {"id": "B", "beat": "S01", "at": 48000, "end": 96000, "text": "旧句"},
            {"id": "C", "beat": "S01", "at": 96000, "end": 144000, "text": "第三句"},
        ]}
        old = self.old.replace("第一句", "第一\n行")
        self.assertEqual(sr.analyze(old, old, timeline=timeline)["summary"]["unchanged"], 3)

    def test_cli_writes_report_and_prints_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            before, after, out = root / "before.srt", root / "after.srt", root / "plan.json"
            before.write_text(self.old, "utf8")
            after.write_text(self.old.replace("旧句", "新句"), "utf8")
            capture = io.StringIO()
            with contextlib.redirect_stdout(capture):
                sr.main([str(before), str(after), "--duration", "3", "--json", str(out)])
            self.assertIn("改字 1", capture.getvalue())
            plan = json.loads(out.read_text("utf8"))
            self.assertEqual(plan["schema"], sr.SCHEMA)
            self.assertEqual(plan["summary"]["text"], 1)

    def test_format_report_mentions_deletion_text_and_gap(self):
        out = sr.format_report(sr.analyze(self.old, "\n\n".join(self.old.split("\n\n")[:2]), duration_s=3))
        self.assertIn("删除 1", out)
        self.assertIn("1.000 s 无字幕", out)
        self.assertIn("第三句", out)


if __name__ == "__main__":
    unittest.main()
