"""按人工标定的句尾和转折点建立本地审阅页。Python 3.10+，仅用标准库。

python proof.py VIDEO --cover PNG --intro-end 7.533333 --tail-start 321.633333 --out NEW_DIR

数值为示例。请按本期实录选秒数，句尾要留足停顿。可用 PATH 或环境变量
FFMPEG、FFPROBE 指向本机可执行文件。本工具只制作审阅副本，原片保持不变。
"""
import argparse
import html
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
from string import Template
import sys


def executable(name):
    tool = shutil.which(os.environ.get(name.upper(), name))
    if not tool:
        raise ValueError(f"找不到 {name}。请加入 PATH 或将 {name.upper()} 指向本机可执行文件。")
    return tool


def run(args):
    result = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True)
    if result.returncode:
        raise ValueError(result.stderr.decode("utf-8", errors="replace").strip()
                         or f"{Path(args[0]).name} 未能完成。")
    return result.stdout


def inspect(probe, path):
    """选取第一路非封面视频和第一路音频，时间点都相对于片头。"""
    data = json.loads(run([
        probe, "-v", "error", "-protocol_whitelist", "file",
        "-show_streams", "-show_format", "-of", "json", str(path)
    ]))
    streams = data.get("streams", [])
    video = next((s for s in streams if s["codec_type"] == "video"
                  and not s.get("disposition", {}).get("attached_pic")), None)
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    if not video or not audio:
        raise ValueError(f"{path.name} 需要同时包含视频和人声或混音音轨。")
    length = float(data["format"].get("duration") or 0)
    if not math.isfinite(length) or length <= 0:
        raise ValueError(f"未能确定 {path.name} 的有效时长。")
    return length, video, audio


def clip(ffmpeg, source, output, video, audio, *, start=0, stop=None):
    # 精确寻址后重新编码，以便在任意帧切入。结尾一路读到文件末尾，
    # 不加时长限制、淡出或 -shortest，避免任一轨道提早截断另一轨。
    cmd = [ffmpeg, "-hide_banner", "-nostdin", "-n", "-v", "error", "-xerror"]
    if start:
        cmd += ["-ss", f"{start:.6f}"]
    cmd += ["-protocol_whitelist", "file", "-i", str(source)]
    if stop is not None:
        cmd += ["-t", f"{stop:.6f}"]
    cmd += [
        "-map", f"0:{video['index']}", "-map", f"0:{audio['index']}",
        "-map_metadata", "-1", "-map_chapters", "-1",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart", str(output)
    ]
    run(cmd)


def clock(seconds):
    mins, ms = divmod(round(seconds * 1000), 60_000)
    return f"{mins:02d}:{ms // 1000:02d}.{ms % 1000:03d}"


PAGE = Template("""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; media-src 'self' file:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'">
<title>封面与首尾审阅 · $source</title>
<style>
*{box-sizing:border-box}
:root{color-scheme:dark;--red:#ff725b;--line:#413e39;--dim:#c3bdb4}
body{margin:0;background:#141414;color:#faf5ea;font:16px/1.6 system-ui,"Microsoft YaHei",sans-serif}
main{max-width:1330px;margin:auto;padding:20px clamp(16px,4vw,62px) 28px}
header,.row{display:flex;align-items:center;justify-content:space-between;gap:8px}
header{border-bottom:1px solid var(--line);padding-bottom:14px;flex-wrap:wrap}
h1,h2,p{margin:0}h1{font-size:clamp(21px,2vw,30px)}h2{font-size:19px}
b{color:var(--red);font:600 16px ui-monospace,monospace;margin-right:.65em}
small,p{color:var(--dim);font-size:14px}
small{overflow-wrap:anywhere}
button{font:inherit;font-size:14px;font-weight:600;cursor:pointer;background:#302d2b;color:#faf5ea;
 border:1px solid #514c46;border-radius:6px;padding:7px 12px}
button:hover{border-color:var(--red)}
button:focus-visible{outline:3px solid var(--red);outline-offset:2px}
#sound{background:#faf5ea;color:#151515;border:0;padding:10px 16px}
#sound[aria-pressed=true]{background:var(--red)}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:clamp(16px,2.5vw,42px);padding:20px 0}
.stage{display:flex;align-items:center;justify-content:center;margin:12px 0 13px;
 height:clamp(370px,calc(100vh - 275px),650px);background:#0b0b0b;overflow:hidden;border-radius:5px}
video{width:100%;height:100%;object-fit:contain}
img{width:165px;height:auto;max-width:100%;max-height:100%;object-fit:contain}
img.large{width:100%}
time{display:block;font:13px/1.7 ui-monospace,Consolas,monospace;color:var(--dim)}
footer{border-top:1px solid var(--line);padding-top:12px}
@media(max-width:800px){
 main{max-width:530px}.grid{grid-template-columns:1fr;gap:30px}
 .stage{height:auto;aspect-ratio:9/16}.cover{aspect-ratio:auto;padding:18px 0}
 .cover img.large{max-height:72vh}
 header{position:sticky;top:0;background:#141414f7;z-index:1;padding-block:10px}
 main{padding-top:0}h1{font-size:19px}header small{display:none}
}
</style></head><body>
<main>
<header>
 <div><h1>封面与首尾审阅</h1><small>本地审阅　·　$source</small></div>
 <button id="sound" aria-pressed="false">静音看画面</button>
</header>
<div class="grid">
 <section>
  <h2><b>01</b>封面</h2><time id="width">缩略图　165 px</time>
  <div class="stage cover"><img id="art" src="cover.png" alt="本期封面"></div>
  <div class="row"><p>缩小看一次，确认对象和动作仍然清楚。</p><button id="zoom" aria-pressed="false">放大</button></div>
 </section>
 <section>
  <h2><b>02</b>开场完整句</h2><time>00:00.000 → $intro</time>
  <div class="stage"><video controls playsinline preload="auto" src="intro.mp4" aria-label="开场完整句"></video></div>
  <p>开场直接展示封面承诺的事实。</p>
 </section>
 <section>
  <h2><b>03</b>转折到片尾</h2><time>$tail → $last</time>
  <div class="stage"><video controls playsinline preload="auto" src="ending.mp4" aria-label="转折到片尾"></video></div>
  <p>核对片尾结论，听完尾音，看动作落定。</p>
 </section>
</div>
<footer><p>先静音看首帧与字幕，再开声按原速听完两段。播放其中一段时，另一段会暂停。时间码对应原片。</p></footer>
</main>
<script>
const zoom=document.getElementById('zoom'), sound=document.getElementById('sound');
const clips=Array.from(document.querySelectorAll('video'));
zoom.onclick=()=>{
 const large=document.getElementById('art').classList.toggle('large');
 zoom.setAttribute('aria-pressed',large);
 zoom.textContent=large?'缩小':'放大';
 document.getElementById('width').textContent=large?'放大查看':'缩略图　165 px';
};
function mute(flag){
 for(const v of clips) if(v.muted!==flag) v.muted=flag;
 sound.setAttribute('aria-pressed',flag);
 sound.textContent=flag?'恢复声音':'静音看画面';
}
sound.onclick=()=>mute(!clips[0].muted);
for(const v of clips){
 v.onplay=()=>clips.forEach(other=>{if(other!==v)other.pause()});
 v.onvolumechange=()=>mute(v.muted);
}
</script>
</body></html>
""")


def make(args):
    src = args.video.resolve(strict=True)
    cover = args.cover.resolve(strict=True)
    if not src.is_file() or not cover.is_file():
        raise ValueError("视频和封面均须为本地文件。")
    with cover.open("rb") as f:
        if f.read(8) != b"\x89PNG\r\n\x1a\n":
            raise ValueError("请提供 PNG 封面。")
    ffmpeg, probe = executable("ffmpeg"), executable("ffprobe")
    length, video, audio = inspect(probe, src)
    if not 0 < args.intro_end <= length or not 0 <= args.tail_start < length:
        raise ValueError(f"请在全片 {length:.6f} 秒内选定句尾和转折点。")

    out = args.out.absolute()
    if out.exists():
        raise ValueError(f"目录或文件已存在，请另选新目录。{out}")
    out.mkdir(parents=True, exist_ok=False)
    intro, tail = out / "intro.mp4", out / "ending.mp4"
    clip(ffmpeg, src, intro, video, audio, stop=args.intro_end)
    clip(ffmpeg, src, tail, video, audio, start=args.tail_start)
    for part in [intro, tail]:
        duration, v, a = inspect(probe, part)
        print(f"{part.name}  {duration:.3f} s  {v['codec_name']} + {a['codec_name']}")
    shutil.copyfile(cover, out / "cover.png")
    page = PAGE.substitute(source=html.escape(src.name), intro=clock(args.intro_end),
                           tail=clock(args.tail_start), last=clock(length))
    (out / "index.html").write_text(page, encoding="utf-8")
    print(out / "index.html")


def main():
    parser = argparse.ArgumentParser(
        description="按本期实录人工选择句尾和转折点。只在新目录内生成离线审阅副本。")
    parser.add_argument("video", metavar="VIDEO", type=Path, help="带声音的本地原片")
    parser.add_argument("--cover", required=True, type=Path, metavar="PNG")
    parser.add_argument("--intro-end", required=True, type=float, metavar="SECONDS",
                        help="完整开场句的尾音及停顿结束处，从片头计秒")
    parser.add_argument("--tail-start", required=True, type=float, metavar="SECONDS",
                        help="最后一次转折开始处，从片头计秒，保留到原片结束")
    parser.add_argument("--out", required=True, type=Path, metavar="NEW_DIR",
                        help="尚不存在的输出目录")
    try:
        make(parser.parse_args())
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    # Windows 在重定向输出时可能使用不支持中文的本地代码页。
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    main()
