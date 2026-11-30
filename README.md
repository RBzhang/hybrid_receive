# Hybrid digital–analog backscatter: measured analog data analysis

This repository contains the analysis code, measured statistics, and paper
figures for the existing analog backscatter video captures. The results use
135,000 successfully received REDS frames, their grayscale ground truth and
decoder JSON, plus 75 selected raw IQ windows. No receiver, 35 kHz receive
filter, protocol, or decoder was changed to produce these results.

Start with [the data guide](RECEIVED_DATA_GUIDE.md), the
[first analysis report](ANALOG_DATA_ANALYSIS_REPORT.md), and the
[second-stage report](ANALOG_ANALYSIS_STAGE2_REPORT.md). The full command
sequence is in [analysis/README.md](analysis/README.md).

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

The strong spectral line is an intentionally inserted, acquisition-specific
intermediate-frequency tone. Each measured Welch PSD is recentered using its
verified IF, and the central line is excluded before reporting the detected
baseband modulation bandwidth. The main bandwidth plots use modulation-only
OBW95 under the stated noise, notch, and integration settings. Carrier-inclusive
1–3 kHz OBW values are retained only as diagnostics; they are not video
communication bandwidth. See the second-stage report for the sensitivity
analysis and limits of this measurement.

The digital keyframe in GOP comparisons is an **ideal GT keyframe**, not a
received digital wireless frame. The available captures include successful
analog receptions only and cannot establish a link-wide frame-loss rate.
