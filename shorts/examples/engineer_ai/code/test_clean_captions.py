"""回归用例：旧版整块贴图即使与背景很接近，也会破坏字外像素。"""
import unittest

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFont
    from clean_captions import DARK_INK, LIGHT_INK, glyph_mask, paint, paint_bgr
except ModuleNotFoundError as exc:
    if exc.name != "PIL":
        raise
    raise unittest.SkipTest("字幕测试需要 Pillow") from exc


class CleanTextTests(unittest.TestCase):
    def setUp(self):
        self.face = ImageFont.load_default()
        self.ink = glyph_mask(["365 B", "89.2%"], self.face, (132, 60), 24)

    def test_outside_glyphs_unchanged(self):
        for dark in (True, False):
            base = Image.new("RGB", (222, 94), (16, 57, 54) if dark else "white")
            for i in range(0, base.width, 7):
                ImageDraw.Draw(base).line((i, 0, i, 93), fill=(88, 187, 122))
            got = base.copy()
            paint(got, (43, 13), self.ink, dark_scene=dark)
            target = Image.new("RGB", base.size, LIGHT_INK if dark else DARK_INK)
            coverage = Image.new("L", base.size, 0)
            coverage.paste(self.ink, (43, 13))
            ideal = Image.composite(target, base, coverage)
            self.assertIsNone(ImageChops.difference(got, ideal).getbbox())
            self.assertIsNotNone(ImageChops.difference(got, base).getbbox())

    def test_bgr_matches_rgb(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("OpenCV 路径需要 NumPy")
        rgb = Image.new("RGB", (200, 96), (249, 248, 237))
        bgr = np.asarray(rgb)[:, :, ::-1].copy()
        paint(rgb, (20, 10), self.ink, dark_scene=False)
        paint_bgr(bgr, (20, 10), self.ink, dark_scene=False)
        np.testing.assert_array_equal(np.asarray(rgb), bgr[:, :, ::-1])

    def test_no_clipping(self):
        with self.assertRaises(ValueError):
            paint(Image.new("RGB", (140, 65)), (11, 10), self.ink, dark_scene=True)
        for lines in ([], [" "], ["a", "b", "c"], ["long" * 40]):
            with self.assertRaises(ValueError):
                glyph_mask(lines, self.face, (110, 40), 18)


if __name__ == "__main__":
    unittest.main()
