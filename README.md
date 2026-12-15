# ROCm Visual Lab

## AI配音，无损提速 2.95x，你知道怎么做吗？

[本期分镜](shorts/examples/hip-graph.md) · [研究依据与制作记录](shorts/hip-graph.md) · [语音时间轴使用说明](shorts/guide.md)

打开短片工作台，默认由 VoiceDesignStudio 的「女工程师 · 像同事聊天」读新稿。第一镜的封面文案同时驱动 3:4 封面、9:16 封面和开头动画。改封面可复用旁白。

在 Windows + RX 7900 XTX 上，Qwen3-TTS VoiceDesign 两个场景相对官方 SDPA MATH 的配对加速比中位数取几何平均为 2.9536×。四个正式场景 60 对样本的语音编码和原生 PCM 逐位一致。超长稿有失配，不能推广到任意稿件和设备。

**竖屏短片试用**　双击 [start.bat](start.bat)，打开 [本机工作台](http://127.0.0.1:8793/)。[制作指南](shorts/guide.md) · [EP02 分镜](shorts/examples/EP02.md) · [新一期示范稿](shorts/examples/template.md)

## RVL03R 历史切片

[旁白研究 · F01 女工程师的技术讲解方式](docs/research/f01/README.md) · 声音描述、三轮听评与复查方法

[伙伴声音投稿](voice-submissions/README.md) · 分享应用场景、适合的声音、描述和 Sample

PRD Lite 2.2.0 · EP01 S06 候选，待人审。[实物与七项反馈](evidence/rvl03r/README.md) · [哈希与设备记录](evidence/rvl03r/manifest.json) · [成片代表帧](evidence/rvl03r/finalsheet.jpg)

在本次 Windows 工作区根目录启动，打开 [本地工作台](http://127.0.0.1:8771)。同一项目只运行一个写入服务。已有工作台时直接打开链接。

```powershell
$env:PATH="$PWD\.venv\Scripts;$PWD\.tools;$env:PATH"
$env:PLAYWRIGHT_BROWSERS_PATH="$PWD\.tools\browsers"
$env:PYTHONUTF8="1"
python -m uvicorn app:app --host 127.0.0.1 --port 8771
```

1. 在 Voice Studio 选择预设或编辑描述，选择统一稿或当前 Beat。可以生成新候选，也可用已有参考继续合成。听完参考及至少两段不同的 Base 试听后命名。未认可时用「存为候选」，仅制作草稿。
2. 在视频生产区选择声音，点击「重新生成整部视频」。预览期间点击暂停自动导出即可调整。先保存时机，再点「导出草稿」。手工确认锚点仅供听审者使用。
3. 当前版本由 `versions/current.json` 指向，待导出版本保存在 `versions/editing.json`。用历史下拉框播放或恢复旧片。根目录原始 MP4 仍在原处。参考 WAV、候选和批准快照保存在本机 `studio/`，不随 Git 分发。仅适用于可信本机 S06 项目，当前不支持跨设备迁移 Profile。

新检出按下方基线章节安装锁定环境并先生成原版 WAV 和时间轴。另在根目录执行以下命令获取官方模型。模型目录名为固定 revision。

```powershell
python -c "from huggingface_hub import snapshot_download; from studio import MODELS; [snapshot_download('Qwen/Qwen3-TTS-12Hz-1.7B-'+kind,revision=rev,local_dir='.models/'+rev) for kind,rev in MODELS.items()]"
```

完成四预设生成后运行 `python check_studio.py`，在本机临时副本实测 M25 整片重生与回退，会使用 GPU 并保留测试目录。检查 F40 时保持上面的 PATH 与浏览器环境，另设 `$env:PYTHONPATH="$PWD"`，进入版本目录运行 `python ../../check_media.py` 与 `python ../../check_local.py`。后者在临时副本调用真实 GPU。只对未偏移且无字幕空隙的测试稿执行默认断言。运行 `check_live.py` 会保存编辑，只在可丢弃副本运行并设置 `RVL_URL` 指向其工作台。

---

## 2.1 基线留档

下文为旧版操作与环境记录。当前以本文开头的版本路径、设备范围和验收状态为准。未测试的 RX 7900 XTX 为 NOT_RUN。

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

本次测试设备为 Windows 11、Radeon 8060S **gfx1151**。RX 7900 XTX **gfx1100** 物理验收 NOT_RUN。以下锁文件仅对应实测架构。其他架构需单独安装 AMD 对应架构的设备包并验证。没有 CPU 或远程语音回退。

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
