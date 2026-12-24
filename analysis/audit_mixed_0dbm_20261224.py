#!/usr/bin/env python3
"""Audit the published 0 dBm mixed capture CSVs; no access to raw BMP/IQ."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import median

DISTANCES = (0.5, 1.0, 1.5, 2.0)
SCENES = ("249", "252", "258")
PIXELS = 240 * 320


def read_rows(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def num(rows, key):
    return [float(r[key]) for r in rows]


def p10(values):
    values = sorted(values)
    i = (len(values) - 1) * 0.1
    j = int(i)
    return values[j] + (values[min(j + 1, len(values) - 1)] - values[j]) * (i - j)


def pooled_psnr(rows):
    mse = math.fsum(10 ** (-p / 10) for p in num(rows, "psnr_db")) / len(rows)
    return -10 * math.log10(mse) if mse > 0 else float("inf")


def equal(a, b, message):
    assert math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-9), (message, a, b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, default=Path(__file__).resolve().parent / "results/mixed_initial_20261224")
    ap.add_argument("--output", type=Path, default=None)
    args = ap.parse_args()
    src = args.input
    out = args.output or src
    fpath, gpath = src / "frames.csv", src / "groups.csv"
    frames, groups = read_rows(fpath), read_rows(gpath)
    assert len(frames) == 2000 and len(groups) == 20
    assert len({(r["group"], int(r["sequence"])) for r in frames}) == len(frames)
    expected = {(f"reds{s}", 3, d) for s in SCENES for d in DISTANCES}
    expected |= {("car", f, d) for f in (3, 5) for d in DISTANCES}
    assert {(g["source"], int(g["fps"]), float(g["distance_m"])) for g in groups} == expected
    assert len({g["group"] for g in groups}) == 20
    for g in groups:
        rows = [r for r in frames if r["group"] == g["group"]]
        assert {int(r["sequence"]) for r in rows} == set(range(100))
        assert len(rows) == 100
        assert all(r["source"] == g["source"] and r["fps"] == g["fps"] and r["distance_m"] == g["distance_m"] for r in rows)
        assert all(r["receiver"] == ("digital" if int(r["sequence"]) % 10 == 0 else "analog") for r in rows)
        a = [r for r in rows if r["receiver"] == "analog"]
        d = [r for r in rows if r["receiver"] == "digital"]
        assert len(a) == int(g["analog_frames"]) == 90
        assert len(d) == int(g["digital_frames"]) == 10
        assert int(g["frames"]) == 100 and not g["missing_sequence_numbers"]
        assert all(int(r["filled_rows"]) == 240 for r in d)
        assert g["iq_complete"] == "True" and float(g["iq_seconds"]) == 11
        equal(int(g["iq_samples"]) / float(g["sample_rate_hz"]), 11, g["group"])
        equal(median(num(d, "frame_correlation")), float(g["digital_frame_corr_median"]), g["group"])
        equal(median(num(a, "min_pilot_correlation")), float(g["analog_pilot_corr_median"]), g["group"])
        equal(sum(num(d, "row_sync_failures")), float(g["digital_row_failures_sum"]), g["group"])
        if g["source"].startswith("reds"):
            for key, value in {
                "analog_psnr_median_db": median(num(a, "psnr_db")),
                "analog_psnr_p10_db": p10(num(a, "psnr_db")),
                "analog_mae_median": median(num(a, "mae")),
                "digital_exact_gt": sum(num(d, "exact_gt")),
                "digital_differing_pixels_median": median(num(d, "differing_pixels")),
            }.items():
                equal(value, float(g[key]), f"{g['group']}:{key}")
            for r in rows:
                p = float(r["psnr_db"])
                n = int(r["differing_pixels"])
                err = float(r["mae"])
                mse = 255**2 * 10**(-p/10)
                assert 0 <= n <= PIXELS
                assert (n == 0) == (int(r["exact_gt"]) == 1) == math.isinf(p)
                assert mse + 1e-7 >= err**2 and mse <= 255 * err + 1e-6
                assert n / PIXELS <= err + 1e-7 and err <= 255 * n / PIXELS + 1e-7
        else:
            assert all(not r["psnr_db"] and not r["exact_gt"] for r in rows)
    red = [r for r in frames if r["source"].startswith("reds")]
    assert len(red) == 1200
    summary = []
    for dist in DISTANCES:
        rr = [r for r in red if float(r["distance_m"]) == dist]
        a = [r for r in rr if r["receiver"] == "analog"]
        k = [r for r in rr if r["receiver"] == "digital"]
        gg = [g for g in groups if g["source"].startswith("reds") and float(g["distance_m"]) == dist]
        assert len(a) == 270 and len(k) == 30 and len(gg) == 3
        summary.append({
            "distance_m": dist, "analog_frames": len(a), "digital_frames": len(k),
            "analog_scene_median_psnr_db": median(num(gg, "analog_psnr_median_db")),
            "analog_pooled_psnr_db": pooled_psnr(a),
            "digital_median_psnr_db": median(num(k, "psnr_db")),
            "digital_pooled_psnr_db": pooled_psnr(k),
            "digital_exact_frames": int(sum(num(k, "exact_gt"))),
            "digital_differing_pixels_median": median(num(k, "differing_pixels")),
            "digital_pixel_difference_percent": sum(num(k, "differing_pixels")) / (len(k) * PIXELS) * 100,
            "digital_header_corr_median": median(num(k, "frame_correlation")),
            "analog_min_pilot_corr_median": median(num(a, "min_pilot_correlation")),
            "digital_frames_with_row_failures": sum(float(r["row_sync_failures"]) > 0 for r in k),
            "digital_row_failure_records": int(sum(num(k, "row_sync_failures"))),
            "iq_window_power_median": median(num(gg, "iq_mean_power")),
        })
    base = summary[0]["iq_window_power_median"]
    for row in summary:
        row["iq_window_power_relative_db"] = 10 * math.log10(row["iq_window_power_median"] / base)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "distance_audit_0dbm.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(summary)
    audit = {
        "source_commit": "35c669b3b02375c765797b8411abefe863db3aab",
        "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (fpath, gpath)},
        "groups": len(groups), "frames": len(frames), "red_frames": len(red),
        "car_frames": len(frames)-len(red),
        "analog_frames": sum(r["receiver"] == "analog" for r in frames),
        "digital_frames": sum(r["receiver"] == "digital" for r in frames),
        "duplicate_saved_ids": 0, "missing_saved_indices": 0, "mode_schedule_mismatch": 0,
        "group_summary_mismatch": 0, "iq_complete_metadata_groups": 20, "iq_seconds_metadata_total": 220,
        "scope": "CSV internal consistency only. Source-frame identity, TX attempts, raw BMP/JSON/IQ and RF calibration not independently checked.",
    }
    (out / "audit_0dbm.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print("PASS: 20 groups, 2000 saved rows; all schedule and aggregate checks passed.")


if __name__ == "__main__":
    main()
