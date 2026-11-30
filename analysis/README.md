# Existing analog v2 data analysis

Run from repository root with Python 3, NumPy, Pillow, pandas and Matplotlib:

```bash
python3 analysis/analog_data_analysis.py --smoke
python3 analysis/iq_spectrum.py --smoke
python3 analysis/analog_data_analysis.py --all
python3 analysis/iq_spectrum.py
python3 analysis/pattern_analysis.py
MPLCONFIGDIR=/tmp/mpl-wireless-cam python3 analysis/summarize_and_plot.py
```

All scripts read `receivedImage/` and write under `analysis/results/`. The
full per-frame CSV contains all 135,000 image pairs; each IQ PSD is retained
as a compressed NPZ with the common frequency grid. The figure source tables
are CSV or NPZ in the same result directory. Figure exports have PDF, SVG and
PNG forms. No receiver is run or changed.

`RealAnalogREDSGOP` in `reds_gop_dataset.py` returns 17-frame NumPy tensors.
The `ideal_digital_keyframe` field is GT and is explicitly an ideal keyframe
condition. No measured digital keyframe is present. Scene IDs are partitioned
once across all five rates, preventing scene leakage.

See `../ANALOG_DATA_ANALYSIS_REPORT.md` for definitions, interpretation and
limitations. These results are analyses of successful decoded frames only.

## Stage 2

The second-stage scripts read the same stored data and the Stage-1 PSD NPZs.
They write only under `analysis/results/stage2/`:

```bash
python3 analysis/stage2_spatial.py --smoke
python3 analysis/stage2_iq_reference.py --smoke
python3 analysis/stage2_fusion.py --smoke
python3 analysis/stage2_spatial.py
python3 analysis/stage2_iq_reference.py
python3 analysis/stage2_iq_post.py
python3 analysis/stage2_baseband_bandwidth.py
python3 analysis/stage2_fusion.py
python3 analysis/stage2_fusion_post.py
python3 analysis/stage2_dataset_audit.py
MPLCONFIGDIR=/tmp/mpl-wireless-cam python3 analysis/stage2_summarize_plot.py
```

Stage-2 fusion SSIM uses **8×8 nonoverlapping local windows** for the four
baselines; its values are comparable to each other, while Stage-1 SSIM uses
7×7 sliding windows. The motion baseline estimates one translation from the
GT keyframe and the current *received* analog frame. Current-frame GT is
used solely for scoring. `ANALOG_ANALYSIS_STAGE2_REPORT.md` documents the
frequency bins, simulation reference, IQ thresholds and statistical limits.
The bandwidth analysis re-centers each raw-IQ Welch PSD by its *measured*
intermediate frequency. It removes the deliberately inserted IF line and
reports detected baseband modulation OBW90/95/99, with OBW95 used for the
main figures and resource table. `baseband_modulation_bandwidth.csv` and
`baseband_psd_npz/` retain all 75 IQ results and the sensitivity sweeps.
The 35 kHz receive filter is not changed or applied to these saved IQ data.
