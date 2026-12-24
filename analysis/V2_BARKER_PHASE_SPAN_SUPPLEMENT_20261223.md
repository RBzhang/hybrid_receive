# Analog V2 Barker-13 phase span: four added shift captures

> **2026-12-24 RF confirmation:** All nine groups use 400 MHz excitation; the shared unshifted group receives at 400 MHz; both +10 MHz captures receive at 410 MHz. Other per-run RX/sideband details remain unarchived. See [configuration correction](../RF_CONFIGURATION_CORRECTION_20261224.md).

This supplement analyzes four new `receivedImage/` directories acquired with
`pm_rx_analog_v2_iq_gui.grc`: `V2_IQ_shift_0M`, `V2_IQ_shift_1Mraw`,
`V2_IQ_shift_5Mraw`, and `V2_IQ_shift_20Mraw`. Each saved JSON has a matching
FC32 IQ window and grayscale BMP. All 275 new frames are successfully decoded
frames. The earlier 295-frame analysis remains in
[`V2_BARKER_PHASE_SPAN_20261223.md`](V2_BARKER_PHASE_SPAN_20261223.md); its
per-frame CSV is unchanged. Across both batches there are 570 frames.

The measured **phase dynamic range** here is the settled Barker-13 0/255
chip-level phase separation, not the entire IQ phase trace's extreme-to-extreme
range. The four new sets use 5 MSps IQ, 500 kpixel/s, 800 IQ samples per chip,
and a dominant 250 kHz receive IF. The `raw` suffix denotes direct frequency
shifting by the internal switch, while `ring` denotes the circulator scheme.
The 0 MHz directory has no topology suffix, so it is reported separately
without assigning it to either scheme.

| New capture directory | Frames | Median (rad) | Median (deg) | P10–P90 (rad) | Observed min–max (rad) | Decoder calibration median (rad) |
|---|---:|---:|---:|---:|---:|---:|
| `V2_IQ_shift_0M` | 69 | 0.7752 | 44.41 | 0.7743–0.7759 | 0.7718–0.7764 | 0.7760 |
| `V2_IQ_shift_1Mraw` | 67 | 0.2513 | 14.40 | 0.2506–0.2521 | 0.2493–0.2526 | 0.2517 |
| `V2_IQ_shift_5Mraw` | 68 | 0.2452 | 14.05 | 0.2445–0.2461 | 0.2439–0.2465 | 0.2452 |
| `V2_IQ_shift_20Mraw` | 71 | 0.1861 | 10.66 | 0.1853–0.1866 | 0.1846–0.1873 | 0.1857 |

The new raw/internal-switch median falls from 0.2513 rad at 1 MHz to
0.1861 rad at 20 MHz, about 26% lower. Its new 5 MHz value lies between them;
the previously measured 10 MHz raw median is 0.2313 rad. By contrast, the
previously measured circulator medians at 1/5/10/20 MHz are
0.7890/0.7952/0.7877/0.7816 rad. At matched nominal shifts, the
circulator-to-raw median ratios are 3.14×, 3.24×, 3.41×, and 4.20×,
respectively. These are descriptive comparisons across separate acquisitions.
In particular, the earlier 10 MHz setup notes distinguish wireless
circulator reception from wired serial reception and different external
attenuation. The new frame JSONs do not document all such setup details, so
the ratios do not isolate the RF component's effect or quantify insertion
loss, RF efficiency, or frame error rate. The 0 MHz measurement is not used
as a control point for either topology.

## Method and reproducibility

The updated [`v2_barker_phase_span.py`](v2_barker_phase_span.py) applies the
same estimator as the original report. It mixes the saved IQ by −250 kHz,
averages the 65–90% settled portion of each 800-sample Barker chip, searches
a bounded alignment window around the JSON frame-head estimate, and fits the
13 unwrapped chip phases to an intercept, linear trend, and known Barker
signs. Twice the sign coefficient is the high–low phase difference. The
median alignment shift relative to the JSON estimate is around −300 IQ
samples; direct sampling at the estimate would include transitions and
underestimate the span. The median fit residuals for the four new sets are
all about 0.001 rad. The new Barker medians agree closely with the decoder's
independently stored 0/255 calibration-ramp separation (table last column).
The 1 MHz raw IQ also contains strong other spectral lines; the settled-chip
complex averaging suppresses them at the 250 kHz measurement tone.

From the repository root, with NumPy installed:

```bash
python3 analysis/v2_barker_phase_span.py \
  --sets V2_IQ_shift_0M V2_IQ_shift_1Mraw V2_IQ_shift_5Mraw V2_IQ_shift_20Mraw \
  --output analysis/results/v2_barker_phase_span_extra_20261223.csv
python3 analysis/summarize_v2_barker_phase_span_extra.py
```

The first CSV has one record per new frame and is published at
[`v2_barker_phase_span_extra_20261223.csv`](results/v2_barker_phase_span_extra_20261223.csv)
with the user's explicit approval. The second command combines it with the
**unchanged** original
`analysis/results/v2_barker_phase_span_20261223.csv` into
[`v2_barker_phase_span_comparison_20261223.csv`](results/v2_barker_phase_span_comparison_20261223.csv).
P10/P90 are empirical linear percentiles of successful frames, not
confidence limits or independent experiment repetitions. Raw IQ and images
stay local and are not part of the analysis repository.
