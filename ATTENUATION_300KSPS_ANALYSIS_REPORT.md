# 300 kSPS 不同衰减条件下的图像与 IQ 分析

> **2026-12-24 频率补充：** 400 MHz 实际 CW 激励、无移频 400 MHz 接收，与本批 IQ JSON RX 中心字段一致。参见[统一频率设置](RF_CONFIGURATION_CORRECTION_20261224.md)。

补充采集的 **85 dB 全量 REDS 图像**及其与 80/90 dB 的配对结果见
[`ATTENUATION_300KSPS_85DB_REPORT.md`](ATTENUATION_300KSPS_85DB_REPORT.md)。

数据批次：`receivedImage/newsample/`、`receivedImage/new_IQ_REDS_select/`、`receivedImage/new_IQ_test/`。分析日期：2026-12-13。本文的 300 kSPS 指采集元数据中的图像像素/字节速率；IQ 原始采样率为 5 MSPS。档位名称 0、60、70、80、90 dB 是采集目录给出的衰减标签，不能据此单独计算无线链路的绝对信噪比。原始采集文件未被修改。

## 1. 数据清点与可比范围

| 数据 | 每档记录 | 五档总数 | 用途 |
|---|---:|---:|---|
| 全量 REDS：GT 对应 BMP/JSON | 270 场景 × 100 帧 = 27,000 | 135,000 帧 | 主图像质量、解码元数据、空间误差 |
| 选定 REDS：3 次原始采集 × 10 张 | 通常 30 组；90 dB 为 32 组 | 152 组 IQ/BMP/JSON；其中 141 组纳入 IQ 分析 | 可信 GT 配对的图像质量、保留采集的 IQ 频谱 |
| 五种测试图：3 次采集 × 5 张 | 通常 15 组；0、70 dB 各多 1 组 | 77 组 IQ/BMP/JSON | 图案响应；全部 IQ 用于频谱 |

229 组原始 IQ 三件套均存在，IQ 字节数与 JSON 中的样本区间一致，`window_complete=true`，样本均为有限复数；按下述采集排除规则，**218 组纳入 IQ 分析**。SHA-256 清单见 [`iq_sha256_manifest.csv`](analysis/results/attenuation_300ksps/iq_sha256_manifest.csv)，逐档清点见 [`dataset_inventory.csv`](analysis/results/attenuation_300ksps/dataset_inventory.csv)。全量 REDS 的五档具有相同的 27,000 个 GT 相对路径、相同尺寸 320×240、蛇形扫描元数据，故可以逐帧配对。

90 dB 全量目录中有 275 个路径在采集记录中标为补采/重发来源，其中 273 个来自 V1、2 个来自 V2；现有全量目录是在这些记录替换后组成的完整集合。这 **不是** 90 dB 链路丢帧率。来源路径见 [`300KSPS_90dB_retransmission_sources.csv`](analysis/300KSPS_90dB_retransmission_sources.csv)。

选定 REDS 的 **90 dB 第 2 次采集整次排除**：其 11 组记录（`0000`—`0010`）因帧序歧义均不进入选定图像质量、IQ 频谱、相关性或相应图表，排除清单见 [`excluded_acquisition_iq.csv`](analysis/results/attenuation_300ksps/excluded_acquisition_iq.csv)。这些原始文件保留在清点与 SHA-256 清单中。90 dB 第 3 次采集的额外 `0000` 和两组测试图 `0000` 仍进入 IQ 频谱，但因无可靠 GT 配对而不进入图像质量；见 [`unpaired_iq_frames.csv`](analysis/results/attenuation_300ksps/unpaired_iq_frames.csv)。因此选定 REDS 的图像质量统计为 0—80 dB 每档 30 张、90 dB **20 张**。测试图只按预设图案顺序配对，避免用最小 MSE 把受损图案误配到恒灰图。

## 2. 分析口径

沿用前期 Stage 1 的同一灰度图指标：PSNR、7×7 有效窗口 SSIM、MAE、低/高频 RMSE、梯度保留量和相邻帧时间差误差；GT 与接收 BMP 按相对路径或已核实的选定序号配对。PSNR/SSIM 是对各帧分别计算后取平均，因此与“平均 MSE 再求 PSNR”不同。全量数据以 **270 个场景** 为重采样单位，3,000 次 bootstrap 给出 95% 区间；同一场景在五档中的均值配对相减。区间反映场景抽样差异，不包括采集日期、硬件条件或补采决策带来的系统误差。选定 10 张图的区间以图像内容为单位重采样，先在各内容内平均纳入的采集：0—80 dB 各 3 次，90 dB 为第 1、3 次共 2 次。

IQ 方法沿用前期 Stage 1/2 的时窗和带宽口径，但首先对 **5 MSPS 原始复数 IQ 作 150 kHz 时域下变频**：`z[n] = IQ[n] × exp(−j2π × 150000 × n / 5000000)`。按采集元数据定位有效图像和 padding，分别对下变频后的样本作 16,384 点 Welch PSD；去除基带载波附近 ±1 kHz，扣除 padding 谱并按 5 倍噪声尺度检测调制频谱，再在 ±100 kHz 范围求 90/95/99% 占用带宽。恒灰相位诊断同样从 150 kHz 下变频开始，再用恒值区间细估小的残余频偏。原始 IQ 的载波峰只用于核验中频位置，不参与基带频谱的频率轴平移。频谱功率使用原始 IQ 数字样本单位，未校准为天线端瓦特或 dBm；载波/噪底比也不是解调后图像 SNR。每个 IQ 文件的频谱在 [`psd_npz/`](analysis/results/attenuation_300ksps/psd_npz/) 中留存。

## 3. 全量 REDS 图像质量

| 衰减 | 帧数 | 平均 PSNR dB（场景 95% CI） | 平均 SSIM | MAE 灰度级 | 高频 RMSE | 时间差误差 |
|---:|---:|---:|---:|---:|---:|---:|
| 0 dB | 27,000 | 21.043 [20.783, 21.319] | 0.5953 | 14.60 | 20.74 | 24.99 |
| 60 dB | 27,000 | 21.038 [20.776, 21.308] | 0.5943 | 14.63 | 20.75 | 25.02 |
| 70 dB | 27,000 | 20.999 [20.738, 21.259] | 0.5856 | 14.84 | 20.82 | 25.22 |
| 80 dB | 27,000 | 20.600 [20.372, 20.829] | 0.5177 | 16.38 | 21.55 | 27.16 |
| 90 dB | 27,000 | 18.083 [17.955, 18.212] | 0.3089 | 24.35 | 27.79 | 40.23 |

同一场景配对后，相对 0 dB 的平均 PSNR 变化分别为：60 dB **−0.005** [−0.0065, −0.0034]、70 dB **−0.044** [−0.0482, −0.0401]、80 dB **−0.443** [−0.4768, −0.4127]、90 dB **−2.960** [−3.1074, −2.8197] dB。90 相对 80 dB 又变化 **−2.517** [−2.625, −2.410] dB；SSIM 变化 −0.2088 [−0.2154, −0.2023]。0—60 dB 之间虽有可检测的微小均值差异，实际图像质量近乎相同；80 dB 开始明显退化，90 dB 出现大幅下降。0 与 90 dB 的 PSNR 第 5 百分位由 17.98 降到 16.06 dB。完整统计见 [`image_condition_summary.csv`](analysis/results/attenuation_300ksps/image_condition_summary.csv) 与 [`paired_scene_change_summary.csv`](analysis/results/attenuation_300ksps/paired_scene_change_summary.csv)。

![全量图像质量](analysis/results/attenuation_300ksps/figures/01_full_reds_quality.png)

![逐场景配对差值](analysis/results/attenuation_300ksps/figures/02_paired_scene_changes.png)

90 dB 的 275 条补采路径从 **所有档位同时剔除** 后，90 dB 平均 PSNR 从 18.0830 变为 18.0822 dB，SSIM 从 0.30891 变为 0.30886；主结论对这些路径的纳入不敏感。此敏感性检查不能恢复补采之前未保留的完整接收尝试。

## 4. 选定图像与测试图

| 衰减 | 选定 REDS 配对数 | 内容平均 PSNR dB | 内容平均 SSIM | 恒灰 PSNR dB | 渐变 PSNR dB | 竖条 PSNR dB |
|---:|---:|---:|---:|---:|---:|---:|
| 0 dB | 30 | 20.54 | 0.601 | 48.56 | 37.94 | 7.22 |
| 60 dB | 30 | 20.50 | 0.599 | 47.89 | 37.52 | 7.23 |
| 70 dB | 30 | 20.48 | 0.590 | 39.84 | 36.00 | 7.18 |
| 80 dB | 30 | 20.15 | 0.522 | 29.57 | 30.42 | 7.08 |
| 90 dB | 20 | 17.64 | 0.320 | 21.14 | 21.20 | 6.97 |

选定 REDS 与全量数据的趋势一致。90 dB 仅使用第 1、3 次采集，内容平均 PSNR 为 17.635 dB、SSIM 为 0.3198。测试图的恒灰行条纹幅度由 0 dB 的 1.24 增至 90 dB 的 18.41 灰度级，表明高衰减下有明显结构化误差。竖条对比度保留量在各档约 0.34，棋盘格 PSNR 约 10.3—10.8 dB，随机灰度图约 10.7—11.0 dB：这些图案在低衰减时就有较大的固定重建损失，不能把其绝对 PSNR 当作纯噪声指标。随机图相邻差分保留量的上升主要与噪声增多一致，不能解释成细节恢复。详见 [`selected_condition_summary.csv`](analysis/results/attenuation_300ksps/selected_condition_summary.csv) 和 [`pattern_condition_summary.csv`](analysis/results/attenuation_300ksps/pattern_condition_summary.csv)。

![选定图像](analysis/results/attenuation_300ksps/figures/04_selected_reds_quality.png)

![测试图](analysis/results/attenuation_300ksps/figures/05_test_pattern_quality.png)

## 5. IQ 频谱与恒灰噪声

这批 IQ 的 JSON 记录 RX 中心频率为 400 MHz；Welch 频率格点上的载波峰为约 150.146 kHz，恒灰相位细估的 IF 约 150.000 kHz。前期 300 kSPS 其他批次的中心频率和接收设置可能不同，不能直接比较绝对 IQ 功率或固定杂散位置。

| 衰减 | REDS IQ 窗口 | 载波/远端 padding 噪底中位 dB | 检出调制功率中位（样本单位） | 检出 OBW95 中位 kHz |
|---:|---:|---:|---:|---:|
| 0 dB | 30 | 95.04 | 1.044×10⁻² | 22.93 |
| 60 dB | 30 | 75.27 | 8.866×10⁻⁷ | 22.87 |
| 70 dB | 30 | 65.36 | 8.806×10⁻⁸ | 22.17 |
| 80 dB | 30 | 55.19 | 7.995×10⁻⁹ | 19.48 |
| 90 dB | 21 | 45.12 | 7.550×10⁻¹⁰ | 13.98 |

纳入分析的 REDS **141 组 IQ** 均检出调制。90 dB 保留的 21 组中有 4 组 JSON 校准相位阶跃不再单调，其他档位没有。测试图在 80 dB 有 1 组、90 dB 有 3 组未检出调制，均对应恒灰弱调制图案；不能把“未检出”当作图像帧丢失。OBW95 随衰减减小，受到高频分量先跌入检测噪底的影响，**不能**据此宣称发射信号的物理带宽收窄。频谱结果见 [`iq_condition_summary.csv`](analysis/results/attenuation_300ksps/iq_condition_summary.csv)。

![150 kHz 下变频后的 REDS IQ 频谱](analysis/results/attenuation_300ksps/figures/07_reds_modulation_psd.png)

恒灰图在每次独立采集中测 12 个居中的 4 ms 恒值区间；下表先汇总每次采集，再取三次采集的中位数。相位采用圆周残差，避免弱信号下 `unwrap` 产生假性的多圈漂移。

| 衰减 | 幅度中位（样本单位） | 幅度变异系数中位 | 相位圆周残差标准差中位 rad |
|---:|---:|---:|---:|
| 0 dB | 1.0176 | 0.0103 | 0.0065 |
| 60 dB | 0.00897 | 0.0144 | 0.0155 |
| 70 dB | 0.00279 | 0.0437 | 0.0441 |
| 80 dB | 0.000876 | 0.1381 | 0.1418 |
| 90 dB | 0.000300 | 0.3770 | 0.5111 |

恒灰结果表明相对幅度扰动和相位扰动随衰减明显增加，与图像质量在 80—90 dB 加速下降一致；这里是同批数据的关联诊断，不是独立的因果或器件噪声标定。12 个区间也不应当算作 12 次独立硬件采集。详见 [`flat_iq_condition_summary.csv`](analysis/results/attenuation_300ksps/flat_iq_condition_summary.csv)。

## 6. 空间误差与解释边界

每场景取首帧、每档 270 帧做 Stage 3 风格的残差空间诊断。横向相邻误差相关从 0 dB 的 0.640 增至 90 dB 的 0.765；行均值误差的标准差从 2.81 增至 6.24 灰度级。暗区（GT 0—15）平均偏差为 +11.75→+15.12，亮区（GT 240—255）为 −17.81→−22.92。这与压缩对比度及行结构化误差相符，不能用独立同分布白噪声模型概括。全量图像“梯度保留量”在 90 dB 升高也含有噪声梯度，不能解释为真细节增多。空间采样结果见 [`spatial_condition_summary.csv`](analysis/results/attenuation_300ksps/spatial_condition_summary.csv) 和 [`conditional_gray_error.csv`](analysis/results/attenuation_300ksps/conditional_gray_error.csv)。

![同一 GT 帧对照](analysis/results/attenuation_300ksps/figures/11_example_same_gt_frame.png)

本文的结论针对这些保存成功并可配对的帧，以及采集窗口中的 IQ。补采前各档尝试次数、未保存帧、天线端接收功率、AGC/模拟增益的独立标定均不在现有数据中，所以不报告真实丢帧率或接收灵敏度门限。选定图像中的内容差异会混杂逐文件 IQ 功率与 PSNR 的相关，不能用该相关量估计频谱特征对质量的因果贡献。

## 7. 复现与产物

在项目根目录依次运行：

```bash
PYTHONPATH=analysis python3 analysis/attenuation_300_manifest.py
PYTHONPATH=analysis python3 analysis/attenuation_300_images.py
PYTHONPATH=analysis python3 analysis/attenuation_300_iq.py
PYTHONPATH=analysis python3 analysis/attenuation_300_spatial.py
PYTHONPATH=analysis python3 analysis/attenuation_300_flat_iq.py
MPLCONFIGDIR=/tmp/mpl-attenuation PYTHONPATH=analysis python3 analysis/attenuation_300_summarize.py
```

逐帧主指标保存在 [`image_metrics.csv.gz`](analysis/results/attenuation_300ksps/image_metrics.csv.gz)，218 组纳入分析的逐 IQ 指标在 [`iq_metrics.csv`](analysis/results/attenuation_300ksps/iq_metrics.csv)，整次排除的 11 组另列于 [`excluded_acquisition_iq.csv`](analysis/results/attenuation_300ksps/excluded_acquisition_iq.csv)。其他表、12 组 PNG/PDF/SVG 图表在 [`attenuation_300ksps/`](analysis/results/attenuation_300ksps/) 中。代码入口说明见 [`analysis/README.md`](analysis/README.md)。
