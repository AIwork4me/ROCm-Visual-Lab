# ROCm Visual Lab

Turn a Markdown storyboard into a narrated vertical video, two covers and a social post. On Windows, an AMD GPU generates the voice locally. Recorded speech sets the pace for the animation and captions.

[简体中文](README.md) · [Download ZIP](https://github.com/AIwork4me/ROCm-Visual-Lab/archive/refs/heads/main.zip) · [Hear the reference voice](https://raw.githubusercontent.com/AIwork4me/VoiceDesignStudio/f247c0cc3f9db9e6f509cc90efc765a6a6f98b70/voice-gallery/engineer-conversation/sample.mp3) · [Example storyboard](shorts/examples/hip-graph.md) · [MIT License](LICENSE)

![ROCm Visual Lab. The cover stays on the left while the short demonstrates a coffee recipe, graph replay and a timing comparison.](docs/images/rocm-visual-lab.webp)

## Plan a hardware explainer

The [Chinese production guide](shorts/examples/field_report/README.md) follows a dual-R9700 Qwen4 video from benchmark sources to the email copy. Let the question and its answer set the length. Leave time to hear the last word and read the recommendation. Reuse the [brief](shorts/examples/field_report/next.md) or paste the [seven-shot storyboard](shorts/examples/field_report/r9700.md) into the workbench for an illustrated preview. A local script can draft captions and cut points from a new VoiceDesignStudio Series mix. Supply your own authorized audio and photos for the edited version.

## Try it without a GPU

[Download the ZIP](https://github.com/AIwork4me/ROCm-Visual-Lab/archive/refs/heads/main.zip), extract the entire folder and open `docs/demo.html` in Chrome. You can scrub through all nine shots, jump to a chapter and switch to the accompanying post. No server, model or Python installation is required.

The **silent replay** uses the timing and captions of a real 93.97-second export. The workbench produces an MP4 with audio. The current interface, examples and [14-second voice sample](https://raw.githubusercontent.com/AIwork4me/VoiceDesignStudio/f247c0cc3f9db9e6f509cc90efc765a6a6f98b70/voice-gallery/engineer-conversation/sample.mp3) are in Mandarin.

**Watch shot six.** The CPU submissions collapse into one replay while the GPU still performs the computation. The coffee-shop sequence explains why remembering a recipe helps even when every latte is made from scratch.

The 2.95× figure belongs to the [Qwen3-TTS-ROCm experiment](https://github.com/AIwork4me/Qwen3-TTS-ROCm), measured across two VoiceDesign workloads on an RX 7900 XTX. The video was made on a Radeon 860M. The [experiment notes](shorts/hip-graph.md) explain the statistics and an extra-long input that produced different results.

## How was this short made?

Choose **05 · 这条视频怎么做的？** in the same offline player. Jump to shot three. Watch for the bracket under the four blocks, then see how the [Markdown storyboard](shorts/examples/visual-lab.md) ties it to the words “four bytes.”

![Four frames from the 90.7-second tutorial showing the opening, the bracket, the Markdown cue and a 100 ms timing adjustment.](docs/images/visual-lab.webp)

In the workbench, try changing `1份稿` to `一份稿` on the cover line. Both covers and the post title update before you record a single word.

## Make a short on Windows

If you already use VoiceDesignStudio, place the two repositories next to each other. In the Visual Lab directory, run the checks and launch the workbench.

```powershell
.\start.bat --check
.\start.bat
```

<details>
<summary><b>First-time setup</b></summary>

1. Prepare Windows 11 x64, a compatible AMD driver, [uv](https://docs.astral.sh/uv/getting-started/installation/), Chrome and [FFmpeg with libx264 plus FFprobe](https://ffmpeg.org/download.html). Put the executables on PATH or in `ROCm-Visual-Lab\.tools`.
2. Extract [Visual Lab](https://github.com/AIwork4me/ROCm-Visual-Lab/archive/refs/heads/main.zip) and [VoiceDesignStudio](https://github.com/AIwork4me/VoiceDesignStudio/archive/f247c0cc3f9db9e6f509cc90efc765a6a6f98b70.zip) as sibling folders named `ROCm-Visual-Lab` and `VoiceDesignStudio`. Each folder should contain its own startup script.
3. In the Studio directory, run `.\setup.bat gfx1152` for Radeon 860M or `.\setup.bat` for 8060S. Check the [runtime guide](https://github.com/AIwork4me/VoiceDesignStudio/blob/f247c0cc3f9db9e6f509cc90efc765a6a6f98b70/docs/amd-runtime.md) for other setups. In **我的声音**, select the conversational engineer sample and start a reading to download the **Base** model.
4. Run the two commands above in the Visual Lab directory. The check verifies local tools, reference voice and model files. The first recording exercises GPU inference. You can point `RVL_STUDIO` at a different Studio checkout and `VDS_MODELS` at the directory containing model revisions.

</details>

Open the [local workbench](http://127.0.0.1:8793/). The HIP Graph example opens on the first visit. Later visits return to your latest preview.

| Step | Try this |
| --- | --- |
| **01 分镜稿** · Storyboard | Pick a sample with **载入示例**. Switch between 3:4 and 9:16 covers as you write. Use **检查分镜** to check pronunciations and jump to a line. Click **生成预览** when ready. |
| **02 对齐预览** · Timing | Press **听前后** to play a short excerpt around a cue. Nudge it by 100 ms. **保存为新版** saves a new version and returns you to the same cue. |
| **03 成片与文案** · Video and copy | Check the first five seconds with **看前 5 秒**. Export with **导出 MP4 草稿**. Review the actual video, copy the title and body separately, then download **下载素材包**. |

![The workbench shows the feed cover and editable source links beside the finished timing comparison.](docs/images/release.png)

## Start with what you want to say

Choose **旁白转分镜** and **新建整份草稿**. Give the episode a name and separate shots with a blank line. Try “FP32 占 4 个字节。” The local rules suggest four blocks and a cue. Edit the proposed Markdown before applying it.

- Pick a caption and choose **听这段** to audition a phrase. **只重录这段** saves a new version. Compare with the previous recording and listen across the edit.
- Choose **挑封面** to compare three designs and edit their titles. **信息流预览** shows a simulated two-column feed. Tap your tile to open the vertical cover or play the exported MP4.
- Open **成片与文案** to check caption timing, terminology, loudness, sampled text bounds and copy. New kits include **review.json**. Check pronunciation and the actual phone layout yourself before posting.

![Three cover designs with an editable title for each option.](docs/images/cover-choice.png)

## Keep copy and video in sync

The opening uses the same artwork as the cover. The optional `## 发布文案` section at the end of the Markdown file references values from the cover and timing chart. Use the [complete example](shorts/examples/hip-graph.md) to see how they fit together.

```markdown
## 发布文案
标题 | {主题}{收益}{结果}，怎么做到的？
正文 | 给同一段技术稿配音，从 {原耗时} 秒缩短到了 {新耗时} 秒。
正文 | {条件}。另测的超长稿出现了差异。
仓库 | AIwork4me/Qwen3-TTS-ROCm
话题 | AI配音 Qwen3TTS HIPGraph ROCm
```

Post edits leave narration untouched. When the source MP4, audio and every shot's render inputs match, the exporter reuses the original video, verifies the full decode and repacks the kit. Cover edits can reuse voice takes.

<details>
<summary><b>How timing works</b></summary>

![The inspector shows recorded waveform, shots, captions, estimated speech anchors and visual events on one timeline.](docs/images/timeline.png)

Each 30 fps frame corresponds to 1,600 samples of the 48 kHz master. The player and exporter share one frame renderer. Pauses and text position provide estimated word cues. Listen before publishing to catch terminology, timing and pronunciation errors.

</details>

Find the new version under `output/shorts/<version>/`. The kit includes a 1080 × 1920 H.264/AAC video, a 3:4 cover, a 9:16 cover when a poster is specified, `post.txt`, SRT captions, the WAV master, the script and timeline. Review on a phone and check the source files before sharing the ZIP. Posting stays manual.

### Share a smaller MP4

After export, choose **生成小体积版** in **03 成片与文案**. The default file budget is 17 MB. Smaller originals are reused. Larger videos get a separate two-pass H.264 copy at 1080 × 1920 and 30 fps with the original AAC packets. Re-encoding is lossy. Use **回看** to review fine text and motion before sharing the MP4. Both the original and the ZIP stay intact.

For an existing local export, run `python -m shorts.compact "video.mp4"` with FFmpeg and FFprobe on PATH. Add `--max-mb 24` for a larger budget. The estimate includes Base64 wrapping and excludes the rest of the message. No email is sent.

## Contribute

Try the [shared storage](shorts/examples/template.md) or [memory and precision](shorts/examples/EP02.md) example. For animation changes, start with [draw.js](shorts/draw.js), run `python -m unittest discover` and check frames around each cue. When [reporting a problem](https://github.com/AIwork4me/ROCm-Visual-Lab/issues), include the shot, timestamp, expected result and GPU, with personal information removed.

[Workflow guide in Chinese](shorts/guide.md) · [Implementation and scope](https://github.com/AIwork4me/ROCm-Visual-Lab/pull/12) · [VoiceDesignStudio](https://github.com/AIwork4me/VoiceDesignStudio)

## License

ROCm Visual Lab is available under the [MIT License](LICENSE). External models, dependencies and third-party assets retain their own licenses.
