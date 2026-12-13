"""Selected-frame, test-pattern and 150 kHz-downconverted IQ analysis.

Reuses the Stage-1 7x7 SSIM and test-pattern diagnostics, and the Stage-1/2
Welch payload-minus-padding modulation-OBW method. Mixes the IQ samples to
baseband before computing their PSD. All source data are read-only.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

from analog_data_analysis import DATA, OUT, load_gray, metadata, metrics
from iq_spectrum import (F, FS, NFFT, PATTERNS, SCALE, SELECTED, WIN,
                         carrier, stage_centers, welch_at)
from pattern_analysis import analyze
from stage2_baseband_bandwidth import modulation_psd, width


LEVELS = (0, 60, 70, 80, 90)
DEST = OUT / "attenuation_300ksps"
DDC_HZ = 150_000.0
DDC_OSCILLATOR = np.exp(-2j * np.pi * DDC_HZ * np.arange(NFFT) / FS)


def welch_ddc_at(x: np.ndarray, centers: np.ndarray) -> tuple[np.ndarray, int]:
    """Mix each raw 5 MSPS IQ window by -150 kHz, then estimate its PSD.

    A window-local oscillator phase is sufficient because Welch averages
    squared FFT magnitudes; the absolute phase is used for the flat-IQ study.
    """
    starts = np.asarray(centers, dtype=np.int64) - NFFT // 2
    starts = starts[(starts >= 0) & (starts + NFFT <= x.size)]
    if not len(starts):
        raise ValueError("no complete DDC Welch windows")
    power = np.zeros(NFFT, dtype=np.float64)
    for start in starts:
        baseband = np.asarray(x[start:start + NFFT], dtype=np.complex128) * DDC_OSCILLATOR
        power += np.abs(np.fft.fft(baseband * WIN)) ** 2
    return np.fft.fftshift(power / (len(starts) * SCALE)), len(starts)


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        raise ValueError(f"no rows for {path}")
    keys = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def selected_gt_match(rx: np.ndarray, references: list[np.ndarray]) -> tuple[int, float, float]:
    # Content check only; ambiguous images are never assigned a GT for PSNR.
    y = rx[::8, ::8].astype(np.float64).ravel()
    y -= y.mean()
    yn = np.linalg.norm(y)
    scores = []
    for ref in references:
        x = ref[::8, ::8].astype(np.float64).ravel()
        x -= x.mean()
        scores.append(float(np.dot(x, y) / max(np.linalg.norm(x) * yn, 1e-12)))
    order = np.argsort(scores)
    return int(order[-1]) + 1, scores[order[-1]], scores[order[-2]]


def run() -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    psd_dir = DEST / "psd_npz"
    psd_dir.mkdir(exist_ok=True)
    refs = [load_gray(DATA / "GT_320x240" / rel) for rel in SELECTED]
    patterns = [load_gray(DATA / "test_patterns_320x240" / rel) for rel in PATTERNS]
    quality: list[dict] = []
    pattern_rows: list[dict] = []
    unpaired: list[dict] = []
    excluded: list[dict] = []
    spectra: list[dict] = []
    tally = {"reds": 0, "pattern": 0}
    for kind, top, reference in (("reds", "new_IQ_REDS_select", refs),
                                 ("pattern", "new_IQ_test", patterns)):
        for db in LEVELS:
            for repeat in (1, 2, 3):
                folder = DATA / top / (f"IQ_REDS_select_300KSPS_{db}dB_{repeat}"
                                       if kind == "reds" else
                                       f"IQ_test_300KSPS_{db}dB_{repeat}")
                if not folder.is_dir():
                    raise FileNotFoundError(folder)
                if kind == "reds" and db == 90 and repeat == 2:
                    # The complete acquisition has an ambiguous frame order.
                    # Inventory it for provenance, but use none of its BMPs
                    # or IQ windows in any quality or spectrum statistic.
                    infos = sorted(folder.glob("*.json"))
                    indices = sorted(int(p.stem.rsplit("_", 1)[-1]) for p in infos)
                    if indices != list(range(11)):
                        raise ValueError(f"unexpected excluded acquisition inventory: {folder}")
                    for number in indices:
                        stem = folder / f"received_analog_v2_{number:04d}"
                        if not all(stem.with_suffix(ext).is_file()
                                   for ext in (".json", ".bmp", ".fc32")):
                            raise FileNotFoundError(f"incomplete excluded triplet: {stem}")
                        excluded.append(dict(attenuation_db=db, repeat=repeat,
                                             received_index=number,
                                             source_id=f"reds_{db}dB_r{repeat}_{number:04d}",
                                             reason="ambiguous_frame_order_entire_acquisition"))
                    continue
                for info in sorted(folder.glob("*.json")):
                    stem = info.with_suffix("")
                    number = int(stem.name.rsplit("_", 1)[-1])
                    bmp, raw = stem.with_suffix(".bmp"), stem.with_suffix(".fc32")
                    if not bmp.is_file() or not raw.is_file():
                        raise FileNotFoundError(f"incomplete triple: {stem}")
                    meta = json.loads(info.read_text())
                    cap = meta.get("iq_capture", {})
                    if (meta.get("pixel_rate_hz") != 300_000
                            or cap.get("sample_rate_hz") != FS
                            or not cap.get("window_complete")
                            or raw.stat().st_size % 8
                            or raw.stat().st_size // 8 !=
                            cap["sample_index_end_exclusive"] - cap["sample_index_start"]):
                        raise ValueError(f"bad IQ metadata or length: {stem}")
                    rx = load_gray(bmp)
                    source_id = f"{kind}_{db}dB_r{repeat}_{number:04d}"
                    match_num = None
                    match_corr = math.nan
                    second_corr = math.nan
                    use_quality = False
                    reason = ""
                    if kind == "reds":
                        match_num, match_corr, second_corr = selected_gt_match(rx, refs)
                        use_quality = 1 <= number <= 10 and match_num == number
                        reason = "fixed_sequence_verified" if use_quality else "extra_or_mismatched"
                        if use_quality:
                            row = dict(attenuation_db=db, repeat=repeat,
                                       received_index=number, gt_number=match_num,
                                       gt_relative_path=SELECTED[match_num-1],
                                       pairing_basis=reason, match_corr=match_corr,
                                       match_second_corr=second_corr,
                                       source_id=source_id)
                            row.update(metrics(refs[match_num-1], rx))
                            row.update(metadata(meta))
                            quality.append(row)
                        else:
                            unpaired.append(dict(attenuation_db=db, repeat=repeat,
                                                 received_index=number,
                                                 best_gt_number=match_num,
                                                 best_corr=match_corr,
                                                 second_corr=second_corr,
                                                 reason=reason, source_id=source_id))
                    else:
                        use_quality = 1 <= number <= 5
                        if use_quality:
                            row = dict(attenuation_db=db, repeat=repeat,
                                       received_index=number, pattern=PATTERNS[number-1],
                                       source_id=source_id)
                            row.update(metrics(patterns[number-1], rx))
                            row.update(metadata(meta))
                            row.update(analyze(patterns[number-1], rx, number))
                            pattern_rows.append(row)
                        else:
                            unpaired.append(dict(attenuation_db=db, repeat=repeat,
                                                 received_index=number,
                                                 reason="extra_pattern_frame",
                                                 source_id=source_id))

                    x = np.memmap(raw, dtype="<c8", mode="r")
                    if not np.isfinite(x).all():
                        raise ValueError(f"non-finite IQ sample: {raw}")
                    centers, _ = stage_centers(meta, 300)
                    raw_payload, _ = welch_at(x, centers["payload"])
                    if_hz = carrier(raw_payload)
                    if abs(if_hz - DDC_HZ) > 5_000:
                        raise ValueError(f"unexpected measured IF {if_hz}: {raw}")
                    pay_bb, n_payload = welch_ddc_at(x, centers["payload"])
                    pad_bb, n_padding = welch_ddc_at(x, centers["padding"])
                    full_bb, n_full = welch_ddc_at(x, centers["full"])
                    modulation, sigma = modulation_psd(pay_bb, pad_bb)
                    df = FS / NFFT
                    carrier_bin = int(np.argmin(abs(F)))
                    off = abs(F) > 700_000
                    floor = float(np.median(pad_bb[off]))
                    spec = dict(attenuation_db=db, repeat=repeat, kind=kind,
                                received_index=number, source_id=source_id,
                                quality_pair=int(use_quality),
                                calibration_nonpositive_steps=int(np.sum(
                                    np.diff(np.asarray(meta["calibration_phase_radians"],
                                                       dtype=float)) <= 0)),
                                iq_samples=len(x), measured_if_hz=if_hz,
                                ddc_frequency_hz=DDC_HZ,
                                rx_center_frequency_hz=cap["rx_center_frequency_hz"],
                                payload_windows=n_payload, padding_windows=n_padding,
                                full_windows=n_full,
                                payload_carrier_psd=pay_bb[carrier_bin],
                                padding_noise_floor_psd=floor,
                                carrier_to_padding_floor_db=10*math.log10(
                                    max(pay_bb[carrier_bin], 1e-300)/max(floor, 1e-300)),
                                modulation_noise_scale_psd=sigma,
                                modulation_power_sample_units=modulation.sum()*df,
                                raw_iq_rms_sample_units=float(
                                    np.sqrt(np.mean(abs(x[::16].astype(np.complex128))**2))))
                    for pct in (.90, .95, .99):
                        spec[f"baseband_modulation_obw{int(pct*100)}_hz"] = width(modulation, pct)
                    spec["modulation_detected"] = int(np.isfinite(spec["baseband_modulation_obw95_hz"]))
                    spectra.append(spec)
                    np.savez_compressed(psd_dir / f"{source_id}.npz", frequency_hz=F,
                                        measured_if_hz=if_hz, ddc_frequency_hz=DDC_HZ,
                                        raw_payload_psd_sample2_hz=raw_payload,
                                        ddc_payload_psd_sample2_hz=pay_bb,
                                        ddc_padding_psd_sample2_hz=pad_bb,
                                        ddc_full_psd_sample2_hz=full_bb,
                                        baseband_modulation_psd_sample2_hz=modulation)
                    tally[kind] += 1
                    if tally[kind] % 25 == 0:
                        print(f"{kind}: {tally[kind]} captures", flush=True)
    write_csv(DEST / "selected_image_metrics.csv", quality)
    write_csv(DEST / "pattern_metrics.csv", pattern_rows)
    write_csv(DEST / "unpaired_iq_frames.csv", unpaired)
    write_csv(DEST / "excluded_acquisition_iq.csv", excluded)
    write_csv(DEST / "iq_metrics.csv", spectra)
    for stale in psd_dir.glob("reds_90dB_r2_*.npz"):
        stale.unlink()
    print(f"wrote quality={len(quality)}, patterns={len(pattern_rows)}, "
          f"spectra={len(spectra)}, unpaired={len(unpaired)}, "
          f"excluded_acquisition={len(excluded)}", flush=True)


if __name__ == "__main__":
    run()
