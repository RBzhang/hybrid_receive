# Stage 4：IQ 分段对齐、动态响应与边界效应（四档）

> **四档汇报快照（2026-11-30）**：仅使用 100、300、400、500 kSPS；200 kSPS 全部暂缓纳入。原始历史五档结果见源提交 [16d38177](https://github.com/RBzhang/hybrid_receive/tree/16d38177202bcddf6557c5946b8d244de0ea1a8c)，不属于本版图表。

IQ 5 MSPS 逐文件 DDC；IF 约 50/150/200/250 kHz。保留 60 个捕获的 720 个 Barker-7 标记；最低捕获 marker score 0.99459。单比例映射最大标记偏差 343.65 μs，分段映射用于诊断；5 MSPS 的 0.2 μs 采样间隔不代表绝对定位精度。原始 IQ 不经过现有 35 kHz 数字低通；额外目标隔离和噪声仍影响估计。

| kSPS | 按行重置 RMSE | 按协议组连续 RMSE | 差值 95% 场景 CI |
|---:|---:|---:|---:|
| 100 | 12.84 | 12.82 | -0.028 至 -0.009 |
| 300 | 14.55 | 14.41 | -0.187 至 -0.101 |
| 400 | 14.82 | 14.60 | -0.266 至 -0.159 |
| 500 | 14.88 | 14.58 | -0.365 至 -0.231 |

按组连续历史模型更接近真实蛇形发送。最新统一幅频拟合采用 Stage 5 的按组连续 FIR，并在排除该档后重新拟合，详见 Stage 5，不再引用旧五档联合拟合。恒灰 IQ 相位残差含慢变项及干扰，不是纯白噪声。阶跃时间具有估计方法依赖性，稳健值见 Stage 5。

## 图表
- [23 fir magnitude](analysis/report_4rates/figures/23_fir_magnitude.svg)
- [24 fir phase](analysis/report_4rates/figures/24_fir_phase.svg)
- [25 fir group delay](analysis/report_4rates/figures/25_fir_group_delay.svg)
- [26 fir impulse](analysis/report_4rates/figures/26_fir_impulse.svg)
- [27 fir step](analysis/report_4rates/figures/27_fir_step.svg)
- [30 ddc if](analysis/report_4rates/figures/30_ddc_if.svg)
- [31 timing error](analysis/report_4rates/figures/31_timing_error.svg)
- [32 marker quality](analysis/report_4rates/figures/32_marker_quality.svg)
- [33 flat phase residual](analysis/report_4rates/figures/33_flat_phase_residual.svg)
- [34 flat phase drift](analysis/report_4rates/figures/34_flat_phase_drift.svg)
- [39 boundary model](analysis/report_4rates/figures/39_boundary_model.svg)

数据：[四档汇报目录](analysis/report_4rates/README.md)。
