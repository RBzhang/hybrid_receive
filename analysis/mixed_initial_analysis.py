"""Summarize the mixed v2 captures without copying raw images or IQ.

The stored CF32 is sampled *after* the receiver's IF rotator and digital
low-pass filter; its frequency axis is therefore already baseband. The
experiment's IF is 150 kHz for 3 fps and 250 kHz for 5 fps.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image


DATA = Path(__file__).resolve().parent.parent / "receivedImage"
MIXED = DATA / "mixed"
OUT = Path(__file__).resolve().parent / "results" / "mixed_initial_20261224"


def gray(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        return np.asarray(im.convert("L"), dtype=np.int16)


def stats(rows: list[dict], key: str) -> tuple[float, float]:
    a = np.asarray([r[key] for r in rows if r[key] is not None], dtype=float)
    return (float(np.median(a)), float(np.percentile(a, 10))) if len(a) else (float("nan"),) * 2


def iq_spectrum(folder: Path) -> dict:
    meta = json.loads((folder / "first_digital_v2_iq.json").read_text())
    path = folder / meta["iq_file"]
    fs = float(meta["sample_rate_hz"])
    count = path.stat().st_size // 8
    assert path.stat().st_size % 8 == 0 and count == meta["sample_count"]
    iq = np.memmap(path, dtype="<c8", mode="r")
    nfft = 131072
    # Separate short windows spread through the continuous eleven-second file.
    starts = np.linspace(nfft, count - 2 * nfft, 12, dtype=np.int64)
    window = np.hanning(nfft)
    power = np.zeros(nfft, dtype=np.float64)
    mean_power = []
    for start in starts:
        x = np.asarray(iq[start : start + nfft], dtype=np.complex128)
        mean_power.append(float(np.mean(np.abs(x) ** 2)))
        x -= np.mean(x)
        power += np.abs(np.fft.fftshift(np.fft.fft(x * window))) ** 2
    freq = np.fft.fftshift(np.fft.fftfreq(nfft, 1 / fs))
    total = power.sum()
    cdf = np.cumsum(power) / total
    lo, hi = np.interp([0.005, 0.995], cdf, freq)
    center = float(np.sum(freq * power) / total)
    # A wide check of baseband placement, not a demodulation quality metric.
    near = float(power[np.abs(freq) <= 1.5e6].sum() / total)
    return {
        "iq_samples": int(count), "iq_complete": meta["complete"],
        "iq_seconds": count / fs, "sample_rate_hz": fs,
        "baseband_centroid_khz": center / 1e3,
        "baseband_99pct_width_mhz": (hi - lo) / 1e6,
        "power_within_1p5mhz_pct": near * 100,
        "iq_mean_power": float(np.mean(mean_power)),
    }


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    frames = []
    groups = []
    for folder in sorted(MIXED.iterdir()):
        if not folder.is_dir() or not list(folder.glob("*.bmp")):
            continue
        name = folder.name
        parts = name.split("_")
        source, fps, distance = parts[1], int(parts[2][:-3]), float(parts[3][:-1])
        scene = source[4:] if source.startswith("reds") else None
        files = sorted(folder.glob("received_*_v2_*.bmp"))
        per_group = []
        for path in files:
            receiver = path.name.split("_")[1]
            index = int(path.stem.split("_")[-1])
            meta = json.loads(path.with_suffix(".json").read_text())
            rx = gray(path)
            if rx.shape != (240, 320):
                raise ValueError(f"Unexpected image shape: {path}: {rx.shape}")
            row = {
                "group": name, "source": source, "fps": fps, "distance_m": distance,
                "sequence": index, "receiver": receiver,
                "psnr_db": None, "mae": None, "exact_gt": None,
                "differing_pixels": None,
                "frame_correlation": None, "min_row_correlation": None,
                "row_sync_failures": None, "filled_rows": None,
                "min_pilot_correlation": None, "frequency_fit_residual_rad": None,
            }
            if scene is not None:
                gt = gray(DATA / "GT_320x240" / scene / f"{index:08d}.png")
                err = rx.astype(np.float64) - gt
                mse = float(np.mean(err * err))
                row.update(psnr_db=(float("inf") if mse == 0 else 10 * np.log10(255**2 / mse)),
                           mae=float(np.mean(np.abs(err))), exact_gt=int(mse == 0),
                           differing_pixels=int(np.count_nonzero(err)))
            if receiver == "digital":
                rc = meta.get("row_correlations", [])
                row.update(frame_correlation=meta.get("frame_correlation"),
                           min_row_correlation=min(rc) if rc else None,
                           row_sync_failures=sum(bool(v) for v in meta.get("row_sync_failures", [])),
                           filled_rows=meta.get("filled_rows"))
            else:
                pc = meta.get("pilot_correlations", [])
                row.update(min_pilot_correlation=min(pc) if pc else None,
                           frequency_fit_residual_rad=meta.get("frequency_fit_residual_radians"))
            per_group.append(row)
            frames.append(row)
        analog = [r for r in per_group if r["receiver"] == "analog"]
        digital = [r for r in per_group if r["receiver"] == "digital"]
        g = {
            "group": name, "source": source, "fps": fps, "distance_m": distance,
            "if_frequency_hz": 150000 if fps == 3 else 250000,
            "frames": len(per_group), "analog_frames": len(analog), "digital_frames": len(digital),
            "missing_sequence_numbers": ";".join(str(i) for i in sorted(set(range(100)) - {r["sequence"] for r in per_group})),
            "analog_psnr_median_db": stats(analog, "psnr_db")[0] if scene else None,
            "analog_psnr_p10_db": stats(analog, "psnr_db")[1] if scene else None,
            "analog_mae_median": stats(analog, "mae")[0] if scene else None,
            "digital_exact_gt": sum(r["exact_gt"] for r in digital) if scene else None,
            "digital_differing_pixels_median": stats(digital, "differing_pixels")[0] if scene else None,
            "digital_frame_corr_median": stats(digital, "frame_correlation")[0],
            "analog_pilot_corr_median": stats(analog, "min_pilot_correlation")[0],
            "digital_row_failures_sum": sum(r["row_sync_failures"] or 0 for r in digital),
            **iq_spectrum(folder),
        }
        groups.append(g)
        print(name, g["frames"], g["analog_psnr_median_db"], g["power_within_1p5mhz_pct"])
    write_csv(OUT / "frames.csv", frames)
    write_csv(OUT / "groups.csv", groups)


if __name__ == "__main__":
    main()
