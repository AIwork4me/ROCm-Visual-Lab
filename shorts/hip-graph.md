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
python shorts/check_graph.py 20261215-130059-c7fde3c2
```

请在可用的本地 Python 环境中运行，确保 FFmpeg 在 PATH 中。最后一步需要先生成预览并导出，换成本机实际版本号。

## 2026-12-15 实物检查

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
