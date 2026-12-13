"""Read-only file inventory and SHA-256 manifest for the new IQ triplets."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from analog_data_analysis import DATA
from attenuation_300_images import DEST, LEVELS


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(4 * 1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def write(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)


def run() -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    inventory = []
    manifest = []
    for kind, top, prefix, intended in (
        ("reds", "new_IQ_REDS_select", "IQ_REDS_select", 10),
        ("pattern", "new_IQ_test", "IQ_test", 5),
    ):
        for db in LEVELS:
            for rep in (1, 2, 3):
                folder = DATA / top / f"{prefix}_300KSPS_{db}dB_{rep}"
                stems = {p.stem for p in folder.iterdir() if p.suffix in (".bmp", ".json", ".fc32")}
                extras = 0
                for stem in sorted(stems):
                    files = {ext: folder / f"{stem}.{ext}" for ext in ("bmp", "json", "fc32")}
                    if not all(p.is_file() for p in files.values()):
                        raise FileNotFoundError(f"incomplete IQ triplet: {folder/stem}")
                    number = int(stem.rsplit("_", 1)[-1])
                    extras += int(number == 0)
                    meta = json.loads(files["json"].read_text())
                    cap = meta["iq_capture"]
                    sample_count = files["fc32"].stat().st_size // 8
                    if (not cap["window_complete"]
                            or sample_count != cap["sample_index_end_exclusive"] - cap["sample_index_start"]):
                        raise ValueError(f"IQ length/metadata mismatch: {folder/stem}")
                    manifest.append(dict(kind=kind, attenuation_db=db, repeat=rep,
                                         received_index=number,
                                         relative_stem=(folder / stem).relative_to(DATA).as_posix(),
                                         bmp_sha256=sha256(files["bmp"]),
                                         json_sha256=sha256(files["json"]),
                                         fc32_sha256=sha256(files["fc32"]),
                                         iq_samples=sample_count,
                                         window_complete=int(cap["window_complete"])))
                inventory.append(dict(dataset=kind, attenuation_db=db, repeat=rep,
                                      expected_numbered_frames=intended,
                                      triplets=len(stems), extra_index_0000=extras,
                                      scenes=""))
                print(f"hashed {kind} {db} dB repeat {rep}: {len(stems)}", flush=True)
    for db in LEVELS:
        folder = DATA / "newsample" / f"300KSPS_{db}dB"
        bmps = list(folder.glob("*/*.bmp"))
        jsons = list(folder.glob("*/*.json"))
        scenes = {p.parent.name for p in bmps}
        if len(bmps) != 27_000 or len(jsons) != 27_000 or len(scenes) != 270:
            raise ValueError(f"unexpected full REDS inventory: {folder}")
        inventory.append(dict(dataset="full_reds", attenuation_db=db, repeat="",
                              expected_numbered_frames=27_000,
                              triplets="", extra_index_0000="", scenes=len(scenes)))
    write(DEST / "iq_sha256_manifest.csv", manifest)
    write(DEST / "dataset_inventory.csv", inventory)
    print(f"wrote manifest for {len(manifest)} IQ triplets")


if __name__ == "__main__":
    run()
