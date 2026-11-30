# Stage 1：模拟接收图像及频谱统计（四档）

> **四档汇报快照（2026-11-30）**：仅使用 100、300、400、500 kSPS；200 kSPS 全部暂缓纳入。原始历史五档结果见源提交 [16d38177](https://github.com/RBzhang/hybrid_receive/tree/16d38177202bcddf6557c5946b8d244de0ea1a8c)，不属于本版图表。

## 数据范围与评价定义

270 个 REDS 序列，每序列 100 帧，GT 共 27,000 帧；四档各 27,000 张成功接收 BMP/JSON，总计 108,000 张。IQ 每档 10 个 REDS 选帧和 5 个测试图案，共 60 个捕获；IQ 与全量图像属于不同采集批次。协议每帧 100,000 时隙，76,800 像素，固定 35 kHz 接收低通，IQ 5 MSPS，先按实际 IF 下变频再分析。无配准、裁剪、亮度拟合；PSNR 峰值 255，SSIM 用 Stage 1 的 7×7 定义。场景为置信区间重采样单位。

| 速率 (kSPS) | 名义 fps | 平均 PSNR (dB) | 95% 场景 CI | 中位 PSNR | P5 PSNR | 平均 SSIM |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 1 | 23.61 | 23.43–23.77 | 23.44 | 21.17 | 0.682 |
| 300 | 3 | 20.35 | 20.13–20.57 | 20.05 | 17.59 | 0.486 |
| 400 | 4 | 19.64 | 19.43–19.87 | 19.32 | 16.89 | 0.439 |
| 500 | 5 | 19.17 | 18.94–19.39 | 18.84 | 16.41 | 0.411 |

从本地 image_metrics.csv 重新筛选 108,000 行，计算 5% 分位网格分布（非逐点精确 ECDF）、复杂度五分位、低高频方差比和帧间差分 RMSE。100→500 kSPS 的平均 PSNR 下降 4.44 dB，帧间差分 RMSE 21.74→30.14 灰度级。原有低/高频方差比从 1.004/0.790 变为 0.898/0.468；方差比不代表正确恢复的信息比例。恒灰与梯度保持相对良好，随机与棋盘格细节失真大。接收成功条件下的 pilot 相关不能视作 RF SNR。

| 速率 | 有效像素时间 (s) | 完整帧 (s) | 可检测调制 OBW95 (kHz) | 有效像素 BWT (kHz·s) |
|---:|---:|---:|---:|---:|
| 100 | .7680 | 1.0000 | 19.83 | 15.23 |
| 300 | .2560 | .3333 | 18.29 | 4.68 |
| 400 | .1920 | .2500 | 18.90 | 3.63 |
| 500 | .1536 | .2000 | 19.86 | 3.05 |

OBW 为明确门限、中心凹口和积分范围的可检测调制带宽，不是总 RF 占用或信道带宽。零填充不等于 RF 静默，以上 BWT 不是完整系统频谱效率。无连续失败记录，不能估计整体漏帧率。

## 图表
- [01 psnr](analysis/report_4rates/figures/01_psnr.svg)
- [02 ssim](analysis/report_4rates/figures/02_ssim.svg)
- [03 metadata](analysis/report_4rates/figures/03_metadata.svg)
- [04 pattern psnr](analysis/report_4rates/figures/04_pattern_psnr.svg)
- [05 pattern detail](analysis/report_4rates/figures/05_pattern_detail.svg)
- [12 bandwidth time](analysis/report_4rates/figures/12_bandwidth_time.svg)
- [45 psnr quantile cdf](analysis/report_4rates/figures/45_psnr_quantile_cdf.svg)
- [46 ssim quantile cdf](analysis/report_4rates/figures/46_ssim_quantile_cdf.svg)
- [47 quality complexity](analysis/report_4rates/figures/47_quality_complexity.svg)
- [48 variance retention](analysis/report_4rates/figures/48_variance_retention.svg)
- [49 temporal difference rmse](analysis/report_4rates/figures/49_temporal_difference_rmse.svg)
- [52 same reds spectrum four rates](analysis/report_4rates/figures/52_same_reds_spectrum_four_rates.svg)

数据：[四档汇报目录](analysis/report_4rates/README.md)。
