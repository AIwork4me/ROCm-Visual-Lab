# RVL03R · S06 候选复验

PRD Lite 2.2.0，基线 `588a978ba51ba9ae8802bdb0ea30175bb5f2d50e`。RVL03R-00–07，R01–R10 相关回归与 R13–R15。未修改 PRD、AGENTS 或旁白。当前状态 **PENDING_HUMAN**。只保存了候选，未代表用户确认任何声音、锚点、平台效果或发布意愿。未进入 RVL04。

## 先看实物

本机根目录 `C:\Users\rocm\Desktop\ROCm_Lab`。下列目录内均有 `output/S06.mp4`、`audio/master.wav`、`output/S06.srt`、`timeline.json`、`overrides.json` 和 `build.json`。原始文件另有本机快照 `.tools/baseline` 及 `.tools/baseline.csv`，逐项核对哈希未变。模型和音视频仅在本机，远端评审无法据截图完成听审。

| 用途 | 目录 | 时长 / 帧 | MP4 SHA256 |
|---|---|---|---|
| 原版 | 根目录 | 28.600 s / 858 | 451e9abb02542bf0785479c679bc74a8346dd69d559cf9322064a082cd4c6bba |
| CustomVoice 动画对照 | versions/20261212-153339-d0c1c7 | 32.167 s / 965 | 35cdb8dede73ca3bd4f003f605125226343834b2bd938c46ed7b48cfbe32c4af |
| F40 主草稿 | versions/20261212-155236-3256ad | 27.933 s / 838 | 8fbe77ebf53a802ad015a3fb4d5dd8c75f0453726a84b68636cbb7fa36182f1b |
| M25 独立换声测试 | .tools/cold-1797063544836729200/versions/20261212-161912-89657e | 26.867 s / 806 | 8bfee6131915eae20969984befcb4d51a273bb56df28655dabfc4e0e7c3798a2 |

[全部路径、音频和时间轴 SHA256、设备与模型 revision](manifest.json) · [声音工作台](studio.png) · [重启后的 Inspector](restart.png) · [实际 MP4 播放](final-preview.png) · [成片代表帧](finalsheet.jpg)

## 物理路径与故障

Windows 11 build 26300，Radeon 8060S gfx1151，驱动 32.0.22032.6002，可见 106213015552 字节。Python 3.12.13，PyTorch 2.14.0+rocm10.2.0，HIP 7.17.26434，ROCm 10.2.0，qwen-tts 0.1.1。其他 GPU 含 RX 7900 XTX 为 NOT_RUN。两套模型的主权重和 tokenizer 均按 Hugging Face 对应 revision 的 LFS SHA256 复验。CustomVoice 使用既有 1.7B 真声缓存，未重跑该模型。

按 [Qwen 官方示例](https://github.com/QwenLM/Qwen3-TTS/blob/main/README.md) 在本地用 BF16、SDPA 生成 VoiceDesign 原创参考，按实际合成文本重建 Base prompt，跨文本复用，无 Base instruct。逐条试听了参考句。每种风格均有参考、统一稿和技术数字稿，批次共用耗时，不能按文件重复相加。VoiceDesign 五条 144.16 s，Base 两批 426.30 s 与 234.70 s。原生接口和 PCM 校验 PASS，模型稳定性曾 FAIL。15 条文件均经 FFmpeg 解码。候选未获人审。

| 风格 | 本机 studio 子目录 | 统一稿 / 技术稿 WAV 文件名，参考均为 reference.wav |
|---|---|---|
| M40 | ab2ffc687aa48778 | 520f4bcc1260 / 41400e2e8fb2 |
| M25 | a4b138c5319941e5 | 8e54511b911f / e781018f1094 |
| F40 | a35bba911966e304 | 3066b235dbb9 / c3328efe303c |
| F25 | 0db2105436fe3054 | 031e98c92231 / 27ceaeadee54 |
| 自定义英文描述 | 4c717120e2b400d8 | 96c66e8b738c / 75c67fb8c709 |

首次切换 F40 时发生 `torch.AcceleratorError: CUDA error: unspecified launch failure`，调用栈经过 create_voice_clone_prompt / Mimi pad，另一次发生于权重加载。独立全 1 BF16 矩阵乘法一度在第 390 次返回 15.75，预期 64。诊断串行启动仍失败，根因未确定。失败目录 `versions/20261212-150746-d70137/process.log`，本机 `.tools/mm.log` 和 `.tools/reuse.log`。未改驱动或回退 CPU。加强了前后 GPU 数值检查，在项目根目录初始化模型与参考条件后恢复。无法据此保证设备长期稳定。失败时未发布半成品。

## 回归结果

- A01–A03 相关范围 PASS。真实稿件解析、错误行号、采样边界、帧补齐和词典边界已测。A02 全量 120 WAV 为 NOT_RUN。外部任意 SVG 导入不在本次回归。
- A04–A05 PASS。[浏览器记录](live.json)覆盖 WAV 播放、循环、逐帧、变速、缩放和安全区。WMMA 刻意推迟 1200 ms 时 SVG 在 F470 首次可见，修正并重启后 F434 可见。提前和延后策略保留。自动操作耗时 2.13 s，人工投入未计。
- A06 PASS。[F40 解码和画面误差](media.json)与[渲染记录](render.json)覆盖 H.264 yuv420p 1080×1920、30 fps、48 kHz AAC、黑帧检查、事件周围及字幕区域与预览对照。−15.7 LUFS、−1.8 dBTP，音轨相关 0.99993。F40 渲染约 167.76 s，独立无场景缓存重渲染 140.66 s，完整文件 SHA256 一致。
- A07 PASS。[局部回归](local.json)只把 B01 的 BF16 改为 B F sixteen，重生 102.31 s，另七条 A/B WAV 不变，旧调整过期。未改时复用 0.25 s。当前仅 S06，跨幕复用 NOT_RUN。
- A11 技术路径 PASS，用户确认 PENDING_HUMAN。界面逐一选择预设、载入 B03、切回统一稿，播放暂停 F40 参考及两条 Base，命名保存候选，重启恢复。未点击正式批准。
- A12 候选路径 PASS。F40 恢复时先在独立进程合成四 Beat 的两种读法，用时 138.30 + 140.96 s。工作台重试复用校验后的同一 Profile 新 WAV，重建并暂停预览，试听修改后导出。另用 [check_studio.py](../../check_studio.py) 从无新声缓存的隔离副本执行 M25 保存、进程重启、整片按钮、八条真实 WAV、[实时预览](m25-preview.png)、自动导出、成片播放、回退原片再切回。旁白及时间轴阶段 275.2 s，导出验证 127.6 s。[M25 完整解码](m25-media.json)通过。旧审阅没有转成已确认。
- A13、A08 人工部分 PENDING_HUMAN。A09 完整八幕和 A10 第二期 NOT_RUN。无发布或合并操作。

## 七项体验复验

| 反馈 | 旧片观察及改动 | 仍需人审 |
|---|---|---|
| 中文自然度 | B03 停顿明显，B04 语调有变化。F40 固定参考，保留完整语义句群和独立观察停顿 | 前两句吸气声可闻，比较是否接受 |
| 英文和数字 | 旧片混用原文和词典。保留逐 Beat A/B，F40 当前使用词典版 | 听 WMMA 是否读全，Wavefront、BF16、FP32 是否自然。数字试听中的 MAC 读作“麦克”，尚未认可 |
| 计算解释 | 旧片全景常驻。以 5 + 1×3 + 2×4 = 16 为小例子，再显示实际指令形状、两组复制、交织输出及下一 K 块加 6 的示意 | 额外数学演示无新增旁白，检查理解负担 |
| 语义同步 | 对照真实 WAV 重定位七个事件。WMMA 约 14.44 s，检查前后帧。仍标 estimated | 逐词听审并在 Inspector 确认 |
| 字幕 | 旧默认均分。改用实音低能量区间估算，核听后把末段切换调至 22.54 s。术语保留原文 | 确认精简字幕及换行节奏 |
| 手机可读性 | 拆开画面焦点，使用 72 px 标题、52 px 字幕和可调安全区。检查[360](live360-07.png)及[430](live430-10.png) CSS px，每档 11 个时点，固定安全区逐帧文字检查 | 真机和平台遮挡未确认 |
| 发布意愿 | 保留新旧版本、候选标识和问题列表 | 待 Alex 明确认可，未通过前不进入 RVL04 |

技术依据见 [AMD RDNA 3 ISA](https://www.amd.com/content/dam/amd/en/documents/radeon-tech-docs/instruction-set-architectures/rdna3-shader-instruction-set-architecture-feb-2023_0.pdf#page=82) 与 [AMD Wave32 fragment layout](https://rocm-handbook.amd.com/projects/amd-rocm-optimization-guide/en/latest/compiler-builtins/rdna/rdna3-dense-wmma-builtins.html)。同编号模 16 的两条 Lane 接收相同的 A 行、B 列。输出行 i、列 j 属于 Lane 16×(i mod 2)+j。画面是数学模型，未声称单周期完成或实际性能收益。
## Voice Studio 按钮与进度回归 · R13 / A11

PRD Lite 2.2.0，复现版本 `fecbf641bbde953b9c007ee7e120d15b11e9fa3d`。旧界面点击前后 #one 均为 active、disabled=false、底色 rgb(80,226,197)。busy 仅拦截重复提交，页顶文字容易在滚动后消失。应在原位立即显示工作状态并锁定提交，持续显示真实阶段，失败后可重试。

- PASS · 真实浏览器点击后出现加载图标与“生成中…”，锁定重复请求，刷新后继续跟踪。新增候选与四预设按六步显示，复用参考合成为三步。已完成步数决定进度条，每步耗时不等。实测[第 2 步](voice-progress.png)与[失败恢复](voice-failure.png)。
- PASS · `python check_voice_progress.py` 使用本机 8771 工作台和已有试听文件，拦截并回放任务状态，覆盖防重复、刷新、失败重试、完成及试听。此项仅验收 UI。
- FAIL · 本次 Windows 8060S 单个 M40、四预设及复用参考的 GPU 复测仍遇到 `torch.AcceleratorError: CUDA error: unspecified launch failure`。首次 rocBLAS 原生崩溃导致隔离测试服务退出，已改用现有子进程执行器。修复后 M40 约 55 秒在第 2 步报错，工作台仍可用，未生成新候选。独立 BF16、cumsum、矩阵乘法正常，串行诊断和同步检查未恢复模型推理。实际 GPU 根因未确定，未改变驱动或回退 CPU。复现时编辑 M40 描述、选择 B03、点击生成，查看本机 process.log。原有媒体与个人声音未改动。

## M40 第 2 步故障复现 · R02/R13 · A02/A11

基线 046321557b896f10ae71c5b1020a1c4868954664，PRD Lite 2.2.0。M40 编辑描述，选择 B03，点「生成新候选」。预期一条参考和两条不同文本的 Base WAV。实测 105.2 秒失败。

Windows 11 26300，8060S gfx1151，驱动 32.0.22032.6002，torch 2.14.0+rocm10.2.0，HIP 7.17.26434。逐算子同步时第 146 次操作把 1×143 的 int64 掩码转为 float32，耗时 10.64 秒。第 147 次操作 cumsum 报 unspecified launch failure。只对已有 float32 张量累加通过，单独执行 int64 掩码的 float() 后同步，无需加载模型也复现故障。原有 BF16 矩阵和 SDPA 检查漏掉了该路径。系统记录非正常重启，重启后原代码通过第 2 步。无法从这些记录确定底层驱动或硬件故障原因。

最小修复范围是仅在受影响的 Windows 软件栈上改用等价的二值掩码传给官方 RoPE 函数，检查结果和故障提示，保留 GPU 推理、模型文件、语音参数与既有候选。

### 修复版复验

- PASS · 在锁定的 Windows gfx1151、torch 2.14.0+rocm10.2.0、qwen-tts 0.1.1 上，模型加载前校验二值掩码转换与累加。仅适配当前实例的 RoPE 输入。使用官方 API、GPU BF16 和 SDPA，无 CPU 推理，无驱动变更。子进程的 GPU 错误即使被退出信息淹没也能识别，界面不再建议立即重试。
- PASS · 在项目环境运行 `python check_voice_gpu.py`。测试在旧代码拦截到直接转换，修复后真实 GPU 单条与四条左补齐掩码均通过，位置与偏移量与官方参考计算完全相同。进程失败测试使用合成日志，`python check_voice_progress.py` 使用回放状态确认故障提示、防重复、刷新和播放。
- PASS · 重启后在隔离库对照运行旧版 120.0 秒。修复版在 M40 预设后追加“像在白板前讲解，语气轻松。”，选 S06.B03、开启术语优化、生成中刷新。实测六步耗时合计 80.9 秒，[完成截图](m40-finished.png)。两次使用独立随机种子，无法推断性能提升。没有复用缓存。以下文件在本机 `.tools/voice-test/dcb603f3fada63b4/`，48 kHz 单声道 PCM16，FFmpeg 完整解码、采样数、非静音、哈希与 Chromium 播放至 ended 通过。模型 revision 与仓库 studio.py 的 MODELS 相同。

| 文件 | 内容 | 音长 / 秒 | 合成 / 秒 | SHA256 |
|---|---|---:|---:|---|
| reference.wav | VoiceDesign | 6.80 | 23.35 | f9ef78b975edb0d0c3ef66c101d242a0fe86b5738a5004d81b54c1aaa460ae51 |
| cc22b3f14638.wav | Base B03 | 4.80 | 12.11 | d796501024c81ce9680bc082ee48a649a5d7e2b08fd8b698545d5d29b5d0264d |
| 159550c9bcd4.wav | Base 技术稿 | 11.20 | 24.72 | 57b3ea5cdae0f3dfe2aa8e0a02dbe0c6a759df0c54f8a7ec33649075b1fafdcf |

PENDING_HUMAN · 音色与发音。NOT_RUN · 再次诱发系统级故障、其他 GPU、本次补丁的四声音整批合成与成片重渲染。未修改已选声音或现有成片。系统重启后旧版也能完成，无法证明仅靠代码可以恢复异常的 GPU 运行状态。
