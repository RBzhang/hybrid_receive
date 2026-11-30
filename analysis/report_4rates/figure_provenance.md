# Figure provenance

- 52 newly rendered line/scatter charts: see plot_specs_*.json and plot_data/*.csv. Quantile-grid distributions (not exact ECDF) and complexity use the locally available full image_metrics.csv filtered to 108,000 records; remaining new plots use committed per-rate summary CSVs.
- 50 and 51 are original endpoint-only SVGs (100 and 500 kSPS) copied unchanged from the pinned source commit.
- 52 retains four independent measured SVG spectrum curves from the pinned source figure, removing the excluded-rate curve and legend. Original axis limits retained; not a new PSD calculation.
- Source-rate-specific statistics were retained; shared magnitude fit and cross-rate spur statistics recomputed on four rates. No original capture or five-rate shared bootstrap rerun.
- Raw-data-only spectrograms, heatmaps and waveform panels that cannot be safely regenerated from accessible summaries are not included. The 55 present figures are not a one-to-one reproduction of all 55 original plot types.
