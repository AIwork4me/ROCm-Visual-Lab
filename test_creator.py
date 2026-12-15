"""Local regressions for authoring, one-phrase repair and preflight."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import soundfile as sf

from shorts.assist import suggest
from shorts.board import outline, read
from shorts.export import frame_key
from shorts.produce import check_join, phrase_text, splice, timing_inputs
from shorts.review import preflight, report
from voice import sha

MD = (Path(__file__).parent / "shorts/examples/visual-lab.md").read_text("utf8")
WORDS = "先导入分镜，再生成预览，最后导出短片。\n\n封面决定第一眼，标题告诉你看什么。"
TERMS = '{"ROCm":"Rock em"}'


class CreatorTest(unittest.TestCase):
    def test_local_assist(self):
        made = suggest(WORDS, "试试看", MD, True)
        board = outline(made["md"])
        self.assertEqual(board["ep"], "06")
        self.assertEqual([b["art"][0] for b in board["beats"]], ["流程", "对比"])
        self.assertEqual("\n\n".join(b["text"] for b in board["beats"]), WORDS)
        self.assertEqual(board["beats"][1]["events"][1]["cue"], "标题告诉你看什么")
        appendix = suggest(WORDS, "", MD, False)["md"]
        added = outline(MD.replace("## 发布文案", appendix + "\n\n## 发布文案"))
        self.assertEqual(added["beats"][-1]["id"], "S12.B01")
        self.assertEqual(added["post"], outline(MD)["post"])
        self.assertEqual(added["beats"][0], outline(MD)["beats"][0])
        with self.assertRaises(ValueError):
            suggest("#### 动画\n提问 | A | B", "测试", MD, True)
        with self.assertRaises(ValueError):
            suggest("   ", "测试", MD, True)

    def test_fact_aware_suggestion(self):
        made = suggest("FP32 占 4 个字节。", "一个数占多少空间？", MD, True)
        shot = outline(made["md"])["beats"][0]
        self.assertEqual(shot["art"], ["格子", "FP32", "4", "32 比特"])
        self.assertEqual(shot["events"][0]["cue"], "4 个字节")
        self.assertEqual(shot["poster"][2], "4 字节")
        other = suggest("FP32 占 8 个字节。", "核对单位", MD, True)
        self.assertNotIn("格子 |", other["md"])

    def test_layout(self):
        for layout in ("薄荷蓝", "珊瑚红", "经典黄"):
            updated = outline(
                MD.replace("#### 动画", "#### 版式\n" + layout + "\n#### 动画", 1)
            )
            self.assertEqual(updated["beats"][0]["layout"], layout)
            self.assertEqual(updated["post"], outline(MD)["post"])
        for bad in ("", "未知", "经典黄\n薄荷蓝"):
            with self.assertRaisesRegex(ValueError, "版式"):
                outline(MD.replace("#### 动画", "#### 版式\n" + bad + "\n#### 动画", 1))

    def test_layout_preserves_timing_and_only_invalidates_dependent_frames(self):
        def inputs(md):
            board = read(md, TERMS)
            board.update(subs=[], dur=10)
            for i, b in enumerate(board["beats"]):
                b.update(start=i * 48000, end=(i + 1) * 48000)
            keys = [
                frame_key(board, i, {"chrome": "1", "renderer": ["a"]})
                for i in range(10)
            ]
            return [timing_inputs(b) for b in board["beats"]], keys

        before, frames = inputs(MD)
        after, other = inputs(
            MD.replace("#### 动画", "#### 版式\n薄荷蓝\n#### 动画", 1)
        )
        self.assertEqual(before, after)
        self.assertEqual([i for i in range(10) if frames[i] != other[i]], [0, 6])
        changed, _ = inputs(MD.replace("动画 | reveal", "旁白 | reveal", 1))
        self.assertNotEqual(before, changed)

    def test_replacement_boundaries(self):
        b = read(MD, TERMS)["beats"][1]
        self.assertIn("Rock em", phrase_text(b, 0))
        self.assertNotIn("Rock em", phrase_text(b, 1))
        with self.assertRaises(ValueError):
            phrase_text(b, -1)
        with self.assertRaisesRegex(ValueError, "跨过"):
            phrase_text({"text": "HIP\nGraph", "hits": [[0, "HIPGraph", "hi"]]}, 1)

    def test_splice_keeps_neighbors_and_rejects_loud_boundary(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("shorts.produce.OUT", Path(tmp)),
        ):
            cache = Path(tmp) / "takes"
            cache.mkdir()
            src, rec = cache / "orig.wav", cache / "test.wav"
            signal = np.zeros(20000)
            signal[1000:4000] = 0.5
            signal[16000:18000] = 0.25
            sf.write(src, signal, 24000, subtype="DOUBLE")
            sf.write(rec, np.ones(5000) * 0.12, 24000, subtype="DOUBLE")
            row = {
                "take": "orig",
                "cuts": [500, 2200, 15000, 19500],
                "sha256": sha(src),
            }
            with self.assertRaisesRegex(ValueError, "清晰停顿"):
                check_join(row, 1)
            row["cuts"][1] = 6000
            original = check_join(row, 1)
            splice(row, 1, {"key": "test", "sha256": sha(rec)}, original)
            pcm, rate = sf.read(cache / (row["take"] + ".wav"))
            self.assertEqual(rate, 24000)
            self.assertEqual(row["cuts"], [0, 5500, 10500, 15000])
            np.testing.assert_array_equal(pcm[:5500], signal[500:6000])
            np.testing.assert_array_equal(pcm[10500:], signal[15000:19500])
            self.assertEqual(sha(src), sha(cache / "orig.wav"))

    def test_unrecorded_preflight(self):
        rows = preflight(MD, TERMS)["checks"]
        self.assertEqual(
            [r["state"] for r in rows], ["pending", "ok", "pending", "pending", "ok"]
        )
        self.assertEqual(preflight(MD, "")["checks"][1]["state"], "review")

    def test_all_five_checks_flag_actionable_problems(self):
        b = read(
            MD.replace("仓库 | AIwork4me/ROCm-Visual-Lab", "仓库 | author/wrong"), TERMS
        )
        b["beats"][1]["captions"][0] = "我打开的是 Rock em Visual Lab"
        b.update(
            samples=1200,
            subs=[
                {
                    "beat": "S02.B01",
                    "id": "S02.B01.L1",
                    "at": 0,
                    "end": 1200,
                    "text": "我打开的是",
                }
            ],
        )
        safety = {
            "frames": 5,
            "risks": [
                {
                    "frame": 40,
                    "beat": "S02.B01",
                    "sub": "S02.B01.L1",
                    "text": "示例",
                    "reason": "可能被字幕遮住",
                }
            ],
        }
        result = report(b, safety, {"source": "WAV", "lufs": -28, "true_peak": -0.1})
        self.assertEqual([r["state"] for r in result["checks"]], ["review"] * 5)
        self.assertEqual(result["checks"][3]["issues"][0]["frame"], 40)
        self.assertEqual(result["human"], "PENDING_HUMAN")

    def test_stale_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            board = read(MD, TERMS)
            board["audio"] = "old"
            (d / "episode.md").write_bytes(MD.encode())
            (d / "dictionary.json").write_bytes(TERMS.encode())
            (d / "timeline.json").write_text(json.dumps(board), "utf8")
            (d / "preview.json").write_text(
                json.dumps(
                    {
                        "timeline": sha(d / "timeline.json"),
                        "files": {"cover.png": "old"},
                    }
                ),
                "utf8",
            )
            status = preflight(MD, TERMS, d)["checks"]
            self.assertEqual(status[-1]["label"], "版本一致性")
            self.assertEqual(len(status[-1]["issues"]), 3)
            self.assertEqual(
                preflight(MD + "\n", TERMS, d)["checks"][2]["state"], "pending"
            )
