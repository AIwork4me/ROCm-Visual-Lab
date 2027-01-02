"""临时生成无声学意义的 PCM 计数样本，验证校时和返工。"""
import json
import tempfile
import unittest
import wave
from pathlib import Path

import voice_timeline as vt


class VoiceTimelineTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.plan = self.root / "计划.json"
        self.out = self.root / "第一遍"
        self.data = {
            "fps": 30,
            "takes": [
                self.take("甲 1.wav", 24000, {"问": 1, "答": 12001}, [
                    dict(vo="能答对几题？", trigger="问", cues=[["问", "能答对几题"]]),
                    dict(vo="七成。", trigger="答", reveal="七成", cues=[["答", "七成"]]),
                ], 200),
                self.take("乙.wav", 12008, {"新": 0, "数": 8000}, [
                    dict(vo="新结果是 75.5%。", trigger="数", reveal="75.5%",
                         cues=[["新", "新结果是"], ["数", "75.5%"]]),
                ], 500),
            ],
        }

    def take(self, name, samples, marks, shots, gap, rate=24000):
        wav = self.root / name
        with wave.open(str(wav), "wb") as f:
            f.setparams((1, 3, rate, samples, "NONE", ""))
            f.writeframes(b"\x11\x22\x33" * samples)
        return dict(wav=name, sha256=vt.read_audio(wav)[2], marks=marks,
                    shots=shots, gap_ms=gap, visible_ms=100)

    def save(self):
        self.plan.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf8")

    def build(self, out=None):
        self.save()
        out = out or self.out
        vt.run(self.plan, out)
        vt.run(self.plan, out, check=True)
        return json.loads((out / "timeline.json").read_text(encoding="utf8"))

    def test_exact_sample_boundaries_and_tail(self):
        a, b, c = self.build()
        self.assertEqual(a["start"], 0)
        self.assertEqual(a["cues"][0]["start"], 1)
        self.assertEqual((a["end"], b["start"], b["trigger"]), (16, 16, 16))
        self.assertEqual((b["end"], c["start"], c["trigger"], c["end"]), (36, 36, 46, 67))
        self.assertIn("00:00:01,533 --> 00:00:01,833\n75.5%",
                      (self.out / "旁白.srt").read_text(encoding="utf8"))
        _, count, _, pcm = vt.read_audio(self.out / "旁白.wav")
        self.assertEqual(count, c["end"] * 800)
        self.assertEqual(pcm, b"\x11\x22\x33" * 24000 + bytes(4800*3) +
                         b"\x11\x22\x33" * 12008 + bytes((12000+792)*3))

    def test_extend_reveal_without_recutting_voice(self):
        old = self.build()
        self.data["takes"][0]["extra_ms"] = 400
        new = self.build(self.root / "再剪")
        self.assertEqual(old[0], new[0])
        self.assertEqual(old[1]["trigger"], new[1]["trigger"])
        self.assertEqual(new[1]["cues"][-1]["end"] - old[1]["cues"][-1]["end"], 12)
        self.assertEqual(new[1]["end"], new[2]["start"])
        self.assertEqual(new[2]["trigger"] - old[2]["trigger"], 12)
        self.assertEqual(new[2]["end"] - old[2]["end"], 12)
        with self.assertRaises(ValueError):
            vt.run(self.plan, self.out, check=True)

    def test_fractional_frames_accumulate_samples_not_rounded_clips(self):
        row = dict(vo="好。", trigger="好", cues=[["好", "好"]])
        take = self.take("短.wav", 1601, {"好": 0}, [row], 100, rate=16000)
        self.data["takes"] = [take] * 100
        timeline = self.build()
        self.assertEqual(timeline[-1]["end"], 601)
        self.assertEqual(vt.read_audio(self.out / "旁白.wav")[1], 601*16000//30)
        self.data["takes"].append(self.take("异.wav", 900, {"好": 0}, [row], 100))
        with self.assertRaisesRegex(ValueError, "采样率"):
            self.build(self.root / "不兼容")

    def test_refuse_spoilers_text_drift_and_invalid_marks(self):
        take = self.data["takes"][1]
        row = take["shots"][0]
        for change in ({"trigger": "新"}, {"vo": "新结果是 755%。"},
                       {"cues": [["新", "新结果是 75.5%"]]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                take["shots"][0] = {**row, **change}
                self.build()
        take["shots"][0] = row
        for n in (-1, 0, 12008, 1.25):
            with self.subTest(sample=n), self.assertRaises(ValueError):
                take["marks"]["数"] = n
                self.build()
        self.assertFalse(self.out.exists())

    def test_replacement_requires_fresh_marks(self):
        self.save()
        path = self.root / "乙.wav"
        path.write_bytes(path.read_bytes()[:-1] + b"\0")
        with self.assertRaisesRegex(ValueError, "重新|重标"):
            vt.run(self.plan, self.out)
        path.write_bytes(path.read_bytes()[:-6])
        with self.assertRaisesRegex(ValueError, "截断"):
            vt.run(self.plan, self.out)

    def test_no_overwrite_and_detect_changed_exports(self):
        self.build()
        with self.assertRaises(FileExistsError):
            vt.run(self.plan, self.out)
        for name in ("旁白.wav", "旁白.srt", "timeline.json", "voice_qa.json"):
            path = self.out / name
            original = path.read_bytes()
            with self.subTest(name=name), self.assertRaises(ValueError):
                path.write_bytes(original[:-1] + b"!")
                vt.run(self.plan, self.out, check=True)
            path.write_bytes(original)


if __name__ == "__main__":
    unittest.main()
