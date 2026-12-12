# ROCm Visual Lab · EP01 S06

PRD Lite 2.1.0 的单场景草稿。原仓库没有独立的定稿讲稿，[episode.md](episode.md) 按 PRD 示例补齐四个 Beat，需作者审阅。[工作台截图](evidence/restart.png) · [浏览器成片预览](evidence/playback.png) · [文件校验](evidence/hashes.json)

## 在本机查看

直接播放 `output/S06.mp4`。本机已安装项目环境，在仓库根目录用 PowerShell 启动工作台，打开 [localhost](http://127.0.0.1:8765)。已有服务时直接打开链接。

```powershell
$env:PATH="$PWD\.venv\Scripts;$PWD\.tools;$env:PATH"
$env:PLAYWRIGHT_BROWSERS_PATH="$PWD\.tools\browsers"
python app.py
```

- 从事件列表选 WMMA。点击「试听锚点」，用 ±1 帧检查。金色竖线是词语锚点，旁边的色线是计划触发点。SVG 状态来自图元透明度和实际边界。只有本人听审后才能点人工确认。
- 偏移和持续时间单位为 ms，字幕起止相对当前事件所在 Beat。输入后按 Tab 刷新，支持撤销、重置及保存。「选用」会立即切换并保存语音。已过期的调整需重新确认。导出草稿后用「成片预览」播放实际 MP4。
- A 为原文，B 为词典版。试听按钮独立播放，重新合成只强制刷新选中版本。旧 WAV 和元数据按内容哈希保留。只在本机打开可信项目，CLI 与服务不能同时写项目。
- 现场采用 B01/B04 词典版、B02/B03 原文版。B04 原文版数字逐位读、停顿较长。词典读法和所有语义锚点待用户确认。人工听审、手机和平台预览均为 PENDING_HUMAN。

## 从干净检出复现

本次测试设备为 Windows 11、Radeon 8060S **gfx1151**。RX 7900 XTX **gfx1100** 物理验收 BLOCKED。以下锁文件仅对应实测架构。其他架构需单独安装 AMD 对应架构的设备包并验证。没有 CPU 或远程语音回退。

准备 Python 3.12、uv、微软中文雅黑字体、带 libx264 的 FFmpeg / FFprobe 8.1，放在 PATH 或项目 .tools 目录。按 [Qwen3-TTS-ROCm](https://github.com/AIwork4me/Qwen3-TTS-ROCm) 的 CustomVoice、BF16 和 SDPA 路径调用官方包。使用已固定的运行时集合，跳过上游 Gradio 演示依赖。soxr 是 librosa 的依赖，用于高质量重采样。推理在本地离线执行。

```powershell
uv venv --python 3.12
$env:PATH="$PWD\.venv\Scripts;$PWD\.tools;$env:PATH"
$env:PLAYWRIGHT_BROWSERS_PATH="$PWD\.tools\browsers"
uv pip install --no-deps --index https://stable.repo.amd.com/rocm/whl-next/ -r requirements-gfx1151.txt
python -m playwright install chromium --only-shell
python -c "from huggingface_hub import snapshot_download; from voice import REV; snapshot_download('Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice',revision=REV,local_dir='.models/'+REV)"
python voice.py
python timeline.py
python app.py
```

本次权重主文件通过 ModelScope 分段获取，校验与 Hugging Face 对应 revision 的 LFS SHA256 一致。模型、浏览器、工具、WAV、媒体和工作缓存不进 Git。仅在本地保留合成文件，重新采样可能产生不同结果。可在全新环境中先运行 voice.py，再用 candidate.py 恢复本次候选时机，该脚本只接受对应 WAV 且不得已有 overrides.json。其他录音用 timeline.py 生成估算位置后重新听审。

## 时钟和验核

- 唯一主时钟是 48 kHz 单声道 PCM。半开区间，帧 i 在 i × 1600 采样点取值，非整帧触发向上量化；在最后一帧后停止。保留自然停顿，另加 1.5 s 和 0.7 s 观察停顿，场景末尾补不足一帧的静音。此片恰好整帧。SRT 用最接近的毫秒。
- 本片只有一幕，局部时间和全片时间相同。预览用 Audio.currentTime，离线用 i/30，二者调用同一个 renderAt。SVG 是协作示意，不表示实际 ISA 寄存器映射或测得的吞吐。技术参考为 [AMD GPUOpen](https://gpuopen.com/learn/wmma_on_rdna3/)。
- 词典按大小写、ASCII 标识符边界、长词优先替换。可在 local_terms.json 写入如 `{"S06.B01":{"BF16":"B F sixteen"}}` 的单段覆盖，重复锚点可写 `词#2`。修改稿件、术语或音色后停服务运行 timeline.py 再预览。
- 在可丢弃的本次候选副本中运行 `python check_live.py`。它会通过界面保存 +1200 ms，再点击异常、测量实际触发、修正为 0 并保存。重启 app.py 后运行 `python check_live.py --restart`。该回归固定本次 WMMA 帧，不能用于其他录音。截图与日志会更新 evidence 目录。
- 完成预览后由页面导出，或单独运行 `python render.py`，再用 `python check_media.py` 对完整解码、响度、黑帧、音轨相关、事件前后 RGB 及字幕区域作检查。单独运行 `python check_local.py` 在临时副本验证实际单 Beat 重生成。
- 覆盖项与语音哈希和事件依赖绑定。有意提前和延后分别以 −200 ms、+200 ms 为预期值。未听审事件显示 estimated。当前仅实现可信 S06 SVG，未开放外部代码导入、多幕复用及发布工作流。详细范围和失败记录见 PR。
