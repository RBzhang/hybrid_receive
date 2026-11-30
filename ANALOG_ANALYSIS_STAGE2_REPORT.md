# Stage 2：空间、时间信息及基带调制带宽（四档）

> **四档汇报快照（2026-11-30）**：仅使用 100、300、400、500 kSPS；200 kSPS 全部暂缓纳入。原始历史五档结果见源提交 [16d38177](https://github.com/RBzhang/hybrid_receive/tree/16d38177202bcddf6557c5946b8d244de0ea1a8c)，不属于本版图表。

低频定义为 8×8 块平均展开，高频为残差；相关性、nMSE、二维交叉谱及帧间差分均沿用原定义，且只保留四档独立统计。频谱计算采用逐文件实测 IF、零填充谱扣除、5 倍噪声尺度门限、中心 ±1 kHz 凹口和 ±100 kHz 积分。

| kSPS | 低频 Pearson | 高频 Pearson | 低频 nMSE | 高频 nMSE | 帧差 Pearson |
|---:|---:|---:|---:|---:|---:|
| 100 | .995 | .801 | .018 | .370 | .713 |
| 300 | .982 | .555 | .052 | .727 | .489 |
| 400 | .974 | .482 | .069 | .820 | .432 |
| 500 | .967 | .430 | .086 | .879 | .395 |

| kSPS | 调制 OBW90 (kHz) | OBW95 (kHz) | OBW99 (kHz) | 理想 PM OBW95 (kHz) |
|---:|---:|---:|---:|---:|
| 100 | 15.11 | 19.83 | 66.45 | 54.00 |
| 300 | 14.44 | 18.29 | 27.13 | 103.48 |
| 400 | 15.44 | 18.90 | 26.73 | 107.78 |
| 500 | 15.64 | 19.86 | 27.42 | 115.32 |

每档 10 张 REDS IQ 中位数，理想 PM 仅为模拟参考。可检测调制 OBW95 约 18–20 kHz，OBW99 对门限、凹口、谱尾敏感，不宜解释为真实链路带宽随速率缩窄。低频场景结构相对保留，但运动保真下降，不能把低频相关性等同于运动保真。数字融合与网络研究不在本次汇报范围。

## 图表
- [06 spatial temporal correlation](analysis/report_4rates/figures/06_spatial_temporal_correlation.svg)
- [07 spatial nmse](analysis/report_4rates/figures/07_spatial_nmse.svg)
- [08 spatial coherence](analysis/report_4rates/figures/08_spatial_coherence.svg)
- [09 horizontal coherence](analysis/report_4rates/figures/09_horizontal_coherence.svg)
- [09 vertical coherence](analysis/report_4rates/figures/09_vertical_coherence.svg)
- [10 detected bandwidth](analysis/report_4rates/figures/10_detected_bandwidth.svg)
- [11 selected obw95](analysis/report_4rates/figures/11_selected_obw95.svg)
- [12 bandwidth time](analysis/report_4rates/figures/12_bandwidth_time.svg)
- [50 ideal measured spectra 100 500](analysis/report_4rates/figures/50_ideal_measured_spectra_100_500.svg)
- [52 same reds spectrum four rates](analysis/report_4rates/figures/52_same_reds_spectrum_four_rates.svg)

数据：[四档汇报目录](analysis/report_4rates/README.md)。
