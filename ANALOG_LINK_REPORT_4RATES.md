# 模拟 Backscatter 链路：四档综合实验报告

> **四档汇报快照（2026-11-30）**：仅使用 100、300、400、500 kSPS；200 kSPS 全部暂缓纳入。原始历史五档结果见源提交 [16d38177](https://github.com/RBzhang/hybrid_receive/tree/16d38177202bcddf6557c5946b8d244de0ea1a8c)，不属于本版图表。

## 摘要

以现有 108,000 张成功接收 REDS 帧/JSON 与 60 组滤波前 IQ 为依据，系统表征固定接收链路的图像保真、频谱、静态幅相响应、时域动态及结构性误差。所有汇报表格和图形均只使用保留的四档配置，无插值，不将当前分支作为五档完整实验替代。排除原因是重采集批次的幅相特性和恒灰质量与其余档不一致，待条件复核后再纳入。不能据此证明具体硬件原因。

| 速率 (kSPS) | 名义 fps | PSNR (dB) | SSIM | 低频/高频相关 | 调制 OBW95 (kHz) | IQ 相位跨度 (deg) | PAVA rise/fall (μs) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 | 1 | 23.61 | .682 | .995/.801 | 19.83 | 39.23 | 34.4/64.6 |
| 300 | 3 | 20.35 | .486 | .982/.555 | 18.29 | 40.52 | 35.4/63.0 |
| 400 | 4 | 19.64 | .439 | .974/.482 | 18.90 | 40.59 | 36.4/63.4 |
| 500 | 5 | 19.17 | .411 | .967/.430 | 19.86 | 38.85 | 35.8/63.8 |

![PSNR](analysis/report_4rates/figures/01_psnr.svg)

![Spatial and temporal information](analysis/report_4rates/figures/06_spatial_temporal_correlation.svg)

![Detected bandwidth](analysis/report_4rates/figures/10_detected_bandwidth.svg)

![Static phase span](analysis/report_4rates/figures/21_iq_phase_span.svg)

![Dynamic asymmetry](analysis/report_4rates/figures/29_step_asymmetry.svg)

![Shared magnitude fit](analysis/report_4rates/figures/23_fir_magnitude.svg)

## 主要结论

1. 随速率提高，PSNR 与 SSIM 下降；500 kSPS 的低频相关仍约 .967，而高频仅 .430，帧间差分相关仅 .395。
2. 在固定门限及载波凹口的测量定义下，四档可检测调制 OBW95 18.29–19.86 kHz；不能等同于绝对空口占用。名义传输时间缩短使条件性调制 BWT 减少，不证明整体系统资源优势。
3. 九级校准静态相位跨度 38.85–40.59°，幅度变化 4.77–5.79%；相位映射仍为接收端等效响应。
4. 稳健 IQ 阶跃 34.4–36.4 μs 上升、63.0–64.6 μs 下降，说明归一化动态响应有方向差异，绝对硬件延迟未识别。
5. 组连续 BMP FIR 的共享一阶幅频时间常数重新拟合为 16.236 μs、等效 -3 dB 9.803 kHz，拟合 RMSE 0.1513 dB。相频不可用同一阶模型替代。
6. 像素误差正偏、重尾、有记忆且灰度相关；建议使用完整复数 FIR 和正则化均衡为后续处理基线。现阶段无恢复性能结果。
7. 60 个 IQ 的固定谱成分约 -6.108 kHz、局部功率比 -32.04 dB；未发现稳定画质负相关，不建议直接扣除正弦。

## 分阶段报告

- [Stage 1 图像与频谱统计](ANALOG_DATA_ANALYSIS_REPORT.md)
- [Stage 2 空间时序信息与基带频谱](ANALOG_ANALYSIS_STAGE2_REPORT.md)
- [Stage 3 误差及链路辨识](ANALOG_ANALYSIS_STAGE3_REPORT.md)
- [Stage 4 动态响应与时间映射](ANALOG_ANALYSIS_STAGE4_REPORT.md)
- [Stage 5 固定谱成分及模型](ANALOG_ANALYSIS_STAGE5_REPORT.md)
- [全部55张SVG及数据索引](analysis/report_4rates/README.md)

## 证据边界与更新

本版为从源提交统计文件重建的汇报快照。独立速率的已计算统计和场景 CI 直接保留；跨档幅频拟合、谱峰统计和选帧去均值相关已重新计算。图像指标分位网格/复杂度直接从本地全量 image_metrics.csv 的四档子集计算。52 张重新绘制的 SVG 与三张源图衍生/端点图提供可用汇报素材；并非逐一重建原有55种图形。原始 FC32/BMP/JSON 未全部可访问，部分依赖原始数据的时频图、热图和波形图未重绘，未以模拟数据代替。没有重新执行完整五阶段处理和共享 bootstrap。所有旧结果仍可从源提交或 main 恢复。后续在完整实验分支重采集并重新计算，检查采集条件、GT 配对及幅相一致性后，再建立五档报告。
