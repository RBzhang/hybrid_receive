# Stage 3：像素误差及链路辨识（四档）

> **四档汇报快照（2026-11-30）**：仅使用 100、300、400、500 kSPS；200 kSPS 全部暂缓纳入。原始历史五档结果见源提交 [16d38177](https://github.com/RBzhang/hybrid_receive/tree/16d38177202bcddf6557c5946b8d244de0ea1a8c)，不属于本版图表。

108,000 张成功接收图像用于全量误差统计；按源场景分离训练、验证和测试（216/27/27），模型预测接收图像，不是恢复 GT 的性能。蛇形顺序、协议分组、各档独立辨识均保持原定义。IQ 60 组，校准相位跨度/幅度范围是接收端等效幅相响应，不是绝对反射系数。

| kSPS | 平均误差 | 方差 | 偏度 | 超额峰度 | P5/P95 |
|---:|---:|---:|---:|---:|---:|
| 100 | 2.74 | 295.1 | 1.34 | 5.73 | -20/32 |
| 300 | 5.03 | 631.2 | .98 | 4.10 | -28/52 |
| 400 | 5.65 | 743.1 | .86 | 3.63 | -31/57 |
| 500 | 6.16 | 828.8 | .78 | 3.33 | -33/61 |

| kSPS | IQ 相位跨度 (deg) | 相对幅度范围 (%) | 95% FIR 能量记忆 (像素) |
|---:|---:|---:|---:|
| 100 | 39.23 | 5.79 | 2 |
| 300 | 40.52 | 5.44 | 6 |
| 400 | 40.59 | 5.65 | 8 |
| 500 | 38.85 | 4.77 | 10 |

| kSPS | AWGN+偏差预测 RMSE | 灰度模型 | FIR | Hammerstein |
|---:|---:|---:|---:|---:|
| 100 | 16.58 | 16.37 | 12.84 | 12.84 |
| 300 | 23.83 | 22.78 | 14.55 | 14.64 |
| 400 | 25.77 | 24.25 | 14.82 | 14.92 |
| 500 | 27.24 | 25.32 | 14.87 | 15.02 |

误差有偏、非高斯、依赖灰度和相邻像素；FIR 对真实接收图像的预测明显优于简单噪声模型。95%能量对应的像素记忆换算约20 μs，仅为当前 BMP 模型的定义量，不等同于 IQ 10–90% 阶跃时间。自然边缘和相关性包含源图像相关及等效接收失真，非独立物理归因。

## 图表
- [13 error bias](analysis/report_4rates/figures/13_error_bias.svg)
- [14 error variance](analysis/report_4rates/figures/14_error_variance.svg)
- [15 error shape](analysis/report_4rates/figures/15_error_shape.svg)
- [16 gray response](analysis/report_4rates/figures/16_gray_response.svg)
- [17 gray variance](analysis/report_4rates/figures/17_gray_variance.svg)
- [18 scan memory](analysis/report_4rates/figures/18_scan_memory.svg)
- [19 natural edge fall](analysis/report_4rates/figures/19_natural_edge_fall.svg)
- [19 natural edge rise](analysis/report_4rates/figures/19_natural_edge_rise.svg)
- [20 protocol group](analysis/report_4rates/figures/20_protocol_group.svg)
- [21 iq phase span](analysis/report_4rates/figures/21_iq_phase_span.svg)
- [22 iq amplitude span](analysis/report_4rates/figures/22_iq_amplitude_span.svg)
- [35 calibration phase](analysis/report_4rates/figures/35_calibration_phase.svg)
- [36 calibration amplitude](analysis/report_4rates/figures/36_calibration_amplitude.svg)
- [37 model validation](analysis/report_4rates/figures/37_model_validation.svg)
- [38 temporal residual](analysis/report_4rates/figures/38_temporal_residual.svg)
- [51 iq trajectory 100 500](analysis/report_4rates/figures/51_iq_trajectory_100_500.svg)

数据：[四档汇报目录](analysis/report_4rates/README.md)。
