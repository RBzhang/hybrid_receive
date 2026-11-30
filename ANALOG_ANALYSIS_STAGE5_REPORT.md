# Stage 5：固定谱成分与四档共享动态模型（汇报版）

> **四档汇报快照（2026-11-30）**：仅使用 100、300、400、500 kSPS；200 kSPS 全部暂缓纳入。原始历史五档结果见源提交 [16d38177](https://github.com/RBzhang/hybrid_receive/tree/16d38177202bcddf6557c5946b8d244de0ea1a8c)，不属于本版图表。

## 固定谱成分（重新计算）

从 60 个完整 IQ 的候选峰重新统计：中位 -6.108 kHz，范围 -6.177 至 -6.019 kHz；峰 PSD/背景中位 16.91 dB，指定 ±300 Hz 局部杂散/目标 IF ±1 kHz 功率比中位 -32.04 dB，原始峰频率与 IF Pearson -0.102。候选峰来自预设搜索窗口，非独立检出率。DDC 后的位置均位于 35 kHz 名义范围之外，未独立测量滤波器抑制。40 个 REDS IQ 选帧重新去除速率和图像均值后的 PSNR 与杂散功率比相关为 +0.176，无一致劣化关系。持出区间正弦扣除后相位残差 SD 中位增加约 0.05%–0.33%，不建议扣除。

## 动态响应

| kSPS | PAVA rise (μs) | PAVA fall (μs) | 指数 rise (μs) | 指数 fall (μs) |
|---:|---:|---:|---:|---:|
| 100 | 34.4 | 64.6 | 35.16 | 61.52 |
| 300 | 35.4 | 63.0 | 39.55 | 61.52 |
| 400 | 36.4 | 63.4 | 35.16 | 65.92 |
| 500 | 35.8 | 63.8 | 39.55 | 61.52 |

捕获中位数；PAVA/指数均支持下降比上升慢，但 500 kSPS 持续阈值法配对 CI 可跨零。PAVA 可抹除振荡，指数参数依赖模型，不代表独立硬件测量。稳定时间多未定。

## 四档共享一阶幅频模型（重新计算）

使用组连续 FIR 的四档 1–25 kHz 共 100 个已保存幅频点，等权最小化 dB RMSE；τ 在 2–80 μs 以 0.001 μs 网格优化。共享 τ=16.236 μs，f3dB=9.803 kHz，RMSE=0.1513 dB。留一档验证 RMSE：100/300/400/500 kSPS 分别 0.246/0.114/0.118/0.127 dB。本次未运行原始场景级共享 bootstrap，不引用旧五档 CI。

幅频近似 |H(f)| = 1/sqrt(1+(2πfτ)^2)，但相频、群时延不等同一阶理论响应，均衡优先用完整复数 FIR。该模型是 BMP 端到端等效幅频，不是独立硬件带宽。GT-only 边缘验证在下降方向均改善，上升方向 500 kSPS 的 CI 包含零；原训练曲线仍可能存在选择偏差。

## 图表
- [28 step fall](analysis/report_4rates/figures/28_step_fall.svg)
- [28 step rise](analysis/report_4rates/figures/28_step_rise.svg)
- [29 step asymmetry](analysis/report_4rates/figures/29_step_asymmetry.svg)
- [23 fir magnitude](analysis/report_4rates/figures/23_fir_magnitude.svg)
- [24 fir phase](analysis/report_4rates/figures/24_fir_phase.svg)
- [25 fir group delay](analysis/report_4rates/figures/25_fir_group_delay.svg)
- [40 direction model](analysis/report_4rates/figures/40_direction_model.svg)
- [41 raw spur](analysis/report_4rates/figures/41_raw_spur.svg)
- [42 ddc spur](analysis/report_4rates/figures/42_ddc_spur.svg)
- [43 spur quality](analysis/report_4rates/figures/43_spur_quality.svg)
- [44 tone diagnostic](analysis/report_4rates/figures/44_tone_diagnostic.svg)

数据：[四档汇报目录](analysis/report_4rates/README.md)。
