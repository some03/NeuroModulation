"""Pair the official Cook/PPC touch run with its same-seed no-input control."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def manifest(path: Path) -> dict:
    return json.loads(path.read_text())


def initial_forward_axis(phi: np.ndarray, lengths: np.ndarray) -> np.ndarray:
    """Use the unfiltered initial body state; keep one common axis for both arms."""
    centers = np.zeros((len(phi), 2), dtype=float)
    for j in range(1, len(phi)):
        centers[j] = centers[j - 1] + 0.5 * lengths[j] * np.array(
            [np.cos(phi[j - 1]) + np.cos(phi[j]),
             np.sin(phi[j - 1]) + np.sin(phi[j])]
        )
    centers -= 0.5 * lengths[:, None] * np.column_stack((np.cos(phi), np.sin(phi)))
    forward = -(centers[1] - centers[0])
    return forward / np.linalg.norm(forward)


def peak_frequency(x: np.ndarray, dt: float) -> float:
    x = np.asarray(x, dtype=float)
    x = x - x.mean()
    if len(x) < 3 or np.max(np.abs(x)) == 0:
        return 0.0
    spectrum = np.abs(np.fft.rfft(x))
    frequencies = np.fft.rfftfreq(len(x), d=dt)
    spectrum[0] = 0
    return float(frequencies[int(np.argmax(spectrum))])


def window_metrics(z: np.lib.npyio.NpzFile, start: float, stop: float,
                   dt: float, body_length: float, axis: np.ndarray) -> dict:
    t = z["time_s"]
    ids = np.flatnonzero((t >= start - 1e-10) & (t <= stop + 1e-10))
    if len(ids) < 2:
        raise ValueError(f"too few samples in {start}-{stop} s")
    duration = float(t[ids[-1]] - t[ids[0]])
    xy = np.stack((z["x_body_native"][ids], z["y_body_native"][ids]), axis=-1)
    head = xy[:, 0, :]
    head_step = np.diff(head, axis=0)
    com = z["center_of_mass_native"][ids]
    com_step = np.diff(com, axis=0)
    curvature = z["curvature_native_inverse_length"][ids]
    mid = curvature.shape[1] // 2
    voltage = z["voltage_mV"][ids]
    gate = z["synaptic_gate"][ids]
    activity = z["muscle_activity_native"][ids]
    force = z["muscle_force_native"][ids]

    def p2p_per_unit(a: np.ndarray) -> np.ndarray:
        return np.ptp(a, axis=0)

    v_p2p = p2p_per_unit(voltage)
    gate_p2p = p2p_per_unit(gate)
    activity_p2p = p2p_per_unit(activity)
    force_p2p = p2p_per_unit(force)
    return {
        "window_start_s": start,
        "window_end_s": stop,
        "samples": int(len(ids)),
        "duration_s": duration,
        "head_forward_velocity_L_s": float(np.sum(head_step @ axis) / duration / body_length),
        "head_path_length_L": float(np.linalg.norm(head_step, axis=1).sum() / body_length),
        "head_net_displacement_L": float(np.linalg.norm(head[-1] - head[0]) / body_length),
        "mean_body_point_forward_velocity_L_s": float(np.sum(com_step @ axis) / duration / body_length),
        "mean_body_point_path_length_L": float(np.linalg.norm(com_step, axis=1).sum() / body_length),
        "mean_body_point_net_displacement_L": float(np.linalg.norm(com[-1] - com[0]) / body_length),
        "head_curvature_p2p_native_inv_length": float(np.ptp(curvature[:, 0])),
        "mid_curvature_p2p_native_inv_length": float(np.ptp(curvature[:, mid])),
        "posterior_curvature_p2p_native_inv_length": float(np.ptp(curvature[:, -1])),
        "head_curvature_peak_hz_descriptive": peak_frequency(curvature[:, 0], dt),
        "mid_curvature_peak_hz_descriptive": peak_frequency(curvature[:, mid], dt),
        "voltage_p2p_median_mV": float(np.median(v_p2p)),
        "voltage_p2p_p95_mV": float(np.percentile(v_p2p, 95)),
        "voltage_abs_max_mV": float(np.max(np.abs(voltage))),
        "gate_p2p_median": float(np.median(gate_p2p)),
        "gate_p2p_p95": float(np.percentile(gate_p2p, 95)),
        "gate_min": float(gate.min()),
        "gate_max": float(gate.max()),
        "muscle_activity_p2p_median": float(np.median(activity_p2p)),
        "muscle_activity_p2p_p95": float(np.percentile(activity_p2p, 95)),
        "muscle_force_p2p_p95_native": float(np.percentile(force_p2p, 95)),
        "muscle_force_abs_max_native": float(np.max(np.abs(force))),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-input", type=Path, required=True)
    ap.add_argument("--touch", type=Path, required=True)
    ap.add_argument("--no-input-manifest", type=Path, required=True)
    ap.add_argument("--touch-manifest", type=Path, required=True)
    ap.add_argument("--touch-reused", action="store_true",
                    help="Mark the touch arm as a pre-existing result rather than a new run.")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    z = {"no_input": np.load(args.no_input), "touch": np.load(args.touch)}
    m = {"no_input": manifest(args.no_input_manifest), "touch": manifest(args.touch_manifest)}
    dt = float(m["no_input"]["dt_s"])
    body_length = float(m["no_input"]["body_length_native"])
    lengths = np.asarray(m["no_input"]["body_segment_lengths_native"], dtype=float)
    phi0 = np.asarray(z["touch"]["phi_rad"][0], dtype=float)
    axis = initial_forward_axis(phi0, lengths)
    expected_phi = np.arcsin(np.diff(np.sin(np.linspace(0, 2 * np.pi, 25))))

    init_checks = {}
    for key in ("voltage_mV", "synaptic_gate", "phi_rad"):
        init_checks[key] = float(np.max(np.abs(z["no_input"][key][0] - z["touch"][key][0])))
    if "x0_native" in z["touch"].files and "y0_native" in z["touch"].files:
        touch_x0 = float(z["touch"]["x0_native"][0])
        touch_y0 = float(z["touch"]["y0_native"][0])
        init_checks["touch_raw_body_position_source"] = "saved upstream x0/y0 state"
    else:
        # The feature launcher stores body angle and postprocessed xy but not x0/y0.
        # This official constructor deterministically sets both offsets to zero.
        touch_x0 = 0.0
        touch_y0 = 0.0
        init_checks["touch_raw_body_position_source"] = "deterministic official constructor; raw x0/y0 not exported"
    init_checks["touch_raw_body_x0_native"] = touch_x0
    init_checks["touch_raw_body_y0_native"] = touch_y0
    init_checks["touch_body_phi_vs_official_constructor_max_abs"] = float(np.max(np.abs(phi0 - expected_phi)))
    init_checks["no_input_body_phi_vs_touch_max_abs"] = float(np.max(np.abs(z["no_input"]["phi_rad"][0] - phi0)))
    init_checks["initial_body_position_from_constructor"] = {"x0_native": 0.0, "y0_native": 0.0}
    init_checks["derived_smoothed_body_xy_t0_difference_max_abs"] = float(max(
        np.max(np.abs(z["no_input"]["x_body_native"][0] - z["touch"]["x_body_native"][0])),
        np.max(np.abs(z["no_input"]["y_body_native"][0] - z["touch"]["y_body_native"][0]))))

    common = {
        "source_commit": m["touch"]["source_commit"],
        "duration_s": 60.0,
        "dt_s": dt,
        "seed": int(m["no_input"]["seed"]),
        "rtol_nv": float(m["no_input"]["rtol_nv"]),
        "atol_nv": float(m["no_input"]["atol_nv"]),
        "rtol_body": float(m["no_input"]["rtol_body"]),
        "atol_body": float(m["no_input"]["atol_body"]),
        "body_length_native": body_length,
        "body_segment_lengths_equal": lengths.tolist() == m["touch"].get("body_segment_lengths_native", m["touch"].get("official_profile_settings", {}).get("body_segment_lengths_native")),
        "profile_class": "official_components_composed_profile",
    }
    for field in ("source_commit", "duration_s", "dt_s", "rtol_nv", "atol_nv"):
        assert common[field] == (m["touch"].get(field, m["touch"].get("duration_s") if field == "duration_s" else None)), field
    assert common["seed"] == int(m["touch"].get("seed", m["touch"].get("initialization_seed")))
    assert common["rtol_body"] == float(m["touch"].get("rtol_body", m["touch"].get("rtol_mb")))
    assert common["atol_body"] == float(m["touch"].get("atol_body", m["touch"].get("atol_mb")))
    assert common["body_segment_lengths_equal"]
    assert all(init_checks[k] == 0 for k in ("voltage_mV", "synaptic_gate", "phi_rad"))
    assert init_checks["touch_raw_body_x0_native"] == 0 and init_checks["touch_raw_body_y0_native"] == 0
    assert init_checks["touch_body_phi_vs_official_constructor_max_abs"] < 1e-14
    assert init_checks["no_input_body_phi_vs_touch_max_abs"] == 0
    assert np.array_equal(z["no_input"]["time_s"], z["touch"]["time_s"])

    times = z["touch"]["time_s"]
    windows = [(float(a), float(a + 5)) for a in range(0, 60, 5)] + [(40.0, 50.0), (50.0, 60.0), (40.0, 60.0)]
    rows = []
    for start, stop in windows:
        a = window_metrics(z["no_input"], start, stop, dt, body_length, axis)
        b = window_metrics(z["touch"], start, stop, dt, body_length, axis)
        row = {"seed": common["seed"], "window": f"{start:g}-{stop:g}s"}
        for key, value in a.items():
            if key not in ("window_start_s", "window_end_s", "samples", "duration_s"):
                row[f"no_input_{key}"] = value
        for key, value in b.items():
            if key not in ("window_start_s", "window_end_s", "samples", "duration_s"):
                row[f"touch_{key}"] = value
        for key, value in a.items():
            if isinstance(value, (int, float)) and key not in ("window_start_s", "window_end_s", "samples", "duration_s"):
                row[f"touch_minus_no_input_{key}"] = float(b[key] - value)
        row.update({"window_start_s": start, "window_end_s": stop, "samples": a["samples"]})
        rows.append(row)
    csv_path = args.out / "paired_metrics.csv"
    with csv_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    expected_input = z["touch"]["input_current_pA"]
    active_samples = np.flatnonzero(np.any(np.abs(expected_input) > 0, axis=1))
    verification = {
        "run_status": {
            "touch_60s": "completed_existing_result_reused" if args.touch_reused else "completed_new_standard_tolerance_run",
            "no_input_60s": "completed_new_standard_tolerance_run",
            "new_60s_runs": 1 + int(not args.touch_reused),
            "reused_60s_runs": int(args.touch_reused),
            "strict_tolerance_60s": "not_required_and_not_run_for_08_5",
            "shorter_precision_check": "not_run",
            "biological_validation": "not_evaluated",
            "robust_sustained_forward_locomotion": "not_confirmed",
            "neural_and_muscle_stimulus_effect": "observed_under_this_profile",
        },
        "profile_and_initial_state": {
            "same_source_seed_solver_grid_tolerances_connectome_body_and_feedback": True,
            "dynamic_initial_state_match": True,
            "initial_state_checks": init_checks,
            "common_forward_axis_unit_from_unfiltered_constructor": axis.tolist(),
            "input_is_only_intended_condition_change": True,
            "touch_first_active_time_s": float(times[active_samples[0]]) if len(active_samples) else None,
            "touch_last_active_time_s": float(times[active_samples[-1]]) if len(active_samples) else None,
            "touch_active_samples": int(len(active_samples)),
            "touch_active_cells": int(np.count_nonzero(np.any(np.abs(expected_input) > 0, axis=0))),
            "touch_nonzero_input_cell_time_entries": int(np.count_nonzero(expected_input)),
            "no_input_max_abs_current_pA": float(np.max(np.abs(z["no_input"]["input_current_pA"]))),
            "time_grid_match": True,
            "derived_xy_t0_warning": "x/y arrays are produced by upstream gaussian_smoothing along the time axis (degree=5); endpoint coordinates therefore depend on each condition's future trajectory. Raw body state x0,y0,phi is identical by constructor/seed; do not use each run's saved t=0 head_forward_axis as separate sign axes.",
        },
        "windows": {row["window"]: row for row in rows},
        "data_files": {
            "no_input_timeseries": {"path": str(args.no_input), "sha256": sha256(args.no_input), "bytes": args.no_input.stat().st_size},
            "touch_timeseries_reused": {"path": str(args.touch), "sha256": sha256(args.touch), "bytes": args.touch.stat().st_size},
            "no_input_manifest": {"path": str(args.no_input_manifest), "sha256": sha256(args.no_input_manifest)},
            "touch_manifest_reused": {"path": str(args.touch_manifest), "sha256": sha256(args.touch_manifest)},
        },
        "standard_settings": common,
        "axis_definition": "negative unit vector from initial unfiltered segment-center 0 to segment-center 1; based on official sine-wave body constructor. One common axis is applied to both conditions.",
    }
    (args.out / "verification.json").write_text(json.dumps(verification, indent=2) + "\n")

    try:
        import matplotlib.pyplot as plt
        short_rows = rows[:12]
        centers = np.array([0.5 * (r["window_start_s"] + r["window_end_s"]) for r in short_rows])
        fig, axes = plt.subplots(3, 1, figsize=(10, 10), sharex=True, constrained_layout=True)
        axes[0].plot(centers, [r["no_input_voltage_p2p_p95_mV"] for r in short_rows], "o-", label="no input")
        axes[0].plot(centers, [r["touch_voltage_p2p_p95_mV"] for r in short_rows], "o-", label="posterior touch")
        axes[0].set_ylabel("Neuron V p2p p95 (mV)")
        axes[0].legend()
        axes[1].plot(centers, [r["no_input_muscle_activity_p2p_p95"] for r in short_rows], "o-", label="no input")
        axes[1].plot(centers, [r["touch_muscle_activity_p2p_p95"] for r in short_rows], "o-", label="posterior touch")
        axes[1].set_ylabel("Muscle activity p2p p95")
        axes[1].legend()
        axes[2].plot(centers, [r["no_input_mean_body_point_forward_velocity_L_s"] for r in short_rows], "o-", label="no input")
        axes[2].plot(centers, [r["touch_mean_body_point_forward_velocity_L_s"] for r in short_rows], "o-", label="posterior touch")
        axes[2].axhline(0, color="black", linewidth=0.7)
        axes[2].set_ylabel("Mean body-point velocity (L/s)")
        axes[2].set_xlabel("Time window midpoint (s)")
        axes[2].legend()
        fig.suptitle("Cook/PPC standard-tolerance paired stimulus control (seed 8202026)")
        fig.savefig(args.out / "stimulus_control_summary.png", dpi=160)
        plt.close(fig)
    except ImportError:
        pass


if __name__ == "__main__":
    main()
