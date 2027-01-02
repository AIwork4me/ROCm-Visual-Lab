"""以已对齐的 SRT 和 PCM WAV 重排镜头。保留原音频，绝不按字数猜时间。"""
import argparse
import csv
import json
import re
import sys
import wave
from pathlib import Path
from story import letters, read_table


def parse_clock(value):
    m = re.fullmatch(r"(\d+):([0-5]\d):([0-5]\d)[,.](\d{3})", value)
    if not m:
        raise ValueError("时间须为 HH:MM:SS,mmm，收到 "+value)
    h, minute, s, ms = map(int, m.groups())
    return ((h*60+minute)*60+s)*1000+ms


def parse_srt(text):
    cues = []
    for n, block in enumerate(re.split(r"\n\s*\n", text.replace("\r","").strip()), 1):
        lines = block.strip().splitlines()
        if len(lines)<3 or not lines[0].isdigit() or "-->" not in lines[1]:
            raise ValueError(f"第 {n} 条 SRT 格式不完整")
        a,z = (parse_clock(k.strip()) for k in lines[1].split("-->"))
        word = "".join(lines[2:]).strip()
        if not letters(word) or a>=z or (cues and a<cues[-1]["end_ms"]):
            raise ValueError(f"第 {n} 条字幕为空、重叠或逆序")
        cues.append(dict(start_ms=a, end_ms=z, text=word))
    return cues


def build(rows, cues, samples, rate, fps=30):
    if min(samples,rate,fps)<=0 or not rows or not cues:
        raise ValueError("需要非空的镜头、字幕、音轨和正整数帧率")
    # 近似毫秒只用于字幕。结尾必须向上取整，最后一个采样不能丢。
    total=(samples*fps+rate-1)//rate
    if cues[-1]["end_ms"]*rate>samples*1000+rate//2:
        raise ValueError("字幕超过实际人声时长，请检查录音版本或片尾留白")
    frame=lambda ms:(ms*fps+500)//1000
    timeline=[]
    offset=0
    for row in rows:
        i=row["镜号"]
        target=letters(row["口播"])
        if not target:
            raise ValueError(f"镜 {i} 无口播。独立无声镜头需在剪辑软件中单独定点。")
        joined=""
        first=offset
        while len(joined)<len(target) and offset<len(cues):
            joined+=letters(cues[offset]["text"])
            offset+=1
        if joined!=target:
            raise ValueError(f"镜 {i} 的口播与字幕 {first+1}–{offset} 不同。核对文字或在换镜处拆开字幕。")
        start=0 if not timeline else frame(cues[first]["start_ms"])
        shift=int(row.get("入点偏移帧") or 0)
        if not timeline and shift:
            raise ValueError("首镜从第 0 帧开始，无需偏移")
        start+=shift
        if timeline:
            if start<frame(cues[first-1]["end_ms"]) or start>frame(cues[first]["start_ms"]):
                raise ValueError(f"镜 {i} 的切点跨入字幕，请在两条字幕之间切镜")
            if start<=timeline[-1]["in_frame"] or start>=total:
                raise ValueError(f"镜 {i} 没有独立的画面帧")
            timeline[-1]["out_frame"]=start
        timeline.append(dict(shot=i,heading=row.get("画面",""),in_frame=start,
                             out_frame=total,cue_first=first+1,cue_last=offset))
    if offset!=len(cues):
        raise ValueError(f"第 {offset+1} 条起有未匹配字幕，请核对片尾")
    return dict(samples=samples,rate=rate,seconds=samples/rate,fps=fps,frames=total,
                subtitle_count=len(cues),last_subtitle_end_ms=cues[-1]["end_ms"],
                after_caption_ms=round(samples*1000/rate)-cues[-1]["end_ms"],shots=timeline)


def reveals(keys,cues,duration_ms=None):
    """完全按审片者填写的数字核对，不把字幕时间当声音测量，不做 OCR。"""
    findings=[]
    for key in keys:
        text=key["关键词"].strip()
        if not text:
            raise ValueError("揭晓表关键词不能为空")
        found=next((c for c in cues if text in c["text"]),None)
        hit=found["start_ms"] if found else None
        voice=int(key["发声毫秒"]) if key.get("发声毫秒") else None
        picture=int(key["画面毫秒"]) if key.get("画面毫秒") else None
        for t in (voice,picture):
            if t is not None and (t<0 or (duration_ms and t>=duration_ms)):
                raise ValueError(f"「{text}」标注时点不在成片内")
        notes=[]
        if not found:
            notes.append("未命中，请复核读法或跨条字幕")
        if voice is None:
            notes.append("待听校，缺实际发声时点")
        if picture is None:
            notes.append("待看片，缺画面时点")
        if voice is not None and hit is not None and hit<voice:
            notes.append(f"字幕所在句早 {voice-hit} 毫秒，核对是否提前泄题")
        if voice is not None and picture is not None and picture<voice:
            notes.append(f"画面早 {voice-picture} 毫秒，核对是否为有意预告")
        findings.append(dict(keyword=text,cue_ms=hit,voice_ms=voice,picture_ms=picture,review=notes))
    return findings


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--wav",type=Path,required=True)
    p.add_argument("--fps",type=int,default=30)
    p.add_argument("--out",type=Path,required=True)
    opt=p.parse_args()
    root=opt.folder
    rows=read_table(root/"逐镜表.csv",["镜号","口播"])
    cues=parse_srt((root/"旁白.srt").read_text(encoding="utf-8-sig"))
    with wave.open(str(opt.wav),"rb") as f:
        count,rate=f.getnframes(),f.getframerate()
        f.setpos(max(0,count-1))
        if len(f.readframes(1))!=f.getsampwidth()*f.getnchannels():
            raise ValueError("WAV 尾部不完整")
    result=build(rows,cues,count,rate,opt.fps)
    extra=root/"揭晓.csv"
    if extra.exists():
        result["keywords"]=reveals(read_table(extra,["关键词","发声毫秒","画面毫秒"]),cues,result["seconds"]*1000)
    with opt.out.open("x",encoding="utf8") as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
    print(f"{len(rows)} 镜，{len(cues)} 条字幕，{result['frames']} 帧。请复看断句、实际发声和尾音。")


if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,EOFError,wave.Error,csv.Error) as exc:
        sys.exit(f"重排未完成。{exc}")
