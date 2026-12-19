# 300 kSPS 模拟图像 85 dB 补充分析

分析日期：2026-12-19。新增数据位于 `receivedImage/REDS_300K_85dB/`。它含 270 个场景、每场景 100 帧，共 27,000 对 BMP/JSON；与 `GT_320x240/` 的相对路径完整一一对应。元数据记录 300 kpixel/s、320×240、100,000 字节时隙和蛇形扫描，与既有 `newsample/300KSPS_80dB`、`300KSPS_90dB` 的图像分析口径一致。原始文件未修改。

## 方法

沿用此前 [`ATTENUATION_300KSPS_ANALYSIS_REPORT.md`](ATTENUATION_300KSPS_ANALYSIS_REPORT.md) 的 Stage 1 灰度图指标：逐帧 PSNR、7×7 有效窗口 SSIM、MAE、低/高频 RMSE、梯度和相邻帧时间差误差，以及 Barker 导频相关和频率拟合残差。85 dB 与 80/90 dB 使用相同的 27,000 个 GT 相对路径；先对每个场景的 100 帧求均值，再按场景配对求差。95% 区间由 270 个场景的 3,000 次 bootstrap 得到，反映场景间差异，不覆盖不同采集批次带来的系统误差。空间诊断每场景取首帧。

## 图像质量

| 衰减 | 帧数 | 平均 PSNR dB（场景 95% CI） | 平均 SSIM（场景 95% CI） | MAE 灰度级 | 高频 RMSE | 时间差误差 |
|---:|---:|---:|---:|---:|---:|---:|
| 80 dB | 27,000 | 20.600 [20.367, 20.832] | 0.5177 [0.5119, 0.5241] | 16.377 | 21.549 | 27.156 |
| **85 dB** | **27,000** | **19.801 [19.608, 19.998]** | **0.4289 [0.4250, 0.4326]** | **18.925** | **23.243** | **31.044** |
| 90 dB | 27,000 | 18.083 [17.955, 18.216] | 0.3089 [0.3057, 0.3123] | 24.347 | 27.788 | 40.229 |

85 dB 逐帧 PSNR 中位数为 19.580 dB，第 5 百分位为 17.275 dB。导频最小相关的中位数在 80/85/90 dB 依次为 0.9771/0.9720/0.9575；频率拟合残差中位数依次为 0.00363/0.00629/0.01136 rad。图像误差和解码诊断均显示 85 dB 位于 80 与 90 dB 之间。完整指标及区间见 [`85db_condition_comparison.csv`](analysis/results/attenuation_300ksps/85db_condition_comparison.csv)。

![80、85、90 dB 图像质量](analysis/results/attenuation_300ksps/figures/13_85db_quality.png)

## 相邻衰减档位的配对差异

| 同场景差值 | PSNR dB（95% CI） | SSIM（95% CI） | MAE 灰度级（95% CI） |
|---|---:|---:|---:|
| 85 − 80 dB | −0.799 [−0.845, −0.755] | −0.0889 [−0.0925, −0.0854] | +2.548 [2.498, 2.599] |
| 90 − 85 dB | −1.718 [−1.784, −1.653] | −0.1200 [−0.1230, −0.1169] | +5.422 [5.347, 5.497] |

从 80 到 85 dB 已有清晰退化，而 85 到 90 dB 的 PSNR、SSIM 与 MAE 变化幅度更大。配对单位是 270 个场景；所有差值在相同 GT 路径下计算。详见 [`85db_paired_scene_changes.csv`](analysis/results/attenuation_300ksps/85db_paired_scene_changes.csv)。

![同一 GT 帧对照](analysis/results/attenuation_300ksps/figures/14_85db_example.png)

## 空间误差与解释边界

每场景首帧的残差标准差在 80/85/90 dB 约为 **23.63/25.55/30.47** 灰度级，横向相邻误差相关约 **0.665/0.704/0.765**；行均值误差的标准差约 **3.40/4.39/6.24** 灰度级。85 dB 的暗区（GT 0—15）平均偏差为 +13.33，亮区（GT 240—255）为 −20.00，说明对比度压缩与空间相关误差仍在增强。85 dB 的 270 个空间样本见 [`85db_spatial_scene_metrics.csv`](analysis/results/attenuation_300ksps/85db_spatial_scene_metrics.csv)，按 GT 灰度分组的误差见 [`85db_conditional_gray_error.csv`](analysis/results/attenuation_300ksps/85db_conditional_gray_error.csv)。

该目录只保存已接收并成功写入的图像与解码元数据，没有对应的新增原始 IQ 窗口。因此本报告不计算 85 dB IQ 频谱，也不从保存成功的 27,000 帧推断实际丢帧率或灵敏度门限。90 dB 既有全量数据包含 275 条补采/重发来源；其纳入与剔除对既有均值影响很小，详见前期报告。相邻档位虽有同一 GT 帧，采集并非同时发生，配对区间不消除批次漂移。

## 复现

在项目根目录运行：

```bash
PYTHONPATH=analysis python3 analysis/attenuation_300_85db.py
MPLCONFIGDIR=/tmp/mpl-attenuation PYTHONPATH=analysis python3 analysis/attenuation_300_85db_summary.py
```

逐帧表为 [`85db_image_metrics.csv.gz`](analysis/results/attenuation_300ksps/85db_image_metrics.csv.gz)，条件汇总与场景配对表分别为 [`85db_condition_comparison.csv`](analysis/results/attenuation_300ksps/85db_condition_comparison.csv) 和 [`85db_paired_scene_changes.csv`](analysis/results/attenuation_300ksps/85db_paired_scene_changes.csv)。
