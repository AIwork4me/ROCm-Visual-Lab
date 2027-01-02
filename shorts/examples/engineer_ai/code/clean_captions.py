"""无阴影字幕。只在字形覆盖的像素上合成，保留原画的细线和纹理。

Pillow 的 RGB 帧可直接使用 paint。OpenCV 的 BGR 数组见 paint_bgr。
"""
from PIL import Image, ImageDraw

LIGHT_INK = (253, 253, 250)
DARK_INK = (18, 39, 37)


def glyph_mask(lines, face, size, leading):
    """在局部坐标中按实际字形的边界居中。超出可用区时交还剪辑者断句。"""
    w, h = size
    if isinstance(lines, str):
        lines = lines.splitlines()
    if not lines or any(not line.strip() for line in lines):
        raise ValueError("字幕不能为空")
    if leading <= 0 or leading * len(lines) > h:
        raise ValueError("行高超出可用区")
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    top = (h - len(lines) * leading) // 2
    for i, line in enumerate(lines):
        left, upper, right, lower = draw.textbbox((0, 0), line, font=face)
        if right - left > w or lower - upper > leading:
            raise ValueError("字幕超出可用区，请先调整断句或字号")
        x = (w - left - right) // 2
        y = top + i * leading + (leading - upper - lower) // 2
        draw.text((x, y), line, font=face, fill=255)
    return mask


def paint(frame, xy, mask, *, dark_scene):
    """原位合成到 RGB 帧。禁止描边、投影和整块底色。"""
    x, y = xy
    if frame.mode != 'RGB' or mask.mode != 'L':
        raise ValueError("需要 RGB 帧和灰度字形蒙版")
    if x < 0 or y < 0 or x + mask.width > frame.width or y + mask.height > frame.height:
        raise ValueError("字幕越界")
    frame.paste(LIGHT_INK if dark_scene else DARK_INK, (x, y, x + mask.width, y + mask.height), mask)


def paint_bgr(frame, xy, mask, *, dark_scene):
    """原位合成到 OpenCV 帧。复制一个小区域，字形外的像素保持逐字节一致。"""
    import numpy as np
    x, y = xy
    if frame.dtype != np.uint8 or frame.ndim != 3 or frame.shape[2] != 3:
        raise ValueError("需要 8 位 BGR 帧")
    if x < 0 or y < 0 or x + mask.width > frame.shape[1] or y + mask.height > frame.shape[0]:
        raise ValueError("字幕越界")
    region = frame[y:y + mask.height, x:x + mask.width]
    tile = Image.fromarray(region[:, :, ::-1])
    paint(tile, (0, 0), mask, dark_scene=dark_scene)
    region[:] = np.asarray(tile)[:, :, ::-1]
