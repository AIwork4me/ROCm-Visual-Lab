"""只读核验已有竖屏 MP4。退出码 0 为所选检查无异常，2 为硬错误，3 为画质待复核。"""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

MIN_VMAF = 95.0
STRIDE = 3


def mime_bytes(n):
    """每行最多 76 个 Base64 字符和 CRLF，不含邮件正文、附件头和分隔符。"""
    chars = 4 * ((n + 2) // 3)
    return chars + 2 * ((chars + 75) // 76)


def faststart(stream, size):
    """只读 MP4 顶层 box 头，兼容 64 位长度。"""
    offset = 0
    moov = mdat = None
    while offset < size:
        stream.seek(offset)
        header = stream.read(8)
        if len(header) != 8:
            raise ValueError("MP4 顶层 box 头不完整")
        length = int.from_bytes(header[:4], "big")
        if length == 1:
            length = int.from_bytes(stream.read(8), "big")
        elif length == 0:
            length = size - offset
        if length < stream.tell() - offset or offset + length > size:
            raise ValueError(f"MP4 box 长度异常，偏移 {offset}")
        if header[4:] == b"moov" and moov is None:
            moov = offset
        if header[4:] == b"mdat" and mdat is None:
            mdat = offset
        offset += length
    if moov is None or mdat is None:
        raise ValueError("MP4 缺少 moov 或 mdat")
    return moov < mdat


def run(tool, *args):
    # 不经过 shell。避免从调用环境继承 FFREPORT 并意外写日志。
    env = os.environ.copy()
    env.pop("FFREPORT", None)
    exe = env.get(tool.upper()) or tool
    try:
        proc = subprocess.run([exe, *args], stdin=subprocess.DEVNULL, capture_output=True,
                              encoding="utf-8", errors="replace", env=env, check=False)
    except OSError as exc:
        raise ValueError(f"无法启动 {tool}，请检查 PATH 或 {tool.upper()} 环境变量。{exc}") from exc
    if proc.returncode or (tool == "ffprobe" and proc.stderr.strip()):
        raise ValueError(f"{tool} 执行失败。{proc.stderr.strip()[-800:]}")
    return proc


def probe(path, *options):
    result = run("ffprobe", "-v", "error", "-of", "json", "-show_data_hash", "sha256",
                 *options, "-protocol_whitelist", "file", "-f", "mov", "-i", str(path))
    return json.loads(result.stdout)


def aac_hashes(packets, time_base):
    """分别核对包长度与包内容、时基与音频包时间戳及跳样信息。"""
    if not packets:
        raise ValueError("AAC 中没有音频包")
    content = hashlib.sha256()
    timing = hashlib.sha256(str(Fraction(time_base)).encode("ascii"))
    total = 0
    for p in packets:
        tag = p.get("data_hash", "")
        size = int(p["size"])
        if not re.fullmatch(r"SHA256:[a-fA-F0-9]{64}", tag) or size <= 0:
            raise ValueError("未能取得完整 AAC 包哈希")
        content.update(size.to_bytes(8, "big") + bytes.fromhex(tag[7:]))
        stamps = [int(p[k]) for k in ("pts", "dts", "duration")]
        stamps.append(p.get("side_data_list", []))
        timing.update(json.dumps(stamps, sort_keys=True, separators=(",", ":")).encode("ascii"))
        total += size
    return dict(audio_packets=len(packets), audio_bytes=total,
                audio_packets_sha256=content.hexdigest(), audio_timing_sha256=timing.hexdigest())


def inspect_file(path, limit):
    path = Path(path).resolve(strict=True)
    if not path.is_file():
        raise ValueError("输入必须是本地文件")
    size = path.stat().st_size
    with path.open("rb") as stream:
        ready = faststart(stream, size)
    data = probe(path, "-show_streams", "-show_format")
    video = [s for s in data["streams"] if s["codec_type"] == "video"]
    audio = [s for s in data["streams"] if s["codec_type"] == "audio"]
    if len(video) != 1 or len(audio) != 1 or audio[0]["codec_name"] != "aac":
        raise ValueError("需要一条视频和一条 AAC 音轨")
    v, a = video[0], audio[0]
    packets = probe(path, "-select_streams", "a:0", "-show_packets", "-show_entries",
                    "packet=pts,dts,duration,size,data_hash")["packets"]
    hashes = aac_hashes(packets, a["time_base"])
    if a.get("nb_frames") and int(a["nb_frames"]) != len(packets):
        raise ValueError("实读 AAC 包数与音轨元数据不一致")
    wire = mime_bytes(size)

    def seconds(track, field):
        return float(int(track[field]) * Fraction(track["time_base"]))

    return dict(file=path.name, bytes=size, mime_bytes=wire, mime_overhead_bytes=wire-size,
                within_budget=size <= limit, faststart=ready,
                duration=float(data["format"]["duration"]), frames=int(v["nb_frames"]),
                width=v["width"], height=v["height"], video_codec=v["codec_name"],
                fps=str(Fraction(v["avg_frame_rate"])), nominal_fps=str(Fraction(v["r_frame_rate"])),
                video_start=seconds(v, "start_pts"), video_duration=seconds(v, "duration_ts"),
                audio_start=seconds(a, "start_pts"), audio_duration=seconds(a, "duration_ts"),
                audio_codec=a["codec_name"], sample_rate=int(a["sample_rate"]),
                channels=a["channels"], audio_config=a.get("extradata_hash"), **hashes)


def check_track(rec):
    issues = []
    if not rec["faststart"]:
        issues.append("缺少 faststart，moov 在 mdat 之后")
    if (rec["width"], rec["height"]) != (1080, 1920):
        issues.append("分辨率不是 1080×1920")
    if rec["fps"] != "30" or rec["nominal_fps"] != "30":
        issues.append("平均或标称帧率不是 30 fps")
    if rec["frames"] <= 0 or any(abs(rec[k] - rec["frames"]/30) > 1/30 + 1e-6
                                 for k in ("duration", "video_duration", "audio_duration")):
        issues.append("容器、视频或音轨时长与帧数不符")
    if abs(rec["video_start"] - rec["audio_start"]) > 1/30:
        issues.append("音视频起点相差超过一帧")
    return issues


def compare(master, mail):
    groups = {
        "duration": ("duration", "video_duration", "audio_duration"),
        "start": ("video_start", "audio_start"),
        "frames": ("frames",), "resolution": ("width", "height"),
        "fps": ("fps", "nominal_fps"),
        "aac_config": ("audio_codec", "channels", "sample_rate", "audio_config"),
        "aac_packets": ("audio_packets", "audio_bytes", "audio_packets_sha256"),
        "aac_timing": ("audio_timing_sha256",),
    }
    return {k: all(master[f] == mail[f] for f in fields) for k, fields in groups.items()}


def ffmpeg(paths, options, frames):
    args = ["-nostdin", "-hide_banner", "-nostats", "-xerror", "-progress", "pipe:1"]
    for path in paths:
        args += ["-protocol_whitelist", "file", "-f", "mov", "-threads", "4", "-i", str(path.resolve())]
    proc = run("ffmpeg", *args, *options, "-fps_mode", "passthrough", "-f", "null", "-")
    counts = re.findall(r"^frame=\s*(\d+)", proc.stdout, re.MULTILINE)
    if not counts or int(counts[-1]) != frames or "progress=end" not in proc.stdout:
        raise ValueError("完整解码未结束或解码帧数与元数据不一致")
    return proc.stderr


def sample_vmaf(master, mail, frames):
    # libvmaf 的第一个输入为待测邮件版，第二个为参考原片。
    graph = ("[0:v:0]settb=AVTB,setpts=PTS-STARTPTS[dist];"
             "[1:v:0]settb=AVTB,setpts=PTS-STARTPTS[ref];"
             f"[dist][ref]libvmaf=n_threads=4:n_subsample={STRIDE}:shortest=1:repeatlast=0[v]")
    log = ffmpeg([mail, master], ["-filter_complex", graph, "-map", "[v]", "-an"], frames)
    scores = re.findall(r"VMAF score:\s*(-?\d+(?:\.\d+)?)", log)
    if not scores:
        raise ValueError("没有取得 VMAF 分数，请检查 ffmpeg 是否带 libvmaf")
    return float(scores[-1])


def audit(args):
    limit = int(args.max_mb * 1_000_000)
    errors, risks, unchecked = [], [], []
    report = dict(budget_bytes=limit, master=None, mail=None, comparison=None,
                  errors=errors, risks=risks, unchecked=unchecked,
                  vmaf=dict(score=None, threshold=MIN_VMAF, stride=STRIDE))
    if not args.decode:
        unchecked.append("decode")
    if not args.vmaf:
        unchecked.append("vmaf")
    for role, path in (("master", args.master), ("mail", args.mail)):
        if not path:
            continue
        try:
            rec = report[role] = inspect_file(path, limit)
            errors.extend(f"{role} · {s}" for s in check_track(rec))
            if role == "mail" and not rec["within_budget"]:
                errors.append("邮件版原始文件超出体积上限")
            if args.decode:
                rec["decoded"] = False
                ffmpeg([path], ["-map", "0:v:0", "-map", "0:a:0"], rec["frames"])
                rec["decoded"] = True
        except (OSError, ValueError, KeyError, TypeError, ArithmeticError) as exc:
            errors.append(f"{role} · 无法完成核验，{exc}")
    if report["master"] and report["mail"]:
        same = report["comparison"] = compare(report["master"], report["mail"])
        for key, ok in same.items():
            if not ok:
                errors.append(f"原片与邮件版不一致，检查 {key}")
    if args.vmaf and errors:
        unchecked.append("vmaf")
    elif args.vmaf:
        try:
            score = sample_vmaf(args.master, args.mail, report["master"]["frames"])
            report["vmaf"]["score"] = score
            if score < MIN_VMAF:
                risks.append(f"抽样 VMAF {score:.4f} 低于 {MIN_VMAF:g}，请对照原片复查画质")
        except ValueError as exc:
            unchecked.append("vmaf")
            risks.append(f"无法评估 VMAF，{exc}")
    report["status"] = "error" if errors else "review" if risks else "checked"
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", type=Path)
    parser.add_argument("--mail", type=Path)
    parser.add_argument("--max-mb", type=float, default=17, help="邮件文件限额，十进制 MB，未加 MIME")
    parser.add_argument("--decode", action="store_true", help="完整解码视频与声音到空输出")
    parser.add_argument("--vmaf", action="store_true", help="每三帧抽一帧比较，需 --mail 和 libvmaf")
    parser.add_argument("--json", type=Path, help="仅新建报告，拒绝覆盖已有文件")
    args = parser.parse_args(argv)
    if args.vmaf and not args.mail:
        parser.error("--vmaf 需要 --mail")
    if not math.isfinite(args.max_mb * 1e6) or args.max_mb < 1e-6:
        parser.error("--max-mb 必须为至少 1 字节的有限正数")
    if args.json and args.json.exists():
        parser.error("报告文件已存在，请换用新路径")
    report = audit(args)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.json:
        try:
            with args.json.open("x", encoding="utf-8") as out:
                out.write(text + "\n")
        except OSError as exc:
            parser.error(f"无法新建报告，{exc}")
    print(text)
    for note in report["errors"] + report["risks"]:
        print(note, file=sys.stderr)
    return {"checked": 0, "error": 2, "review": 3}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
