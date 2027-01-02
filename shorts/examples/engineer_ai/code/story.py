"""一审用的策划和分镜检查。只检查表里有据可查的内容，不预测流量。"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

BRIEF = {
    "观众": "", "选题缘由": "", "想讲清的事": "", "一句话结论": "",
    "独立标题": "", "标题": "", "封面主句": "", "封面副句": "",
    "标题单独传达的内容": "", "值得留意的细节": "", "标题和封面承诺的内容": "",
    "首帧": "", "第一句": "", "开头交代的事实": "", "后文展开的内容": "", "最后一句": "",
    "本期类型": "", "贯穿全片的例子": "", "术语的日常解释": "",
    "画面演示的动作": "", "只改变的条件": "", "结论适用范围": "",
    "数字与证据": [], "提早检查的词": []
}
# 只导入旧表中的编辑记录。原有的互动设计不参与一审。
ALIASES = {
    "观众点开的理由": "选题缘由", "看完能回答的问题": "想讲清的事",
    "一句话答案": "一句话结论", "遮住封面后能读懂的事": "标题单独传达的内容",
    "哪里出人意料": "值得留意的细节", "点开后能得到什么": "标题和封面承诺的内容",
    "提前给的答案": "开头交代的事实", "留到后面的疑问": "后文展开的内容",
    "本期讲哪一种问题": "本期类型", "术语用日常话怎么说": "术语的日常解释",
    "只改一个条件再看": "只改变的条件", "结论适用到哪里": "结论适用范围",
}
AUDIENCE_PROMPT = re.compile(
    r"猜一?猜|你们?(?:觉得|认为|猜|知道吗|怎么看|有没有想过|会怎么|选哪)"
    r"|(?:大家|你们?|各位)(?:不妨|可以)?(?:先)?(?:想一?想|判断一下|猜一下|知道吗|觉得)"
    r"|评论区[，,、 ]*(?:见|聊聊|留言|告诉|说说)"
)
SHOTS = "镜号 幕 入点_分秒帧 出点_不含 画面 辅助文字 口播 剪辑 声音 素材 取景 预览 入点偏移帧".split()
SOURCES = "编号 内容 署名 使用镜号 原始链接 本地文件 使用说明 权利与限制 SHA256".split()
PHRASES = ("一个非常有意思的变化", "这就给人工智能带来了一个新的可能性", "让我们先来回顾",
           "要理解这个问题", "更值得关注的是", "这正是", "这意味着", "众所周知",
           "你敢相信", "颠覆认知", "划时代", "彻底取代", "未来已来", "赋能")


def normalize_brief(data):
    if not isinstance(data, dict):
        raise ValueError("选题.json 须为对象")
    # 两套字段同时存在时，优先保留新表的编辑决定。原始记录不回写。
    result = {k: data[k] for k in BRIEF if k in data}
    for old, new in ALIASES.items():
        if old in data and new not in result:
            result[new] = data[old]
    return result


def make_folder(folder):
    folder.mkdir(parents=True, exist_ok=False)
    templates = Path(__file__).resolve().parents[1] / "下一期模板"
    for name in ("第一眼审阅卡.md", "成片验收单.md"):
        source = templates / name
        if source.is_file():
            (folder / name).write_bytes(source.read_bytes())
    data = dict(BRIEF)
    data["数字与证据"] = [{"原话": "", "性质": "", "素材": "", "适用条件": ""}]
    (folder/"选题.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    for name, keys in [("逐镜表", SHOTS), ("素材来源", SOURCES),
                       ("揭晓", ["关键词","发声毫秒","画面毫秒","口径"])]:
        with (folder/(name+".csv")).open("x", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerow(keys)


def read_table(path, required):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f)
        missing = set(required) - set(rows.fieldnames or [])
        if missing:
            raise ValueError(f"{path.name} 缺列 {sorted(missing)}")
        result = []
        for row in rows:
            if None in row:
                raise ValueError(f"{path.name} 第 {rows.line_num} 行多列，检查英文逗号和引号")
            if any(row.values()):
                result.append({k: (v or "").strip() for k, v in row.items()})
        return result


def letters(line):
    return re.sub(r"[\s，。？！、：…“”！?,!]", "", line).casefold()


def source_ids(line):
    return [v for v in re.split(r"[,，、\s]+", line.strip()) if v]


def review(b, shots, sources):
    errors, notes = [], []
    b = normalize_brief(b)
    if any(not isinstance(b.get(k, ""), str) for k in list(BRIEF)[:-2]):
        raise ValueError("选题.json 的文字项须为字符串")
    for k in ("观众", "选题缘由", "想讲清的事", "一句话结论", "标题", "封面主句",
              "第一句", "开头交代的事实", "最后一句"):
        if not b.get(k, "").strip():
            notes.append("待填写「" + k + "」")
    for k in ("标题单独传达的内容", "值得留意的细节", "标题和封面承诺的内容"):
        if not b.get(k,"").strip():
            notes.append(f"标题与封面待补「{k}」。请用具体事实写明。")
    if b.get("标题") and letters(b["标题"])==letters(b.get("封面主句","")):
        notes.append("标题与封面主句完全相同。试试让其中一句补充人物关系、方法或关键条件。")
    if b.get("画面演示的动作","").strip() and not b.get("贯穿全片的例子","").strip():
        notes.append("补上贯穿全片的例子，让画面演示和讲解对应起来。")
    if b.get("只改变的条件","").strip() and not b.get("结论适用范围","").strip():
        notes.append("写明条件改变后的结论适用范围。")
    if not shots:
        errors.append("逐镜表还没有镜头")
    ids, seen = set(), set()
    for row in sources:
        k = row["编号"]
        if not k or k in ids:
            errors.append(f"素材编号缺失或重复「{k}」")
        ids.add(k)
        if not row.get("原始链接") and not row.get("本地文件"):
            notes.append(f"素材 {k} 补出处或本地位置")
        for key in ("署名", "使用说明", "权利与限制"):
            if not row.get(key):
                notes.append(f"素材 {k} 待补{key}")
    custom=b.get("提早检查的词", [])
    if not isinstance(custom, list) or not all(isinstance(x,str) and x.strip() for x in custom):
        raise ValueError("提早检查的词须为非空词语组成的列表，或空列表")
    script = ""
    for s in shots:
        n, line = s["镜号"], s["口播"]
        if not n or n in seen:
            errors.append(f"镜号缺失或重复「{n}」")
        seen.add(n)
        for k in ("画面", "剪辑", "素材"):
            if not s.get(k):
                notes.append(f"镜 {n} 待补{k}")
        unknown = set(source_ids(s["素材"])) - ids
        if unknown:
            errors.append(f"镜 {n} 找不到素材 {sorted(unknown)}")
        flags = [p for p in PHRASES if p in line]
        if flags:
            notes.append(f"镜 {n}「{flags[0]}」试着删掉这句铺垫，直接说观察到的变化。")
        prompt = AUDIENCE_PROMPT.search(line)
        if prompt:
            notes.append(f"镜 {n}「{prompt.group()}」改由讲解者直接描述现象，或用画面演示具体动作。")
        if any(x in line for x in custom) or re.search("只需要|只要.+就|必然|百分之百|保证|特别火|最近大火", line):
            notes.append(f"镜 {n} 复核前提或时效「{line}」")
        script += line
    if script:
        for k, match in [("第一句", str.startswith), ("最后一句", str.endswith)]:
            if b.get(k) and not match(letters(script), letters(b[k])):
                notes.append(f"逐镜口播和约定的{k}不同，请听一遍。")
    facts = b.get("数字与证据", [])
    if not isinstance(facts, list) or any(not isinstance(r, dict) for r in facts):
        raise ValueError("数字与证据须为对象列表")
    for j, item in enumerate(facts, 1):
        if not all(isinstance(item.get(k), str) and item[k].strip()
                   for k in ("原话", "性质", "素材", "适用条件")):
            notes.append(f"第 {j} 条证据缺原话、性质、素材或适用条件")
            continue
        missing = set(source_ids(item["素材"])) - ids
        if missing:
            errors.append(f"证据 {j} 找不到素材 {sorted(missing)}")
        if item["性质"] == "思想实验" and not re.search("假设|假如|如果|设想|比如|举例", item["原话"]):
            notes.append(f"第 {j} 条假设未标明前提，勿写成实测。")
    if re.search(r"\d|千倍|翻倍", script) and not facts:
        notes.append("口播中有数量，请登记关键数字及其条件。")
    if re.search(r"\d+\s*(分钟|秒)看懂", b.get("标题","")):
        notes.append("标题包含时长承诺，导出后须与实长核对。")
    return errors, notes


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("init","review"))
    p.add_argument("folder", type=Path)
    p.add_argument("--out", type=Path, help="把一审页写入一个新 Markdown 文件")
    args = p.parse_args()
    root = args.folder
    if args.action == "init":
        make_folder(root)
        print(f"已建 {root}。照本包示例填写三份文件。")
        return 0
    b = normalize_brief(json.loads((root/"选题.json").read_text(encoding="utf-8-sig")))
    shots = read_table(root/"逐镜表.csv", ["镜号","画面","口播","素材"])
    assets = read_table(root/"素材来源.csv", ["编号"])
    errors, notes = review(b, shots, assets)
    report = ["# 第一轮审阅", "", f"{len(shots)} 镜，{len(assets)} 项素材，{len(errors)} 处结构错误，{len(notes)} 项待人工复看。", ""]
    for k in list(BRIEF)[:-2]:
        if k == "本期类型":
            report += ["", "## 讲解与画面演示", ""]
        report.append(f"- **{k}**　{b.get(k) or '待定'}")
    for label, items in [("需修正", errors), ("请再听一遍", notes)]:
        report.extend(["", "## "+label, ""] + (["- "+s for s in items] or ["无自动命中。"]))
    report.extend(["", "## 数字与证据", ""])
    for row in b.get("数字与证据", []):
        report.append("- "+"　".join(str(row.get(k,"")) for k in ("性质","原话","适用条件","素材")))
    report += ["", "## 逐镜听读", ""]
    for s in shots:
        report += [f"**{s['镜号']}　{s['画面']}**　{s['口播'] or '留白'}", "", f"> {s.get('剪辑','')}　〔{s['素材']}〕", ""]
    report.append("自动检查覆盖表格、素材编号与部分措辞。请人工复核证据、声音自然度和缩略图的可读性。")
    text = "\n".join(report)+"\n"
    if args.out:
        with args.out.open("x", encoding="utf8") as f:
            f.write(text)
        print(args.out, report[2])
    else:
        print(text)
    return 2 if errors else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, csv.Error) as exc:
        sys.exit(f"无法完成一审。{exc}")
