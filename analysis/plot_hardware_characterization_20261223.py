#!/usr/bin/env python3
"""Build single-column hardware figures from the two committed result CSVs.

Run from the repository root. Final output requires genuine Times New Roman::

    python3 analysis/plot_hardware_characterization_20261223.py

An optional --font-path accepts a locally available licensed TTF/OTF file.
--draft allows layout inspection with a fallback font and refuses the final
output directory. It must not be used for publication files.
"""

import argparse
import csv
import math
import re
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.ticker import FixedLocator, FixedFormatter, NullLocator
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
PHASE_CSV = ROOT / "analysis/results/v2_barker_phase_span_20261223.csv"
TONE_CSV = ROOT / "analysis/results/capture_tone_response_20261223.csv"
OUTPUT = ROOT / "analysis/results/hardware_characterization_20261223"
SOURCE_COMMIT = "10e1c4c3d9897c14e14f7f4bbe96a705d1f5299a"
HALF_POWER_DB = 10 * math.log10(0.5)
MM_PER_IN = 25.4


def read_csv(path):
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def phase_summary(path):
    raw = read_csv(path)
    names = (
        ("V2_IQ_shift1Mring", "Circulator", "OTA", 1, 76),
        ("V2_IQ_shift5Mring", "Circulator", "OTA", 5, 45),
        ("V2_IQ_shift_10Mring", "Circulator", "OTA", 10, 68),
        ("V2_IQ_shift20Mring", "Circulator", "OTA", 20, 66),
        ("V2_IQ_shift10Mraw", "Serial", "wired", 10, 40),
    )
    if len(raw) != 295:
        raise ValueError(f"expected 295 Barker frames, got {len(raw)}")
    rows = []
    for name, topology, connection, shift, expected in names:
        values = np.array([float(r["phase_span_rad"]) * 180 / math.pi
                           for r in raw if r["dataset"] == name])
        if len(values) != expected or not np.all(np.isfinite(values)):
            raise ValueError(f"unexpected Barker group {name}: {len(values)}")
        p10, median, p90 = np.quantile(values, [0.1, 0.5, 0.9], method="linear")
        rows.append(dict(dataset=name, topology=topology, connection=connection,
                         rf_shift_mhz=shift, n_frames=len(values),
                         median_deg=median, p10_deg=p10, p90_deg=p90,
                         phase_span_unit="deg"))
    if not np.allclose([r["median_deg"] for r in rows],
                       [45.21, 45.56, 45.13, 44.78, 13.25], atol=0.01):
        raise ValueError("Barker medians differ from the reviewed source batch")
    return rows


def tone_summary(path):
    raw = read_csv(path)
    expected = [500, 1000, 2000, 5000, 6000, 7000, 8000, 9000,
                10000, 12000, 15000, 20000]
    frequencies = [int(r["nominal_modulation_hz"]) for r in raw]
    if frequencies != expected:
        raise ValueError(f"expected 12 ordered tone frequencies, got {frequencies}")
    amp = np.array([float(r["phase_fundamental_peak_rad"]) for r in raw])
    if np.any(~np.isfinite(amp)) or np.any(amp <= 0):
        raise ValueError("invalid tone amplitude")
    reference = float(np.mean(amp[:3]))
    db = 20 * np.log10(amp / reference)
    i = frequencies.index(9000)
    if not (db[i] > HALF_POWER_DB > db[i + 1]):
        raise ValueError("half-power crossing is not between 9 and 10 kHz")
    crossing_hz = frequencies[i] + (frequencies[i + 1] - frequencies[i]) * (
        (HALF_POWER_DB - db[i]) / (db[i + 1] - db[i]))
    if abs(crossing_hz - 9139.2) > 1:
        raise ValueError("half-power interpolation differs from the reviewed source batch")
    rows = [dict(capture=r["capture"], modulation_hz=f,
                 phase_fundamental_peak_rad=a, reference_peak_rad=reference,
                 normalized_amplitude=a / reference, response_db=d,
                 is_measured=True)
            for r, f, a, d in zip(raw, frequencies, amp, db)]
    return rows, crossing_hz


def write_csv(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def configure_font(font_path, draft):
    if font_path:
        font_manager.fontManager.addfont(str(font_path))
        family = font_manager.FontProperties(fname=str(font_path)).get_name()
    else:
        try:
            filename = font_manager.findfont("Times New Roman", fallback_to_default=False)
            family = font_manager.FontProperties(fname=filename).get_name()
        except ValueError:
            family = None
    if family != "Times New Roman":
        if not draft:
            raise RuntimeError("Times New Roman is not installed. Supply --font-path "
                               "or install it; final figures were not generated.")
        family = "Liberation Serif"
    plt.rcParams.update({
        "font.family": family,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "axes.unicode_minus": False,
        "axes.linewidth": 0.65,
    })
    return family


def style_axes(ax, paired):
    ax.tick_params(axis="both", which="major", labelsize=7.0 if paired else 8.2,
                   width=0.65, length=2.4, pad=2)
    ax.grid(axis="y", color="0.87", linewidth=0.45)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_linewidth(0.65)


def phase_panel(ax, rows, paired=False):
    ring = [r for r in rows if r["topology"] == "Circulator"]
    wired = next(r for r in rows if r["topology"] == "Serial")
    x = np.array([r["rf_shift_mhz"] for r in ring])
    y = np.array([r["median_deg"] for r in ring])
    error = np.array([[r["median_deg"] - r["p10_deg"] for r in ring],
                      [r["p90_deg"] - r["median_deg"] for r in ring]])
    ax.errorbar(x, y, yerr=error, fmt="o-", color="#176B83", mfc="#176B83",
                mec="#176B83", linewidth=1.0, markersize=3.5 if paired else 4.2,
                elinewidth=0.85, capsize=2.0, capthick=0.8,
                label="Circulator" if paired else "Circulator (OTA)")
    ax.errorbar([wired["rf_shift_mhz"]], [wired["median_deg"]],
                yerr=[[wired["median_deg"] - wired["p10_deg"]],
                      [wired["p90_deg"] - wired["median_deg"]]],
                fmt="s", color="#A23E37", mfc="white", mec="#A23E37",
                markersize=3.7 if paired else 4.6, markeredgewidth=1.0,
                elinewidth=0.85, capsize=2.0, capthick=0.8,
                label="Serial" if paired else "Serial (wired)")
    ax.set_xscale("log")
    ax.set_xlim(0.8, 25)
    ax.set_ylim(0, 54)
    ax.xaxis.set_major_locator(FixedLocator([1, 5, 10, 20]))
    ax.xaxis.set_major_formatter(FixedFormatter(["1", "5", "10", "20"]))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_yticks([0, 15, 30, 45])
    ax.set_xlabel("RF shift (MHz)", fontsize=7.4 if paired else 8.5, labelpad=3)
    ax.set_ylabel("Phase span (deg)", fontsize=7.4 if paired else 8.5, labelpad=2)
    ax.legend(loc="lower left" if paired else "upper right",
              fontsize=6.1 if paired else 7.7,
              frameon=False, handlelength=1.2, borderpad=0.1,
              labelspacing=0.22, handletextpad=0.35)
    style_axes(ax, paired)


def tone_panel(ax, rows, crossing_hz, paired=False):
    x = np.array([r["modulation_hz"] / 1000 for r in rows])
    y = np.array([r["response_db"] for r in rows])
    # Explicit linear-frequency interpolation. On the log x axis a direct
    # Matplotlib segment would interpolate in displayed log-frequency instead.
    for i in range(len(x) - 1):
        xx = np.linspace(x[i], x[i + 1], 20)
        yy = np.interp(xx, x[i:i + 2], y[i:i + 2])
        ax.plot(xx, yy, color="#176B83", linewidth=1.0)
    ax.plot(x, y, "o", color="#176B83", markersize=2.8 if paired else 3.6)
    ax.axhline(HALF_POWER_DB, color="0.4", linewidth=0.8,
               linestyle=(0, (3, 2)))
    ax.plot([crossing_hz / 1000], [HALF_POWER_DB], marker="D", linestyle="none",
            mfc="white", mec="#A23E37", markeredgewidth=0.9,
            markersize=3.4 if paired else 4.4)
    if not paired:
        ax.annotate("9.14 kHz", (crossing_hz / 1000, HALF_POWER_DB),
                    xytext=(-58, -18), textcoords="offset points", fontsize=7.5,
                    color="#A23E37")
    ax.set_xscale("log")
    ax.set_xlim(0.43, 22)
    ax.set_ylim(-15, 1.4)
    ax.xaxis.set_major_locator(FixedLocator([0.5, 1, 2, 5, 10, 20]))
    ax.xaxis.set_major_formatter(FixedFormatter(["0.5", "1", "2", "5", "10", "20"]))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_yticks([-15, -10, -5, 0])
    ax.set_xlabel("Modulation frequency (kHz)", fontsize=7.4 if paired else 8.5,
                  labelpad=3)
    ax.set_ylabel("Normalized response (dB)", fontsize=7.4 if paired else 8.5,
                  labelpad=2)
    style_axes(ax, paired)


def save_figure(fig, output, basename):
    for ext in ("pdf", "svg", "png"):
        fig.savefig(output / f"{basename}.{ext}", dpi=350,
                    facecolor="white", transparent=False)
    plt.close(fig)


def make_figures(output, phase, tone, crossing):
    width = 85 / MM_PER_IN
    height = 83 / MM_PER_IN
    fig = plt.figure(figsize=(width, height))
    ax = fig.add_axes([0.55 / width, 0.55 / height,
                       2.52 / width, 2.43 / height])
    phase_panel(ax, phase)
    save_figure(fig, output, "fig_rf_phase_span_barker")

    fig = plt.figure(figsize=(width, height))
    ax = fig.add_axes([0.55 / width, 0.55 / height,
                       2.52 / width, 2.43 / height])
    tone_panel(ax, tone, crossing)
    save_figure(fig, output, "fig_bias_tone_response")

    width = 86 / MM_PER_IN
    height = 46 / MM_PER_IN
    fig = plt.figure(figsize=(width, height))
    panel_width = 1.13
    panel_height = 1.12
    ax_a = fig.add_axes([0.43 / width, 0.43 / height,
                         panel_width / width, panel_height / height])
    ax_b = fig.add_axes([2.02 / width, 0.43 / height,
                         panel_width / width, panel_height / height])
    phase_panel(ax_a, phase, paired=True)
    tone_panel(ax_b, tone, crossing, paired=True)
    ax_a.text(0, 1.09, "(a)", transform=ax_a.transAxes, fontsize=7.5)
    ax_b.text(0, 1.09, "(b)", transform=ax_b.transAxes, fontsize=7.5)
    save_figure(fig, output, "fig_hardware_characterization_pair")


def validate_final_pdfs(output):
    sizes = {
        "fig_rf_phase_span_barker": (85, 83),
        "fig_bias_tone_response": (85, 83),
        "fig_hardware_characterization_pair": (86, 46),
    }
    for basename, (width_mm, height_mm) in sizes.items():
        pdf = output / f"{basename}.pdf"
        info = subprocess.run(["pdfinfo", str(pdf)], check=True,
                              text=True, capture_output=True).stdout
        fonts = subprocess.run(["pdffonts", str(pdf)], check=True,
                               text=True, capture_output=True).stdout
        if not re.search(r"^Pages:\s+1$", info, re.MULTILINE):
            raise RuntimeError(f"PDF must have one page: {pdf}")
        match = re.search(r"^Page size:\s+([\d.]+) x ([\d.]+) pts", info,
                          re.MULTILINE)
        if match is None or any(abs(float(actual) - expected / MM_PER_IN * 72) > 0.02
                                for actual, expected in zip(match.groups(),
                                                            (width_mm, height_mm))):
            raise RuntimeError(f"incorrect PDF page size: {pdf}")
        font_lines = fonts.splitlines()[2:]
        if not font_lines:
            raise RuntimeError(f"PDF has no text fonts: {pdf}")
        for line in font_lines:
            name = re.sub(r"[^a-z]", "", line.split()[0].lower())
            if "timesnewroman" not in name or "yes" not in line:
                raise RuntimeError(f"non-embedded or substitute PDF font in {pdf}: {line}")
    print("Validated single-page PDF sizes and embedded Times New Roman fonts")


def write_readme(output, font, crossing_hz, draft):
    suffix = "DRAFT — not for publication" if draft else "Final figure set"
    text = f"""# Hardware characterization figures

{suffix}. Source data version: `hybrid_receive@{SOURCE_COMMIT}`. This task follows
`analysis/HARDWARE_FIGURE_TASK_20261223.md`. All plotted values derive from the
committed `analysis/results/v2_barker_phase_span_20261223.csv` and
`analysis/results/capture_tone_response_20261223.csv`, with no raw IQ needed
to redraw these published statistics.

Regenerate from the repository root with `python3 analysis/plot_hardware_characterization_20261223.py`.
Dependencies: NumPy, Matplotlib, genuine Times New Roman. Use `--font-path PATH`
to register a licensed local TTF/OTF when needed. Figures are 85 × 83 mm
(individual) and 86 × 46 mm (side-by-side), with 8.2–8.5 pt individual text
and 7.0–7.4 pt pair-panel text. Figure font: {font}. PNG is 350 dpi;
PDF/SVG retain vector lines. PDF font embedding and visible layout require
separate validation before final use.

`rf_phase_span_summary.csv` has four circulator OTA shifts (1/5/10/20 MHz,
76/45/68/66 successful decoded frames) and one serial wired 10 MHz capture
(40 frames). Error bars are empirical P10–P90 of per-frame settled Barker-13
0/255 phase separation, not confidence intervals. The 10 MHz medians are
45.13° versus 13.25° (about 3.41×). The project lead states that RX gain,
excitation power, bias range, and switch model/shift clock settings were
matched, while external attenuation differed. Serial reception was wired
and circulator reception OTA; the comparison is not a single-factor topology
test. IQ rate was 5 MSps and pixel rate was 500 kSps. Specific per-run RF
center, sideband, gain, and attenuation values are not in these CSVs.

`bias_tone_response_normalized.csv` contains only the twelve real tone
measurements. The reference is the mean phase fundamental peak for 0.5/1/2
kHz. The half-power line is {HALF_POWER_DB:.9f} dB; its linearly interpolated
frequency between the measured 9 and 10 kHz points is {crossing_hz / 1000:.4f}
kHz. The open diamond is an interpolated point, not a thirteenth capture.
The project lead describes this test as a wired circulator receiver without
RF shift, with a signal generator driving nominal 1.5–2.0 V sinusoidal bias
around the favorable static range, bypassing the video sender DAC. These
configuration details were not recorded in the IQ JSON. Each tone has one
independent 1 s, 5 MSps raw-IQ capture. Digital IF was 50 kHz; the analysis
does not use the normal receiver's 35 kHz low-pass. The nominal generator
voltage was not separately verified at the bias load. The interpolated
9.14 kHz crossing describes this received test chain, not one component's
intrinsic cutoff.

Suggested English captions:

**Fig. A.** Received Barker-13 phase span across RF shift settings. Markers
show medians; bars show per-frame P10–P90 among 295 successfully decoded
frames. Circulator reception was over the air at 1, 5, 10, and 20 MHz;
serial reception was wired at 10 MHz. Matched nominal gain, excitation,
bias range, and switch settings do not make this a single-factor topology
comparison because connection and external attenuation differed.

**Fig. B.** Received phase-modulation fundamental under sinusoidal bias drive
in the wired, no-RF-shift circulator setup. Each of twelve frequencies has
one 1 s raw-IQ capture. Response is normalized to the mean 0.5/1/2 kHz
amplitude. The open diamond marks the interpolated half-power crossing at
about 9.14 kHz, not a measured frequency or a component cutoff.

Suggested Chinese captions:

**图 A.** 不同射频移频条件下接收的 Barker-13 稳态相位跨度。点为成功解码帧的中位数，
误差棒为经验 P10–P90；环形器采用无线接收（1、5、10、20 MHz），串联拓扑仅展示
10 MHz 有线接收。本图并非仅改变拓扑的单因素对照。

**图 B.** 有线、无射频移频的环形器测试链在正弦偏置激励下的接收相位基波响应。
十二个频点各有一次 1 秒原始 IQ 采集，响应以 0.5/1/2 kHz 平均幅度归一化。
空心菱形标示约 9.14 kHz 的半功率插值交点，并非实测频点或单器件截止频率。
"""
    (output / "README.md").write_text(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase-csv", type=Path, default=PHASE_CSV)
    parser.add_argument("--tone-csv", type=Path, default=TONE_CSV)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT)
    parser.add_argument("--font-path", type=Path)
    parser.add_argument("--draft", action="store_true",
                        help="use fallback font for layout check; never publish")
    args = parser.parse_args()
    output = args.output_dir.resolve()
    if args.draft and output == OUTPUT.resolve():
        raise ValueError("draft output must use a separate --output-dir")
    phase = phase_summary(args.phase_csv)
    tone, crossing = tone_summary(args.tone_csv)
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "rf_phase_span_summary.csv", phase)
    write_csv(output / "bias_tone_response_normalized.csv", tone)
    print(f"Barker frames: {sum(r['n_frames'] for r in phase)}; "
          f"tones: {len(tone)}; half-power: {crossing / 1000:.4f} kHz")
    try:
        font = configure_font(args.font_path, args.draft)
    except RuntimeError as exc:
        (output / "README.md").write_text(
            "# Hardware characterization figures — font blocked\n\n"
            f"Source data version: `hybrid_receive@{SOURCE_COMMIT}`. "
            "The two summary CSVs were generated from committed source CSVs.\n\n"
            f"Half-power threshold: {HALF_POWER_DB:.9f} dB; "
            f"linear-frequency interpolation: {crossing / 1000:.4f} kHz.\n\n"
            f"**Final figures are absent:** {exc}\n\n"
            "Run `python3 analysis/plot_hardware_characterization_20261223.py "
            "--font-path /path/to/TimesNewRoman.ttf` after obtaining the genuine font. "
            "The command will write two single-column figures, a side-by-side "
            "version, and replace this status with full captions and details.\n"
        )
        raise
    make_figures(output, phase, tone, crossing)
    if not args.draft:
        validate_final_pdfs(output)
    write_readme(output, font, crossing, args.draft)
    print(f"Wrote figures and summaries to {output}")


if __name__ == "__main__":
    main()
