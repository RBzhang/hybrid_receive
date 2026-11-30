# 四档汇报分析与复现

源提交：[16d38177](https://github.com/RBzhang/hybrid_receive/tree/16d38177202bcddf6557c5946b8d244de0ea1a8c)。完整实验分析脚本保持原样；本分支报告只使用 100/300/400/500 kSPS。所有当前发布图和表集中在 [report_4rates](report_4rates/README.md)。

- 运行 `node analysis/report_4rates/render_report.mjs` 可从固定 plot_specs 重新生成52张汇报 SVG；三张来源图已直接保存。
- `report_4rates/tables` 保留使用的四档 CSV 子集及重新计算的统计量；plot_data 是绘图点。
- 后续获得完整原始数据时，回到 main（或由其建立新采集分支），依据历史 [analysis/README.md](https://github.com/RBzhang/hybrid_receive/blob/16d38177202bcddf6557c5946b8d244de0ea1a8c/analysis/README.md) 运行原完整分析流程。原脚本仍采用五档 RATES，不能直接在本快照运行并期望得到四档分析。
- 原先 `analysis/results` 的五档成果仅从此汇报分支移除，历史提交和 main 不受影响；原始采集文件不受修改。
- 本版没有重新生成原始数据依赖的所有历史图，也没有重跑共享场景 bootstrap；只使用已验证的现有结果及本地全量指标。详见报告证据边界。
