"""Local, editable suggestions. All spoken words and graphic labels come from the author."""

import re

from .board import outline, width, wrap


def lines(text):
    """Prefer sentence boundaries. Reject a word that would need cutting."""
    out = []
    for raw in text.splitlines():
        raw = raw.strip()
        if raw.startswith("#") or "|" in raw:
            raise ValueError("这里只填旁白，请去掉 Markdown 标题和竖线。")
        while raw:
            try:
                wrap(raw)
                out.append(raw)
                break
            except ValueError:
                choices = [
                    i
                    for i in range(1, len(raw))
                    if width(raw[:i]) <= 15
                    and not re.match(r"[A-Za-z0-9_.-]{2}", raw[i - 1 : i + 1])
                ]
                if not choices:
                    raise ValueError(
                        "连续英文或数字过长，请将术语单独分行或精简。"
                    ) from None
                end = max(choices, key=lambda i: (raw[i - 1] in "，。？！、；,.!? ", i))
                out.append(raw[:end].strip())
                raw = raw[end:].strip()
    return out


def keywords(text):
    chunks = re.split(r"[\n。！？、，；：,!?;:]+|(?<!\d)\.|\.(?!\d)", text)
    parts = []
    for part in chunks:
        part = part.strip()
        if not part:
            continue
        if width(part) <= 10 and part not in parts:
            parts.append(part)
            continue
        words = re.findall(
            r"[A-Za-z][\w.+-]*|\d+(?:[.]\d+)?(?:%|×)?|[\u4e00-\u9fff]", part, re.ASCII
        )
        label = ""
        for word in words:
            if width(label + word) > 10:
                break
            label += word
        if label and label in text and label not in parts:
            parts.append(label)
    return parts


def suggest(text, title, script, new):
    if not text.strip():
        raise ValueError("请先写下你想讲的话。")
    paragraphs = [
        p for p in re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip()) if p.strip()
    ]
    ep = re.match(r"\ufeff?#\s+EP(\d{1,4})", script)
    number = (
        1
        if new
        else max([0] + [int(x) for x in re.findall(r"(?m)^##\s+S(\d+)", script)]) + 1
    )
    title = title.strip()
    if new and (not title or "|" in title or "\n" in title or width(title) > 18):
        raise ValueError("请写一个短片名，控制在 18 个汉字宽以内。")
    blocks = []
    hints = []
    for i, paragraph in enumerate(paragraphs, number):
        voice = "\n".join(lines(paragraph))
        parts = keywords(voice)
        if not parts:
            raise ValueError(
                f"第 {i - number + 1} 段没有适合的短语，请补充中文或短关键词。"
            )
        size = re.search(
            r"\b(FP16|BF16|FP32|FP64|INT8|INT16|INT32|INT64)\b[^。！？\n]{0,14}?(?<!\d)([1248])\s*个?字节",
            voice,
            re.ASCII,
        )
        if size and int(re.search(r"\d+", size[1])[0]) == int(size[2]) * 8:
            kind = "格子"
            labels = [size[1], size[2], f"{int(size[2]) * 8} 比特"]
            cues = [voice[size.start(2) : size.end()]]
        elif len(parts) >= 3:
            kind = "流程" if re.search("先|再|接着|然后|最后", voice) else "总结"
            labels = [parts[0], parts[len(parts) // 2], parts[-1]]
            cues = labels[1:]
        elif len(parts) == 2:
            kind = "对比"
            labels = parts
            cues = parts.copy()
        else:
            kind = "提问"
            labels = [parts[0] if width(parts[0]) <= 6 else "为什么？", "你怎么看？"]
            cues = [parts[0]]
        # An anchor at sample zero would erase a new episode's opening cover.
        if new and i == 1 and voice.startswith(cues[0]):
            cues = cues[1:]
            actions = ["result"]
        else:
            actions = ["reveal", "result"]
        events = []
        for j, (word, action) in enumerate(zip(cues, actions), 1):
            events.append(f"- E{j:02} | {word} | {action} | synchronize")
        block = [
            f"## S{i:02}：{parts[0]}",
            f"### B01：{parts[-1] if len(parts) > 1 else '想一想'}",
            "#### 旁白",
            voice,
        ]
        if new and i == 1:
            subject = parts[0] if width(parts[0]) <= 5 else "一起看"
            result = (
                parts[-1]
                if width(parts[-1]) <= 6 and parts[-1] != subject
                else f"{len(paragraphs)}镜"
            )
            lead, benefit = "看看", "怎么理解？"
            question = "关键一步"
            if kind == "格子":
                subject, benefit, result = labels[0], "占多大？", labels[1] + " 字节"
                lead, question = "换成比特", "是多少？"
            elif kind == "流程" and len(parts) == 3:
                subject, benefit, result = "这件事", "怎么做？", "3步"
                if width(parts[0]) <= 5 and width(parts[-1]) <= 7:
                    lead, question = parts[0], parts[-1]
            block += [
                "#### 封面",
                f"{subject} | {benefit} | {result} | {lead} | {question} | {title}",
            ]
        block += ["#### 动画", " | ".join([kind, *labels])]
        if events:
            block += ["#### 事件", *events]
        block += ["#### 观察停顿", "0.2 秒"]
        blocks.append("\n".join(block))
        hints.append(f"S{i:02} · {kind} · " + (" / ".join(cues) or "按镜头节奏"))
    result = "\n\n".join(blocks)
    if new:
        num = (int(ep[1]) % 9999 + 1) if ep else 1
        result = (
            f"# EP{num:02}：{title}\n\n"
            + result
            + "\n\n## 发布文案\n标题 | {结果}，{片名}\n正文 | "
            + blocks[0]
            .split("#### 旁白\n", 1)[1]
            .split("\n####", 1)[0]
            .replace("\n", "")
        )
        outline(result)
    else:
        outline("# EP01：追加\n\n" + result)
    return {"md": result, "hints": hints}
