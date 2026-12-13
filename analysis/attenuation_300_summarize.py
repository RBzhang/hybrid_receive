"""Repeat-aware summaries and figures for the 300 kSPS attenuation captures."""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from attenuation_300_images import DEST, LEVELS
from analog_data_analysis import DATA, load_gray
from iq_spectrum import F


FIG = DEST / "figures"
METRICS = ("psnr", "ssim", "mae", "low_frequency_rmse",
           "high_frequency_rmse", "gradient_retention",
           "temporal_difference_error")
RNG = np.random.default_rng(20261213)


def ci_mean(values, nboot=3000):
    a = np.asarray(values, dtype=float)
    a = a[np.isfinite(a)]
    if not len(a):
        return np.nan, np.nan, np.nan
    draws = RNG.integers(0, len(a), size=(nboot, len(a)))
    means = a[draws].mean(axis=1)
    return float(a.mean()), float(np.quantile(means, .025)), float(np.quantile(means, .975))


def savefig(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf", "svg"):
        fig.savefig(FIG / f"{name}.{ext}", dpi=180, bbox_inches="tight")
    plt.close(fig)


def run() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    images = pd.read_csv(DEST / "image_metrics.csv.gz")
    selected = pd.read_csv(DEST / "selected_image_metrics.csv")
    patterns = pd.read_csv(DEST / "pattern_metrics.csv")
    iq = pd.read_csv(DEST / "iq_metrics.csv")
    spatial = pd.read_csv(DEST / "spatial_scene_metrics.csv")
    gray = pd.read_csv(DEST / "conditional_gray_error.csv")
    flat = pd.read_csv(DEST / "flat_iq_capture_summary.csv")
    if len(images) != 135_000 or len(selected) != 146 or len(patterns) != 75 or len(iq) != 229:
        raise ValueError("unexpected input row counts")
    scenes = images.groupby(["attenuation_db", "scene"], as_index=False)[list(METRICS)].mean()
    scenes.to_csv(DEST / "scene_mean_metrics.csv", index=False)
    summary = []
    for db in LEVELS:
        part = images[images.attenuation_db == db]
        unit = scenes[scenes.attenuation_db == db]
        row = dict(attenuation_db=db, frames=len(part), scenes=len(unit),
                   retransmitted_frames=int(part.retransmitted_90db.sum()),
                   psnr_median=float(part.psnr.median()),
                   psnr_p5=float(part.psnr.quantile(.05)),
                   ssim_median=float(part.ssim.median()),
                   pilot_corr_min_median=float(part.pilot_corr_min.median()),
                   freq_fit_residual_median_rad=float(part.frequency_fit_residual_radians.median()))
        for name in METRICS:
            row[f"{name}_mean"], row[f"{name}_scene_ci_lo"], row[f"{name}_scene_ci_hi"] = ci_mean(unit[name])
        summary.append(row)
    image_summary = pd.DataFrame(summary)
    image_summary.to_csv(DEST / "image_condition_summary.csv", index=False)

    # Pair the same scene and GT frame across conditions before taking a scene
    # mean. Scene, not frame, is the independent bootstrap unit.
    changes = []
    change_summary = []
    for name in METRICS:
        wide = scenes.pivot(index="scene", columns="attenuation_db", values=name)
        if wide.isna().any().any() or wide.shape != (270, 5):
            raise ValueError("missing scene in paired comparison")
        for reference, targets in ((0, LEVELS[1:]), (80, (90,))):
            for db in targets:
                delta = wide[db] - wide[reference]
                mean, lo, hi = ci_mean(delta)
                change_summary.append(dict(metric=name, attenuation_db=db,
                                           reference_db=reference, mean_change=mean,
                                           scene_ci_lo=lo, scene_ci_hi=hi,
                                           median_scene_change=float(delta.median())))
                changes.extend(dict(scene=scene, metric=name, attenuation_db=db,
                                    reference_db=reference, change=float(value))
                               for scene, value in delta.items())
    pd.DataFrame(changes).to_csv(DEST / "paired_scene_changes.csv", index=False)
    change_summary = pd.DataFrame(change_summary)
    change_summary.to_csv(DEST / "paired_scene_change_summary.csv", index=False)

    # 90 dB contains documented replacements. Exclude those exact GT paths
    # from all conditions to keep the sensitivity comparison paired.
    replaced = set(images[(images.attenuation_db == 90) &
                          (images.retransmitted_90db == 1)].relative_path)
    restricted = images[~images.relative_path.isin(replaced)]
    sensitivity = []
    for db in LEVELS:
        full = images[images.attenuation_db == db]
        subset = restricted[restricted.attenuation_db == db]
        sensitivity.append(dict(attenuation_db=db, excluded_gt_paths=len(replaced),
                                frames_remaining=len(subset),
                                full_mean_psnr=float(full.psnr.mean()),
                                paired_subset_mean_psnr=float(subset.psnr.mean()),
                                full_mean_ssim=float(full.ssim.mean()),
                                paired_subset_mean_ssim=float(subset.ssim.mean())))
    pd.DataFrame(sensitivity).to_csv(DEST / "retransmission_exclusion_sensitivity.csv", index=False)

    selected_summary = []
    for db in LEVELS:
        part = selected[selected.attenuation_db == db]
        by_content = part.groupby("gt_number")[["psnr", "ssim", "mae"]].mean()
        row = dict(attenuation_db=db, paired_captures=len(part),
                   distinct_gt=len(by_content),
                   repeats_min=int(part.groupby("gt_number").size().min()),
                   repeats_max=int(part.groupby("gt_number").size().max()))
        for name in ("psnr", "ssim", "mae"):
            row[f"{name}_content_mean"], row[f"{name}_ci_lo"], row[f"{name}_ci_hi"] = ci_mean(by_content[name])
        selected_summary.append(row)
    pd.DataFrame(selected_summary).to_csv(DEST / "selected_condition_summary.csv", index=False)
    subset90 = selected[(selected.attenuation_db == 90) & (selected.repeat != 2)]
    pd.DataFrame([dict(attenuation_db=90, analysis="all_confident_pairs",
                       captures=int((selected.attenuation_db == 90).sum()),
                       content_mean_psnr=float(selected[selected.attenuation_db == 90]
                                               .groupby("gt_number").psnr.mean().mean()),
                       content_mean_ssim=float(selected[selected.attenuation_db == 90]
                                               .groupby("gt_number").ssim.mean().mean())),
                  dict(attenuation_db=90, analysis="clean_repeats_1_and_3",
                       captures=len(subset90),
                       content_mean_psnr=float(subset90.groupby("gt_number").psnr.mean().mean()),
                       content_mean_ssim=float(subset90.groupby("gt_number").ssim.mean().mean()))
                  ]).to_csv(DEST / "selected_90db_pairing_sensitivity.csv", index=False)

    pattern_summary = patterns.groupby(["attenuation_db", "pattern"]).agg(
        captures=("psnr", "size"), psnr_mean=("psnr", "mean"),
        psnr_sd=("psnr", "std"), ssim_mean=("ssim", "mean"),
        mae_mean=("mae", "mean"), output_std_mean=("output_std", "mean"),
        input_output_corr_mean=("input_output_corr", "mean"),
        row_stripe_amplitude_mean=("row_stripe_amplitude", "mean"),
        stripe_contrast_retention_mean=("stripe_contrast_retention", "mean"),
        random_adjacent_difference_retention_mean=("random_adjacent_difference_retention", "mean"),
    ).reset_index()
    pattern_summary.to_csv(DEST / "pattern_condition_summary.csv", index=False)

    iq_summary = []
    for (kind, db), part in iq.groupby(["kind", "attenuation_db"]):
        run_med = part.groupby("repeat")[["baseband_modulation_obw95_hz",
                                               "carrier_to_padding_floor_db",
                                               "modulation_power_sample_units"]].median()
        iq_summary.append(dict(kind=kind, attenuation_db=db, windows=len(part),
                               runs=part.repeat.nunique(),
                               ddc_frequency_hz=float(part.ddc_frequency_hz.median()),
                               measured_if_hz_median=float(part.measured_if_hz.median()),
                               measured_if_hz_min=float(part.measured_if_hz.min()),
                               measured_if_hz_max=float(part.measured_if_hz.max()),
                               modulation_detected=int(part.modulation_detected.sum()),
                               calibration_nonmonotone_windows=int(
                                   (part.calibration_nonpositive_steps > 0).sum()),
                               carrier_to_padding_floor_db_median=float(part.carrier_to_padding_floor_db.median()),
                               carrier_psd_median=float(part.payload_carrier_psd.median()),
                               padding_noise_psd_median=float(part.padding_noise_floor_psd.median()),
                               modulation_power_median=float(part.modulation_power_sample_units.median()),
                               modulation_obw95_hz_median=float(part.baseband_modulation_obw95_hz.median()),
                               modulation_obw95_run_median_min=float(run_med.baseband_modulation_obw95_hz.min()),
                               modulation_obw95_run_median_max=float(run_med.baseband_modulation_obw95_hz.max())))
    iq_summary = pd.DataFrame(iq_summary).sort_values(["kind", "attenuation_db"])
    iq_summary.to_csv(DEST / "iq_condition_summary.csv", index=False)

    spatial_summary = spatial.groupby("attenuation_db", as_index=False).agg(
        scenes=("scene", "size"), error_sd_mean=("error_sd", "mean"),
        error_lag1_x_mean=("error_lag1_x", "mean"),
        error_lag1_y_mean=("error_lag1_y", "mean"),
        row_error_mean_sd_mean=("row_error_mean_sd", "mean"),
        column_error_mean_sd_mean=("column_error_mean_sd", "mean"))
    spatial_summary.to_csv(DEST / "spatial_condition_summary.csv", index=False)
    flat_summary = flat.groupby("attenuation_db", as_index=False).agg(
        repeats=("repeat", "size"),
        amplitude_mean_median=("amplitude_mean", "median"),
        amplitude_cv_median=("amplitude_cv", "median"),
        phase_residual_circular_sd_median_rad=("phase_residual_circular_sd_rad", "median"),
        refined_if_median_hz=("refined_if_hz", "median"))
    flat_summary.to_csv(DEST / "flat_iq_condition_summary.csv", index=False)

    # Association is descriptive: windows within each run share acquisition
    # conditions and several 90 dB run-2 frames could not be GT-paired.
    joined = selected.merge(iq[["source_id", "carrier_to_padding_floor_db",
                                "modulation_power_sample_units",
                                "baseband_modulation_obw95_hz"]], on="source_id")
    associations = []
    for db, part in joined.groupby("attenuation_db"):
        for key in ("carrier_to_padding_floor_db", "modulation_power_sample_units",
                    "baseband_modulation_obw95_hz"):
            associations.append(dict(attenuation_db=db, metric=key,
                                     paired_frames=len(part),
                                     spearman_psnr=float(
                                         part.psnr.rank().corr(part[key].rank()))))
    pd.DataFrame(associations).to_csv(DEST / "iq_quality_descriptive_associations.csv", index=False)

    # Figure 1: all matched REDS frames, scene-level bootstrap intervals.
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for ax, name, label in zip(axes, ("psnr", "ssim"), ("PSNR (dB)", "SSIM (7x7)")):
        ax.errorbar(image_summary.attenuation_db, image_summary[f"{name}_mean"],
                    yerr=[image_summary[f"{name}_mean"]-image_summary[f"{name}_scene_ci_lo"],
                          image_summary[f"{name}_scene_ci_hi"]-image_summary[f"{name}_mean"]],
                    marker="o", capsize=3)
        ax.set(xlabel="Attenuation label (dB)", ylabel=label)
        ax.grid(alpha=.25)
    savefig(fig, "01_full_reds_quality")

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for ax, name, label in zip(axes, ("psnr", "ssim"),
                               ("Paired scene PSNR change (dB)", "Paired scene SSIM change")):
        sub = change_summary[(change_summary.metric == name) &
                             (change_summary.reference_db == 0)]
        ax.errorbar(sub.attenuation_db, sub.mean_change,
                    yerr=[sub.mean_change-sub.scene_ci_lo,
                          sub.scene_ci_hi-sub.mean_change], marker="o", capsize=3)
        ax.axhline(0, color="0.5", lw=1)
        ax.set(xlabel="Attenuation label (dB), relative to 0 dB", ylabel=label)
        ax.grid(alpha=.25)
    savefig(fig, "02_paired_scene_changes")

    fig, ax = plt.subplots(figsize=(7, 4.2))
    for db in LEVELS:
        values = np.sort(images.loc[images.attenuation_db == db, "psnr"].to_numpy())
        ax.plot(values, np.arange(1, len(values)+1)/len(values), label=f"{db} dB")
    ax.set(xlabel="Frame PSNR (dB)", ylabel="Empirical CDF")
    ax.grid(alpha=.25); ax.legend(ncol=5, fontsize=8)
    savefig(fig, "03_full_reds_psnr_cdf")

    fig, ax = plt.subplots(figsize=(7, 4.2))
    for num, part in selected.groupby("gt_number"):
        y = part.groupby("attenuation_db").psnr.mean()
        ax.plot(y.index, y.values, marker=".", alpha=.65, lw=1, label=f"GT {num}")
    ax.set(xlabel="Attenuation label (dB)", ylabel="Selected REDS PSNR (dB)")
    ax.grid(alpha=.25); ax.legend(ncol=2, fontsize=8)
    savefig(fig, "04_selected_reds_quality")

    fig, ax = plt.subplots(figsize=(7, 4.2))
    for pattern, part in pattern_summary.groupby("pattern"):
        ax.errorbar(part.attenuation_db, part.psnr_mean, yerr=part.psnr_sd,
                    marker="o", capsize=2, label=pattern.replace(".png", ""))
    ax.set(xlabel="Attenuation label (dB)", ylabel="Test-pattern PSNR (dB)")
    ax.grid(alpha=.25); ax.legend(fontsize=8)
    savefig(fig, "05_test_pattern_quality")

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for kind, part in iq_summary.groupby("kind"):
        axes[0].plot(part.attenuation_db, part.carrier_to_padding_floor_db_median,
                     marker="o", label=kind)
        axes[1].plot(part.attenuation_db, part.modulation_obw95_hz_median/1000,
                     marker="o", label=kind)
    axes[0].set(xlabel="Attenuation label (dB)",
                ylabel="Carrier / off-band padding floor (dB)")
    axes[1].set(xlabel="Attenuation label (dB)",
                ylabel="Detected modulation OBW95 (kHz)")
    for ax in axes: ax.grid(alpha=.25); ax.legend()
    savefig(fig, "06_iq_carrier_and_obw")

    fig, ax = plt.subplots(figsize=(7, 4.2))
    band = np.abs(F) <= 50_000
    for db in LEVELS:
        keys = iq[(iq.kind == "reds") & (iq.attenuation_db == db)].source_id
        psds = [np.load(DEST / "psd_npz" / f"{key}.npz")["baseband_modulation_psd_sample2_hz"]
                for key in keys]
        median = np.median(np.stack(psds), axis=0)
        ax.plot(F[band]/1000, 10*np.log10(np.maximum(median[band], 1e-18)),
                label=f"{db} dB", lw=1)
    ax.set(xlabel="Baseband frequency after 150 kHz DDC (kHz)",
           ylabel="Median payload-minus-padding PSD (dB sample²/Hz)")
    ax.grid(alpha=.25); ax.legend()
    savefig(fig, "07_reds_modulation_psd")

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for ax, col, ylabel in zip(axes,
                               ("pilot_corr_min_median", "freq_fit_residual_median_rad"),
                               ("Median minimum Barker-7 correlation",
                                "Median frequency-fit residual (rad)")):
        ax.plot(image_summary.attenuation_db, image_summary[col], marker="o")
        ax.set(xlabel="Attenuation label (dB)", ylabel=ylabel)
        ax.grid(alpha=.25)
    savefig(fig, "08_decoder_metadata")

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    axes[0].plot(spatial_summary.attenuation_db,
                 spatial_summary.error_lag1_x_mean, marker="o", label="Horizontal")
    axes[0].plot(spatial_summary.attenuation_db,
                 spatial_summary.error_lag1_y_mean, marker="o", label="Vertical")
    axes[0].set(xlabel="Attenuation label (dB)", ylabel="Lag-1 error correlation")
    axes[0].legend()
    axes[1].plot(spatial_summary.attenuation_db,
                 spatial_summary.row_error_mean_sd_mean, marker="o")
    axes[1].set(xlabel="Attenuation label (dB)",
                ylabel="SD of row-mean image error (gray levels)")
    for ax in axes: ax.grid(alpha=.25)
    savefig(fig, "09_spatial_error_structure")

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    axes[0].semilogy(flat_summary.attenuation_db,
                     flat_summary.amplitude_mean_median, marker="o", label="Mean amplitude")
    axes[0].semilogy(flat_summary.attenuation_db,
                     flat_summary.amplitude_cv_median, marker="s", label="Amplitude CV")
    axes[0].set(xlabel="Attenuation label (dB)",
                ylabel="Flat-pattern IQ amplitude (sample units)")
    axes[0].legend()
    axes[1].semilogy(flat_summary.attenuation_db,
                     flat_summary.phase_residual_circular_sd_median_rad, marker="o")
    axes[1].set(xlabel="Attenuation label (dB)",
                ylabel="Flat-pattern phase circular SD (rad)")
    for ax in axes: ax.grid(alpha=.25)
    savefig(fig, "10_flat_iq_residual")

    relative = "026/00000063.png"
    gt = load_gray(DATA / "GT_320x240" / relative)
    fig, axes = plt.subplots(2, 3, figsize=(10, 5.6))
    panels = [("GT", gt)]
    for db in LEVELS:
        rx = load_gray(DATA / "newsample" / f"300KSPS_{db}dB" /
                       Path(relative).with_suffix(".bmp"))
        value = images.loc[(images.relative_path == relative) &
                           (images.attenuation_db == db), "psnr"].iloc[0]
        panels.append((f"{db} dB: {value:.1f} dB PSNR", rx))
    for ax, (title, frame) in zip(axes.flat, panels):
        ax.imshow(frame, cmap="gray", vmin=0, vmax=255, interpolation="nearest")
        ax.set_title(title, fontsize=10)
        ax.axis("off")
    savefig(fig, "11_example_same_gt_frame")

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for db, part in gray.groupby("attenuation_db"):
        x = (part.gt_gray_bin_lo + part.gt_gray_bin_hi) / 2
        axes[0].plot(x, part.mean_error, marker=".", label=f"{db} dB")
        axes[1].plot(x, part.error_sd, marker=".", label=f"{db} dB")
    axes[0].set(xlabel="GT gray level", ylabel="Mean received-minus-GT error")
    axes[1].set(xlabel="GT gray level", ylabel="Error SD")
    for ax in axes: ax.grid(alpha=.25); ax.legend(fontsize=8)
    savefig(fig, "12_conditional_gray_error")
    print(f"summaries and figures written to {DEST}")


if __name__ == "__main__":
    run()
