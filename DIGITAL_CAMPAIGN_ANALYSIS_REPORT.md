# 数字接收图像与 IQ 数据分析

> **2026-12-24 频率补充：** 所有实验实际 CW 激励为 400 MHz；无移频有线衰减数字采集在 400 MHz，10 MHz 移频无线接收在 410 MHz。不同选定捕获的现有元数据及衰减未知口径不改写。参见[统一频率设置](RF_CONFIGURATION_CORRECTION_20261224.md)。

分析批次：`receivedImage/digital_REDS/`、`digital_IQ_select/`、`digital_IQ_test/`。分析日期：2026-12-18。原始接收文件保持不变；脚本和产物位于 `analysis/digital_campaign_*.py` 与 `analysis/results/digital_campaign/`。

## 数据范围与配对

全量 REDS 包含 1 Mbps/90 dB、2 Mbps/85 dB、2 Mbps/90 dB、3 Mbps/85 dB、3 Mbps/90 dB、4 Mbps/85 dB、4 Mbps/90 dB 七个条件；每条件有 270 个场景、每场景 100 帧，共 189,000 对 GT 与接收 BMP/JSON。`digital_4Mbps_85` 目录省略了 `dB` 后缀，统计时按 85 dB 归档。选定 REDS 有四速率、每速率三次、每次 10 张，共 120 组 IQ/BMP/JSON；测试图有 66 组，其中按固定图案顺序可配对 60 组，额外编号的 6 组只用于 IQ 频谱。选定图像的固定编号与 GT 内容核对通过，不通过相似度搜索改变配对。

## 方法

图像质量沿用模拟 Stage 1 的 7×7 有效窗口 SSIM、PSNR、MAE、低高频误差、梯度与相邻帧时间差误差。数字图还计算完全一致帧比例、GT 与 BMP 像素字节的异或比特差异，并从解码 JSON 统计 PN 行同步失败数和预测行数。每场景首帧另做空间误差相邻相关、行均值误差和按 GT 灰度分组的偏差分析。字节差异是**解码后图像的误差比例**，不等于射频链路的原始 BER；JSON 说明无 CRC，成功保存的帧也不能用于推断全部发送帧的丢失率。全量质量以场景为重采样单位，2,000 次 bootstrap 给出 95% 区间；85/90 dB 差异只在同时具有两档数据的 2、3、4 Mbps 上逐场景配对。

原始 IQ 的采样率随速率变化：1、2、3、4 Mbps 的采集分别为 5、10、16.667、20 MSPS。抽查原始谱峰后，各速率分别使用 **50、100、150、200 kHz** 作为中频，对复数 IQ 样本乘 `exp(−j2π f_IF n/f_s)` 做时域下变频，再在完整帧内取 64 个 Welch 窗估计基带 PSD。3 Mbps 的实际 IQ 采样率为 16.667 MSPS，分析采用每份 JSON 的实际值。调制谱指标去除载波附近至少 ±3 kHz，并用远离调制的频谱中位噪底做阈值扣除。IQ 截取窗口没有可确认的无调制 padding，因此此处不用模拟分析的 payload 减 padding 法；占用带宽是明确阈值下的**检出基带调制带宽**，受噪底和图案内容影响。IQ 数字幅度没有天线端功率标定。

## 全量 REDS 图像结果

| 速率/衰减 | 帧数 | 平均 PSNR dB | 平均 SSIM（场景 95% CI） | 解码图像比特差异 | 平均 MAE | 有行同步失败的帧 |
|---|---:|---:|---:|---:|---:|---:|
| 1 Mbps / 90 dB | 27,000 | 28.98 | 0.8828 [0.8794, 0.8862] | 0.003658 | 0.930 | 0.0% |
| 2 Mbps / 85 dB | 27,000 | 43.45 | 0.9950 [0.9948, 0.9951] | 0.000146 | 0.037 | 0.0% |
| 2 Mbps / 90 dB | 27,000 | 19.85 | 0.5033 [0.4928, 0.5130] | 0.029997 | 7.503 | 3.22% |
| 3 Mbps / 85 dB | 27,000 | 35.08 | 0.9674 [0.9663, 0.9685] | 0.000952 | 0.240 | 0.03% |
| 3 Mbps / 90 dB | 27,000 | 17.51 | 0.3853 [0.3760, 0.3949] | 0.051538 | 12.666 | 11.28% |
| 4 Mbps / 85 dB | 27,000 | 28.42 | 0.8594 [0.8516, 0.8669] | 0.004738 | 1.200 | 1.16% |
| 4 Mbps / 90 dB | 27,000 | 15.53 | 0.2943 [0.2856, 0.3027] | 0.081902 | 19.567 | 74.47% |

上述 PSNR 是逐帧 PSNR 的平均。七组全量数据的**完全一致帧比例均为 0**，所以没有无穷大 PSNR 参与均值；数值的主趋势与 SSIM、MAE 和比特差异一致。`filled_pixels` 在元数据中表示完成输出的像素数，不能解释成错误像素数，因此同步诊断采用失败行数与预测行数。全量明细见 [`condition_summary.csv`](analysis/results/digital_campaign/condition_summary.csv)，逐帧指标分别保存在七个 `digital_*.csv.gz` 文件中。

![全量数字图像质量](analysis/results/digital_campaign/figures/01_full_quality.png)

![解码行同步诊断](analysis/results/digital_campaign/figures/02_decoder_diagnostics.png)

## 同场景 85/90 dB 比较

同一场景在 90 dB 相对 85 dB 的变化：

| 速率 | SSIM 差值（场景 95% CI） | 解码图像比特差异增加 | 有行同步失败的帧比例增加 |
|---:|---:|---:|---:|
| 2 Mbps | −0.4917 [−0.5017, −0.4818] | +0.02985 [0.02964, 0.03009] | +3.22 个百分点 |
| 3 Mbps | −0.5821 [−0.5907, −0.5729] | +0.05059 [0.05027, 0.05091] | +11.25 个百分点 |
| 4 Mbps | −0.5650 [−0.5725, −0.5584] | +0.07716 [0.07679, 0.07753] | +73.31 个百分点 |

90 dB 下，升高速率伴随更大的图像字节误差、MAE 和行同步问题。4 Mbps/90 dB 平均每帧有约 1.485 个预测行，表明同步恶化显著；其余错误仍可能在已判为同步成功的行内发生。1 Mbps 没有对应的 85 dB 数据，因此不进入配对差值。完整配对值见 [`paired_90_minus_85.csv`](analysis/results/digital_campaign/paired_90_minus_85.csv)。

![同一 GT 帧在七个条件下的接收结果](analysis/results/digital_campaign/figures/05_same_gt_frame.png)

每场景首帧的空间诊断（每条件 270 帧）显示，残差标准差在 2 Mbps 的 85/90 dB 为 1.73/25.98 灰度级，在 3 Mbps 为 4.47/33.97，在 4 Mbps 为 9.90/42.61。90 dB 的行均值误差波动分别为 3.33、5.10、7.36 灰度级，提示弱信号条件下既有逐像素错误，也有行方向的结构化扰动。具体每场景值与按 GT 灰度分组的偏差见 [`spatial_scene_metrics.csv`](analysis/results/digital_campaign/spatial_scene_metrics.csv) 和 [`conditional_gray_error.csv`](analysis/results/digital_campaign/conditional_gray_error.csv)。

![空间误差](analysis/results/digital_campaign/figures/04_spatial_error.png)

## 选定图、测试图与基带 IQ

四种速率各有 30 张选定 REDS 图像，全部与对应 GT **逐像素完全一致**；五种测试图各有三次固定序号采集，共 60 张，也全部逐像素一致。该结论仅针对这些已保存的选定采集，不能替代全量 REDS 的衰减试验。六组额外 `000000` 测试图未用于图像质量统计。

| 速率 | 下变频 IF | 选定 REDS IQ 数 | 选定 IQ 载波/远端谱底中位 | 选定 IQ 检出 OBW95 中位 | OBW95 / 比特率 |
|---:|---:|---:|---:|---:|---:|
| 1 Mbps | 50 kHz | 30 | 54.66 dB | 1.256 MHz | 1.256 |
| 2 Mbps | 100 kHz | 30 | 55.84 dB | 2.512 MHz | 1.256 |
| 3 Mbps | 150 kHz | 30 | 54.59 dB | 3.756 MHz | 1.252 |
| 4 Mbps | 200 kHz | 30 | 58.09 dB | 5.018 MHz | 1.255 |

选定 REDS 基带检出带宽与比特率近似成比例，四档归一化 OBW95 约为 1.25。测试图因内容不同，其 OBW95 中位数约为 1.205、2.430、3.562、4.971 MHz；这包括六组没有固定 GT 配对的额外 IQ 窗口。所有选定 REDS 的下变频 PSD 最高谱格位于基带 0 Hz；部分测试图可抑制载波，因此测试图最高谱格不必在 0 Hz。频谱原始记录见 [`iq_metrics.csv`](analysis/results/digital_campaign/iq_metrics.csv)，每窗口 PSD 见 [`psd_npz/`](analysis/results/digital_campaign/psd_npz/)。

![下变频带宽](analysis/results/digital_campaign/figures/03_ddc_bandwidth.png)

## 解释边界与复现

三批数据并非每个速率与衰减的完整交叉实验。`digital_IQ_select` 和 `digital_IQ_test` 的目录没有衰减标签，不能把其 IQ 频谱直接归因于全量 REDS 的 85/90 dB 差异。全量目录中 1 Mbps 只有 90 dB；跨速率比较还可能受到采集设置差异影响。原始 IQ 截窗以已检出的帧为中心，不包含连续射频流中的全部尝试；完全一致帧比例只针对已保存的图像。

从项目根目录运行：

```bash
PYTHONPATH=analysis python3 analysis/digital_campaign_images.py
PYTHONPATH=analysis python3 analysis/digital_campaign_iq.py
PYTHONPATH=analysis python3 analysis/digital_campaign_spatial.py
MPLCONFIGDIR=/tmp/mpl-digital PYTHONPATH=analysis python3 analysis/digital_campaign_summary.py
```
