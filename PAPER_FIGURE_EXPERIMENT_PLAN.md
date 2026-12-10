# 论文图表补充任务：模拟接收与物理链路

日期：2026-12-10。基线：本仓库 03732398；论文 [Hybrid_video @ 6dfceb4](https://github.com/RBzhang/Hybrid_video/tree/6dfceb454c612340c1e4b984ccc0b23837e8266a/paper)。本任务是实验工程的执行建议，尚未执行。保持现有协议、硬件和五档数据；200 kSPS 使用重采 IQ，四档历史分支不覆盖。无需重新采集整套 REDS 或 IQ。论文补充衰减实验只展示七档有线条件，不展示旧 wireless 条件；不因此删除五档主实验物理证据。

## 交付优先级

| ID | 优先级 | 任务 | 执行类型 | 论文图 |
|---|---|---|---|---|
| RX1 | P0 | 五档信息保留、画质和资源组合图 | 现有数据重绘 | 模拟链路信息保留 |
| RX2 | P0 | 五档简单参考融合的相对原始观测增益 | 现有数据聚合 | 恢复设计动机 |
| RX3 | P0 | 静态幅相与频谱、动态阶跃与 FIR 两组图 | 现有数据重绘 | 物理链路 |
| RX4 | P1 | 测试图案方向性、空间频率响应和自然图像实例 | 现有数据聚合/导出 | 失真机理 |
| RX5 | P2 | 环形器与串联结构同条件扫频 | 可选补采硬件数据 | RF 硬件对照 |

## RX1：信息保留与资源

从 analysis/results/image_summary.csv、analysis/results/stage2/ 中 spatial_rate_bootstrap.csv、baseband_rate_quality_resource.csv 及对应报告提取 100/200/300/400/500 kSPS。输出四面板：(a) 低频/高频/帧差 Pearson，(b) 低频/高频 nMSE，(c) 原始 PSNR、SSIM（独立坐标或分面），(d) 条件可检测 OBW95 与像素调制 BWT（不同单位分面，不混作总RF占用）。保留现有270场景bootstrap区间，未归档区间不补造；全量135000成功帧不是恢复测试子集。各档 OBW95 依据10张自然图像的中位数，保持现有估计器；75组IQ不等于135000帧IQ。BWT定义 OBW95×76800/Fs；另列协议时隙100000/Fs，禁止混用。

## RX2：设计动机的五档证据

复用 Stage 2 fusion_frame_metrics.csv、fusion_scene_bootstrap.csv、fusion_paired_scene_bootstrap.csv、fusion_gain_by_gop_offset.csv。按 (rate,scene,frame) 核对 L=17 的四种方式（raw、repeat、direct、shift）目标集合一致，每档预期21600帧。输出：
- (a) 五档速率下三种方法相对 raw 的同帧均值差与场景级95%区间，水平零线；保留500 kSPS的原始绝对PSNR作小表或标注。
- (b) 参考间隔内偏移/最近参考距离分层，注明有效目标数和序列尾部处理。若已有文件仅含汇总，先核对同帧身份；不可将不同子集相减作为配对增益。
与恢复仓库 A1 的预对齐实验组合，说明简单融合的局限；不把简单平移对照等同于稠密光流或最终 PRAF。

## RX3：统一四张物理层图（优先重绘，不补采）

- 静态：Stage 3 iq_gray_response.csv、iq_amplitude_phase_metrics.csv；Stage 1 PSD NPZ（analysis/results/psd_npz/）、Stage 2 baseband_modulation_bandwidth.csv。分别显示幅度/相位随九级灰度，以及理想无记忆调相与实测条件可检测基带谱。对齐单位、采样率、归一化和频率轴，明确捕获数量。
- 动态：以 Stage 4 sample_step_curve_capture_bootstrap.csv、sample_step_by_capture.csv、sample_step_asymmetry_paired_capture.csv 绘制升/降沿；以 Stage 5 group_fir_complex_frequency_response.csv 和 Stage 4 continuous_frequency_response.csv 绘制幅频/相频与共享模型。采用 Stage 4 修正的定时，禁止回退到受后段定时偏差影响的旧IQ模型；保留原始升降沿非对称和置信区间，标明端到端等效而非器件单独带宽。
- 优先使用已存在的真实逐点CSV/NPZ；如表格不足以复原图，调用现有 analysis 脚本从本地原始 IQ 重导出，不从 PDF 像素或摘要数字拟造曲线。保留原始四张PDF作对照；若组合后字号不可读，使用两行布局而非强行横排。

## RX4：方向性失真和可视化（P1）

利用 pattern_metrics.csv、Stage 2 spatial_band_cross_spectra.csv、directional_band_cross_spectra.csv、spatial_spectrum_*ksps.npz、Stage 4 edge_direction_paired_unit_bootstrap.csv。展示同一测试图案在五档的条纹对比度、随机灰度相关、方向分层误差；自然图像选择固定同一源场景/帧，五档共同存在，展示 GT/100/300/500 kSPS 接收图及固定ROI。优先按事先定义的中位画质选样，并另保留高纹理/低纹理诊断；记录实际场景、帧、坐标、选择规则和数值，不只挑好看的例子。无需神经网络。

## RX5：可选硬件补采（非本轮阻塞）

仅当原有 VNA/接收记录不足时，复用当前串联和环形器样机，固定激励、偏压范围、负载、测量带宽和校准，以相同移频频率（无移频基线、1/5/20 MHz；环形器各点仅在实际可测时记录）对比相位跨度。每个条件重复测量并保存原始复数响应、测量配置和照片；若设备允许记录两状态 S 参数、插损/隔离。明确哪些是静态 VNA、哪些是实际收发侧带相位，不能混为同一受控曲线。无精确结果时仍保留定性结论，不填估计值。无需重画 PCB。

## 交付规范与验收

建议新建 analysis/results/paper_figures_20261210/{data,figures,manifest.json,README.md}，使用新目录，不覆盖 Stage 1–5。每个图导出矢量PDF与PNG预览（300dpi），CSV逐点数值含单位、rate、sample_count、CI上下限（如有）、估计器和源文件；manifest记录基线commit、脚本、运行命令、数据哈希（尤其200 kSPS）、抽样种子、运行环境。原始大文件本地保留，Git提交轻量结果和脚本。统一字体、轴标签、颜色与线型；场景级和IQ捕获级区间分别标明。验收先核对现有报告数字（如低频 .995→.967、高频 .801→.430、BWT15.23→3.05），再检查新图和所有索引。若原始文件本地缺失，记录缺项，不伪造。完成后通知主仓库以固定提交同步，本文档本身不代表实验完成。
