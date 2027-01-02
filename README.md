# ROCm Visual Lab

**一份 Markdown 分镜，生成有声短片、双版封面和发布文案。** 在 Windows 上用 AMD GPU 本地配音。

[English](README.en.md)　·　[下载 ZIP](https://github.com/AIwork4me/ROCm-Visual-Lab/archive/refs/heads/main.zip)　·　[试听女工程师](https://raw.githubusercontent.com/AIwork4me/VoiceDesignStudio/f247c0cc3f9db9e6f509cc90efc765a6a6f98b70/voice-gallery/engineer-conversation/sample.mp3)　·　[制作指南](shorts/guide.md)　·　[参与改进](#参与改进)　·　[MIT 许可证](LICENSE)

![ROCm Visual Lab。左侧是 AI 配音提速的封面，右侧轮播拿铁配方、HIP Graph 回放和计时对比。](docs/images/rocm-visual-lab.webp)

## 先看一条 94 秒的短片

**AI 配音无损提速 2.95 倍，怎么做到的？** 同一段配音，原来要等近 30 秒，现在 10 秒内就能生成。用一杯拿铁讲清 HIP Graph，再看为什么超长稿会让「无损」打个问号。

1. [下载这个版本](https://github.com/AIwork4me/ROCm-Visual-Lab/archive/refs/heads/main.zip)，完整解压，双击 `docs/demo.html`。用 Chrome 就能看，无需 Python、模型或 AMD 显卡。
2. 点第六镜 **「到底省了什么？」**。看上排的 CPU 提交怎样合成一次，再看下排的 GPU 计算保留了哪些步骤。
3. 切到 **「发布文案」**，对照封面上的数字、正文里的测试条件和结尾的代码地址。

演示按真实旁白的时间轴播放动画和字幕，**无声**。想听默认讲解风格，可以[试听 VoiceDesignStudio 的 14 秒定版样音](https://raw.githubusercontent.com/AIwork4me/VoiceDesignStudio/f247c0cc3f9db9e6f509cc90efc765a6a6f98b70/voice-gallery/engineer-conversation/sample.mp3)。工作台导出的 MP4 带旁白。

[读这期的分镜](shorts/examples/hip-graph.md) · [核对实测数据](shorts/hip-graph.md) · [获取 Qwen3-TTS-ROCm 完整加速代码](https://github.com/AIwork4me/Qwen3-TTS-ROCm)

> 2.95× 是这期视频讲解的实验结果。它来自 RX 7900 XTX 上 VoiceDesign 短稿和技术稿的综合加速比。视频制作机使用 Radeon 860M。不同设备、稿长和制作任务的速度会不同。

## 这条视频怎么做的？

在同一个 `docs/demo.html` 里选 **「05 · 这条视频怎么做的？」**。从第三镜开始看，猜猜四个方块下面的括号会在哪个词出现。下一镜把 [Markdown 原稿](shorts/examples/visual-lab.md) 摊开给你看。

![90.7 秒制作演示中的四帧。封面变成开场，四个字节出现括号，原稿标记关键词，再把动作推后 0.1 秒。](docs/images/visual-lab.webp)

想自己动手？先把首镜的「1份稿」改成「一份稿」。封面和发布标题会一起变化，这一步不用录音。[跟着做一次 →](shorts/guide.md#跟着第-5-期做一次)

## 从一个例子讲清 AI 技术

[《工程师科普AI技术》科普短视频制作](shorts/examples/engineer_ai/README.md) 从一条会议提醒和一个机械手转笔实验讲起。可以复制[下一期模板](shorts/examples/engineer_ai/下一期模板)，用[配套脚本](shorts/examples/engineer_ai/05_代码与试跑.md)核对逐镜稿、按实录安排数字揭晓、绘制无阴影字幕并检查交付文件。

## 用真实硬件和公开跑分讲清一个选择

双卡 R9700 跑 Qwen4，如何区分一个人出字快和十六个人少排队？[90 秒实拍短片制作指南](shorts/examples/field_report/README.md)用七段讲解串起装机照片、项目截图和同条件数据。可以直接复制[下一期任务单](shorts/examples/field_report/next.md)，或把[完整分镜](shorts/examples/field_report/r9700.md)粘到工作台预演。使用外部 Series 配音时，附带脚本可按本机新录音重算转场和字幕草稿。

## 做自己的第一条短片

**已经在用 VoiceDesignStudio？** 把两份仓库放在同一个父目录，确认已下载 Base 模型，准备好 Chrome、FFmpeg 和 FFprobe。进入 Visual Lab 目录，运行下方两条命令。以后双击 `start.bat` 即可。

```powershell
.\start.bat --check
.\start.bat
```

<details>
<summary><b>第一次在 Windows 上使用？展开安装步骤</b></summary>

推荐 Windows 11 x64、适配的 AMD 显卡驱动、Chrome、[uv](https://docs.astral.sh/uv/getting-started/installation/) 和带 libx264 的 [FFmpeg / FFprobe](https://ffmpeg.org/download.html)。项目使用 Python 3.12 和 Windows ROCm 环境。

1. 解压 [Visual Lab](https://github.com/AIwork4me/ROCm-Visual-Lab/archive/refs/heads/main.zip) 和 [VoiceDesignStudio](https://github.com/AIwork4me/VoiceDesignStudio/archive/f247c0cc3f9db9e6f509cc90efc765a6a6f98b70.zip)，把包含启动脚本的两个目录按下图命名。把 `ffmpeg.exe`、`ffprobe.exe` 放到 `.tools`，已加入 PATH 可跳过。
2. 在 `VoiceDesignStudio` 目录打开 PowerShell。Radeon 860M 运行 `.\setup.bat gfx1152`，8060S 运行 `.\setup.bat`。其他型号先查 [Studio 的运行环境说明](https://github.com/AIwork4me/VoiceDesignStudio/blob/f247c0cc3f9db9e6f509cc90efc765a6a6f98b70/docs/amd-runtime.md)。
3. 在 Studio 的「我的声音」选「像同事聊天」，用这条样音新建试读，按提示下载 **Base**。默认路径使用这条合成样音和转写。自定义 VoiceDesign 描述有独立的模型配置，见[制作指南](shorts/guide.md)。
4. 在 `ROCm-Visual-Lab` 下运行上面的检查和启动命令。`--check` 检查工具和文件，录音时才验证 GPU 推理。

```text
工作目录/
├─ VoiceDesignStudio/
│  └─ setup.bat
└─ ROCm-Visual-Lab/
   ├─ .tools/
   ├─ docs/demo.html
   └─ start.bat
```

已有其他安装位置时，在同一个 PowerShell 窗口设置 `$env:RVL_STUDIO` 指向 Studio 根目录，`$env:VDS_MODELS` 指向模型版本文件夹的父目录，再运行启动命令。遇到 MISS 可按[常见问题](shorts/guide.md#常见问题)逐项排查。

</details>

打开[本机工作台](http://127.0.0.1:8793/)。首次载入 HIP Graph，有历史记录时回到最近的预览。想从小改动开始，选 **「载入示例 → 张量 · 共享存储」**，先试着改一句标题。

| 在哪里 | 动手试一次 |
| --- | --- |
| **01 分镜稿** | 边改稿边看封面和发布标题，切换 3:4 和 9:16。点「检查分镜」核对术语，点击任意一镜回到原文。满意后点「生成预览」。 |
| **02 对齐预览** | 选一个动作，点「听前后」，播完这小段会自动停。每次微调 0.1 秒，「保存为新版」后留在同一句复听。 |
| **03 成片与文案** | 点「看前 5 秒」检查封面切入正片的节奏。导出 MP4 草稿后回看实际文件，分别复制标题和正文，下载素材包。 |

![成片与文案。左边核对 3:4 封面、标题、正文、代码链接和话题，右边回看 9:16 有声视频。](docs/images/release.png)

## 从一句旁白开始

还没有 Markdown？点 **「旁白转分镜」**，选「新建整份草稿」，输入片名和想讲的话。空一行就换一镜。可以先试试「FP32 占 4 个字节。」工作台会建议四个格子和一个触发词。确认后再应用，全程在本地完成。

- **只改一句声音**，在「对齐预览」选对应的字幕，点「听这段」或「只重录这段」。新版能和上一版对听，还能连听接缝。
- **拿不准哪张封面更好**，点「挑封面」，修改备选标题，放到双列信息流里看看。选好再写回分镜，应用后可撤回。
- **准备发布**，打开「成片与文案」查看自动检查。字幕、术语、响度、遮挡和文案逐项显示，点击问题回到原文或画面。

![三个真实的封面候选，选中后可直接改发布标题或放进信息流预览。](docs/images/cover-choice.png)

[试用这五个功能](shorts/guide.md#从旁白到发布前检查) · [本地实测与限制](shorts/creator-review.md)

## 让标题直接引用封面数字

封面写下 `2.95x`，在发布标题里引用 `{结果}`，会显示成「2.95倍」。技术稿的两个秒数直接取自计时图。正文保留实验条件和例外，仓库字段生成可复制的 GitHub 地址。

下面两段分别放在首镜和稿件末尾。可以直接改[完整样例](shorts/examples/hip-graph.md)。

```markdown
#### 封面
AI配音 | 无损提速 | 2.95x | 你知道 | 怎么做吗？ | RX 7900 XTX · VoiceDesign 双场景实测
```

```markdown
## 发布文案
标题 | {主题}{收益}{结果}，怎么做到的？
正文 | 给同一段技术稿配音，从 {原耗时} 秒缩短到了 {新耗时} 秒。
正文 | {条件}。正式实验有 {一致}/{总数} 对样本逐位一致，另测的超长稿出现了差异。
仓库 | AIwork4me/Qwen3-TTS-ROCm
话题 | AI配音 Qwen3TTS HIPGraph ROCm
```

**小改动可以很轻。** 只改末尾的发布文案，工作台会核对原片、画面和音轨，条件一致就复用 MP4 并重新打包。改封面可沿用旁白。改了一镜的讲法，可以单独重录，再连听前后两镜。

<details>
<summary><b>看看真实声音怎样驱动画面</b></summary>

![第六镜的对齐预览。时间轴显示波形、分镜、字幕、锚点和动画，选中的动作对应“只剩一次”。](docs/images/timeline.png)

48 kHz 音轨是唯一时钟。30 fps 下每帧对应 1,600 个采样点。工作台依据停顿和句内位置估算词语出现的时刻，预览和导出使用同一套绘图函数。重点数字、英文术语和动画节奏仍需亲耳确认。

[从点开到看完的五个检查](shorts/guide.md#从点开到看完) · [HIP Graph 真机记录](shorts/hip-graph.md) · [历史 S06 工作流](docs/legacy.md)

</details>

## 导出后拿到什么

新版保存在 `output/shorts/<版本号>/`。**`kit.zip`** 收好本次交付所需文件。

| 用途 | 文件 |
| --- | --- |
| 发短片 | `video.mp4` · 1080 × 1920、30 fps、H.264 + AAC、内嵌字幕 |
| 选封面 | `cover.png` · 3:4 信息流。设置首镜封面时另有 `cover-9x16.png` |
| 贴文案 | `post.txt` · 标题、正文和选填的 GitHub 地址、话题 |
| 复核草稿 | `review.json` · 新导出的五项检查、MP4 校验值及待人审事项 |
| 再编辑 | `captions.srt`、`master.wav`、`episode.md`、`timeline.json` |

项目在本机处理稿件和音频，不会自动上传或发布。请在手机上完整听看一次。素材包里含原稿和音频，分享前检查内容。

### 单独发送小体积 MP4

导出原片后，在「03 成片与文案」点 **生成小体积版**。默认目标为 17 MB，已符合要求的片子直接下载原片。新副本保留 1080 × 1920、30 fps 和原始 AAC 音轨。画面经过两遍有损编码，请点「回看」检查小字和运动细节。只发送下载的 MP4，原片及素材包保持不变。

已有本地成片也可以运行 `python -m shorts.compact "成片.mp4"`。参见[调整体积和检查画质](shorts/guide.md#小体积分享)。

导出后如果只是想按改过的字幕返工，先运行 `python -m shorts.srt_revision captions.srt edited.srt --timeline timeline.json`，产出一张「改字/改时/删/增 + 字幕覆盖空档」的修订单，再按[从改过的 SRT 返工](shorts/srt-revision.md)只重做受影响部分。**SRT 是字幕导出，不是音轨或时间线的编辑源。**

## 参与改进

- **写分镜**　从[共享存储](shorts/examples/template.md)或[显存与精度](shorts/examples/EP02.md)开始。贡献时请附实验条件与可复现的结果。
- **做动画**　从 [draw.js](shorts/draw.js) 看单帧如何绘制。改动后运行 `python -m unittest discover`，并在工作台检查触发前后各一帧。
- **反馈体验**　在 [Issues](https://github.com/AIwork4me/ROCm-Visual-Lab/issues) 写下分镜、时间点和预期效果。安装问题请附显卡型号、系统和检查结果，删去私人路径。

[声音设计研究](docs/research/f01/README.md) · [伙伴声音投稿](voice-submissions/README.md) · [产品范围](PRD.md) · [版本与验证记录](https://github.com/AIwork4me/ROCm-Visual-Lab/pull/12)

## 许可证

ROCm Visual Lab 采用 [MIT 许可证](LICENSE)。外部模型、依赖和第三方素材遵循各自的许可条款。
