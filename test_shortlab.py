"""Fast regressions. Native media checks are separate, see shorts/guide.md."""

import copy
import tempfile
import unittest
from pathlib import Path

import numpy as np

from shorts.board import align, outline, read
from shorts.export import frame_key, same_movie
from shorts.post import plain
from shorts.produce import illustrate, stamp
from shorts.speech import dictionary, spoken
from voice import save, sha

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

    def test_self_tour(self):
        md = (EXAMPLES / "visual-lab.md").read_text("utf8")
        board = read(md, TERMS)
        beats = board["beats"]
        self.assertEqual(len(beats), 10)
        self.assertEqual(sum(len(b["events"]) for b in beats), 20)
        self.assertEqual(board["post"]["title"], "1份稿，搞定有声视频、封面和文案")
        self.assertIn(
            "https://github.com/AIwork4me/ROCm-Visual-Lab", board["post"]["body"]
        )
        self.assertTrue(
            outline(md.replace("1份稿", "一份稿"))["post"]["title"].startswith("一份稿")
        )
        with self.assertRaisesRegex(ValueError, "第 12 行封面「结果」过长"):
            outline(md.replace("1份稿", "这里确实写太长了"))
        with self.assertRaisesRegex(ValueError, "第 .* 行.*格子"):
            outline(md.replace("格子 | FP32 | 4 | 32 比特", "计时 | 4 | 1"))
        with self.assertRaisesRegex(ValueError, "第 .* 行.*首镜封面"):
            outline(
                md.split("#### 封面")[0] + "#### 动画" + md.split("#### 动画", 1)[1]
            )

        board.update(dur=10, subs=[])
        for i, b in enumerate(beats):
            b.update(start=i * 48000, end=(i + 1) * 48000)
        wave = list(range(300))
        cue = beats[2]["events"][0]
        cue["at"] = 120000
        preview = {"chrome": "1", "renderer": ["a"]}

        def keys():
            illustrate(board, wave)
            return [frame_key(board, i, preview) for i in range(10)]

        before = keys()
        self.assertEqual(beats[4]["illustration"]["peaks"], wave[60:90])
        self.assertEqual(beats[5]["illustration"]["marker"], 0.5)
        self.assertEqual(beats[6]["illustration"]["poster"], beats[0]["poster"])
        self.assertEqual(beats[7]["illustration"]["repo"], "AIwork4me/ROCm-Visual-Lab")
        cue["at"] += 4800
        moved = keys()
        self.assertEqual([i for i in range(10) if moved[i] != before[i]], [2, 4, 5])
        self.assertAlmostEqual(beats[5]["illustration"]["marker"], 0.6)
        board["post"]["title"] += "！"
        renamed = keys()
        self.assertEqual([i for i in range(10) if renamed[i] != moved[i]], [7])

    def test_publication_matches_script(self):
        md = (EXAMPLES / "hip-graph.md").read_text("utf8")
        draft = outline(md)
        post = draft["post"]
        self.assertEqual(post["title"], "AI配音无损提速2.95倍，怎么做到的？")
        self.assertFalse(post["notes"])
        for text in (
            "29.671",
            "9.894",
            "2.95倍",
            "60/60",
            "超长稿",
            "#AI配音",
            "https://github.com/AIwork4me/Qwen3-TTS-ROCm",
        ):
            self.assertIn(text, post["body"])
        self.assertEqual(plain(post), post["title"] + "\n\n" + post["body"] + "\n")
        base = read(md.split("## 发布文案")[0], TERMS)
        self.assertEqual(read(md, TERMS)["beats"], base["beats"])
        updated = md.replace("29.671 |", "30.81 |").replace("AI配音 |", "新主题 |")
        other = outline(updated)["post"]
        self.assertIn("30.81", other["body"])
        self.assertNotIn("29.671", other["body"])
        self.assertTrue(other["title"].startswith("新主题"))

    def test_post_validation(self):
        md = (EXAMPLES / "hip-graph.md").read_text("utf8")
        for before, after in [
            ("| 2.95x |", "| 9.99x |"),
            ("{条件}", "{错别字}"),
            ("AIwork4me/Qwen3-TTS-ROCm", "http://untrusted"),
            ("标题 |", "标题 | a\n标题 |"),
            ("话题 |", "话题 | #\n话题 |"),
            ("正文 |", "原文 |"),
            ("## 发布文案", "## 发布文案\n## 发布文案"),
        ]:
            with (
                self.subTest(after=after),
                self.assertRaisesRegex(ValueError, "第 .* 行"),
            ):
                outline(md.replace(before, after, 1))
        edited = outline(md.replace("{结果}，怎么做到的", "7倍，怎么做到的"))
        self.assertTrue(edited["post"]["notes"])

    def test_other_topics(self):
        legacy = read(self.md, TERMS)
        self.assertEqual(legacy["post"]["title"], legacy["title"])
        self.assertIn("精度", legacy["post"]["body"])
        new = outline((EXAMPLES / "template.md").read_text("utf8"))
        self.assertIn("12 B", new["post"]["title"])
        self.assertIn("expand", new["post"]["body"])
        for board in (legacy, new):
            self.assertNotIn("Qwen3", plain(board["post"]))
            self.assertNotIn("github.com", plain(board["post"]))
        long = "保留" * 2400
        draft = outline(
            self.md + "\n## 发布文案\n正文 | " + long + "\n话题 | #显存 显存"
        )
        self.assertEqual(draft["post"]["body"], long + "\n\n#显存")

    def test_movie_reuse_requires_same_render_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            old = root / "20261215-140155-ba4cba71"
            old.mkdir()
            folder = root / "next"
            board = read(self.md, TERMS)
            for i, b in enumerate(board["beats"]):
                b.update(start=i * 48000, end=(i + 1) * 48000)
            board.update(dur=8, subs=[], audio="unchanged", parent=old.name)
            save(old / "timeline.json", board)
            proof = {
                "chrome": "1",
                "renderer": ["r"],
                "timeline": sha(old / "timeline.json"),
            }
            save(old / "preview.json", proof)
            movie = old / "video.mp4"
            movie.write_bytes(b"cache-key-test")
            save(old / "qa.json", {"sha256": sha(movie), "decode": "PASS"})
            board["post"]["title"] = "新标题"
            self.assertEqual(same_movie(folder, board, proof), movie)
            self.assertIsNone(same_movie(folder, dict(board, audio="changed"), proof))
            self.assertIsNone(
                same_movie(folder, board, dict(proof, renderer=["other"]))
            )
            different = copy.deepcopy(board)
            different["beats"][0]["poster"] = ["另一张封面"]
            self.assertIsNone(same_movie(folder, different, proof))
            movie.write_bytes(b"changed")
            self.assertIsNone(same_movie(folder, board, proof))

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
