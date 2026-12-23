#!/usr/bin/env python3
"""Measure the phase and envelope tone response of capture/*.cf32.

Run from the repository root with NumPy::

    python3 analysis/capture_tone_response_20261223.py \
        --output analysis/results/capture_tone_response_20261223.csv
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np


FREQUENCIES = {
    "0.5khz": 500,
    "1kHz": 1_000,
    "2khz": 2_000,
    "5khz": 5_000,
    "6khz": 6_000,
    "7khz": 7_000,
    "8khz": 8_000,
    "9khz": 9_000,
    "10khz": 10_000,
    "12khz": 12_000,
    "15khz": 15_000,
    "20kHz": 20_000,
}
CARRIER_HZ = 50_000  # pm_test_cap.grc if_freq
DECIMATION = 10


def tone_peak(signal, frequency, sample_rate):
    time = (np.arange(len(signal)) + 0.5) / sample_rate
    return float(2 * abs(np.mean(signal * np.exp(-2j * np.pi * frequency * time))))


def measure(path, frequency):
    meta = json.loads(path.with_suffix(".json").read_text())
    fs = int(meta["actual_sample_rate_hz"])
    iq = np.memmap(path, dtype="<c8", mode="r")
    if fs != 5_000_000 or len(iq) != meta["sample_count"] or len(iq) != 5_000_000:
        raise ValueError(f"unexpected IQ size or rate: {path}")
    if path.stat().st_size != len(iq) * 8:
        raise ValueError(f"incomplete IQ file: {path}")

    # Mix the measured 50 kHz carrier to zero before phase extraction. The
    # ten-sample complex box average suppresses out-of-band components and
    # gives 500 kSps, well above twice the highest measured 60 kHz harmonic.
    index = np.arange(len(iq), dtype=np.float64)
    baseband = np.array(iq, dtype=np.complex64, copy=True)
    baseband *= np.exp(-2j * np.pi * CARRIER_HZ * index / fs)
    baseband = baseband.reshape(-1, DECIMATION).mean(axis=1)
    rate = fs // DECIMATION
    time = (np.arange(len(baseband)) + 0.5) / rate
    phase = np.unwrap(np.angle(baseband))
    phase -= np.polyval(np.polyfit(time, phase, 1), time)
    envelope = abs(baseband)
    envelope = envelope / envelope.mean() - 1

    peaks = [tone_peak(phase, frequency * harmonic, rate)
             for harmonic in (1, 2, 3)]
    envelope_peak = tone_peak(envelope, frequency, rate)
    segments = np.array([tone_peak(phase[i * 100_000:(i + 1) * 100_000],
                                   frequency, rate)
                         for i in range(5)])

    # An independent raw-IQ spectral check uses a centered 0.2 s segment.
    raw = np.asarray(iq[2_000_000:3_000_000], dtype=np.complex128)
    spectrum = np.fft.fft(raw * np.hanning(len(raw)))
    def bin_mag(hz):
        return float(abs(spectrum[int(round(hz * len(raw) / fs)) % len(raw)]))
    carrier = bin_mag(CARRIER_HZ)
    lower = bin_mag(CARRIER_HZ - frequency)
    upper = bin_mag(CARRIER_HZ + frequency)
    return {
        "capture": path.name,
        "nominal_modulation_hz": frequency,
        "sample_count": len(iq),
        "carrier_hz": CARRIER_HZ,
        "phase_fundamental_peak_rad": peaks[0],
        "phase_fundamental_peak_to_peak_rad": 2 * peaks[0],
        "phase_fundamental_peak_deg": peaks[0] * 180 / np.pi,
        "phase_second_harmonic_peak_rad": peaks[1],
        "phase_third_harmonic_peak_rad": peaks[2],
        "envelope_fundamental_peak_fraction": envelope_peak,
        "phase_fundamental_segment_cv": float(np.std(segments, ddof=1) / np.mean(segments)),
        "lower_sideband_dbc": 20 * np.log10(lower / carrier),
        "upper_sideband_dbc": 20 * np.log10(upper / carrier),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=Path("capture"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = [measure(args.data_root / f"{stem}.cf32", hz)
            for stem, hz in FREQUENCIES.items()]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(f"{row['capture']}: {row['phase_fundamental_peak_rad']:.6f} rad peak; "
              f"sidebands {row['lower_sideband_dbc']:.1f}/"
              f"{row['upper_sideband_dbc']:.1f} dBc")


if __name__ == "__main__":
    main()
