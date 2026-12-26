# R9700 案例如何核对数据与实拍

[返回制作指南](README.md) · [看分镜原稿](r9700.md)

本次资料核对日期为 2026 年 12 月 26 日。以下均是外部公开记录。制作电脑没有运行这些模型基准。使用时复核版本、量化和实验条件，避免用一台机器的照片指代另一台机器的实测。

## 从原始记录到一句口播

| 出处 | 同组条件 | 原始记录 | 可以讲的结论 |
| --- | --- | --- | --- |
| [Strata #10020](https://github.com/Niko1221/Strata/issues/10020) 的 What happened 与 Model, size and settings | Windows 11、两个 R9700，Strata 0.2.33，UD-Q8_K_XL，PLE 取自 Q6，按层自动切分，MTP 开启 | 约 0.1K、13K、47K 输入之后，解码分别为 145、127、120 tok/s | 这台机器分两段装入了模型。提示加长时解码变慢。文中另一个 DFlash2 配置报错，不能把这三项归给它。 |
| [rkcth 的 Radiance 模型卡](https://huggingface.co/rkcth/Qwen4-35B-A3B-Radiance-IQ4R-v4) 的 Verified Live RDNA4 表 | R9700、Radiance 2.5.0+、IQ4R-v4、i8 KV、DFlash2 每轮草拟 3 个 token，单请求解码。未列出输入长度 | TP1 为 228.4，TP2 为 348.1 tok/s | (348.1 ÷ 228.4 − 1) × 100% ≈ 52.4%。可说这个案例快了约五成。 |
| [Paiton 社区测试](https://www.reddit.com/r/ROCm/comments/1ydjy6x/paiton_qwen435ba3b_4bit_on_a_single_radeon_ai_pro/) 后半段 Update 的 C16 行 | BetterBench、4 bit、每卡一个实例、每实例 8 槽、会话分流、每卡 250 W、显存超频 | 16 路总吞吐 638.8 → 1,093.4 tok/s，首 token 等待中位数 3,071 → 146 ms | 吞吐提升约 71.2%，排队减少。单流加权解码从 245.8 到 242.4 tok/s，不能把七成套到一个人身上。 |

**用另一组数据检查说法。** [Radeon Arena](https://radeon-arena.com/blog/model-qwen4-35b-a3b/) 的双卡 Radiance IQ8R 测试关闭推测解码，输入 512、输出 128 个 token，预热后三次取中位数，计入首字等待。单请求 187.4 tok/s 和 32 路合计 945 tok/s 回答不同问题。也不能拿这两个值与上表 IQ4R-v4 的纯解码速度算倍率。

## 哪些画面能说明什么

- **硬件与模型规格。** [AMD 产品资料](https://www.amd.com/content/dam/amd/en/documents/partner-hub/radeon-pro/radeon-ai-pro-r9700-datasheet.pdf)核对每卡显存。[千问官方模型卡](https://huggingface.co/Qwen/Qwen4-35B-A3B)核对 40 层、35B 主模型、每步激活约 3B，以及额外的嵌入表和多词预测模块。单卡能否放下还取决于量化包、主机内存映射、KV 缓存和运行时空间。
- **机箱全景与卡身。** [TimmyIT 装机记录](https://timmyit.com/2026/05/25/building-a-local-ai-workstation-with-dual-amd-ai-pro-r9700-32gb-part-1-hardware/)提供机箱、双卡近景和包装视角。[Alex K. Miller 的另一台双卡工作站](https://alexkmiller.com/blog/2026/09/07/dual-r9700-llama-cpp-and-vllm.html)用于说明硬件形态。[Profesional Review 评测](https://www.profesionalreview.com/2026/05/29/gigabyte-radeon-ai-pro-r9700-ai-top-32g-review/)提供 PCIe 接口特写。核对图片 EXIF 旋转，避免竖图横置。
- **项目页与配置。** [Qwen4 仓库](https://github.com/QwenLM/Qwen4)、[Strata 仓库与界面](https://github.com/Niko1221/Strata)和 [Paiton 模型目录](https://github.com/Eliovp-BV/paiton-vllm-plugin/tree/main/models/Qwen4-35B-A3B)展示真实项目。讲双副本时参照 [Paiton 配置说明](https://www.eliovp.com/blog/paiton-qwen4-35b-a3b-radeon-ai-pro-r9700)，为两个实例分别选卡和端口，注意区别于一个进程使用两张卡。
- **数据图。** 保留表头、行名、单位和方法。原表太密时在后一个镜头按数据重绘，给出作者与出处。审核截图时隐藏账号、令牌、浏览器个人信息和本机路径。公开可读与获许可转载是两个独立检查项。
