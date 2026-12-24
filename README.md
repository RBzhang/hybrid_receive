# Hybrid digital–analog backscatter: hardware, receiver and measured data analysis

> **2026-12-24 0 dBm 无线混合采集：** [最新报告（含正式配置、距离统计、独立CSV核查）](analysis/MIXED_V2_INITIAL_REPORT_20261224.md)。固定激励源和Tag、移动RX（0.5–2 m），400/410 MHz，标称天线3 dBi，20组2000帧。旧20 dBm结论仅保留历史，不纳入论文。等待冻结U1恢复及连续IQ切换分析。

> **2026-12-24 RF correction:** All reported experiments use 400 MHz CW excitation; +10 MHz shifted captures receive at 410 MHz, unshifted at 400 MHz. See [authoritative settings](RF_CONFIGURATION_CORRECTION_20261224.md). Historical GRC/JSON fields are preserved, not treated as measured RF settings.

This repository contains the analysis code, measured statistics, and paper
figures for the existing analog backscatter video captures. The results use
135,000 successfully received REDS frames, their grayscale ground truth and
decoder JSON, plus 75 selected raw IQ windows. No receiver, 35 kHz receive
filter, protocol, or decoder was changed to produce these results.

## System and documentation map

The research chain starts at the grayscale DAC/varactor reflection network,
adds RF-switch frequency translation, and ends at the analog v2 receiver and
measured-link analysis. The single-node capture–backscatter–receive–playback
path is established; digital-keyframe and multi-node system benefits remain
separate validation targets.

| Document | Role |
|---|---|
| [Backscatter hardware design and optimization](BACKSCATTER_HARDWARE.md) | Original serial switch topology, measured phase-span compression, ADG901 comparison, circulator-based optimization, current hardware evidence and limitations |
| [Receiver implementation](RECEIVER_IMPLEMENTATION.md) | USRP excitation, IF downconversion, fixed receive filter, timing and grayscale decoding |
| [Protocol and data guide](RECEIVED_DATA_GUIDE.md) | Frame organization, capture provenance, BMP/JSON/FC32 pairing |
| [Stage 1](ANALOG_DATA_ANALYSIS_REPORT.md) and [Stage 2](ANALOG_ANALYSIS_STAGE2_REPORT.md) | Image fidelity, modulation spectrum, spatial and temporal information |
| [Stage 3](ANALOG_ANALYSIS_STAGE3_REPORT.md), [Stage 4](ANALOG_ANALYSIS_STAGE4_REPORT.md), [Stage 5](ANALOG_ANALYSIS_STAGE5_REPORT.md) | Static IQ response, distortion, timing, dynamic response and equivalent models |
| [Reproduction commands](analysis/README.md) and [repository guide](GIT_REPOSITORY_GUIDE.md) | Offline analysis workflow and data availability |

The hardware history and the current captured data are complementary evidence:
the former documents the phase-range optimization, while the latter
characterizes the remaining end-to-end distortion. The reported IQ IF is not
the RF-switch translation clock. No hardware-component-only bandwidth is
inferred from the BMP equivalent response.

## Data availability and reproduction

The original `receivedImage/` images, JSON, and FC32 IQ are **not included**
in this Git repository. To rerun from source, place the existing data tree at
`receivedImage/` with the paths specified in the data guide. Python 3,
NumPy, pandas, Pillow, and Matplotlib are required. The analysis scripts read
those files without modifying them and write to `analysis/results/`.

The repository includes all 75 processed Welch PSDs, their baseband and ideal
reference spectra, aggregate plot data, and all PDF/SVG/PNG figures. Three
large frame-level tables are stored as lossless gzip files to keep each Git
object below GitHub's file-size limit:

```text
analysis/results/image_metrics.csv.gz                    135,000 frames
analysis/results/stage2/spatial_frame_metrics.csv.gz     135,000 frames
analysis/results/stage2/fusion_frame_metrics.csv.gz      108,000 non-keyframes
```

Run `gzip -dk` on these files to obtain the CSV paths expected by the plotting
scripts. The full analysis scripts regenerate the uncompressed CSVs when the
original captures are available. Smoke-test output files are omitted.

## Reading the frequency results

The strong spectral line is the acquisition-specific target IF carrier
component. It need not be interpreted as a separate inserted pilot tone. Each measured Welch PSD is recentered using its
verified IF, and the central line is excluded before reporting the detected
baseband modulation bandwidth. The main bandwidth plots use modulation-only
OBW95 under the stated noise, notch, and integration settings. Carrier-inclusive
1–3 kHz OBW values are retained only as diagnostics; they are not video
communication bandwidth. See the second-stage report for the sensitivity
analysis and limits of this measurement.

The digital keyframe in GOP comparisons is an **ideal GT keyframe**, not a
received digital wireless frame. The available captures include successful
analog receptions only and cannot establish a link-wide frame-loss rate.
