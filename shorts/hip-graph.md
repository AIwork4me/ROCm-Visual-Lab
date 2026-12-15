# HIP Graph 短片制作说明

2026-12-15 · 主线 6db09d6 · PRD Lite 2.3.1 · 分镜工作台 762ca07（PR #11）· RVL05 试用

用户指定本期先做 HIP Graph，面向小红书，约 90 秒，按真实语音时间轴生成。默认采用 VoiceDesignStudio 已定版的「女工程师 · 像同事聊天」。保留已有 VoiceDesign 描述路径和旧版本。此选择仅用于竖屏工作台，历史 S06、EP01 及原有人工验收状态不变。

- R01–R04 / A01–A03。新分镜复用公开合成参考和转写，在本地以 Qwen3-TTS 1.7B Base ICL 读新稿。每镜保留真实 WAV、采样数与运行记录。缺失样音或模型应明确报错。
- R05–R10 / A04、A06–A08。预览、字幕、动画和成片共用 48 kHz 时间轴。保存调整和局部修改可复用旧录音。逐帧验证与完整解码，区分技术检查和实际听审。
- R12–R15 / A09–A13 相关部分。双击启动，保留声音来源、实际发音与字幕区别。交付竖屏视频、封面、SRT、主音轨和来源。须由创作者最终听审及手机试播。

## 成片如何读这些数字

- [正式报告](https://github.com/AIwork4me/Qwen3-TTS-ROCm/blob/c584405f81f9e7f9e7db048f471f438e2ac85cb9/research/QTT-GRAPH-1.1-S/FINAL_REPORT.md)在 Windows、RX 7900 XTX、Qwen3-TTS 1.7B、BF16、batch 1 下比较 B1 官方 SDPA MATH 与 F4。开头的 29.671 秒和 9.894 秒是 VoiceDesign 技术稿各自的热态耗时中位数。封面数字取短稿与技术稿配对加速比中位数 2.9580× 和 2.9493× 的几何平均，得到 2.9536×。计时对象为生成过程。
- [每帧执行数据](https://github.com/AIwork4me/Qwen3-TTS-ROCm/blob/c584405f81f9e7f9e7db048f471f438e2ac85cb9/education/qwen3-tts-hip-graph-article/gfx1100/data/codec_frame_execution.json)给出 80 ms 的语音帧、1 步 Talker 和 15 步 Predictor。它与 30 fps 的视频帧分属两个时间尺度。第六镜方块表示提交关系，数量仅为示意。F4 将反复执行的运算及先后依赖捕获成图，随后每帧一次 replay。图外仍有工作。完整方案也使用静态缓存和设备端掩码。[HIP Graph 机制](https://rocm.docs.amd.com/projects/HIP/en/latest/how-to/hip_runtime_api/hipgraph.html)。
- [正式矩阵和演示数组](https://github.com/AIwork4me/Qwen3-TTS-ROCm/tree/c584405f81f9e7f9e7db048f471f438e2ac85cb9/education/qwen3-tts-hip-graph-article/gfx1100)涵盖四个场景的 60 对记录，其中 55 对热态用于性能分析。逐对核对编码及原生 PCM 的 SHA-256，另将一对数组逐字节比较。第八镜显示该样本第 49 帧的前五个编码和全段波形峰值包络。60/60 的结论只覆盖这批测试。超长稿 F4 产生 2,476 帧，对照为 2,470 帧，已排除。视频 AAC 是发布用压缩音轨。
- [定版样音](https://github.com/AIwork4me/VoiceDesignStudio/tree/f247c0cc3f9db9e6f509cc90efc765a6a6f98b70/voice-gallery/engineer-conversation)由 VoiceDesignStudio 管理。制作机在 Radeon 860M 上使用 Base ICL 录制本片，记录的后端为 860m-f4-v2。没有在制作机上重跑 7900 XTX 基准。

## 重现和检查

将上述两个仓库检出到本项目相邻目录。启动方式见 [制作指南](guide.md)。参考样音 SHA-256 以 862494f3 开头，首录使用种子 97。九镜独立，复用同一份提示。按 PCM 采样数派生成片，未拉伸语速。词位由真实录音的停顿和句内位置估算，仍需听审。

```powershell
python shorts/examples/verify_graph.py
python -m unittest discover
.\start.bat --test
python shorts/check_graph.py 20261215-140155-ba4cba71
```

请在可用的本地 Python 环境中运行，确保 FFmpeg 在 PATH 中。最后一步需要先生成预览并导出，换成本机实际版本号。

## 2026-12-15 发布文案与首用体验

基线 5879a5e · PRD Lite 2.3.1 · RVL05 短片试用。R01、R05、R08–R10、R12、R15 / A01、A04、A06–A10、A13 中涉及短片的部分。用户认可本期封面、成片和发布文案，要求后续保持一致。此前导出缺少发布文案，新安装 Studio 的默认目录也未被启动器识别。

- PASS。新版本为 `output/shorts/20261215-140155-ba4cba71/`。在原有 Windows 11、Radeon 860M 环境复用全部九镜。追加发布段落，混音和时间轴重建 0.75 秒，已校验原片复用、完整解码及打包 8.51 秒。主 WAV、双封面及 MP4 与上版哈希相同。2,819 帧，93.967 秒，AAC 与原音轨相关系数 0.999995。未重跑 TTS。
- PASS。12 项单元测试。验证标题、正文和仓库随例稿切换，正文不进入配音或字幕。改封面、音轨、绘图引擎或损坏源 MP4 时不复用原片。浏览器复查 18 个事件、44 条字幕、前 5 秒回放停止、双封面、复制内容、修改定位、390 / 768 / 1360 像素布局。复制测试使用隔离的剪贴板。素材包内 8 个文件逐字节核对。
- PASS。两份 Git 归档解压到相邻目录，使用本机已装的 Python 环境、Base 权重和视频工具，检查首次加载、未合成时的封面与文案、错误恢复。将 2.95x 改为 7.95x 会在录音前定位到第 111 行。离线演示直接从浏览器打开，82 个抽样帧与本机预览的画面和事件状态一致。
- NOT_RUN。全新系统安装驱动和依赖、其他 GPU、历史 WMMA 故障注入及 EP01/EP02 全片。PENDING_HUMAN。手机和平台最终审阅。无自动发布。

| 文件 | SHA-256 |
| --- | --- |
| video.mp4 | 66489a07b0b1ecfec31c791d5754297c466da4d30d437c77a685b67af9cad0e8 |
| post.txt | 8b5e4da9f7436ad1fe8cffc8ef58e23f46049505d14adb759c90608aad54a79e |
| timeline.json | 4561a8d7896ead14c21ab823fc383fca77d45a5fb6346d5857466c2453da18d6 |
| kit.zip | 01350a303417891d54bbcd904b76a31c9df255e8258665c7d1140bd0256923c0 |
| inspector.png | 8dc5ff665c056dd948149c7c96b7497d61174d4a895cbeb6c56567474466543f |

离线演示使用相同的画布代码。维护者可在完整导出并核对公开例稿后运行 `python shorts/examples/demo.py output/shorts/<版本号>` 更新 docs/demo-data.js。只选取公开动画、字幕、显示时刻与文案，不包含录音、词典、声音描述或设备信息。提交前请复审生成内容。

## 2026-12-15 封面与首镜衔接回归

基线 130aa33 · PRD Lite 2.3.1 · RVL05 · R05、R08、R09、R15 / A04、A06、A07、A13 相关部分。

原版在第 1.5 秒同时切换整屏底色、标题和机器人位置。新版两张封面和首镜共用暖白方格纸及页眉。开场保留一秒完整文案，随后用半秒依次淡出标题、2.95x 和提问，原位显示计时对比。机器人延续原来的呼吸动作。过渡在旁白提示第一项数值变化前完成。

- PASS。两张封面和过渡帧的页眉区逐像素相同，9:16 封面与首帧上方 1,380 行画布一致。对 82 个抽样帧逆序重绘，覆盖第 30–46 帧。18 个动画事件、44 条字幕和浏览器播放检查通过。8 项单元测试通过。
- PASS。用 FFmpeg 将两版成片解码为 270×480 RGB24，对相邻帧各通道的绝对差取平均（0–255，首帧为 0）。原切点第 44→45 帧由 104.01 降至 1.17，第 29–46 帧间最大值由 104.01 降至 5.48。此项仅衡量像素变化。
- PASS。原 9 段旁白全部复用，字幕、主 WAV 和 MP4 内的 AAC 流哈希与前版分别相同。9 镜完整重绘和导出检查用时 63.94 秒。H.264 1080×1920，30 fps，2,819 帧，93.967 秒，AAC 48 kHz。全片解码通过，音频相关系数 0.999995，−16.1 LUFS，−1.8 dBTP。素材包内 7 个文件逐字节核对通过。
- PENDING_HUMAN。手机和平台预览、听审及发布。两个版本均留在本机，当前目录为 output/shorts/20261215-131605-1d29cec1/。opening.mp4 为本地开场预览，transition.jpg 为逐帧对照。

| 文件 | SHA-256 |
| --- | --- |
| video.mp4 | 66489a07b0b1ecfec31c791d5754297c466da4d30d437c77a685b67af9cad0e8 |
| cover.png | 61acb5822f9f23c725ed7c989b95e1d02fde6e0259cd9f4fef911d4026ae2d1b |
| cover-9x16.png | 72a5a93517aa7903f6206082eef4caaf5ce1f0a75195d8723b781d044f05982e |
| master.wav | 8af7cb752c7b91f4748fdfd1b02b51859535e1d899d8dd299de0b3e6670cceca |
| captions.srt | b8dc7e61431214a5f384bbcbe886dd2fc3c7d7e92adc11747567c2e128bbeae2 |
| timeline.json | bd76820e4373edd94f82fe408a5317c1d6546df07a92be2b02973cc577741afa |
| inspector.png | 7b720c2b7249c3aa83d81b34b3664badd7e7953a7fd73ef7e32373162dca3c56 |
| kit.zip | c0249a1165a23cebf0e0b9b0b6a0df4a85f0090b64ad5afae14514e077b89924 |

## 2026-12-15 旧版实物检查（130aa33）

Windows 11 Build 26200 · Radeon 860M gfx1152 · 驱动 32.0.22032.14003 · Python 3.12.13 · torch 2.14.0+rocm10.2.0 · HIP 7.17.26434 · Qwen-TTS 0.1.1 · Chrome 158.0.8127.108。

- PASS。9 镜使用定版合成样音，全部自然结束，最终采用的录音推理合计 254.86 秒，不含模型加载。第二镜换稿补录 25.48 秒，其余 8 镜复用。改封面后 9 镜全部复用，时间轴和音轨重建用时 0.80 秒，主 WAV 哈希相同。绘图代码变化使全部场景重绘，最终渲染与导出校验用时 56.35 秒。
- PASS。65 个预览帧逆序重绘一致。逐个延迟 18 个动画事件，比较相同时刻的画布，18 处像素均改变，恢复时重绘一致。检查了播放、事件跳转、循环开关、变速、逐帧、安全区、偏移、撤销、新一期默认声音和成片播放。
- PASS。44 条连续字幕。4,510,400 个主音轨采样，2,819 帧，93.967 秒。H.264 1080×1920 yuv420p 30 fps，AAC 48 kHz。FFprobe 与全片解码通过。音轨与主 WAV 相关系数 0.999995，综合响度 −16.1 LUFS，真峰值 −1.8 dBTP。素材包内文件与本地版本逐字节相同。
- PENDING_HUMAN。音色、语义位置、手机及平台预览和最终发布。NOT_RUN。历史 WMMA 切片、整套 EP01/EP02 与其他 GPU 回归。此短片独立于历史切片的验收。

本机相对路径为 output/shorts/20261215-130059-c7fde3c2/。模型、音频和视频留在本地。

| 文件 | SHA-256 |
| --- | --- |
| video.mp4 | d173388c44e17d36ef229927e91a99153b47220142ba2c8393c208893e6e4bea |
| cover.png | a660c897003dff3d58432740e00fd0d321e749511240ccdb079a8f2b380069fd |
| cover-9x16.png | 73cc711dd345c6a221e1ceeaec2d8ac9c789445ed60efbda371013914aed9ab8 |
| master.wav | 8af7cb752c7b91f4748fdfd1b02b51859535e1d899d8dd299de0b3e6670cceca |
| captions.srt | b8dc7e61431214a5f384bbcbe886dd2fc3c7d7e92adc11747567c2e128bbeae2 |
| timeline.json | f949227e0e58f35603726f9ed415e1620948f162fb698963a42a530cfe2aa69f |
| kit.zip | 88a7a753ec0563a535c8376a0ef8ee4f67380f14ece6ceed768a9d8dc2a290f3 |
