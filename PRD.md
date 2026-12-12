# ROCm Visual Lab — PRD

- 版本：Lite 2.1.0
- 日期：2026-12-12
- 状态：产品基线，待 Windows 真机实现与验收
- 产品负责人：Alex Zhang（用户最终验收）
- 仓库：AIwork4me/ROCm-Visual-Lab

## 1. 产品定义

个人 AMD GPU / ROCm 技术布道视频生产工作台。输入是在 ChatGPT 中反复讨论后已定稿的 Markdown 作业指导书（旁白、动画设计、字幕、讲解节拍）；输出是可以在小红书和微信视频号发布的带真实旁白、内嵌字幕的竖屏 MP4。

核心：**Voice-driven, Frame-deterministic, Timeline-inspectable**。让观众听到技术概念时，看到对应的计算过程，同时读到准确字幕。让创作者无需重新观看整部视频来定位一个问题。

LivingCourse 是本项目的反例：不能以抽象架构、测试数量或报告代替真正的视频交付。现有 SVG 动画已满足技术讲解的视觉表达基础；优先解决中英混读、音画字幕同步、快速预览修复和视频导出。学习 3Blue1Brown 的问题驱动、连续数学变换和视觉解释方法，结合原创科技漫画，不复制其品牌、角色或视频素材。

**North Star：定稿 Markdown → 真实旁白 → 同步动画/字幕 → 预览、定位、局部修复 → 真实 MP4 → 手机发布前审阅。**

### 1.1 用户与边界

- 单用户、本地优先；Windows Native + Radeon RX 7900 XTX 24 GB (gfx1100)，ROCm 10.2 为目标基线，记录实际驱动、Python、PyTorch/HIP、SDK 版本；不预设可用性。
- ChatGPT 负责知识研究、创作、事实审阅与定稿；本工作台执行制作，不重新理解课程、不改写批准内容。
- SVG/HTML/JS 动画；Python + FastAPI + 原生 HTML/CSS/JS（含 SVG/Canvas 时间轴）；Playwright/Chromium；FFmpeg/FFprobe；本地文件。UI 采用 localhost 单工作区。可用 CPU 渲染和编码，GPU 优先用于 TTS。
- 默认不做：Docker、数据库、微服务、复杂多 Agent、通用剪辑器、Manim/Remotion、课程生成平台、实时 TTS 性能研究、声音克隆/微调、自动社媒发布、账号系统、大型动画组件框架。
- 不得把上述非目标变为视频交付前置条件。需要引入新依赖时，先说明真实阻塞和最小替代方案。

## 2. 产品需求与可验收功能

| ID | 优先级 | 要求 |
|---|---|---|
| R01 | P0 | 本地导入定稿 Markdown，解析 Scene/Beat，忠实保留旁白、字幕、动画指导及技术约束，报出格式错误及行号。 |
| R02 | P0 | Windows Native ROCm 真机 TTS，中文、英文及同句混读；支持真实 WAV 试听、术语候选 A/B、固定音色与单 Beat 重生成。 |
| R03 | P0 | 已有 SVG/HTML 导入；与统一时间轴适配；从定稿 Markdown 制作 SVG 的 Coding Agent 工作流（R11）共用同一接口。 |
| R04 | P0 | 实际音频采样数建立唯一时间轴，支持 Scene/Beat/Event/Frame；派生字幕和动画状态，保留人为确认的语义锚点与偏移。 |
| R05 | P0 | 实时预览真实 WAV + SVG + 字幕；多轨时间轴含真实波形、节拍、语义锚点、事件触发及动画持续区间、字幕。 |
| R06 | P0 | 播放/暂停、拖动、逐帧前后、事件跳转、Beat 循环、变速（0.5/0.75/1/1.25/1.5×）、手机安全区开关；显示当前时间/帧/场景/节拍/旁白/字幕/事件状态。 |
| R07 | P0 | Event Inspector：比较预期语义锚点、计划触发点、实际渲染事件状态，显示偏移、来源、源码/Markdown 位置；可修改偏移/持续时间、字幕时机，立即预览、撤销/重置、保存。 |
| R08 | P0 | 随机访问确定性逐帧渲染，预览与导出复用相同动画、字体、时间轴与字幕布局；真实 MP4 输出与最终成品预览。 |
| R09 | P0 | 局部重生成、缓存、失败恢复；已确认语音和未受影响场景不得无故重算；变更后标记过期产物/审阅状态。 |
| R10 | P0 | 最小自动验核 + 人工语义听审；允许草稿输出，禁止未审阅成品标为 Publish-ready；报告可追溯到实际产物。 |
| R11 | P1（1.0 发布必需） | 通过已安装且用户授权的 Windows Codex 等 Coding Agent CLI 读取 Markdown 和动画约定，生成对应 SVG/HTML，不改写旁白。无需新建 Agent 平台；缺失时明确阻塞，可继续手动导入。 |
| R12 | P1（1.0 发布必需） | 双击 start.bat 启动工作台、打开浏览器；导入新一期 Markdown，通过同一工作流生成第二部 MP4；可导出封面、SRT、WAV 与必要源码/报告。 |

## 3. 最小内容约定：RVL Markdown 2.1

Markdown 是唯一由创作者编写的内容源；其他结构化文件由程序生成。保留原文，机器解析不得推断缺失内容或偷偷重写。UTF-8；标题层级用于解析；允许空行、Markdown 行内标记、列表。Scene/Beat ID 唯一且稳定（场景内 Beat 可用局部 ID）；未知附加说明保留。首版无需通用 Markdown 课程理解。

示例（仅展示 EP01 第六幕的一部分）：

~~~markdown
# EP01：GPU 为什么能算得这么快？

## 全局制作要求
- 画幅：9:16
- 风格：数学可视化 + 原创科技漫画
- 平台：小红书、微信视频号

## S06：WMMA 到底是怎么工作的？

### 场景目标
理解 Wave32 如何协同执行 BF16 矩阵乘加。

### B01：输入数据
#### 旁白
首先，将两个 BF16 矩阵的数据加载到各个 Lane 的寄存器中。
#### 动画
- 显示矩阵 A、B。
- 数据移向对应寄存器，保留颜色。
#### 字幕
BF16 输入 → Lane Fragment
#### 事件
- E01 | BF16 | matrix.highlight | synchronize
- E02 | 寄存器 | fragment.load | synchronize

### B02：协同计算
#### 旁白
整个 Wavefront 通过 WMMA 指令协同完成矩阵乘加。
#### 动画
- 点亮 Matrix Core。
- 展示 16×16×16 矩阵乘加。
#### 事件
- E01 | WMMA | matrix_core.activate | synchronize
#### 观察停顿
1.5 秒

### 技术约束
- RDNA 3 / gfx1100 / Wave32
- BF16 输入、FP32 累加
- 一条 WMMA 指令不等于一个时钟周期
~~~

必需字段：Scene ID/标题、Beat ID/标题、旁白、动画。字幕可选，默认旁白原文并按可读长度分段；精简字幕不得改变原意。事件可选：缺省用 Beat 边界；关键事件需声明或由制作阶段生成可审阅的 ID。每个事件可用词语锚点、动作 ID、策略；重复词必须能指定出现位置或人工定位。观察停顿可选，必须计入音频静音及时间轴。拒绝重复 ID、空旁白及缺失动画说明；错误精确定位。不要要求创作者输入帧号、坐标、音频时间戳或 JSON Schema。

## 4. Technical Voice：先验证真实旁白

复用已有研究：
- https://github.com/AIwork4me/Qwen3-TTS-ROCm （官方 API、BF16/SDPA、多语言、真实 Radeon 验证）
- https://github.com/AIwork4me/LivingVoice （试听比较与固定 Voice Config 的思想，不继承其服务）
- https://github.com/AIwork4me/zcode-remotion （借鉴环境预检及真实媒体验核，不引入 Remotion）

已有 Qwen3-TTS-ROCm README 的 Linux gfx1100/gfx1151、ROCm 7.14.0 证据不是 Windows Native RX 7900 XTX 合格证据；分别支持中文英文也不等于中英混读合格。须真实验证设备、模型、BF16/SDPA、生成 WAV 与运行稳定性；禁止静默 CPU fallback。若 Native GPU 被阻塞，记录根因、证据、最小修复；用户批准的临时替代路径（CPU/WSL2/外部 TTS）可用于草稿视频闭环，但不得标为 Windows Native 合格，不得默认发送内容到外部服务。

首选官方 Qwen3-TTS 1.7B CustomVoice（language Auto，实际支持音色与风格参数须实测），0.6B CustomVoice 为对照。无需自研 TTS 服务或训练。模型在会话中复用，勿逐句加载。保持同一布道音色，保存模型 revision、speaker、language、采样参数、风格和词典版本；不可控的随机性如实记录。保留已听审 WAV，不能要求重新采样时 bitwise 一致。

### 4.1 发音测试

先生成 5 条真实技术旁白（含 AMD、ROCm、GPU、GEMM、WMMA、Wavefront、BF16、FP32、RX 7900 XTX），立即试听和挑选候选，使用合格的场景旁白继续 MP4 纵向切片，不能被完整 benchmark 阻塞。

随后扩充 30 条真实句子、至少 50 个不同技术词/缩写/数字表达；0.6B/1.7B × 原始文本/词典转换 × 30 条 = 120 WAV。固定两模型共同支持的音色；若不可用，披露差异。对失败样本按需比较 Chinese/Auto，不无限扩大矩阵。至少覆盖词语发音、逐字母读法、混合数字与版本、句内切换、矩阵维度、长短段落。记录每条 wav、生成耗时、错误、听审状态与可选 ASR 结果。建议初测术语正确率≥95%；正式视频专业词、数字、版本、无漏读重复幻读必须人工确认。自然度以实际听审为准，ASR 只能辅助内容核对，不得代替发音听审。

原始字幕 display_text 与 TTS spoken_text 分开；支持词典（精确边界、长词优先、不做无条件大小写替换）和 Beat 局部发音覆盖，所有替换可查看。例 WMMA→W M M A、GEMM→gem、ROCm→rock em、BF16→B F sixteen；仅为待测试候选，并非官方或已通过读法。禁止假设模型支持 SSML/IPA。支持试听原始/改写、只重新合成当前 Beat、保留原 WAV/已批准候选。正式发布不使用模拟音轨。

## 5. 核心：Voice-driven Timeline

Scene → Beat → Event → Frame。Beat 是自然完整讲解节拍（建议 3–10 秒，可调整），不按每个英文单词独立合成。声音为主时钟，语义事件为锚点。

- 每个 Beat 真实合成 WAV，统一为 48 kHz PCM（记录转换），测量实际采样数；整数采样数为内部权威时间基准。30 FPS 时每帧 1600 samples。
- 明确记录语音区间、自然停顿、观察停顿、场景 padding。Scene 尾部仅按需要补不足一帧的静音；不截掉旁白，不在每个 Beat 强行补帧，不累积四舍五入秒数。统一全局 PCM 音轨；字幕、事件、动画由同一 timeline.json 派生。明确帧量化规则、边界半开区间及末帧行为；SRT 毫秒由采样时间转换。
- Scene 内按局部时间渲染；全局时间用于播放器与字幕导出。连续场景需要显式转场依赖。
- L1 Scene 对齐；L2 Beat 对齐（MVP 必需）；L3 关键术语 Event（MVP 必需，可手动听审确定，不强制自动 forced alignment）。不得把文字比例估算或 ASR 当作精确已验证语音时间。
- Cue source: beat_boundary / estimated / asr_aligned / manual_verified；未经听审的关键锚点待确认。
- Event 策略：anticipate（有意提前）、synchronize（同步）、reinforce（延后/保持）。存预期偏移与持续时间，默认同步容差 ±300 ms（产品建议，不是平台规定）；提前或延后按预期策略检查，偏差应展示而非强制归零。区分技术时间精度（≤一帧）和人类语义对齐。
- timeline.json 是自动生成的派生文件，不是内容编辑器。overrides.json 保存用户的事件/字幕调整、锚点听审依据（绑定音频哈希）；重新生成若锚点或相关依赖变化，旧调整标记待重审，不得悄悄复用。

最小事件记录示例（样例值）：

~~~json
{
  "id": "S06.B02.E01",
  "cue": "WMMA",
  "cue_sample": 460800,
  "cue_source": "manual_verified",
  "strategy": "synchronize",
  "expected_offset_samples": 0,
  "offset_samples": 0,
  "duration_samples": 72000,
  "animation": "matrix_core.activate"
}
~~~

每个事件记录所属 Scene/Beat、Markdown/动画源码定位、语音 revision、预期与实际计划时间、检查状态；动画端提供可检查的当前事件/视觉对象状态（实际由 renderAt 计算，不得仅回显计划时间冒充观察）。最小数据结构即可，不建通用事件平台。

## 6. Frame-deterministic SVG

- 统一动画接口 window.renderAt(timeSeconds)（局部/全局时间约定明确）、可读取事件状态；可等待字体/资源就绪，所有帧独立重建状态。不要依赖 Date.now、setTimeout、随机数、上一帧 DOM 累积。现有 SMIL 可通过 pauseAnimations/setCurrentTime 等适配，但需实际随机 seek 测试；不合格则最小改造。
- 通过 HTML Audio.currentTime 驱动 Live Preview；每次 seek/暂停/变速/逐帧均更新对应画面及字幕。离线使用 frame index / fps 驱动相同 renderAt；最终渲染等待字体与资源加载、稳定画面后截图。预览不要求所有浏览器像素一致；确定性测试限定固定 Chromium、字体、分辨率、资源和环境。
- 动画质量：Mobile First 1080×1920；可视化数学叙事、连续对象变形、数据流、原创科技漫画；每个视觉事件对应教学意义；矩阵 A 蓝、B 青、累加金色、WMMA 红、控制灰，颜色含义贯穿场景，具体可按 episode 约定。优先动画解释而非静态字幕/PPT。预留可调平台安全区，实际以手机预览为准。字幕清晰，不遮挡数学主体，不显示发音提示替换。
- 复用同一字幕绘制逻辑生成 Live Preview 和最终烧录字幕；SRT 额外导出。内嵌字幕与关键总结可分别展示，但避免相互遮挡。
- 允许导入已制作的 SVG/HTML，也允许 Coding Agent 按规范生成；外部动画作为不可信代码隔离运行、默认仅本地资源，不允许任意网络、文件或主机权限。不得自动执行 Markdown 中未授权的命令。
- 逐场景渲染视频片段，统一尺寸、帧率、编码配置、局部时间。将完整 PCM 音轨合成一次 AAC，避免分段 AAC 编码延迟。FFmpeg CPU H.264 编码优先；不得因硬件编码优化延迟视频。
- 默认输出：MP4 H.264 yuv420p 1080×1920 / 30 FPS CFR / CRF 18–20 / AAC 48 kHz / faststart / 内嵌字幕；建议全片旁白约 -16 LUFS、true peak ≤ -1 dBTP，检测并报告实际值，适当归一化但避免破坏时间。上述为产品默认而非平台强制规格。

## 7. AV Sync Inspector：预览、验核、修复

这是 P0 核心，不是事后功能；随第一段带真实声音的动画同步开发。

单一工作区：左侧/中部竖屏预览、底部可缩放/滚动的多轨时间轴、右侧事件和问题检查器；提供语音实验入口。布局按 Windows PC 操作方便设计，预览本身保持 9:16。

五条轨道共享 playhead 和同一时间坐标：
1. Beat：场景边界、节拍块、标题和审阅状态；
2. Voice：真实 PCM waveform（下采样包络）、语音与停顿；
3. Event：语义锚点、计划触发点、实际事件状态、策略及偏移，异常明显标记；
4. Animation：动作持续区间及对象；
5. Subtitle：原文、起止时间与显示状态。

必须能够播放/暂停、seek、逐帧前后、事件/问题点击跳转、Beat A-B 循环、变速、查看安全区；支持全片与单 Scene 缩放，显示当前 sample/time/frame、Scene/Beat/事件/旁白/字幕/状态。Event Inspector 可试听锚点附近音频、确认或重设语义锚点，调整偏移/持续时间和字幕时机，立即预览，撤销/重置并保存。支持有意提前或延后，不强制零偏移。显示未确认锚点、缺失事件、越界、意外字幕重叠、过期缓存等问题。不能宣称自动判断了技术语义正确性。

Live Preview 使用真实 WAV 与 SVG，不要求先渲染完整 MP4；Rendered Preview 播放实际导出的 MP4，检查编码、字幕、音轨和最终观看体验。两个预览共用同一份批准的生产输入。禁止用模拟波形、虚构事件时间、静态截图、静音视频冒充完成。草稿允许导出，用户正式发布审阅不被自动替代。

## 8. 局部重生成与缓存

按项目目录保存 episode.md、animation.html（可分 scene 文件）、audio/、timeline.json、overrides.json、build.json、scenes/、output/。无需数据库；临时文件写完校验后原子替换，失败保留最近可用产物。UI 明确显示进度/错误/可重试，禁止并发修改同一项目。

- 修改 Beat 旁白/术语/音色：只重生成受影响 WAV（全局音色变更影响全片）；重新计算时间轴；已确认未变 WAV 保留。
- Event/字幕时机/动画代码变化：无需重合成无关音频；立即刷新 Live Preview；仅渲染相关 Scene 及真正受影响的转场。
- Scene 时长变化：后续全局时间重算，局部内容未变的片段可复用；若烧录全局时间/跨场景依赖则失效。最终 MP4 重新合成。
- 缓存 key 涵盖内容、相关词典映射、模型/音色、实际 WAV 哈希、局部 timeline、覆盖、动画资源、字体/浏览器/渲染/编码参数等实际依赖。再次执行不重复生成已有效产物。发生失败或变更时 UI 明确 stale 与待审阅，不能把旧 MP4 当新输出。
- 不在公开 Git 仓库存放模型权重、API key、私有语音参考、敏感内容、大型缓存或帧；保留必要的小型测试及可公开证据。大文件本地持久保存，报告路径与 SHA256。

## 9. 实施路线：按真实产物推进

| 阶段 | 目标 / 完成证据 |
|---|---|
| RVL00 | Windows Native gfx1100 TTS 物理 smoke，先 5 条实际 WAV；真实设备、版本、时长记录；30×4 benchmark 随后完成，不阻塞首段视频。 |
| RVL01–03（一个纵向切片） | EP01 S06 四个 Beat（BF16、Wave32、WMMA、FP32），真实旁白、共享时间轴、真实波形和五轨 Inspector、局部调整、确定性渲染；生成约 20–30 秒真实竖屏 MP4（时长由实际语音决定）。先做此切片，不先铺完整框架。 |
| RVL04 | 完整 EP01 八幕问题驱动故事线；实际手机观看、两平台发布前预览、人工听审；完整 MP4。 |
| RVL05 | start.bat 和易用的 Markdown-only + 已授权 Coding Agent 制作入口；同一引擎用全新 EP02 Markdown（GPU 为什么需要这么多种内存？）完成第二部真实 MP4。 |

EP01 固定八幕：1 AI 大量 GEMM；2 CPU 为何难以单独满足海量 GEMM；3 GPU 为何适合；4 为什么线程组队 Wavefront；5 32 个线程如何分工（Tile/Fragment）；6 WMMA 工作机制；7 WMMA GEMM 为何更快；8 一张图总结。建议 2–3 分钟但不硬性固定，观察停顿由创作需求决定。CPU 能做并行 GEMM；RDNA3 Wave32 是本例而非所有 AMD GPU；普通向量 GEMM 也用 Wavefront；实际 Fragment 映射须依据 ISA；16×16×16=4096 MAC=8192 FLOPs 是指令表达计算量，不等于单周期或实际加速倍率；BF16/FP32 不代表无损。技术引用以官方资料为先：https://gpuopen.com/learn/wmma_on_rdna3/ 及 https://rocm.docs.amd.com/projects/HIP/en/latest/understand/programming_model.html 。不得把模拟演示画面冒充真机性能证据。

## 10. 验收与审阅合同

PASS / FAIL / BLOCKED / NOT_RUN（另可用 PENDING_HUMAN 表示待人审）。测试通过不是视频通过。正式发布候选需要 R01–R12 对应范围通过，未通过必须如实报告；MVP 阶段可输出草稿。

| ID | 对应要求 | 验收方法与实物 |
|---|---|---|
| A01 | R01/R03 | 真实 Markdown 导入保真、非法输入定位、SVG 可播放可 seek。 |
| A02 | R02 | Windows Native GPU 日志、真实 5 WAV；benchmark 120 WAV 与评分表（允许先产片）；专业词/数字正式听审。 |
| A03 | R04 | timeline.json、实际采样数、事件/字幕边界测试；无累积漂移，音轨不截断；技术边界误差≤1 帧。 |
| A04 | R05/R06 | 实际本地工作台录屏或截图+交互日志，真实音频、真实波形、五轨、seek/step/loop/rate、安全区工作。 |
| A05 | R07 | 故意注入一个 WMMA +1200ms 延迟，定位事件并调整，观察实际动画触发变更；保存重启复现；审阅状态失效正确。另验证 deliberate anticipate/reinforce 不被误判。 |
| A06 | R08 | 同一环境顺序/随机/重复 seek 关键帧一致（截图像素哈希或明确阈值，记录环境）；实际导出 MP4，FFprobe 分辨率/帧率/音视频轨，完整解码、无意外黑帧/截断，检查事件附近成品帧与预览。 |
| A07 | R09 | 单 Beat 旁白或事件修改，记录生成前后哈希、耗时、受影响范围；未受影响 WAV/Scene 复用，旧成品 stale；故障重启后恢复。 |
| A08 | R10 | 实际自动同步检查报告；真实人工听审、关键事件语义及手机可读性审阅，无未处理关键问题；不伪造用户确认。 |
| A09 | R08/R10 | S06 真实 20–30s 左右 MP4，EP01 完整八幕 MP4；封面、SRT、WAV、源及实际哈希；用户手机和两平台发布前预览通过才称 Publish-ready（不要求公开发布）。 |
| A10 | R11/R12 | 全新 EP02 定稿 Markdown 经已授权 Agent 与同一工作台生产实际第二部 MP4；无 EP01 专用代码路径；Windows start.bat 启动验证。 |

自动 QA 只需文件/媒体解码、ID 和时间轴一致性、事件实际状态、字体/溢出检查、确定性和缓存依赖测试。字幕时间技术对齐与语义对齐分开验核。人工验收不可由模型自封。

记录首段与完整视频实际 TTS/渲染/人工修改耗时、一次重生成耗时及复用范围；不设未经实测的速度硬门槛。最终交付需能在用户电脑打开实际 MP4 和工作台；若 ChatGPT 审阅无法访问媒体，注明证据缺口，由用户上传片段/截图/验核记录。

## 11. 持续开发闭环

PRD.md 是产品要求权威源；AGENTS.md 是研发执行纪律。用户在实际使用中提出 Bug 或需求 → ChatGPT 对照现行 PRD 判定（已有要求不满足 vs 新需求）→ 更新 PRD 版本/变更记录与 R/A 编号（Bug 也应明确复现、预期、回归验收；必要时补充澄清）→ 用户确认后提交 PRD → Windows Codex 基于该确切 commit 开发 → 提交 PR 与真实证据 → ChatGPT 进行源码/证据审阅 → 用户真机确认，修复或合并。

不要将开发实现自行修改 PRD 以迎合测试结果。变更必须明确原因、范围、非目标、验收与兼容影响；尽量只改相关条目，不无限扩展范围。用户是最终验收和合并决策人。ChatGPT 不持续后台监视仓库，用户发起审阅时核查当前 PR/HEAD 与实际证据。

## 12. 变更记录

- 2.1.0 (2026-12-12)：建立产品基线；将 AV Sync Inspector 与真实纵向切片同时交付；规定 Markdown/Beat/Event、真实中英 TTS、音频主时钟、确定性 SVG、局部重生成与真实 MP4 验收；建立 PRD-first 开发闭环。初始仓库只含 PRD.md 与 AGENTS.md。
