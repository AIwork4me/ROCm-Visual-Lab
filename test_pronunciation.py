import json
import unittest

from pronunciation import Pronunciation


def dictionary(**changes):
    data = {
        "version": "1.8.0",
        "strategy": "minimal_correction",
        "validated_voice": "example",
        "preserve_subtitle_original": True,
        "replacements": {"Chip": "chip", "Lab": "lab"},
        "verified_passthrough": ["Chip Lab"],
        "verified_prosody_rules": {"Lab GPU": "lab，GPU"},
        "verified_alternatives": {"Chip": ["other"]},
        "rejected_alternatives": {"GPU": ["wrong"]},
        "untested_alternatives": {"CPU": ["unused"]},
    }
    return json.dumps(data | changes).encode()


class PronunciationTests(unittest.TestCase):
    def test_single_pass(self):
        output = Pronunciation(b'{"X":"Y", "Y":"Z"}').normalize("X Y")
        self.assertEqual(output["spoken_text"], "Y Z")
        self.assertEqual(output["replacements"], [[0, "X", "Y"], [2, "Y", "Z"]])

    def test_phrase_priority_case_boundaries_and_idempotence(self):
        normalizer = Pronunciation(dictionary())
        original = "在Chip Lab和Lab GPU、Chip和Chip里 CHIP xChip Chip_ Lab2 GPU CPU"
        result = normalizer.normalize(original)
        self.assertEqual(result["display_text"], original)
        self.assertEqual(
            result["spoken_text"],
            "在Chip Lab和lab，GPU、chip和chip里 CHIP xChip Chip_ Lab2 GPU CPU",
        )
        self.assertEqual(len(result["replacements"]), 3)
        again = normalizer.normalize(result["spoken_text"])
        self.assertEqual(again["replacements"], [])
        self.assertEqual(again["spoken_text"], result["spoken_text"])

    def test_bad_input(self):
        for raw in (
            b'{"x":"y","x":"z"}',
            b'{" ":"bad"}',
            b'{"x":" "}',
            b'{"version":"1.8.0","replacements":"error"}',
            b"[]",
            b"\xff",
            b"{",
            dictionary(verified_passthrough=["Lab"]),
            dictionary(verified_prosody_rules={"Lab": "alt"}),
            dictionary(replacements={"x": 1}),
            dictionary(replacements=[]),
            dictionary(extra=True),
            dictionary(untested_alternatives={"X": "bad"}),
            dictionary(preserve_subtitle_original=False),
        ):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                Pronunciation(raw)
