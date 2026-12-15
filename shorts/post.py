"""Local publication drafts. Only the storyboard supplies claims and destinations."""

import math
import re


def split_post(md):
    """Keep the optional footer out of speech, event coordinates and frame keys."""
    lines = md.splitlines(keepends=True)
    fields = {}
    start = None
    for i, line in enumerate(lines):
        if re.fullmatch(r"##\s+发布文案", line.strip()):
            if start is not None:
                raise ValueError(f"第 {i + 1} 行重复的发布文案")
            start = i
        elif start is not None and line.strip():
            key, sep, value = (part.strip() for part in line.partition("|"))
            if not sep or not value or key not in ("标题", "正文", "话题", "仓库"):
                raise ValueError(
                    f"第 {i + 1} 行请写 标题、正文、仓库 或 话题 | 内容，发布文案放在稿末"
                )
            if key != "正文" and key in fields:
                raise ValueError(f"第 {i + 1} 行重复的{key}")
            fields.setdefault(key, []).append((i + 1, value))
    if start is not None and not fields:
        raise ValueError(f"第 {start + 1} 行发布文案为空")
    return "".join(lines[:start]), fields


def compose(board, fields):
    beats = board["beats"]
    poster = beats[0].get("poster")
    refs = {"片名": board["title"]}
    notes = []
    if poster:
        subject, benefit, number, lead, question, scope = poster
        result = re.sub(r"^(\d+(?:\.\d+)?)\s*[xX×]$", r"\1倍", number)
        refs.update(
            主题=subject, 收益=benefit, 结果=result, 提问=lead + question, 条件=scope
        )

    for b in beats:
        kind, *args = b["art"]
        if kind == "计时":
            refs.setdefault("原耗时", args[0])
            refs.setdefault("新耗时", args[1])
        if kind == "校验":
            refs.setdefault("一致", args[0])
            refs.setdefault("总数", args[1])
        if kind == "测速" and poster:
            speed = math.sqrt(float(args[0]) * float(args[1]))
            if re.fullmatch(r"\d+(\.\d+)?倍", result) and float(result[:-1]) != float(
                f"{speed:.2f}"
            ):
                raise ValueError(
                    f"第 {b['line']} 行的测速结果为 {speed:.2f}×，请核对首镜封面 {number}"
                )

    def expand(item):
        n, text = item

        def replace(match):
            key = match[1]
            if key not in refs:
                raise ValueError(f"第 {n} 行无法引用 {{{key}}}，请检查封面或动画参数")
            return refs[key]

        return re.sub(r"\{([^{}]+)\}", replace, text)

    title = expand(fields["标题"][0]) if "标题" in fields else board["title"]
    paragraphs = list(map(expand, fields.get("正文", [])))
    if not paragraphs:
        # Never publish spoken replacements, internal notes or example links by default.
        paragraphs = list(
            dict.fromkeys(b["text"].replace("\n", "") for b in (beats[0], beats[-1]))
        )
    if "仓库" in fields:
        n, repo = fields["仓库"][0]
        if not re.fullmatch(r"[\w-]+/[A-Za-z0-9_.-]+", repo, re.ASCII) or repo.split(
            "/"
        )[1] in (".", ".."):
            raise ValueError(f"第 {n} 行仓库请写 GitHub 用户名/仓库名")
        paragraphs.append(
            f"想自己跑一遍？到 GitHub 获取完整代码 👇\nhttps://github.com/{repo}"
        )
    if "话题" in fields:
        n, tags = fields["话题"][0]
        tags = list(dict.fromkeys(t.removeprefix("#") for t in tags.split()))
        if not all(t and "#" not in t for t in tags):
            raise ValueError(f"第 {n} 行话题请用空格分开")
        paragraphs.append(" ".join("#" + t for t in tags))
    body = "\n\n".join(paragraphs)
    if poster and not any(v in title for v in (number, result)):
        notes.append("标题没有直接引用封面结果，建议核对两者的说法。")
    if poster and re.fullmatch(r"\d+(\.\d+)?倍", result):
        for label, text in [("标题", title), ("正文", body)]:
            multiples = re.findall(
                r"(\d+(?:\.\d+)?)\s*(?:[xX](?![a-zA-Z])|[×倍])", text
            )
            if multiples and float(result[:-1]) not in map(float, multiples):
                notes.append(f"{label}中的倍数与封面不同，请核对统计口径。")
    return {"title": title, "body": body, "notes": notes}


def plain(post):
    return post["title"] + "\n\n" + post["body"] + "\n"
