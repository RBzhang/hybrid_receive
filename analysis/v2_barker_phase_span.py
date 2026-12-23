#!/usr/bin/env python3
"""Measure the settled 0/255 phase separation in analog-v2 Barker-13 IQ.

The output is one row per successfully decoded frame. No receiver DSP or
captured file is modified. Run from the repository root::

    python3 analysis/v2_barker_phase_span.py \
        --output analysis/results/v2_barker_phase_span_20261223.csv
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np


SETS = (
    "V2_IQ_shift_10Mring",
    "V2_IQ_shift1Mring",
    "V2_IQ_shift5Mring",
    "V2_IQ_shift10Mraw",
    "V2_IQ_shift20Mring",
)
BARKER13 = np.array([1, 1, 1, 1, 1, -1, -1, 1, 1, -1, 1, -1, 1])
IF_HZ = 250_000  # pm_rx_analog_v2_iq_gui.grc: if_freq = 5e4*5


def measure(json_path):
    meta = json.loads(json_path.read_text())
    cap = meta["iq_capture"]
    fs = int(cap["sample_rate_hz"])
    chip = int(round(meta["chip_pixels"] * fs / meta["pixel_rate_hz"]))
    if fs != 5_000_000 or chip != 800:
        raise ValueError(f"unexpected timing in {json_path}: fs={fs}, chip={chip}")
    iq_path = json_path.with_suffix(".fc32")
    iq = np.memmap(iq_path, dtype="<c8", mode="r")
    expected = int(cap["estimated_header_offset_in_file"])
    lo = expected - chip
    length = 13 * chip + 2 * chip
    if lo < 0 or lo + length > len(iq):
        raise ValueError(f"incomplete Barker IQ in {iq_path}")

    # Remove the fixed 250 kHz receive IF. A 200-sample settled-chip average
    # also suppresses the strong -750 kHz tone in the 1 MHz ring captures.
    n = np.arange(length, dtype=np.float64)
    baseband = np.asarray(iq[lo:lo + length], dtype=np.complex128)
    baseband *= np.exp(-2j * np.pi * IF_HZ * n / fs)
    integral = np.r_[0j, np.cumsum(baseband)]
    design = np.column_stack((np.ones(13), np.arange(13), BARKER13))
    best = None
    # The JSON position comes from the filtered phase stream and is delayed
    # relative to raw IQ. Search a bounded neighborhood for the strongest
    # Barker pattern, excluding transition portions of each chip.
    for shift in range(-650, -100, 10):
        starts = chip + shift + np.arange(13) * chip
        a = starts + int(0.65 * chip)
        b = starts + int(0.90 * chip)
        chip_iq = (integral[b] - integral[a]) / (b - a)
        phases = np.unwrap(np.angle(chip_iq))
        coefficients = np.linalg.lstsq(design, phases, rcond=None)[0]
        residual = float(np.std(phases - design @ coefficients))
        signed_span = float(2 * coefficients[2])
        score = abs(signed_span) / max(residual, 0.005)
        if best is None or score > best[0]:
            best = (score, shift, signed_span, residual, float(np.mean(abs(chip_iq))))

    _, shift, signed_span, residual, tone_amplitude = best
    calibration = meta["calibration_phase_radians"]
    return {
        "dataset": json_path.parent.name,
        "frame": json_path.stem,
        "phase_span_rad": abs(signed_span),
        "phase_span_deg": abs(signed_span) * 180 / np.pi,
        "signed_phase_span_rad": signed_span,
        "alignment_shift_iq_samples": shift,
        "chip_fit_residual_rad": residual,
        "mean_demodulated_chip_amplitude": tone_amplitude,
        "decoder_calibration_span_rad": abs(calibration[-1] - calibration[0]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=Path("receivedImage"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sets", nargs="+", default=SETS,
                        help="capture directory names under --data-root")
    args = parser.parse_args()
    rows = []
    for name in args.sets:
        paths = sorted((args.data_root / name).glob("*.json"))
        if not paths:
            raise FileNotFoundError(f"no JSON frames in {args.data_root / name}")
        for path in paths:
            if not path.with_suffix(".bmp").is_file():
                raise FileNotFoundError(path.with_suffix(".bmp"))
            rows.append(measure(path))
        subset = np.array([r["phase_span_rad"] for r in rows if r["dataset"] == name])
        if len(subset) != len(paths):
            raise RuntimeError(f"failed to measure all frames in {name}")
        print(f"{name}: n={len(subset)}, median={np.median(subset):.6f} rad, "
              f"P10-P90={np.quantile(subset, .1):.6f}-{np.quantile(subset, .9):.6f} rad")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
