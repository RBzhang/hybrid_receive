"""Recompute Stage-1 image and decoder metrics for the 300 kSPS attenuation set.

The five conditions share the same 27,000 GT frames. Results are written only
under analysis/results/attenuation_300ksps; receivedImage is read-only.
"""
from __future__ import annotations

import csv
import gzip
import json
from pathlib import Path

from analog_data_analysis import DATA, OUT, load_gray, metadata, metrics


LEVELS = (0, 60, 70, 80, 90)
DEST = OUT / "attenuation_300ksps"


def retransmitted_paths() -> set[str]:
    source = Path(__file__).with_name("300KSPS_90dB_retransmission_sources.csv")
    with source.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    result = {row["target_bmp"] for row in rows}
    if len(result) != len(rows):
        raise ValueError("duplicate target path in retransmission manifest")
    return result


def run() -> None:
    gt_root = DATA / "GT_320x240"
    paths = sorted(gt_root.glob("*/*.png"))
    if len(paths) != 27_000:
        raise ValueError(f"expected 27,000 GT images; found {len(paths)}")
    retrans = retransmitted_paths()
    DEST.mkdir(parents=True, exist_ok=True)
    target = DEST / "image_metrics.csv.gz"
    temporary = DEST / "image_metrics.csv.gz.tmp"
    seen_retrans: set[str] = set()
    previous: dict[int, tuple[str, object, object]] = {}
    fieldnames = None
    with gzip.open(temporary, "wt", newline="", compresslevel=3) as handle:
        writer = None
        for i, gp in enumerate(paths, 1):
            rel = gp.relative_to(gt_root)
            gt = load_gray(gp)
            scene = rel.parts[0]
            for level in LEVELS:
                stem = DATA / "newsample" / f"300KSPS_{level}dB" / rel
                bmp = stem.with_suffix(".bmp")
                info = stem.with_suffix(".json")
                if not bmp.is_file() or not info.is_file():
                    raise FileNotFoundError(f"missing BMP/JSON pair: {stem}")
                rx = load_gray(bmp)
                meta = json.loads(info.read_text())
                if (meta.get("pixel_rate_hz") != 300_000
                        or meta.get("frame_width") != 320
                        or meta.get("frame_height") != 240
                        or meta.get("frame_byte_slots") != 100_000
                        or meta.get("scan_order") != "serpentine"):
                    raise ValueError(f"unexpected decoder metadata: {info}")
                prev = previous.get(level)
                prev_gt = prev[1] if prev is not None and prev[0] == scene else None
                prev_rx = prev[2] if prev is not None and prev[0] == scene else None
                rel_bmp = rel.with_suffix(".bmp").as_posix()
                was_retransmitted = level == 90 and rel_bmp in retrans
                if was_retransmitted:
                    seen_retrans.add(rel_bmp)
                row = dict(attenuation_db=level, scene=scene, frame=int(gp.stem),
                           relative_path=rel.as_posix(),
                           retransmitted_90db=int(was_retransmitted))
                row.update(metrics(gt, rx, prev_gt, prev_rx))
                row.update(metadata(meta))
                if writer is None:
                    fieldnames = list(row)
                    writer = csv.DictWriter(handle, fieldnames=fieldnames)
                    writer.writeheader()
                writer.writerow(row)
                previous[level] = (scene, gt, rx)
            if i % 1000 == 0:
                print(f"{i}/27000 GT frames; {i*len(LEVELS)} received frames", flush=True)
    if seen_retrans != retrans:
        raise ValueError(f"retransmission paths absent from GT set: {len(retrans-seen_retrans)}")
    temporary.replace(target)
    print(f"wrote {target}; rows={len(paths)*len(LEVELS)}; 90 dB retransmitted={len(retrans)}")


if __name__ == "__main__":
    run()
