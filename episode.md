# EP01：GPU 为什么能算得这么快？

## 全局制作要求
- 9:16，矩阵 A 蓝、B 青、累加金、WMMA 红。S06 候选稿，待听审。

## S06：WMMA 到底是怎么工作的？
### 场景目标
用同一组数据看清协作粒度。

### B01：输入数据
#### 旁白
首先，将两个 BF16 矩阵的数据加载到各个 Lane 的寄存器中。
#### 字幕
BF16 输入 → Lane 寄存器
#### 动画
- A、B 矩阵亮起，数据沿两条路径进入寄存器。
#### 事件
- E01 | BF16 | matrix.highlight | synchronize
- E02 | 寄存器 | fragment.load | synchronize

### B02：三十二个线程
#### 旁白
看，在 Wave32 模式下，三十二个线程组成一个 Wavefront。
#### 字幕
Wave32 下，32 个线程组成一个 Wavefront
#### 动画
- 寄存器展开成两行，计数至 32，括号圈出整个 Wavefront。
#### 事件
- E01 | Wave32 | wave.expand | synchronize
- E02 | Wavefront | wave.group | anticipate

### B03：协同计算
#### 旁白
整个 Wavefront 通过 WMMA 指令协同完成矩阵乘加。
#### 字幕
整个 Wavefront 协同执行 WMMA
#### 动画
- 32 路汇入红色计算单元，点亮 Matrix Core。突出一行与一列，展示乘加。
#### 事件
- E01 | WMMA | matrix_core.activate | synchronize
#### 观察停顿
1.5 秒

### B04：累加结果
#### 旁白
这里用 FP32 累加。注意，一条指令，可不等于一个时钟周期。
#### 字幕
用 FP32 累加
一条指令 ≠ 一个时钟周期
#### 动画
- 金色累加矩阵汇入输出块，最后保留时钟提示。
#### 事件
- E01 | FP32 | result.accumulate | synchronize
- E02 | 一条指令 | clock.warn | reinforce
#### 观察停顿
0.7 秒

### 技术约束
- RDNA 3 / gfx1100 / Wave32，BF16 输入，FP32 累加。协作示意，不绘制 ISA 逐寄存器映射。
- https://gpuopen.com/learn/wmma_on_rdna3/
