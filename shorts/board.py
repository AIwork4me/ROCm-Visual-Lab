"""Narrow RVL Markdown profile for illustrated shorts."""

import json
import re
import unicodedata
from pathlib import Path

import numpy as np

from timeline import parse

from .post import compose, split_post
from .speech import dictionary, spoken

SHAPES = {
    **dict.fromkeys(
        ["开箱", "导入", "标记", "声轨", "微调", "双封面", "发帖", "打包", "仓库"], 2
    ),
    "计时": 2,
    "派发": 2,
    "咖啡": 3,
    "配方": 3,
    "回放": 2,
    "调度": 2,
    "测速": 2,
    "校验": 2,
    "边界": 2,
    "步幅": 3,
    "提问": 2,
    "格子": 3,
    "实测": 4,
    "数轴": 4,
    "对比": 2,
    "总结": 3,
    "流程": 3,
}


def width(s):
    return sum(1 if unicodedata.east_asian_width(c) in "WF" else 0.57 for c in s)


def wrap(s):
    s = s.rstrip("。，；") or s
    if width(s) < 15.5:
        return s
    options = [
        i
        for i in range(1, len(s))
        if not re.match("[，。！？、；]", s[i])
        and not re.match(r"[A-Za-z0-9_.]{2}", s[i - 1 : i + 1])
        and max(width(s[:i]), width(s[i:])) <= 15.5
    ]
    if not options:
        raise ValueError("字幕过长，请分行或精简")
    i = min(
        options,
        key=lambda n: (
            abs(width(s[:n]) - width(s[n:])) - (6 if s[n - 1] in "，。！？" else 0)
        ),
    )
    return s[:i].rstrip() + "|" + s[i:].lstrip()


def outline(md):
    md, footer = split_post(md.removeprefix("\ufeff"))
    title = re.match(r"#\s+EP(\d{1,4})[：:]\s*([^\n]+)", md)
    if not title:
        raise ValueError("第 1 行请填写 # EP02：视频标题")
    for n, line in enumerate(md.splitlines()[1:], 2):
        if line.strip().startswith("#") and not re.fullmatch(
            r"(?:##\s+S\d+[：:].+|###\s+B\d+[：:].+|####\s+(?:旁白|动画|字幕|事件|观察停顿|封面|版式))",
            line.strip(),
        ):
            raise ValueError(f"第 {n} 行标题或字段不符合短片格式")
    beats = parse(md)
    for b in beats:
        f = b.pop("fields")
        line, instruction = f["动画"][0]
        art = [p.strip() for p in instruction.split("|")]
        if (
            len(f["动画"]) != 1
            or len(art) != 1 + SHAPES.get(art[0], -1)
            or not all(art)
        ):
            raise ValueError(
                f"第 {line} 行画法或参数数量有误。支持 " + "、".join(SHAPES)
            )
        if art[0] in ("计时", "测速", "校验", "边界") and not all(
            re.fullmatch(
                r"\d{1,4}(?:\.\d{1,3})?"
                if art[0] in ("计时", "测速")
                else r"\d{1,4}(?:,\d{3})?",
                x,
            )
            and float(x.replace(",", "")) > 0
            for x in art[1:]
        ):
            raise ValueError(f"第 {line} 行图表需要两个正数")
        if art[0] == "格子" and art[2] not in map(str, range(1, 9)):
            raise ValueError(f"第 {line} 行格子数应为 1–8")
        if art[0] == "步幅" and any(not re.fullmatch(r"-?\d{1,2}", v) for v in art[1:]):
            raise ValueError(f"第 {line} 行步幅示意请填三个短整数")
        if art[0] == "数轴":
            try:
                a, x, y, z = map(float, art[1:])
            except ValueError:
                raise ValueError(f"第 {line} 行数轴请填数字")
            if not a < x < y or z not in (a, y) or not np.isfinite([a, x, y, z]).all():
                raise ValueError(f"第 {line} 行请检查数轴刻度和落点")
        if max(width(b["scene"]["title"]), width(b["title"])) > 13 or any(
            width(p) > 18 for p in art[1:]
        ):
            raise ValueError(f"第 {line} 行附近标题或画面文字太长，请精简")
        if b["pause"] > 60 * 48000:
            raise ValueError(f"第 {line} 行附近停顿超过一分钟，请拆分")
        if art[0] in ("校验", "派发"):
            pair = Path(__file__).parent / "examples/verified-pair.json"
            b["pair"] = json.loads(pair.read_text("utf8"))
        if "封面" in f:
            if not f["封面"]:
                raise ValueError(f"第 {b['line']} 行分镜的封面为空，请填写六项短文案")
            n, cover = f["封面"][0]
            fields = [part.strip() for part in cover.split("|")]
            if b is not beats[0] or len(f["封面"]) != 1:
                raise ValueError(f"第 {n} 行封面只能在首镜填写一行")
            if len(fields) != 6 or not all(fields):
                raise ValueError(f"第 {n} 行封面请用竖线 | 分隔六项，每项都要填写")
            names = ["主题", "收益", "结果", "气泡上行", "气泡下行", "来源"]
            for name, text, limit in zip(names, fields, [5, 6, 6, 5, 7, 23]):
                if width(text) > limit:
                    raise ValueError(
                        f"第 {n} 行封面「{name}」过长，请缩到 {limit} 个汉字宽以内"
                    )
            b["poster"] = fields
        if "版式" in f:
            layout = f["版式"]
            if (
                not b.get("poster")
                or len(layout) != 1
                or layout[0][1] not in ("经典黄", "薄荷蓝", "珊瑚红")
            ):
                raise ValueError(
                    f"第 {b['line']} 行版式需要首镜封面，请选经典黄、薄荷蓝或珊瑚红"
                )
            b["layout"] = layout[0][1]
        b["art"] = art
        lines = b["text"].splitlines()
        try:
            b["captions"] = [wrap(x) for x in (b["captions"] if "字幕" in f else lines)]
        except ValueError as e:
            raise ValueError(f"第 {b['line']} 行 {e}")
        if len(b["captions"]) != len(lines):
            raise ValueError(f"第 {b['line']} 行起，字幕与旁白须逐行对应")
        seen = set()
        for e in b["events"]:
            act = e["action"]
            if (
                (act == "boundary" and e["char"] is not None)
                or act not in ("reveal", "result", "boundary")
                or (act == "result" and art[0] in ("提问", "实测"))
                or act in seen
            ):
                raise ValueError(f"第 {e['line']} 行请使用不重复的 reveal 或 result")
            seen.add(act)
    for b in beats:
        if b["art"][0] in ("双封面", "发帖") and not beats[0].get("poster"):
            raise ValueError(f"第 {b['line']} 行演示需要先填写首镜封面")
        if b["art"][0] in ("微调", "声轨") and not any(
            x["art"][0] == "格子" and any(e["action"] == "reveal" for e in x["events"])
            for x in beats
        ):
            raise ValueError(
                f"第 {b['line']} 行需用含 reveal 事件的格子分镜作为声轨示例"
            )
    board = {"ep": title[1], "title": title[2].strip(), "beats": beats}
    board["post"] = compose(board, footer)
    return board


def read(md, raw):
    board = outline(md)
    spoken(board["beats"], dictionary(raw))
    return board


def weight(s):
    return (
        len(re.findall(r"[\u4e00-\u9fff]", s))
        + sum(max(1, len(a) * 0.52) for a in re.findall("[a-zA-Z0-9]+", s))
        + 0.65 * len(re.findall("[，。？！、]", s))
    )


def align(x, lines, boundaries):
    """Jointly select phrase boundaries. Silence is evidence, not a transcript."""
    ticks = len(x) // 240
    rms = np.sqrt((x[: ticks * 240].reshape(-1, 240) ** 2).mean(1))
    edges = np.flatnonzero(np.diff(np.r_[0, (rms < 0.009).astype(int), 0])).reshape(
        -1, 2
    )
    edges = [(a, b) for a, b in edges if b - a >= 9 and a > 0 and b < ticks]
    # Downweight silence when predicting the speech cost of each phrase.
    cost = np.cumsum(0.21 + 0.79 * (rms > 0.012))
    cost = np.r_[0, cost]
    mass = np.array([max(1, weight(s)) for s in lines])
    expected = cost[-1] * mass / mass.sum()
    if len(lines) == 1:
        return [0, len(x)]
    score = np.full(ticks + 1, 8.0)
    for a, b in edges:
        score[(a + b) // 2] = max(0, 3.6 - (b - a) / 8)
    score[0] = score[-1] = 0
    grid = np.unique(np.r_[0, np.arange(4, ticks, 6), ticks, np.where(score < 8)[0]])
    last = np.array([0])
    loss = np.array([0.0])
    history = []
    for i, exp in enumerate(expected):
        target = expected[: i + 1].sum()
        candidates = (
            grid[np.abs(cost[grid] - target) < max(380, exp * 2)]
            if i < len(lines) - 1
            else np.array([ticks])
        )
        delta = cost[candidates, None] - cost[last]
        penalty = ((delta - exp) / max(18, exp * 0.22)) ** 2 + loss
        penalty[candidates[:, None] - last < 16] = np.inf
        best = np.argmin(penalty, axis=1)
        loss = penalty[np.arange(len(best)), best] + score[candidates] * (
            1.5 if i + 1 in boundaries else 0.57
        )
        history.append((last, best))
        last = candidates
    if not np.isfinite(loss[0]):
        raise ValueError("语句太短或录音异常，无法分段")
    path = [len(x)]
    idx = 0
    for grid, best in reversed(history):
        idx = int(best[idx])
        path.append(int(grid[idx] * 240))
    return path[::-1]
