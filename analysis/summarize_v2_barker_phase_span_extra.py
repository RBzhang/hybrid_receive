#!/usr/bin/env python3
"""Summarize original and supplemental Barker-13 per-frame measurements."""

import csv
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "analysis/results"
SOURCES = (
    RESULTS / "v2_barker_phase_span_20261223.csv",
    RESULTS / "v2_barker_phase_span_extra_20261223.csv",
)
GROUPS = (
    ("V2_IQ_shift_0M", "unspecified", 0, 69),
    ("V2_IQ_shift1Mring", "ring", 1, 76),
    ("V2_IQ_shift_1Mraw", "raw", 1, 67),
    ("V2_IQ_shift5Mring", "ring", 5, 45),
    ("V2_IQ_shift_5Mraw", "raw", 5, 68),
    ("V2_IQ_shift_10Mring", "ring", 10, 68),
    ("V2_IQ_shift10Mraw", "raw", 10, 40),
    ("V2_IQ_shift20Mring", "ring", 20, 66),
    ("V2_IQ_shift_20Mraw", "raw", 20, 71),
)


def summarize():
    frames = []
    for source in SOURCES:
        with source.open(newline="") as handle:
            frames.extend(csv.DictReader(handle))
    if len(frames) != 570:
        raise ValueError(f"expected 570 distinct frames, got {len(frames)}")
    rows = []
    for name, topology, shift, expected_count in GROUPS:
        matched = [r for r in frames if r["dataset"] == name]
        if len(matched) != expected_count:
            raise ValueError(f"{name}: expected {expected_count}, got {len(matched)}")
        values = np.array([float(r["phase_span_rad"]) for r in matched])
        calibration = np.array([float(r["decoder_calibration_span_rad"])
                                for r in matched])
        p10, median, p90 = np.quantile(values, [.1, .5, .9], method="linear")
        rows.append(dict(dataset=name, topology=topology, rf_shift_mhz=shift,
                         n_frames=expected_count, median_rad=median,
                         p10_rad=p10, p90_rad=p90,
                         median_deg=median * 180 / np.pi,
                         p10_deg=p10 * 180 / np.pi,
                         p90_deg=p90 * 180 / np.pi,
                         observed_min_rad=float(values.min()),
                         observed_max_rad=float(values.max()),
                         decoder_calibration_median_rad=float(np.median(calibration))))
    return rows


def main():
    rows = summarize()
    output = RESULTS / "v2_barker_phase_span_comparison_20261223.csv"
    with output.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(f"{row['dataset']}: {row['n_frames']} frames, "
              f"{row['median_rad']:.6f} rad ({row['median_deg']:.3f} deg)")


if __name__ == "__main__":
    main()
