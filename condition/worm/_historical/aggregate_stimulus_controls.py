"""Aggregate per-seed same-initial-state standard-tolerance Cook comparisons."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / "results/locomotion08_5"
ANALYSIS = ROOT / "analysis"


def main() -> None:
    seeds = (8202026, 8202027, 8202028)
    rows: list[dict[str, str]] = []
    verifications = []
    for seed in seeds:
        folder = ANALYSIS / f"seed{seed}"
        with (folder / "paired_metrics.csv").open(newline="") as f:
            rows.extend(csv.DictReader(f))
        verifications.append(json.loads((folder / "verification.json").read_text()))

    out_csv = RESULTS / "paired_metrics.csv"
    with out_csv.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    # Descriptive across-seed summaries only; three pairs are not used for inference.
    selected = ("5-10s", "10-15s", "40-50s", "50-60s", "40-60s")
    metric = "mean_body_point_forward_velocity_L_s"
    summary = {}
    for window in selected:
        window_rows = [r for r in rows if r["window"] == window]
        summary[window] = {}
        for condition in ("no_input", "touch"):
            vals = np.array([float(r[f"{condition}_{metric}"]) for r in window_rows])
            summary[window][condition] = {
                "mean_L_s": float(vals.mean()),
                "min_L_s": float(vals.min()),
                "max_L_s": float(vals.max()),
                "per_seed_L_s": {r["seed"]: float(r[f"{condition}_{metric}"]) for r in window_rows},
            }
        delta = np.array([float(r[f"touch_minus_no_input_{metric}"]) for r in window_rows])
        summary[window]["touch_minus_no_input"] = {
            "mean_L_s": float(delta.mean()),
            "min_L_s": float(delta.min()),
            "max_L_s": float(delta.max()),
            "per_seed_L_s": {r["seed"]: float(r[f"touch_minus_no_input_{metric}"]) for r in window_rows},
        }

    verification = {
        "task": "08-5 standard-tolerance paired touch/no-input comparison",
        "n_seed_pairs": len(seeds),
        "seeds": list(seeds),
        "initial_state_match_all_pairs": all(v["profile_and_initial_state"]["dynamic_initial_state_match"] for v in verifications),
        "same_source_solver_tolerances_grid_and_body_all_pairs": all(v["profile_and_initial_state"]["same_source_seed_solver_grid_tolerances_connectome_body_and_feedback"] for v in verifications),
        "completed_standard_60s_arms": 6,
        "new_standard_60s_runs": 5,
        "reused_standard_60s_runs": 1,
        "strict_tolerance_60s": "not_required_and_not_run",
        "short_precision_run": "not_run",
        "biological_validation": "not_evaluated",
        "robust_sustained_forward_locomotion": "not_confirmed",
        "stimulus_effect": "observed in neural and muscle metrics; signed body-point velocity effect varies by seed/window",
        "large_early_neural_voltage_diagnostic": {
            "status": "reproduced_in_all_three_touch_runs; no extra run required",
            "peak_time_s": 0.03,
            "neuron_index_zero_based": 278,
            "neuron_name": "PLML",
            "voltage_mV_range_across_seeds": [5759.529837940841, 5761.1407476751],
            "input_current_pA": 2999.236428917195,
            "interpretation": "large native-profile numerical values coincident with the prescribed touch input; not labeled biological or numerical failure solely from magnitude",
        },
        "touch_pulse": {
            "input_preset": "input_mat_gentle_post_touch.npy",
            "active_from_s": 0.0,
            "active_through_s": 6.75,
            "active_cell_count": 2,
            "cell_time_nonzero_entries": 1352,
            "continued_after_pulse": False,
        },
        "standard_settings": verifications[0]["standard_settings"],
        "seed_verification": {
            str(seed): {
                "initial_state_match": v["profile_and_initial_state"]["dynamic_initial_state_match"],
                "initial_state_checks": v["profile_and_initial_state"]["initial_state_checks"],
                "run_status": v["run_status"],
            }
            for seed, v in zip(seeds, verifications)
        },
        "body_point_velocity_summary": summary,
        "coordinate_caveat": verifications[0]["profile_and_initial_state"]["derived_xy_t0_warning"],
        "source_analysis_verifications": "per-seed initial-state checks and run status are embedded in this aggregate verification file",
        "paired_metrics_csv": "results/locomotion08_5/paired_metrics.csv",
        "summary_plot": "results/locomotion08_5/stimulus_control_summary.png",
    }
    (RESULTS / "verification.json").write_text(json.dumps(verification, indent=2) + "\n")

    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return
    windows = [f"{a}-{a + 5}s" for a in range(0, 60, 5)]
    centers = np.arange(2.5, 60, 5)
    fig, axes = plt.subplots(3, 1, figsize=(10, 10), sharex=True, constrained_layout=True)
    for condition, label, color in (("no_input", "no input", "tab:blue"), ("touch", "posterior touch", "tab:orange")):
        vals = np.array([[float(r[f"{condition}_{metric}"]) for r in rows if r["window"] == w] for w in windows])
        axes[0].plot(centers, vals.mean(axis=1), "o-", label=label, color=color)
        axes[0].fill_between(centers, vals.min(axis=1), vals.max(axis=1), color=color, alpha=.16)
        voltage_means = [np.mean([float(r[f"{condition}_voltage_p2p_p95_mV"]) for r in rows if r["window"] == w]) for w in windows]
        muscle_means = [np.mean([1.0 - float(r[f"{condition}_muscle_activity_p2p_p95"]) for r in rows if r["window"] == w]) for w in windows]
        axes[1].plot(centers[1:], voltage_means[1:], "o-", label=label, color=color)
        axes[2].plot(centers, muscle_means, "o-", label=label, color=color)
    axes[0].axhline(0, color="black", linewidth=.7)
    axes[0].set_ylabel("Mean body-point forward velocity (L/s)")
    axes[1].set_ylabel("Neuron V p2p p95 (mV; 5–60 s; initial touch p95=577)")
    axes[2].set_ylabel("1 − muscle activity p2p p95")
    axes[2].set_ylim(bottom=0)
    from matplotlib.ticker import ScalarFormatter
    axes[2].yaxis.set_major_formatter(ScalarFormatter(useOffset=False))
    axes[2].set_xlabel("Time window midpoint (s)")
    for ax in axes:
        ax.legend()
    fig.suptitle("Standard-tolerance paired stimulus control (mean and seed range, n=3)")
    fig.savefig(RESULTS / "stimulus_control_summary.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
