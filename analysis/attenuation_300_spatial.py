"""Stage-3-style spatial residual diagnostics on one frame per REDS scene."""
from __future__ import annotations

import csv

import numpy as np

from analog_data_analysis import DATA, load_gray
from attenuation_300_images import DEST, LEVELS


def correlation(a, b):
    a = np.asarray(a, dtype=np.float64).ravel()
    b = np.asarray(b, dtype=np.float64).ravel()
    a -= a.mean(); b -= b.mean()
    den = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / den) if den else np.nan


def run():
    DEST.mkdir(parents=True, exist_ok=True)
    paths = sorted((DATA / "GT_320x240").glob("*/00000000.png"))
    if len(paths) != 270:
        raise ValueError(f"expected 270 scene-first GT frames, found {len(paths)}")
    rows = []
    counts = np.zeros((len(LEVELS), 16), dtype=np.int64)
    errors = np.zeros_like(counts, dtype=np.float64)
    errors2 = np.zeros_like(counts, dtype=np.float64)
    for i, gp in enumerate(paths):
        rel = gp.relative_to(DATA / "GT_320x240")
        gt = load_gray(gp)
        bins = np.minimum(gt.astype(np.int16) // 16, 15)
        for k, db in enumerate(LEVELS):
            rx = load_gray(DATA / "newsample" / f"300KSPS_{db}dB" / rel.with_suffix(".bmp"))
            e = (rx - gt).astype(np.float64)
            rows.append(dict(attenuation_db=db, scene=rel.parts[0],
                             error_sd=float(e.std()),
                             error_lag1_x=correlation(e[:, :-1], e[:, 1:]),
                             error_lag1_y=correlation(e[:-1], e[1:]),
                             row_error_mean_sd=float(e.mean(axis=1).std()),
                             column_error_mean_sd=float(e.mean(axis=0).std())))
            counts[k] += np.bincount(bins.ravel(), minlength=16)
            errors[k] += np.bincount(bins.ravel(), weights=e.ravel(), minlength=16)
            errors2[k] += np.bincount(bins.ravel(), weights=(e*e).ravel(), minlength=16)
        if (i+1) % 90 == 0:
            print(f"spatial: {i+1}/270 scenes", flush=True)
    with (DEST / "spatial_scene_metrics.csv").open("w", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    gray_rows = []
    for k, db in enumerate(LEVELS):
        for g in range(16):
            n = counts[k, g]
            mean = errors[k, g] / n if n else np.nan
            sd = np.sqrt(max(0, errors2[k, g] / n - mean*mean)) if n else np.nan
            gray_rows.append(dict(attenuation_db=db, gt_gray_bin_lo=g*16,
                                  gt_gray_bin_hi=min(255, g*16+15),
                                  pixels=int(n), mean_error=float(mean),
                                  error_sd=float(sd)))
    with (DEST / "conditional_gray_error.csv").open("w", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(gray_rows[0])); w.writeheader(); w.writerows(gray_rows)
    print(f"wrote spatial and gray-conditioned results to {DEST}")


if __name__ == "__main__":
    run()
