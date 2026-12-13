"""Stage-3-style 150 kHz-downconverted flat-pattern IQ diagnostics.

Each record is a 4 ms center slice of one of the 12 constant-image groups.
The measured IF is removed offline; no receiver filter or BMP reconstruction
is applied. Values are digital sample units, not calibrated RF SNR.
"""
from __future__ import annotations

import csv
import json
import math

import numpy as np
import pandas as pd

from analog_data_analysis import DATA
from attenuation_300_images import DEST, LEVELS
from attenuation_300_iq import DDC_HZ
from iq_spectrum import FS
from stage3_iq import baseband, refinement


def run():
    DEST.mkdir(parents=True, exist_ok=True)
    rows = []
    chip = 48  # 160 us at 300 kSPS
    spp_nominal = FS / 300_000
    for db in LEVELS:
        for rep in (1, 2, 3):
            folder = DATA / "new_IQ_test" / f"IQ_test_300KSPS_{db}dB_{rep}"
            stem = folder / "received_analog_v2_0001"
            meta = json.loads(stem.with_suffix(".json").read_text())
            x = np.memmap(stem.with_suffix(".fc32"), dtype="<c8", mode="r")
            key = f"pattern_{db}dB_r{rep}_0001"
            # Start with the configured 150 kHz downconversion; remove only
            # the small measured residual drift in constant padding.
            refined, delta = refinement(x, DDC_HZ, meta, 300)
            hdr = int(meta["iq_capture"]["estimated_header_offset_in_file"])
            spp = spp_nominal * float(meta["last_samples_per_pixel"]) / 5
            byte = (13 + 9) * chip
            for group in range(12):
                payload_start = byte + chip
                center = int(round(hdr + (payload_start + 3200) * spp))
                idx = np.arange(center-10_000, center+10_000, dtype=np.int64)
                z = baseband(x, idx, refined)
                amp = abs(z)
                # At low amplitude, unwrap() may turn isolated noisy phase
                # crossings into a false multi-turn ramp. Use a circular
                # location and spread directly on the DDC samples instead.
                unit = z / np.maximum(amp, 1e-300)
                direction = np.mean(unit)
                residual = np.angle(unit * np.conj(direction))
                coherence = abs(direction)
                circular_sd = math.sqrt(max(0, -2*math.log(max(coherence, 1e-300))))
                first = np.angle(np.mean(unit[:len(unit)//2]))
                second = np.angle(np.mean(unit[len(unit)//2:]))
                half_phase_change = np.angle(np.exp(1j*(second-first)))
                rows.append(dict(attenuation_db=db, repeat=rep, group=group,
                                 source_id=key, samples=len(z),
                                 nominal_ddc_hz=DDC_HZ, refined_if_hz=refined,
                                 if_refinement_hz=delta,
                                 amplitude_mean=float(amp.mean()),
                                 amplitude_sd=float(amp.std()),
                                 amplitude_cv=float(amp.std()/amp.mean()),
                                 phase_residual_circular_sd_rad=circular_sd,
                                 phase_residual_linear_sd_rad=float(residual.std()),
                                 local_phase_slope_hz=float(
                                     half_phase_change/(2*math.pi*.002))))
                byte = payload_start + 6400 + 7*chip
            print(f"flat IQ {db} dB repeat {rep}", flush=True)
    with (DEST / "flat_iq_group_metrics.csv").open("w", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    g = pd.DataFrame(rows)
    capture = g.groupby(["attenuation_db", "repeat", "source_id"], as_index=False).agg(
        groups=("group", "size"),
        amplitude_mean=("amplitude_mean", "median"),
        amplitude_cv=("amplitude_cv", "median"),
        phase_residual_circular_sd_rad=("phase_residual_circular_sd_rad", "median"),
        refined_if_hz=("refined_if_hz", "first"))
    capture.to_csv(DEST / "flat_iq_capture_summary.csv", index=False)
    print(f"wrote {len(rows)} flat-group records")


if __name__ == "__main__":
    run()
