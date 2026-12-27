"""Turn an edited SRT into a reviewable change list before regenerating a video.

SRT is a display projection, not the narration source or a render command. This
module compares an exported captions.srt with an edited copy, maps changed
cues back to a produce.build timeline.json when supplied, and reports the
caption coverage gaps that must be an explicit editorial decision.

Run:  python -m shorts.srt_revision OLD.srt EDITED.srt --timeline timeline.json
"""

import argparse
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

SCHEMA = "rocm-visual-lab.srt-revision/v1"
_TS = re.compile(r"^(\d{1,3}):([0-5]\d):([0-5]\d),(\d{3})$")


@dataclass(frozen=True)
class Cue:
    number: int
    start_ms: int
    end_ms: int
    text: str


def _ms(value):
    match = _TS.fullmatch(value.strip())
    if not match:
        raise ValueError(f"时间格式应为 HH:MM:SS,mmm：{value!r}")
    hours, minutes, seconds, millis = map(int, match.groups())
    if hours > 99:
        raise ValueError("SRT 的小时数不要超过 99")
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + millis


def parse_srt(text):
    """Parse SRT text, preserving the displayed line breaks and numbering order.

    Cue numbers are treated as labels, not identities: an editor may delete a
    block without renumbering the rest. The list order is authoritative here.
    """
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    blocks = [x for x in re.split(r"\n[ \t]*\n", text.strip()) if x.strip()]
    if not blocks:
        raise ValueError("SRT 为空")
    cues = []
    for block_number, block in enumerate(blocks, 1):
        lines = block.split("\n")
        if len(lines) < 3 or not lines[0].strip().isdigit():
            raise ValueError(f"第 {block_number} 块缺少 cue 编号、时间行或字幕文本")
        if "-->" not in lines[1]:
            raise ValueError(f"第 {block_number} 块时间行缺少 -->")
        left, right = lines[1].split("-->", 1)
        try:
            start, end = _ms(left), _ms(right)
        except ValueError as exc:
            raise ValueError(f"第 {block_number} 块：{exc}") from None
        body = "\n".join(lines[2:]).strip("\n")
        if not body.strip():
            raise ValueError(f"第 {block_number} 块没有字幕文本")
        if start >= end:
            raise ValueError(f"第 {block_number} 块结束时间不晚于开始时间")
        if cues and start < cues[-1].end_ms:
            raise ValueError(f"第 {block_number} 块与上一块时间重叠；这不是本工具可比较的连续字幕")
        cues.append(Cue(int(lines[0].strip()), start, end, body))
    return cues


def _context(timeline, cues):
    """Return (old-index to sub metadata, duration_ms) after checking baseline.

    timeline.json written by shorts.produce carries samples at 48 kHz. SRT
    milliseconds were made with round(samples / 48), so the same rounding is
    used here. A mismatch means the two files are not the same export.
    """
    if timeline is None:
        return [], None
    subs = timeline.get("subs")
    if not isinstance(subs, list) or len(subs) != len(cues):
        raise ValueError("timeline.json 的 subs 数量与旧 SRT 不一致；请用原始导出的 SRT 作基准")
    out = []
    for i, (cue, sub) in enumerate(zip(cues, subs)):
        try:
            expected = (
                round(int(sub["at"]) / 48),
                round(int(sub["end"]) / 48),
                sub.get("text", "").replace("|", "\n").strip("\n"),
            )
        except (KeyError, TypeError, ValueError):
            raise ValueError(f"timeline.json 的 subs[{i}] 缺少可比较的时间或文字") from None
        if (cue.start_ms, cue.end_ms, cue.text.strip("\n")) != expected:
            raise ValueError(f"旧 SRT 与 timeline.json 第 {i + 1} 条不一致；先找回同一次导出的 timeline")
        out.append({"subId": sub.get("id"), "beat": sub.get("beat")})
    duration = timeline.get("dur")
    duration_ms = round(float(duration) * 1000) if duration is not None else None
    return out, duration_ms


def _diff_costs(a, b):
    text_same = a.text == b.text
    time_same = a.start_ms == b.start_ms and a.end_ms == b.end_ms
    if text_same and time_same:
        return 0.0
    if text_same or time_same:
        return 1.0
    return 1.9  # cheaper than delete + insert, which costs 2


def align(old, new):
    """Minimal edit alignment of old-to-new cues using timing/text similarity."""
    n, m = len(old), len(new)
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0] = float(i)
    for j in range(1, m + 1):
        dp[0][j] = float(j)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            dp[i][j] = min(
                dp[i - 1][j - 1] + _diff_costs(old[i - 1], new[j - 1]),
                dp[i - 1][j] + 1.0,
                dp[i][j - 1] + 1.0,
            )
    result = []
    i, j = n, m
    while i or j:
        if i and j:
            sub = dp[i - 1][j - 1] + _diff_costs(old[i - 1], new[j - 1])
            if abs(dp[i][j] - sub) < 1e-9:
                a, b = old[i - 1], new[j - 1]
                if a.text == b.text and a.start_ms == b.start_ms and a.end_ms == b.end_ms:
                    action = "same"
                elif a.text == b.text:
                    action = "timing"
                elif a.start_ms == b.start_ms and a.end_ms == b.end_ms:
                    action = "text"
                else:
                    action = "text_and_timing"
                result.append((action, i - 1, j - 1))
                i, j = i - 1, j - 1
                continue
        if i and (not j or abs(dp[i][j] - (dp[i - 1][j] + 1.0)) < 1e-9):
            result.append(("delete", i - 1, None))
            i -= 1
        else:
            result.append(("insert", None, j - 1))
            j -= 1
    result.reverse()
    return result


def _time_fields(cue):
    return {"startMs": cue.start_ms, "endMs": cue.end_ms}


def _change(action, a, b, old_idx, new_idx, meta):
    row = {"action": action}
    if a is not None:
        row.update(oldNumber=a.number, oldText=a.text, oldTime=_time_fields(a))
    if b is not None:
        row.update(newNumber=b.number, newText=b.text, newTime=_time_fields(b))
    if old_idx is not None and old_idx < len(meta):
        row.update(meta[old_idx])
    return row


def coverage(cues, duration_ms=None):
    gaps = []
    cursor = 0
    for cue in cues:
        if cue.start_ms > cursor:
            gaps.append({"startMs": cursor, "endMs": cue.start_ms})
        cursor = max(cursor, cue.end_ms)
    if duration_ms is not None and cursor < duration_ms:
        gaps.append({"startMs": cursor, "endMs": duration_ms})
    return {
        "durationMs": duration_ms,
        "captionEndMs": cues[-1].end_ms if cues else 0,
        "gaps": gaps,
        "gapMs": sum(x["endMs"] - x["startMs"] for x in gaps),
    }


def analyze(old_text, new_text, timeline=None, duration_s=None, old_name="before.srt", new_name="after.srt"):
    """Build the complete, JSON-serialisable review record for two SRT texts."""
    old_cues, new_cues = parse_srt(old_text), parse_srt(new_text)
    meta, timeline_duration = _context(timeline, old_cues)
    duration_ms = timeline_duration
    if duration_s is not None:
        given = round(float(duration_s) * 1000)
        if duration_ms is not None and given != duration_ms:
            raise ValueError("--duration 与 timeline.json 的 dur 不一致")
        duration_ms = given
    if duration_ms is not None and duration_ms <= 0:
        raise ValueError("时长必须大于 0")
    if duration_ms is not None and any(c.end_ms > duration_ms for c in new_cues):
        raise ValueError("修改后的字幕超出视频时长")
    linked = align(old_cues, new_cues)
    summary = {"unchanged": sum(1 for x in linked if x[0] == "same"), "text": 0, "timing": 0, "text_and_timing": 0, "deleted": sum(1 for x in linked if x[0] == "delete"), "inserted": sum(1 for x in linked if x[0] == "insert")}
    for action in ("text", "timing", "text_and_timing"):
        summary[action] = sum(1 for x in linked if x[0] == action)
    changes = [
        _change(action, old_cues[i] if i is not None else None, new_cues[j] if j is not None else None, i, j, meta)
        for action, i, j in linked
        if action != "same"
    ]
    cov = coverage(new_cues, duration_ms)
    warnings = []
    if duration_ms is None:
        warnings.append("未给 --duration 或 timeline.json：尚未核对最后一条字幕之后是否还有空洞。")
    for gap in cov["gaps"]:
        a, b = gap["startMs"], gap["endMs"]
        where = "片头" if a == 0 else ("片尾" if duration_ms is not None and b == duration_ms else "中段")
        warnings.append(f"{where} {a / 1000:.3f}–{b / 1000:.3f} s 无字幕（{ (b - a) / 1000:.3f} s）。若有意留白，请把它写成明确的设计决定。")
    if summary["text"] or summary["text_and_timing"]:
        warnings.append("字句变化不是声音/画面的自动变化；请回写稿件来源，并确认是只改显示字幕还是也要重录旁白。")
    if summary["deleted"] or summary["inserted"]:
        warnings.append("删/增一行可能留下同句的大字、图解或空白时段；请按 timeline 的 beat 标出受影响场景。")
    if summary["timing"] or summary["text_and_timing"]:
        warnings.append("时间变化请重跑字幕不重叠、不越界检查；调整显示偏移不等于剪动真实旁白。")
    return {
        "schema": SCHEMA,
        "old": {"name": old_name, "sha256": hashlib.sha256(old_text.encode("utf8")).hexdigest(), "bytes": len(old_text.encode("utf8")), "cues": len(old_cues)},
        "new": {"name": new_name, "sha256": hashlib.sha256(new_text.encode("utf8")).hexdigest(), "bytes": len(new_text.encode("utf8")), "cues": len(new_cues)},
        "summary": summary,
        "changes": changes,
        "affectedBeatIds": sorted({x["beat"] for x in changes if x.get("beat") is not None}),
        "coverage": cov,
        "warnings": warnings,
    }


def _short_time(t):
    return f"{t['startMs'] / 1000:.3f}–{t['endMs'] / 1000:.3f}s"


def format_report(report):
    s = report["summary"]
    rows = [
        f"字幕修订单：{report['old']['cues']} → {report['new']['cues']} 条",
        f"  无变化 {s['unchanged']}；改字 {s['text']}；改时 {s['timing']}；字+时 {s['text_and_timing']}；删除 {s['deleted']}；新增 {s['inserted']}",
    ]
    label = {"text": "改字", "timing": "改时", "text_and_timing": "改字+改时", "delete": "删除", "insert": "新增"}
    for x in report["changes"]:
        where = " / ".join(y for y in (x.get("beat"), x.get("subId")) if y)
        where = f" [{where}]" if where else ""
        if x["action"] == "delete":
            rows.append(f"  [{label[x['action']]}] cue {x['oldNumber']} {_short_time(x['oldTime'])}{where}")
            rows.append(f"    {x['oldText'].replace(chr(10), ' / ')}")
        elif x["action"] == "insert":
            rows.append(f"  [{label[x['action']]}] 新 cue {x['newNumber']} {_short_time(x['newTime'])}{where}")
            rows.append(f"    {x['newText'].replace(chr(10), ' / ')}")
        else:
            rows.append(f"  [{label[x['action']]}] cue {x['oldNumber']} {_short_time(x['oldTime'])} → {_short_time(x['newTime'])}{where}")
            if "oldText" in x and "newText" in x and x["oldText"] != x["newText"]:
                rows.append(f"    {x['oldText'].replace(chr(10), ' / ')} → {x['newText'].replace(chr(10), ' / ')}")
    if report["affectedBeatIds"]:
        rows.append("  受影响 beat：" + "、".join(report["affectedBeatIds"]))
    c = report["coverage"]
    if c["durationMs"] is None:
        rows.append("  覆盖：没有给时长，未检查片尾。")
    elif c["gapMs"] == 0:
        rows.append(f"  覆盖：0–{c['durationMs'] / 1000:.3f} s 无已知空档。")
    else:
        rows.append(f"  覆盖：有 {c['gapMs'] / 1000:.3f} s 无字幕：")
        for g in c["gaps"]:
            rows.append(f"    - {_short_time(g)}")
    for w in report["warnings"]:
        rows.append("  注意：" + w)
    return "\n".join(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description="对比原始 captions.srt 与改稿，输出改字/改时/删/增和字幕覆盖缺口；不自动改片。")
    parser.add_argument("before", type=Path, help="原始 captions.srt")
    parser.add_argument("after", type=Path, help="编辑后的 SRT")
    parser.add_argument("--timeline", type=Path, help="同一次导出的 timeline.json（可选，用于标出 beat/subId 并核对基准）")
    parser.add_argument("--duration", type=float, help="视频总长（秒）。没有 timeline.dur 时用它检查片尾空档")
    parser.add_argument("--json", dest="report", type=Path, help="把完整修订记录写成 JSON")
    args = parser.parse_args(argv)
    try:
        before = args.before.read_text("utf-8-sig")
        after = args.after.read_text("utf-8-sig")
        timeline = json.loads(args.timeline.read_text("utf-8-sig")) if args.timeline else None
        plan = analyze(before, after, timeline, args.duration, args.before.name, args.after.name)
        print(format_report(plan))
        if args.report:
            args.report.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", "utf8")
            print(f"修订记录：{args.report}")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
