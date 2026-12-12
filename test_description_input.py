"""Regression for legacy audition description intake; no GPU or media required.

Run: python -m unittest test_description_input
This checks the application handoff only, not model context capacity or audio quality.
"""
import unittest
from unittest.mock import patch

import app


def payload(description):
    return {"description": description, "style": "M40", "text": "GPU 技术讲解"}


class DescriptionInputTests(unittest.TestCase):
    def test_long_descriptions_pass_unchanged(self):
        prefix = "  温暖、自然的中文技术旁白。\nEnglish voice style.\n"
        suffix = "\n  "
        for length in (999, 1000, 1001, 4096, 10000):
            with self.subTest(length=length):
                description = prefix + "声" * (length - len(prefix) - len(suffix)) + suffix
                self.assertEqual(len(description), length)
                with patch.object(app.voices, "design", return_value=[{"id": "test"}]) as design, patch.object(app.voices, "auditions"):
                    app.audition(payload(description))
                    self.assertEqual(design.call_args.args[0], {"M40": description})

    def test_empty_or_non_text_description_rejected(self):
        for description in ("", " \n\t ", None, 1001, []):
            with self.subTest(description=description):
                with patch.object(app.voices, "design") as design:
                    with self.assertRaisesRegex(ValueError, "Voice Description"):
                        app.audition(payload(description))
                    design.assert_not_called()


if __name__ == "__main__":
    unittest.main()
