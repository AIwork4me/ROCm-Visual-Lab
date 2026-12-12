# AGENTS.md — ROCm Visual Lab

> 适用于在 Windows 真机上开发本项目的 Codex、Claude Code 及其他 Coding Agent。产品权威源为根目录 PRD.md（初始版本 Lite 2.1.0）。本文件约束研发行为，不替代产品需求。

## 1. 目标与职责

- 用户（Alex Zhang）负责选题、实际体验、产品变更确认与最终发布/合并决策。
- ChatGPT 负责维护经用户确认的 PRD、评审需求与代码/证据、提出修复意见。Windows Codex 负责实现、真机测试、交付实物并提交 PR。
- 每次开发先读取最新 PRD.md 和 AGENTS.md，记录基线 commit、PRD 版本、涉及 R/A/RVL ID。发现冲突优先遵循用户确认的最新 PRD，不能为了实现方便擅自降级需求。
- 本项目唯一产品目标是个人技术布道视频生产：已定稿 Markdown → 中英真实旁白 → SVG/字幕同步 → Inspector 验核/局部修复 → 可播放竖屏 MP4。不是 LivingCourse 式课程平台。

## 2. 四条研发铁律

1. **Video First**：无实际可播放且含真实音轨的 MP4，不得宣称视频生产完成。先纵向切片，后扩展。
2. **Preview Before Render**：真实 WAV 驱动 SVG/字幕 Live Preview，在完整高清视频渲染前即可检查音画语义同步。预览与成品共用时间轴和渲染逻辑。
3. **Inspect Before Fix**：关键教学事件必须可定位、可观察、可试听、可调整；先复现、诊断、最小修复，再回归验证。
4. **Regenerate Only What Changed**：保留已审阅的真实 WAV 和有效场景缓存；只重算受影响部分，必须诚实处理跨幕依赖、过期审阅和最终 MP4 重组。

## 3. 开发顺序：实物优先

- RVL00：Windows Native RX 7900 XTX + ROCm 10.2 目标栈。先记录设备与依赖、真实 GPU 运算、5 条混读 WAV，试听确认可用旁白。复用 Qwen3-TTS-ROCm 的官方 API 经验；不得把 Linux gfx1100 证据或 CPU 回退当 Windows PASS。
- RVL01–03：作为同一个纵向切片实现真实旁白、采样主时钟、四 Beat WMMA 场景、五轨 AV Sync Inspector、事件偏移修复、确定性 SVG 和约 20–30 秒真实 MP4。禁止先建全套框架再做首段视频。
- RVL04：完整八幕 EP01 MP4。通过工作台审阅、真实音频听审与手机预览；待用户确认项如实标记。
- RVL05：双击 start.bat 启动、已授权 Coding Agent Markdown-only 入口；用全新 EP02 真实生产第二部 MP4，证明复用。
- 30×4 TTS benchmark 按 PRD 完成，但 5 条真实 smoke/首场景合格后立即做视频切片，不等待全量 benchmark。
- 每次任务在当前阶段取得实际可验证产物。遇到阻塞，给出错误原文、环境、复现方式、已尝试最小修复与下一项可继续工作；不要无限研究或承诺后台完成。临时替代后端须用户授权并清楚标识。

## 4. 技术约束与工程减法

- Windows Native 优先，记录实际 ROCm/PyTorch/HIP 版本、设备、显存与运行时证据。只修改本项目允许范围内的依赖；不要随意卸载用户驱动/全局软件或升级无关项目。
- Python + FastAPI、原生 HTML/CSS/JS、Qwen3-TTS 官方 Python API、SVG、Playwright/Chromium、FFmpeg/FFprobe、本地文件。最少文件、最少依赖、最小 API。绑定 localhost；安全处理上传路径，隔离外部 HTML/SVG 及 Coding Agent 生成代码，默认本地资源。禁止自动执行 Markdown 中的命令、泄露凭证、默认上传内容或参考音频。
- 不引入 Docker、数据库、Redis、Celery、多 Agent 平台、React/Electron、Remotion/Manim、课程设计模型、通用剪辑系统。新依赖必须对应真实阻塞、说明替代方案及用户收益；重大架构变更先走 PRD 变更流程。
- 以真实语音采样数建立唯一时间轴；48 kHz PCM / 30 FPS 对应 1600 samples/frame。区分 Scene/Beat/Event/Frame、局部与全局时间、预期锚点和实际事件状态。字幕采用原始术语，发音替换仅用于 TTS。
- renderAt 必须无前帧依赖，支持随机 seek；固定环境下检测代表帧重复性。禁止把帧截图间隔或实时录屏冒充确定性渲染。真实波形从 WAV 生成，事件状态从真实动画渲染获得，不回显计划冒充实测。语义锚点注明来源；estimated/ASR 不是 manual_verified。
- 保留有意 anticipate/reinforce 的教学节奏；默认偏移容差只用于相应同步策略。可调整事件、字幕、循环、逐帧、定位源码；无需通用视频剪辑器。
- 先 CPU H.264 编码，GPU 用于 TTS。不开展 TTS 训练、实时性能或硬件编码优化研究，除非用户批准新的 PRD。
- 无必要不改动上游仓库。固定可复现依赖，禁止把模型、私有音频、密钥、大型缓存提交到公开仓库。

## 5. Definition of Done 与测试纪律

每项需求必须用 PRD R01–R12 / A01–A10 映射实际测试及产物。最少覆盖真实 Markdown 解析、TTS、时间轴边界、音画预览、事件可观察性、持久化、随机帧确定性、媒体解码、局部重生成及第二期复用；测试数量不是目标。

- 对每次 Bug 先记录复现、实际/预期、根因和最小改动，再添加针对性回归。修正 +1200ms 的 WMMA 错位时必须观察真实画面变化、保存重启验证；不是仅修改 JSON 或测试断言。
- Windows 真机结果必须附真实环境与日志；单测、模拟 Provider、mock 波形、空音轨、静音 MP4、静态图、其他 GPU/OS 的证据不可代替真实验收。
- 每次媒体交付实际打开并完整解码；FFprobe 验证视频/音轨、帧率、分辨率、时长、字幕和实际音频。检查事件前/中/后帧。保存真实文件位置与 SHA256；必要时提供小型可公开预览/证据，或由用户直接上传媒体。
- 结果状态使用 PASS / FAIL / BLOCKED / NOT_RUN / PENDING_HUMAN。不要跳过失败、伪造人工确认、宣称未运行的测试通过。技术 QA 不等于听审、语义同步或手机发布审阅。人工确认由用户真实完成，未确认只能标草稿/候选。
- 记录 TTS、渲染、重生成、人工投入的实测耗时及缓存复用范围，不设置未经批准的性能门槛。无需为报告写过多框架；证据以可复现为主。

## 6. PRD-first 开发闭环

### 6.1 产品变更

PRD.md 为产品合同。Windows Codex 不得自行重写 PRD 或 AGENTS 来适配已有代码、绕过验收或改变非目标。发现需求缺陷/歧义时，提交问题及可选方案，不擅自改变用户已确认行为。

用户反馈 → ChatGPT 对照现有 R/A 判定 → 如需变更，先升级 PRD 版本、记录问题/新需求、复现/预期、范围、验收、兼容性 → 用户确认并提交 PRD → Windows Codex 拉取并基于精确 commit 实施。

已有要求不满足属于 Bug，不需要为了每个内部实现细节扩展产品范围；但须记录对应验收与回归。如用户指定先改 PRD，则等最新 PRD 确认再实现。若新功能超出范围，先更新 PRD，不抢跑。

### 6.2 Git 工作流

- 开始前检查 git status、当前分支、远端 main、最新 PRD 版本和 commit；不覆盖用户未提交修改。初始仓库仅 PRD.md / AGENTS.md，后续实现文件由 Windows Codex 按实际需要创建。
- 从最新批准基线建立 feature/fix 分支（例如 feat/rvl-vertical-slice 或 fix/event-offset），小步提交；不在 main 直接提交实现，不 force-push、不删除他人分支、不自动合并。
- 一个 PR 聚焦一个可验收纵向成果或一个明确 Bug/功能；可以 Draft PR 持续提交证据。若 PRD 在开发中更新，说明影响并与最新基线对齐，重新运行受影响验收。
- 变更 PRD 和实现尽量分离，使需求变更先于实现，可追溯。PRD 更新须保留版本及变更记录；不将失败的验收删除或改弱。
- 交付后提供 PR URL、精确 HEAD、涉及需求/验收 ID、实物路径/哈希、证据与未完成事项，邀请 ChatGPT 和用户审阅。评审意见按实际代码和证据修复后重新验证；最终合并由用户决定。

### 6.3 PR 交付报告（直接在 PR 正文使用）

    PRD version / baseline commit:
    Implementation HEAD:
    RVL stage:
    R/A coverage:
    What changed and why:
    Actual Windows environment / GPU:
    Reproduction commands:
    Actual WAV / MP4 / Inspector evidence (path, SHA256, link if available):
    Test and acceptance results (PASS/FAIL/BLOCKED/NOT_RUN/PENDING_HUMAN):
    Cache / partial regeneration / measured timing:
    Known defects and limitations:
    Human listening / phone / platform preview status:
    Requested review / next minimal action:

ChatGPT 审阅以精确 PR HEAD 和现行批准 PRD 为依据。仅有报告或绿色 CI 不构成发布通过；不能访问本地媒体时明确证据缺口。用户最终确认产品体验及合并。

## 7. 开工提示

先读 PRD.md；复用真实已有成果，不做无关重构。优先 RVL00，然后立即进入 RVL01–03。交付一段有声音、动画、字幕对齐且可通过 Inspector 快速修复的真实竖屏 MP4，再扩展到完整视频和下一期。任何代码、架构和测试都必须直接服务于这条最短路径。
