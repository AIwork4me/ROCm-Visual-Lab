"""Fast regressions. Native media checks are separate, see shorts/guide.md."""

import copy
import unittest
from pathlib import Path

import numpy as np

from shorts.board import align, read
from shorts.export import frame_key
from shorts.produce import stamp
from shorts.speech import dictionary, spoken

EXAMPLES = Path(__file__).parent / "shorts/examples"
TERMS = '{"ROCm":"Rock em"}'


class ShortTest(unittest.TestCase):
    def setUp(self):
        self.md = (EXAMPLES / "EP02.md").read_text("utf-8-sig")

    def test_both_episodes(self):
        b = read(self.md, TERMS)
        self.assertEqual(len(b["beats"]), 8)
        self.assertEqual(sum(len(r["captions"]) for r in b["beats"]), 35)
        self.assertIn("ROCm", b["beats"][1]["captions"][0])
        self.assertIn("Rock em", b["beats"][1]["spoken"])
        self.assertEqual(
            len(read((EXAMPLES / "template.md").read_text("utf8"), TERMS)["beats"]), 7
        )

    def test_graph(self):
        md = (EXAMPLES / "hip-graph.md").read_text("utf8")
        beats = read(md, '{"HIP":"hip"}')["beats"]
        self.assertEqual(len(beats), 9)
        self.assertEqual(beats[0]["poster"][:3], ["AI配音", "无损提速", "2.95x"])
        self.assertEqual(sum(len(b["events"]) for b in beats), 18)
        self.assertIn("hip Graph", beats[4]["spoken"])
        self.assertIn("HIP Graph", "".join(beats[4]["captions"]))
        self.assertEqual(beats[7]["pair"]["count"], 416640)
        self.assertEqual(len(beats[7]["pair"]["peaks"]), 217)
        self.assertEqual(len(beats[7]["pair"]["tokens"]), 16)
        for bad in ("计时 | 0 | 1", "计时 | 30 | nan", "计时 | 9,004 | 1"):
            with self.assertRaises(ValueError):
                read(md.replace("计时 | 29.671 | 9.894", bad), TERMS)
        with self.assertRaises(ValueError):
            read(md.replace("AI配音 | 无损提速", "AI配音"), TERMS)

        board = {"beats": beats, "ep": "04", "dur": 94, "subs": []}
        for i, b in enumerate(beats):
            b.update(start=i * 48000, end=(i + 1) * 48000)
        preview = {"chrome": "1", "renderer": ["a"]}
        before = [frame_key(board, i, preview) for i in range(9)]
        beats[0]["poster"][0] = "改封面"
        beats[7]["pair"]["peaks"][0] += 1
        self.assertEqual(
            [i for i in range(9) if frame_key(board, i, preview) != before[i]],
            [0, 7],
        )

    def test_dictionary(self):
        for text in [
            '{"a":"b","a":"c"}',
            '{"a":""}',
            "{}",
            '{"replacements":{"a":"b"}}',
        ]:
            with self.assertRaises(ValueError):
                dictionary(text)
        self.assertEqual(
            spoken([{"text": "GPU AMD GPU AGPU gpu"}], {"GPU": "A", "AMD GPU": "GPU"}),
            "A GPU AGPU gpu",
        )

    def test_input_errors(self):
        for a, b in [
            ("数轴 | 2048", "数轴 | 2049"),
            ("格子 | FP32 | 4", "格子 | FP32 | 0"),
            ("E01 | 四个字节", "E01 | 不存在"),
            ("#### 旁白", "#### 旁白稿"),
            ("B02：", "B01："),
            ("同样是 100 万个数", ""),
            ("提问 |", "<script> |"),
            ("提问 | 1,000,000", "提问 | " + "a" * 99),
        ]:
            with self.subTest(a=a), self.assertRaises(ValueError):
                read(self.md.replace(a, b, 1), TERMS)

    def test_align(self):
        sound = np.ones(24000) * 0.2
        gap = np.zeros(4800)
        x = np.r_[sound, gap, sound, gap, sound]
        cuts = align(x, ["甲", "乙", "丙"], [1, 2, 3])
        self.assertEqual(cuts, [0, 26400, 55200, len(x)])
        self.assertEqual(stamp(48000 * 61 + 48), "00:01:01,001")
        with self.assertRaises(ValueError):
            align(sound[:480], ["甲", "乙"], [])

    def test_cross_shot_invalidation(self):
        tl = read(self.md, TERMS)
        for i, b in enumerate(tl["beats"]):
            b.update(start=i * 48000, end=(i + 1) * 48000)
        tl.update(dur=8, subs=[{"at": 96000, "end": 144001, "text": "test"}])

        def keys(t):
            return [
                frame_key(t, i, {"chrome": "1", "renderer": ["a", "b"]})
                for i in range(8)
            ]

        original = keys(tl)

        def changed(t):
            return [i for i, k in enumerate(keys(t)) if k != original[i]]

        other = copy.deepcopy(tl)
        other["subs"][0]["text"] = "changed"
        self.assertEqual(changed(other), [2, 3])
        tl["beats"][2]["art"][2] = "2"
        self.assertEqual(changed(tl), [2, 3])
        tl["dur"] = 9
        self.assertEqual(changed(tl), list(range(8)))


if __name__ == "__main__":
    unittest.main()
