# Voice Design Studio — 音色资产生产工具 PRD

- 文件：VoiceDesignPRD.md
- 版本：1.0.0
- 日期：2026-12-13
- 状态：需求设计，待实现与真机/用户验收
- 产品负责人：Alex Zhang；最终音色与发布准入由用户确认
- 仓库：AIwork4me/ROCm-Visual-Lab
- 关联产品合同：[PRD.md](PRD.md) Lite 2.3.1；研发纪律：[AGENTS.md](AGENTS.md)

## 1. 产品定位与范围

**North Star：输入一段声音描述 → 听到多个候选声音 → 选出最喜欢的一位讲解者 → 固化其声音 → 验证新文案仍像同一位讲解者且术语正确 → 保存可长期复用的声音身份资产。**

为 ROCm Visual Lab 制作原创虚拟讲解者的本地、单用户、低学习成本工具。目标用户懂自己的内容、会听声音，但不一定懂 TTS、采样、模型或声学。用户无需看技术文档、写代码或手动拼 JSON 即可走完全流程。

### 1.1 与主产品的关系（重要）

主 PRD 2.3.1 明确将音色研发外置，并禁止在视频生产页面重建独立 Studio；AGENTS.md 也有相应限制。本 PRD 是用户 2026-12-13 新提出的、范围受限的独立工具需求：**同仓库、独立启动、独立页面、独立资产空间；不把 Studio 重新嵌入视频生产工作台。** 此为对旧「不做音色研发工具」约束的提议性例外，仅在本 PRD 经用户确认后适用本工具；其他主 PRD 和 AGENTS 的约束继续有效。

本次文档不直接修改 PRD.md / AGENTS.md，不改变 RVL03R、S06、A11–A13 或视频交付优先级。后续实现 PR 必须引用获批准的本文件 commit；如需调整视频生产接口（尤其 Base/Voice Clone），先提交独立、最小的主 PRD 与 AGENTS 交叉引用/兼容性修订，经用户确认后实现。禁止自行解释为主视频工作台已经支持 Base。视频研发不依赖本工具的完成；本工具可独立验收。

### 1.2 现有仓库审查与复用

以编写时 main 上读取的 [studio.py](https://github.com/AIwork4me/ROCm-Visual-Lab/blob/main/studio.py)、[voice.py](https://github.com/AIwork4me/ROCm-Visual-Lab/blob/main/voice.py)、[app.py](https://github.com/AIwork4me/ROCm-Visual-Lab/blob/main/app.py)、[studio.js](https://github.com/AIwork4me/ROCm-Visual-Lab/blob/main/studio.js) 和 [test_description_input.py](https://github.com/AIwork4me/ROCm-Visual-Lab/blob/main/test_description_input.py) 为依据；不将 README 的旧版说明当作最新产品合同。

- studio.py 已有 VoiceDesign/Base revision、generate_voice_design、create_voice_clone_prompt、generate_voice_clone、参考音频 SHA 校验、候选保存、两段 Base 试听及 freeze 逻辑，可复用经验证的最小底层能力。
- 旧设计使用固定 REFERENCE、随机 seed、固定 Chinese/temperature 0.75/max_new_tokens 560；旧录音函数强制转为 48 kHz 并限制 44 秒以内，混合旧 terms/local_terms/EXTRA；预设从 PRD 文本正则提取。以上不符合新工具的用户可输入文案、配置可控、原始 WAV 保留、长文本及已验证词典合同，不得直接搬用整套旧流程。
- voice.py 已提供 HIP GPU 检查、BF16/SDPA 路径、边界安全的 rewrite 和文件原子保存；抽取或适配共享能力，不能引入旧 CustomVoice 默认语音或改变现有视频逻辑。
- app.py/studio.js 已存在旧试听页面和后台任务机制；仅复用独立、可测试的底层逻辑，不在主工作台新增入口/依赖、不复活旧四预设、全量批量 benchmark。
- test_description_input.py 已覆盖部分长描述输入；新工具继续落实原文保存、粘贴/文件导入到实际模型 instruct 的端到端合同。
- 开发开始重新核查实际 HEAD、模型 API、运行环境与现有 PR，不以本段源码观察替代真机证据。

### 1.3 设计原则

1. 每一屏只要求用户作一个主要决定；当前步骤有一句目的、一段具体操作说明、一个主要按钮和必要的返回/保存能力。
2. 渐进披露：默认值合理、可直接生成；Temperature、Seed 可见且有短解释；采样其他参数、模型版本、GPU/日志藏在高级详情，不要求初学者理解。
3. 先听再决定：机器可检测文件异常，但不代替人的音色选择、发音或发布判断。
4. 音色描述是设计规格，参考音频是声音身份；Seed 仅帮助同条件复现，不固定跨文案声纹。
5. 软件自动处理模型切换、参考文本传递、哈希、采样率、资产版本和恢复，不让用户管理中间张量或音频目录。
6. 最小可用产品，不建通用音频编辑器、账号系统、数据库、模型训练、真人仿声、在线服务依赖、复杂多 Agent、视频编辑器或强制科研大 benchmark。

## 2. 用户旅程与状态

五步向导（始终显示进度，例如 2/5）：

| 步骤 | 用户看到的标题 | 用户主要决定 | 系统交付 |
|---|---|---|---|
| 1 | 描述你想要的声音 | 输入描述、试听文案，选择 Temperature、Seed | 同文本的 3 个真实 VoiceDesign 候选 |
| 2 | 挑选你最喜欢的声音 | 听 A/B/C，选择一位或继续生成 | 选中的原始参考 WAV 与生成记录 |
| 3 | 固定这位讲解者的声音 | 确认参考录音、实际朗读文本及名称 | Base 可复用条件资产、首段克隆试听 |
| 4 | 用新文案验证 | 试听新文本、判断同一人/术语/自然度 | 短/长/回归验证与人工验收记录 |
| 5 | 保存你的专属声音 | 确认名称及保存位置 | 版本化、可导入、可复验的声音身份包 |

状态：DRAFT → DESIGNING → CANDIDATES_READY → CAST_SELECTED → IDENTITY_READY → REVIEW_PENDING → APPROVED → EXPORTED。RUNNING/FAILED/CANCELLED 是任务状态，与资产状态分开。失败回到最后一个已完成步骤；保存草稿、返回、重试、关闭重开后继续，不能丢掉候选和听审。修改描述、参考音频或模型时创建新 revision，旧版不覆盖；相关下游结果标记 STALE，需重新确认。改回旧快照可恢复已绑定的证据。已批准与已导出独立，不因导出失败撤销原批准。用户可保存未批准候选，但不允许标为正式资产。

## 3. GUI 总体设计

独立 localhost 页面与启动入口（建议 voice_design.bat），复用 Python/FastAPI + 原生 HTML/CSS/JS。默认浏览器打开；不引入新的框架。宽屏主栏约 760–960px，顶部进度、当前页面一张主内容区、底部「上一步」「保存草稿」「下一步/主要操作」。步骤可折叠回看摘要；默认不出现复杂多栏、多轨时间轴、全屏日志或调参矩阵。可键盘操作、清楚的焦点、标签和错误文本；不用颜色作为唯一状态提示。

页面文字使用中文，技术词保留英文（Temperature、Seed、Voice Description），支持原文多行中英文输入。首次打开展示「从描述到可复用声音，共五步。你只需要描述、试听、确认；其他操作由工具完成。」设备准备状态只显示可执行信息，如「已发现 AMD GPU」「Base 尚未准备，前两步仍可继续」。高级技术信息默认折叠。

## 4. 逐功能要求（P0）

### VD01 — 第一步：描述你想要的声音

引导文案：「用自然语言描述你希望的讲解者。可以写年龄感、音色、语言、语速和表达风格。不需要懂声学。我们用同一段文案生成三个不同候选。」

默认显示：

| 输入项 | 默认与行为 | 就地提示 |
|---|---|---|
| Voice Description | 空白或显式选择 F01 示例；粘贴/UTF-8 文件导入、可编辑多行 | 写下你希望听到的声音，例如温暖、知性、沉稳 |
| 试听文案 | 预填约 15–30 秒中英混读短稿，可编辑/导入 | 同一段话才能公平比较不同声音 |
| Temperature | 默认实装 checkpoint 有效值（若为 0.9 则显示 0.9）；支持数值/滑块、恢复默认 | 越高通常变化越丰富；越低通常更集中，不保证固定声音 |
| Seed | 默认「自动生成」，可改固定整数 | 记录随机种子有助复现同一次实验，不保证换稿仍是同一人 |
| 发音词典 | 默认内置已确认 V1.8.0，可选导入其他已确认词典；展示版本 | 字幕保持原文，朗读时自动修正已确认术语 |

高级折叠：候选数量默认 3（允许 1–5；新手推荐 3），Language 默认 Auto（与实际有效默认区别如实显示），实际模型/精度/后端、Talker 与 SubTalker 采样设置、原文与朗读文案差异、日志。第一屏显式展示 Temperature 和 Seed，其他参数不成为必填项。若当前模型有效默认与 UI 示例不一致，以实际配置为准；不声称 0.9 是所有版本的默认。

「生成 3 个候选」：一次加载 VoiceDesign，默认分别执行 3 次同文同描述的独立生成（不因相同固定 seed 产生三个假候选）。自动 seed 为每个候选分配并持久记录；固定 seed 以用户值为第一个，后续派生不同 seed（明确预览 seed 列表；单次精确重试使用对应原 seed）；seed 范围按实装后端校验。只改变 seed 的 A/B 候选保持其他有效配置相同。若实际 batch 方式不同须记录，不混称独立实验。复现按钮固定原文本、描述、seed、模型和有效参数，结果差异如实报告。

原样保存描述和输入文字，不设任意 260/1000 字符上限，不 trim 有效原文，不静默截断。空白校验只用于拒绝空值；模型上下文不足时明确说明实测限制，保留输入。试听稿太长时建议缩短或选择长文本验证，不能自动重写。使用实际接口推导 max_new_tokens，检测截断。

### VD02 — 第二步：人工选角

引导文案：「先听完 A、B、C，选出你最愿意长期听的那位。它们使用相同的文字和声音描述，可能听起来像不同的人。」

三个简洁音频卡：候选 A/B/C、播放/暂停/进度、真实时长、实际生成状态、「我喜欢这个声音」。同一时刻只播放一个音频；可切换原始音频与等响度试听副本，默认等响度（若无法生成，则说明并播放原音）。试听副本不得代替参考原始 WAV。允许可选简短反馈（自然、知性、吸引力、发音问题），不强制复杂七维评分。Seed、实际 RTF、采样细节折叠。选角前提醒检查完整试听；禁止自动评选或假造评分。

按钮：「生成更多候选」（保留旧音频、相同配置追加新 seed）、「调整描述」（创建新实验）、「选定并继续」（用户明确选择有效、已试听确认的候选）。试听不满意可以无限合理迭代，资源和磁盘限制需透明；不自动删除历史。

### VD03 — 第三步：声音身份固化

引导文案：「现在你已经选定一位讲解者。我们将这段声音作为参考，让她去读新的文字，看看还能否保持同样的声音。」

显示已选原始音频、实际朗读文本、参考音频来源（仅工具生成的原创合成声音）和「这段声音清晰完整、文字与实际朗读一致」确认。名称可填 F01 或自定义；若参考发音有误、漏读或文字不一致，返回第二步重选/重生，不用错误转录强行克隆。参考必须完整、无严重噪声/削波/截断；长度依据实际 Base 接口与真实音质，建议短而完整的自然段，不以未经验证的硬阈值拒绝。

系统自动切换至 Qwen3-TTS-12Hz-1.7B-Base，按真实接口调用 create_voice_clone_prompt(ref_audio, ref_text)；默认含参考音频和文本的 ICL 路径（若实装支持），不默认 x_vector_only_mode。ref_text 必须对应实际参考中朗读的 spoken_text（允许用户更正准确转录并留审阅记录）；display_text 仍单独保存。Base 和 VoiceDesign 不应同时常驻造成不必要 OOM；释放模型/显存再加载。若 Base 未准备，提示模型大小/可用磁盘/缓存位置和「准备模型」操作，允许保存及以后继续；不得假装已固定声音或阻塞 VoiceDesign 前两步。

保存 reference.wav 原始采样率、ref_text.txt、原始描述、词典快照、模型 ID/revision、有效配置和哈希。可缓存经安全格式保存的条件张量及兼容元数据；不可依赖跨版本不稳定的 pickle/任意可执行反序列化。首版权威资产是 WAV+文本+清单，可重建 clone prompt；缓存无效时自动重建并提示。通过 generate_voice_clone 生成一段与参考不同的新文本；用户试听后才能进入完整验收。固定身份不等于保证逐样本相同或发音正确。

### VD04 — 第四步：新文案与术语回归

引导文案：「让这位讲解者读三段不同的文字。先听声音是否还是同一位，再听发音和节奏。如果不满意，我们只修复有问题的部分。」

默认按顺序生成和展示：短篇品牌/叙事（约 20–30 秒）、技术教学（约 60 秒）、全量术语长文（约 180 秒，以实测为准），都使用同一固定身份和字典。支持用户自定义新稿、单段重试、查看参考与当前音频对比。至少两段不同于参考的真实 Base 新稿，不允许重放参考冒充新生成。短/长测试至少覆盖 31 个术语和停顿（详见附录）；实际长度/覆盖统计展示。长稿首先单次合成测试，资源/模型限制时保留失败记录并支持自然语义分段，不丢字、不冒充单次合成；记录各段原文、实际输出与拼接点，审阅段间音色。

每个音频用户只需回答三个明确问题：「还是同一个人吗？」「中文自然、愿意继续听吗？」「专业术语和停顿正确吗？」选项：是/需要优化/未试听。语义停顿另有明确确认；专业术语清单可展开逐项正确/读错/未测，支持用户主动确认全选，但未覆盖或未听到的项不允许批量通过。术语每次出现都应正确，漏读计失败。用户可记录问题对应片段或时间、候选拼写和说明。可选高级评分（自然度20、知性15、沉浸20、混读10、节奏10、音色一致性15、感染力10；总分100，建议≥90，未评分不造分）。可选独立 speaker embedding、F0、语速与 ASR 指标作为辅助，不代替人的判断；没有独立声纹模型不阻塞基础流程。

提供「术语修正」子流程，仅出现问题时展开：原词→候选输入→同上下文 A/B 短试听→用户确认→新词典 revision；禁止自动批准未验证映射，保留字幕原文。正式词典更新后，受影响朗读和相关审阅标记 STALE，执行对应回归；换参考/模型则完整复验。既有在线 V1.8.0 仅为输入基线，不自动给本地 Base/其他音色标 PASS。与参考不一致优先回第三步检查参考及文本，必要时重新选角；不得用降低 Temperature 或固定 Seed 冒充身份固化。

### VD05 — 第五步：保存声音身份资产

引导文案：「你已经选择并验证了一位讲解者。为她起个名字，以后制作视频时可以直接使用这份声音资产。」

默认名称由用户确认（如 F01 · 知性科技纪录片女声），可填用途与简短备注。展示已通过/待验证摘要、模型、词典版本、参考录音；状态清楚。按钮「保存正式声音」「存为草稿」「打开资产目录」「导出资产包」。正式保存须确认名称、参考哈希一致、两段不同新稿的同一人/自然度通过、全量术语和停顿人工通过、长文本无未解决关键问题。质量评分如启用，低于建议目标需明确说明并复审；不能自动批准。未达到门槛可保留草稿。

声音包不含模型权重，不含密钥、不自动上传。版本不可变；复制/迁移到另一台设备时校验模型兼容和哈希，必要时重建 prompt 并要求目标设备复验。导出已批准与草稿均能清楚区分。资产库只需搜索/列表、试听参考、查看状态、使用、复制新版本及明确归档，删除需确认且不破坏已引用项目。

## 5. 资产与视频生产集成合同

建议目录（相对路径，可由项目现有规范调整）：

    voice_assets/
      <voice_id>/<revision>/
        manifest.json
        voice_description.txt
        reference.wav
        ref_text.txt
        reference_display_text.txt
        pronunciation_dictionary.json
        generation_config.json
        review.json
        samples/
        SHA256SUMS.txt

manifest 至少含 schema_version、voice_id、revision、name、status、reference_sha256、ref_text_sha256、description_sha256、dictionary_sha256、VoiceDesign/Base model id/revision、有效参数、实际设备/后端、证据和创建时间。记录所有相对文件路径与 SHA256。使用 JSON/UTF-8/WAV，原子写入、拒绝路径越界、重复键、缺失/损坏资产；禁止执行导入内容或加载不可信序列化对象。导出 zip 可选，需防路径穿越且不自动覆盖。大文件、私人参考、运行缓存不提交公开 Git；输出本地路径、哈希与可公开的小型证据。

两种明确不同的交付：

- **Voice Design Specification**：voice_description.txt + pronunciation_dictionary.json。兼容当前主 PRD 的外部资产导入。UI 标明「此导出只复用描述/发音，不能保证固定人物声音」；不能把它命名为已固化身份的生产包。
- **Voice Identity Asset**：上述完整包，使用 Base 克隆固定参考声音。独立工具可导入/重建并实测新文本；真正接入视频工作台必须另行批准主 PRD 的 Base 生产消费接口。未接入前标记「已在声音工具验收，视频生产集成待实现」，不声称主工作台能消费该包。

未来最小生产接口（仅提议，不属本 PRD 的强制实现）：视频工作台只新增声音资产选择/导入，不增加选角和调参页面；固定 Base 参考、字典及有效配置；每个 Beat 使用同一声音身份 revision；缓存 key 绑定模型/身份/朗读文本/有效参数；改词典只重生成命中 Beat，改身份需整体重生成与语义锚点重审，遵循 R14/A12；旧 VoiceDesign 生产仍可用，不强制用户安装 Base。

## 6. 发音基线与 F01 示例

以下是用户既往在线 F01 人工试听记录（31/31 项术语 + 1 项主观停顿，不是当前本地 Base 或跨文案稳定性结果）。内置示例与词典可一键载入，不锁定唯一声音，也不重新引入四种预设。每个新声音独立验收。

词典 V1.8.0：

~~~json
{
  "version": "1.8.0",
  "strategy": "minimal_correction",
  "validated_voice": "F01",
  "validation_level": "human_listening",
  "preserve_subtitle_original": true,
  "replacements": {
    "ROCm": "Rock 'em",
    "NVIDIA": "Nvidia",
    "Warp": "warp",
    "SIMD": "sim dee",
    "HIP": "hip",
    "Kernel": "kernel",
    "Triton": "triton",
    "GEMM": "gemm",
    "Radeon": "Ray-dee-on"
  },
  "verified_passthrough": [
    "GPU", "AMD", "RDNA 3", "BF16", "FP32", "Wavefront",
    "WMMA", "MFMA", "FP16", "CDNA", "VGPR", "SGPR", "LDS",
    "SDPA", "FlashAttention", "Token", "Transformer", "Softmax",
    "Query", "Key", "Value", "Ryzen"
  ],
  "verified_prosody_rules": {
    "AMD RDNA 3": "AMD，RDNA 3"
  },
  "verified_alternatives": {
    "GEMM": ["gem"],
    "Radeon": ["Ray dee on"]
  },
  "rejected_alternatives": {
    "GEMM": ["jem"]
  },
  "untested_alternatives": {
    "Radeon": ["radeon", "Raydeeon"]
  }
}
~~~

规则：区分大小写、完整术语/ASCII 标识符边界、长词优先、单遍不递归，中文邻接可命中。仅从原文生成 spoken_text 一次，避免对已转换内容再次处理；保存实际命中、原文/朗读差异和版本。不得静默合并旧 EXTRA/terms.json/local_terms.json 或应用未验证候选。支持当前主 PRD 的平面映射与明确版本化 schema；导出兼容平面映射时须包含九条替换和一条停顿、避免冲突，保留完整元数据副本。没有实测停顿毫秒值，不将主观验收冒充 200ms 测量。

### 6.1 F01 V4.0 Voice Description（用户确认，原文复用）

A sophisticated female science documentary narrator in her early thirties, with a warm, silky, resonant mid-to-low register voice.

She is a native Mandarin Chinese speaker with fluent, natural American English pronunciation. Her voice conveys intelligence, warmth, curiosity, and the quiet confidence of an experienced technology educator.

She speaks as if personally guiding the audience through a fascinating scientific discovery. Her narration is immersive, conversational, and intellectually engaging, with subtle emotional variation, meaningful pauses, and natural emphasis on important concepts.

She switches effortlessly between Mandarin Chinese and English technical terminology, maintaining clear articulation and natural pronunciation. Preserve distinct rhythmic boundaries between company names, architecture names, and technical concepts.

Use a comfortable, moderate speaking pace, with gentle breathing, natural sentence transitions, and consistent vocal identity.

The listening experience should resemble a premium science documentary: elegant, intelligent, intimate, trustworthy, and captivating.

Avoid robotic reading, news-anchor delivery, commercial advertising, customer-service tones, excessive sweetness, exaggerated emotion, and unnatural pauses.

### 6.2 默认试听与回归文案（显示原文，由词典转换）

选角短稿：
你有没有想过，我们的个人电脑，也可以成为一个人工智能实验室？借助 AMD Ryzen 处理器、AMD Radeon 显卡，以及开源 GPU 计算平台 ROCm，我们可以一起探索人工智能背后的计算原理。

新稿 A：
当我们向人工智能提出一个问题时，电脑内部究竟发生了什么？今天，我们一起走进 GPU 的内部。借助 AMD 的开源 GPU 计算平台 ROCm，让我们看看，数字如何通过并行计算，逐渐转化为人工智能的能力。

新稿 B：
假设我们面前有两个矩阵，A 和 B。取出 A 的一行，再取出 B 的一列，将对应数字相乘，然后把结果加起来。看起来很简单，对吧？在 AMD RDNA 3 架构中，GPU 可以通过 WMMA 指令，让一个 Wavefront 中的多个线程协同完成矩阵乘加运算。我们可以使用 BF16 或 FP16 格式作为输入，并采用 FP32 格式进行累加。在 AMD CDNA 架构中，MFMA 指令也为矩阵计算提供了硬件支持。借助 ROCm，我们可以使用 HIP 编写自己的 GPU Kernel，探索 GEMM 的性能极限。

新稿 C（全量回归；实际时长由输出决定）：

你有没有想过，当我们向大语言模型提出一个问题时，那些看似富有智慧的回答，究竟是如何产生的？

今天，让我们一起走进 GPU 的内部，从最基本的计算原理开始，探索人工智能背后的技术奥秘。

首先，我们需要理解 GPU 为什么擅长并行计算。在 AMD GPU 中，一组协同执行的线程被称为 Wavefront。在 NVIDIA GPU 中，类似的线程组织方式被称为 Warp。通过 SIMD，也就是单指令多数据的执行机制，GPU 可以高效地对大量数据执行相同类型的运算。

如果我们将目光进一步聚焦到矩阵计算，就会发现一个非常有趣的现象。在 AMD RDNA 3 架构中，WMMA 指令能够让多个线程协同完成矩阵乘加运算。而在 AMD CDNA 架构中，MFMA 指令也为高性能矩阵计算提供了硬件支持。为了在计算效率与数值精度之间取得平衡，我们可以使用 FP16 或 BF16 格式作为输入，并采用 FP32 格式进行累加。

不过，拥有强大的计算能力，只是故事的开始。数据能否及时到达计算单元，同样决定着 GPU 的实际性能。在 GPU 内部，VGPR 用于存储向量数据，SGPR 用于存储标量数据。同一个工作组中的线程，还可以通过 LDS 共享数据。当开发者合理利用这些硬件资源时，就有机会减少对外部显存的访问，让计算单元更加高效地工作。

那么，我们该如何将这些硬件能力转化为实际的人工智能应用呢？借助 AMD 的开源 GPU 计算平台 ROCm，我们可以使用 HIP 编程模型，编写自己的 GPU Kernel。我们也可以借助 Triton，更加专注于计算逻辑、数据分块与访存优化。

接下来，让我们把这些知识应用到大语言模型中。当 Transformer 模型生成一个新的 Token 时，GPU 内部需要完成大量的矩阵运算。其中，GEMM 就是一种非常重要的核心计算操作。除此之外，注意力机制也是大语言模型的关键组成部分。

在 SDPA 中，我们首先计算 Query 和 Key 之间的点积，再进行缩放，并通过 Softmax 得到注意力权重，最终对 Value 进行加权求和。通过这个过程，模型能够根据上下文，确定哪些信息值得重点关注。FlashAttention 则进一步优化了注意力计算的数据访问方式，通过数据分块减少 GPU 外部显存的数据读写。

从最基础的线程协作，到矩阵运算，再到复杂的大语言模型推理，我们看到的是一条紧密相连的技术链路。

今天，无论是搭载 AMD Ryzen 处理器的人工智能电脑，还是配备 AMD Radeon 显卡的高性能工作站，都可以成为我们探索人工智能的实验室。借助 ROCm，每一位开发者都有机会深入理解这些计算原理，并尝试优化自己的人工智能应用。

当你真正理解了数字如何在 GPU 内部流动，也就逐渐打开了通往高性能人工智能计算的大门。而这，正是我们一起探索 GPU 技术最令人着迷的地方。

## 7. 工程与质量要求

- Windows Native，优先真实 Radeon 8060S/gfx1151；其他经实际验证可运行的 AMD GPU 同样准入，不固定型号；复用现有 ROCm/HIP/PyTorch 及 Qwen3-TTS-ROCm 经验。记录设备、驱动、运行时、模型 revision、精度和实际放置；真实 HIP/GPU 运算与模型执行证据必需，不能仅凭 is_available 或把 CPU/远程回退算 PASS。
- 模型使用官方 Qwen3-TTS-12Hz-1.7B-VoiceDesign 与 1.7B-Base 实装 API；模型准备按需，不强制装 CustomVoice。支持本地离线已有缓存；未经明确用户操作不下载模型、不上传语音或文案。参考 [Qwen3-TTS 官方仓库](https://github.com/QwenLM/Qwen3-TTS)、[项目依赖经验](https://github.com/AIwork4me/Qwen3-TTS-ROCm)；开发以实际安装版本的签名、默认配置和模型能力为准。
- 单工作区串行 GPU job，防重复提交；任务 ID、真实阶段/已完成数量、实际耗时、取消/失败状态，无法安全中断时说明并在安全点停止。重启恢复已完成候选；不因一个失败删除其他结果。不伪造精确进度或 ETA。
- 原始音频按实际输出采样率保存（通常 24 kHz，实测为准），单独生成等响度试听副本，不能强制旧 48 kHz 或 44s 上限。真实 WAV 解码、采样数、时长、有限值、静音、削波、疑似截断/结束状态检查；异常提示具体处理方式。ASR 只辅助检查漏读/重复，不判断所有术语读音。
- 性能默认折叠：模型加载时间与合成时间分开，实际音频秒数、生成耗时、RTF=耗时/音频时长、实时倍速=音频时长/耗时、峰值分配/保留内存（APU 统一内存不可混用）；不设未实测的速度硬门槛。每候选独立记录有效配置与 seed；同 seed 同输入复现测试不承诺跨版本/设备逐位一致。
- 资产本地持久化、原子提交；任务可恢复、不可变批准快照、失败不覆盖旧资产；UI 显示准确状态。localhost 绑定，校验请求与路径，音频仅由合法资产 ID 读取；不暴露任意文件；不接收真人声音克隆。保留生成合成声音的来源信息。
- 输入保真：999/1000/1001/4096/10000 Unicode 字符、多行、首尾空白、中文英文混排；网页粘贴和 UTF-8 导入，保存/重启/实际模型 instruct 一致。真正模型限制与导入能力分开报告，不能以 mock 代替 GPU 通过。
- 简洁设计不等于删掉错误提示：用户只看到问题、原因的通俗说明及下一步（例如「显存不足，已保留前两段。关闭其他 GPU 应用后重试失败段」），详细日志可展开/复制。

## 8. 逐功能设计理由

| 功能 | 为什么这样设计 |
|---|---|
| 五步向导 | 将生成、选择、声音身份、验证、资产保存的不同决策拆开；新手在每一步知道做什么、为何做、做完得到什么。 |
| 默认示例与 Temperature/Seed 就地解释 | 不会写 prompt 的人可以从示例开始；懂技术的人仍可控制变量，无需看全部采样参数。 |
| 同一短稿 3 个候选 | 让声音本身成为主要变量；低成本找到喜欢的讲解者，避免提前生成大量长文。 |
| 试听与选择分开 | 不用算法代替用户审美；相同响度减少响度偏好，原始音频保证参考真实。 |
| Base 固化与参考文本确认 | 语言描述不能唯一确定声纹；真实参考提供声音身份条件，正确转录降低 ICL 内容错配。 |
| 短→技术→长文新稿 | 对不同文案、连续术语与跨段身份进行逐级验证，既省算力又能发现生产风险。 |
| 词典只在错读时展开 | 31 项基础成果可复用；平常不用管理词典，出现具体问题才进行有证据的最小修正。 |
| 简单人工问题与高级评分分离 | 用户容易完成真实听审，研究人员仍能深入量化；不把复杂评分当工作流必填。 |
| 导出版本化身份包 | 用户选择一次可跨项目复用；哈希、参考、配置及审阅可追溯，升级失败可回退。 |
| 独立入口与双出口 | 避免污染视频生产 UI，不让 Base 成为主项目新硬依赖；既兼容现在的描述导入，又明确未来身份包消费条件。 |
| 断点续做/清楚错误 | 新手遇到模型缺失、OOM、合成失败知道怎么继续，不丢失已付出试听和生成成本。 |

## 9. 验收合同

状态 PASS/FAIL/BLOCKED/NOT_RUN/PENDING_HUMAN。工程通过、用户声音认可、正式资产准入、视频集成是四个独立状态。

| ID | 功能 | 必须提供的验收证据 |
|---|---|---|
| VA01 | VD01 | 真机启动 GUI；填写/载入 F01 示例，默认直接开始；Temperature 与 Seed 实际进入模型调用；同一文案 3 个真实 GPU WAV、不同 seed；记录真实参数、时长、哈希、失败状态。 |
| VA02 | VD01/VD02 | 同输入同 seed 至少 2 次、不同 seed 至少 3 次，比较音频及实际配置；不要求 bitwise，报告实际相同/差异；A/B 切换、进度、继续生成、返回不丢数据、原 WAV 与试听副本分别校验。 |
| VA03 | VD03 | 人工选择真实候选、确认准确 ref_text；Base 真机 create_voice_clone_prompt + generate_voice_clone，至少一个不同文本实际可播放 WAV，重启重建条件；破坏参考哈希/错 revision 明确拒绝，不自动降级。 |
| VA04 | VD04 | 真实 Base 短/技术/长稿，实际覆盖 31 项术语及停顿；人审表默认未测，逐项提交；不同文案至少两段，长稿完整或明确分段；词典失败修正流程和受影响审阅失效；未通过不可正式保存。 |
| VA05 | VD05 | 草稿/正式保存区别、版本不可变、导出/导入到另一临时工作区，SHA 校验，重新加载生成新稿；未批准资产不能标 APPROVED，模型兼容失败能恢复。兼容描述/词典导出在当前消费格式中验证；不宣称 Base 视频集成已完成。 |
| VA06 | 全流程 | 从零启动→使用 F01 示例→3 选 1→固化→新稿验证→保存，由至少 3 位未使用过本工具的目标用户实测（产品验收目标）；至少 3/3 不查文档、不使用 CLI、不需人工代操作完成；记录卡点与用时，首候选开始操作目标≤2分钟（不含模型准备/推理）；未做可用性测试标 PENDING_HUMAN，不宣称零学习成本已证实。 |
| VA07 | 健壮性 | 中途中断/重启、模型缺失、模拟和真实可复现错误（若有）、重复点击、无效词典、长描述输入、非递归边界及原文保真、坏文件/不可信路径拒绝；已完成候选仍在。 |
| VA08 | 回归 | 主工作台不新增 Studio 入口、不改变其模型依赖；现有相关测试与至少既有可运行 S06 预览/生产路径回归，硬件或外部资产阻塞如实记录；独立工具不得阻塞视频主线。 |
| VA09 | 人工准入 | 用户实际确认参考声音、两段不同新稿的身份一致性及自然度、31项+停顿和长稿完整性；所有必需项 PASS，才可 APPROVED。没有人审只可 PENDING_HUMAN。 |

跨文案重复稳定性进一步测试（P1）：固定身份的相同稿重复 5 次、九条修正规则各至少 3 个上下文；独立说话人模型、F0 等可选科研报告。不得以未做完扩展研究阻塞初次试听/草稿保存；需要声明更强生产级稳定性时必须提供对应实测与用户验收。任何真实错误不得通过删除测试、自动标 PASS 或更改验收规则规避。

## 10. 实施优先级与非目标

- VDS00：读取批准 PRD/AGENTS 与最新代码，核查 GPU 和模型；列出复用边界，保持主线不变。
- VDS01：独立启动 + 第一步/第二步真实 VoiceDesign 纵向切片；先让用户听到三段真实音频，VA01–02。
- VDS02：第三步 Base 固化、新稿试听、断点恢复，VA03。
- VDS03：第四步词典回归与人工门禁、第五步资产包导入导出，VA04–05。
- VDS04：端到端新手实测、故障恢复、主线回归，VA06–09；交付 START_HERE、真实证据、可运行 GUI、用户试听路径。
- P1：跨语境重复稳定性、可选独立声学指标与额外模板；后续另行批准主视频生产 Base 消费集成。没有通过 VA 不宣布生产就绪。

每个实现 PR 有真实运行证据、实际 WAV 路径和哈希、设备/参数日志、可用 GUI 截图或录屏、测试结果及待人审事项。不要先构建庞大平台；不要以 mock WAV 或绿色 CI 代替实际音频。Evaluation Before Implementation，先在现有 AMD GPU 栈上评测，再最小实现与回归。

## 11. 变更记录

- 1.0.0 (2026-12-13)：新增独立声音设计工作室需求，五步向导、原创声音选角、Base 身份固化、发音与新稿回归、可移植资产与明确视频消费边界。纳入 F01 V4.0 和 V1.8.0 人工试听基线。仅文档提案，不代表已经实现或通过真机验收。
