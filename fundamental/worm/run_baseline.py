"""Run the locally verified official modWorm Cook/PPC profile."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))
from fundamental.projects.odor_sensory import adapt_relative_stimulus

WORM_ROOT = Path(__file__).resolve().parent
VENDOR_ROOT = WORM_ROOT / "vendor"
DATA_ROOT = PROJECT_ROOT / "fundamental" / "data"
PRESET_BY_INPUT = {
    "gentle_posterior_touch": Path("modWorm/presets_input/input_mat_gentle_post_touch.npy"),
    "gentle_anterior_touch": Path("modWorm/presets_input/input_mat_gentle_ant_touch.npy"),
    "harsh_anterior_touch": Path("modWorm/presets_input/input_mat_harsh_ant_touch.npy"),
    "harsh_posterior_touch": Path("modWorm/presets_input/input_mat_harsh_post_touch.npy"),
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_official():
    """Import modWorm with its expected asset root, then restore caller CWD."""
    cwd = Path.cwd()
    sys.path.insert(0, str(VENDOR_ROOT))
    os.chdir(VENDOR_ROOT)
    try:
        from modWorm import (  # noqa: PLC0415
            muscle_dynamics,
            muscle_body_params,
            network_interactions,
            network_params,
            predefined_classes_mb,
            predefined_classes_nv,
            proprioception_simulation,
            utils,
        )
    finally:
        os.chdir(cwd)
    return (muscle_dynamics, muscle_body_params, network_interactions,
            network_params, predefined_classes_mb, predefined_classes_nv,
            proprioception_simulation, utils)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", choices=("no_input", *PRESET_BY_INPUT),
                    default="gentle_posterior_touch")
    ap.add_argument("--duration-s", type=float, default=None,
                    help="Integration duration; the published preset is zero-padded if extended.")
    ap.add_argument("--seed", type=int, default=8202026)
    ap.add_argument("--protocol", choices=("none", "ash_sensory", "anterior_preset_shift",
                                           "timed_touch_avoidance", "timed_touch_avoidance_waveform",
                                           "riv_turn"), default="none")
    ap.add_argument("--protocol-start-s", type=float, default=4.0)
    ap.add_argument("--sensory-gain-pA", type=float, default=5.0)
    ap.add_argument("--field-mode", choices=("none", "smooth_boundary"), default="none")
    ap.add_argument("--field-width-native", type=float, default=2.0)
    ap.add_argument("--field-boundary-native", type=float, default=0.0)
    ap.add_argument("--field-normal-x", type=float, default=-1.0)
    ap.add_argument("--field-normal-y", type=float, default=0.0)
    ap.add_argument("--rtol-nv", type=float, default=5e-6)
    ap.add_argument("--atol-nv", type=float, default=1e-3)
    ap.add_argument("--rtol-body", type=float, default=2.5e-6)
    ap.add_argument("--atol-body", type=float, default=1e-3)
    ap.add_argument("--out", default="results/locomotion08_4/official_cook_baseline/cli_run")
    args = ap.parse_args()

    caller_cwd = Path.cwd()
    (m_dyn, mb_params, n_inter, n_params, classes_mb, classes_nv,
     ppc, utils) = load_official()
    if Path.cwd() != caller_cwd:
        raise RuntimeError("CWD was not restored after modWorm import")

    workbook = DATA_ROOT / "41586_2019_1352_MOESM9_ESM.xlsx"
    neuron_connect = DATA_ROOT / "NeuronConnect.xls"
    muscle_points = DATA_ROOT / "NeuronFixedPoints.xls"
    preset_rel = PRESET_BY_INPUT.get(args.input, PRESET_BY_INPUT["gentle_posterior_touch"])
    preset_path = VENDOR_ROOT / preset_rel
    preset = np.load(preset_path)
    if preset.ndim != 2 or preset.shape[1] != 279:
        raise ValueError(f"unexpected official input shape: {preset.shape}")
    # The PPC constructor uses 10 ms. CE.timescale is a separate 1 ms
    # neural-only default and does not define the notebook input sampling.
    dt = 0.01
    original_duration = (len(preset) - 1) * dt
    duration = original_duration if args.duration_s is None else args.duration_s
    if abs(duration / dt - round(duration / dt)) > 1e-8:
        raise ValueError("duration must be a multiple of the model timestep")
    if args.input != "no_input" and duration < original_duration:
        raise ValueError("official touch runs must preserve the full official preset")
    nsteps = round(duration / dt) + 1
    stim = np.zeros((nsteps, 279), dtype=float)
    stim[:min(len(preset), nsteps)] = preset[:min(len(preset), nsteps)]
    if args.input == "no_input":
        stim.fill(0)
    protocol_window = None
    sensory_q = np.zeros(nsteps, dtype=float)
    sensory_adaptation = np.zeros(nsteps, dtype=float)
    sensory_current = np.zeros(nsteps, dtype=float)
    if args.protocol in ("ash_sensory",):
        names = {n["name"]: int(n["index"]) for n in json.loads((VENDOR_ROOT / "modWorm/neurons.json").read_text())["neurons"]}
        targets, start_s, stop_s = ("ASHL", "ASHR"), 1.0, 3.0
        sensory_q[round(start_s / dt):min(nsteps, round(stop_s / dt))] = 1.0
        sensory_adaptation, sensory_current = adapt_relative_stimulus(
            sensory_q, dt, gain_pA=args.sensory_gain_pA)
        for target in targets:
            stim[:, names[target]] += sensory_current
        protocol_window = {"targets": targets, "start_s": start_s, "stop_s": stop_s,
                           "sensory_gain_pA": args.sensory_gain_pA, "tau_s": 2.0,
                           "alpha": 0.5, "q_range": [0.0, 1.0],
                           "origin": "Project-derived sensory adapter; uncalibrated experiment profile"}
    elif args.protocol in ("anterior_preset_shift", "timed_touch_avoidance",
                           "timed_touch_avoidance_waveform", "riv_turn"):
        names = {n["name"]: int(n["index"]) for n in json.loads((VENDOR_ROOT / "modWorm/neurons.json").read_text())["neurons"]}
        start_i = round(args.protocol_start_s / dt)
        base_active_mask = np.any(stim != 0, axis=1).copy()
        base_active_samples = np.flatnonzero(base_active_mask)
        base_last_nonzero_s = float(base_active_samples[-1] * dt) if len(base_active_samples) else None
        gap_after_base_s = (args.protocol_start_s - base_last_nonzero_s - dt) if base_last_nonzero_s is not None else None
        if args.protocol == "anterior_preset_shift":
            ant_path = VENDOR_ROOT / PRESET_BY_INPUT["gentle_anterior_touch"]
            ant = np.load(ant_path)
            if start_i + len(ant) > nsteps:
                raise ValueError("duration must include the complete shifted anterior-touch preset")
            stim[start_i:start_i + len(ant)] += ant
            active = np.flatnonzero(np.max(np.abs(ant), axis=0) > 1e-9)
            active_samples = np.flatnonzero(np.any(np.abs(ant) > 1e-9, axis=1))
            exact_active_samples = np.flatnonzero(np.any(ant != 0, axis=1))
            added_active_mask = np.zeros(nsteps, dtype=bool)
            added_active_mask[start_i:start_i + len(ant)] = np.any(ant != 0, axis=1)
            overlap_samples = int(np.count_nonzero(base_active_mask & added_active_mask))
            protocol_window = {"kind": "time_shifted_official_gentle_anterior_preset",
                               "start_s": args.protocol_start_s,
                               "stop_s": args.protocol_start_s + int(exact_active_samples[-1]) * dt,
                               "shifted_array_end_s": args.protocol_start_s + (len(ant) - 1) * dt,
                               "last_nonzero_s": args.protocol_start_s + int(exact_active_samples[-1]) * dt,
                               "last_material_nonzero_s_abs_gt_1e-9_pA": args.protocol_start_s + int(active_samples[-1]) * dt,
                               "base_last_nonzero_s": base_last_nonzero_s,
                               "input_overlap_samples": overlap_samples,
                               "gap_after_base_s": gap_after_base_s,
                               "targets": [next(n["name"] for n in json.loads((VENDOR_ROOT / "modWorm/neurons.json").read_text())["neurons"] if n["index"] == int(i)) for i in active],
                               "max_current_pA_by_cell": {next(n["name"] for n in json.loads((VENDOR_ROOT / "modWorm/neurons.json").read_text())["neurons"] if n["index"] == int(i)): float(np.max(np.abs(ant[:, i]))) for i in active},
                               "combination": f"samplewise additive with posterior-touch start input; {overlap_samples} overlapping samples; {gap_after_base_s:.2f} s zero-sample gap after last base sample; values below 1e-9 pA retained",
                               "preset_sha256": sha256(ant_path), "official_condition_reproduction": False}
        elif args.protocol in ("timed_touch_avoidance", "timed_touch_avoidance_waveform"):
            # Explicit derived condition requested by the user: scale from the
            # ALM columns of the retained anterior preset; AVM receives that scale.
            alm_amp = float(max(np.max(np.abs(np.load(VENDOR_ROOT / PRESET_BY_INPUT["gentle_anterior_touch"])[:, names[c]])) for c in ("ALML", "ALMR")))
            targets = ("ALML", "ALMR", "AVM")
            if args.protocol == "timed_touch_avoidance_waveform":
                ant_path = VENDOR_ROOT / PRESET_BY_INPUT["gentle_anterior_touch"]
                ant = np.load(ant_path)
                source = ant[:, names["ALML"]]
                if start_i + len(source) > nsteps:
                    raise ValueError("duration must include the complete shifted ALM waveform")
                # Preserve the measured ALM waveform and apply the prior derived
                # target assumption: ALML/R plus AVM receive that same waveform.
                for target in targets:
                    stim[start_i:start_i + len(source), names[target]] += source
                active = np.flatnonzero(np.abs(source) > 1e-9)
                exact_active = np.flatnonzero(source != 0)
                added_active_mask = np.zeros(nsteps, dtype=bool)
                added_active_mask[start_i:start_i + len(source)] = source != 0
                overlap_samples = int(np.count_nonzero(base_active_mask & added_active_mask))
                protocol_window = {"kind": "derived_shifted_official_ALM_waveform",
                                   "targets": targets, "source_cell": "ALML",
                                   "start_s": args.protocol_start_s,
                                   "stop_s": args.protocol_start_s + int(exact_active[-1]) * dt,
                                   "shifted_array_end_s": args.protocol_start_s + (len(source) - 1) * dt,
                                   "last_nonzero_s": args.protocol_start_s + int(exact_active[-1]) * dt,
                                   "last_material_nonzero_s_abs_gt_1e-9_pA": args.protocol_start_s + int(active[-1]) * dt,
                                   "base_last_nonzero_s": base_last_nonzero_s,
                                   "input_overlap_samples": overlap_samples,
                                   "max_current_pA_by_cell": {name: float(np.max(np.abs(source))) for name in targets},
                                   "unit": "pA per cell",
                                   "assumption": "AVM and ALMR are assigned the original ALML preset waveform; ALM-to-AVM mapping remains a derived assumption",
                                   "combination": f"samplewise additive with posterior-touch start input; {overlap_samples} overlapping samples; {gap_after_base_s:.2f} s gap after last nonzero base input; values below 1e-9 pA retained in exact stored waveform",
                                   "source_preset_sha256": sha256(ant_path),
                                   "official_condition_reproduction": False}
            else:
                width_s = 2.0
                stop_i = min(nsteps, start_i + round(width_s / dt))
                for target in targets:
                    stim[start_i:stop_i, names[target]] += alm_amp
                protocol_window = {"kind": "derived_flat_pulse", "targets": targets,
                                   "start_s": args.protocol_start_s, "stop_s": stop_i * dt,
                                   "current_pA_each": alm_amp, "unit": "pA per cell",
                                   "assumption": "AVM receives the anterior-preset ALM peak scale; not an official input mapping",
                                   "combination": "samplewise additive with posterior-touch start input; overlap 4.00-6.00 s",
                                   "official_condition_reproduction": False}
        else:
            targets, width_s, amp = ("RIVL", "RIVR"), 3.0, 2700.0
            stop_i = min(nsteps, start_i + round(width_s / dt))
            for target in targets:
                stim[start_i:stop_i, names[target]] += amp
            protocol_window = {"kind": "derived_flat_pulse", "targets": targets,
                               "start_s": args.protocol_start_s, "stop_s": stop_i * dt,
                               "current_pA_each": amp, "unit": "pA per cell",
                               "assumption": "2700 pA delivered separately to RIVL and RIVR as user-specified derived condition",
                               "combination": "samplewise additive with posterior-touch start input; overlap 4.00-6.75 s",
                               "official_condition_reproduction": False}

    # The upstream function requests a sheet title absent from the source workbook.
    import pandas as pd  # noqa: PLC0415
    sheets = pd.ExcelFile(workbook).sheet_names
    requested = "hermaphrodite gap jn symmetric"
    resolved = "herm gap jn symmetric"
    if resolved not in sheets or requested in sheets:
        raise RuntimeError("Cook gap sheet adapter is no longer a unique mapping")
    original_read_excel = pd.read_excel
    sheet_adapter_calls: list[dict[str, str]] = []

    def read_excel_adapter(*pargs, **kwargs):
        if kwargs.get("sheet_name") == requested:
            kwargs = dict(kwargs)
            kwargs["sheet_name"] = resolved
            sheet_adapter_calls.append({"requested": requested, "resolved": resolved})
        return original_read_excel(*pargs, **kwargs)

    pd.read_excel = read_excel_adapter
    try:
        conn_gap_base, conn_syn_base = utils.construct_connectome_Varshney(str(neuron_connect))
        conn_gap, conn_syn = utils.construct_connectome_Cook(str(workbook))
        muscle_map = utils.construct_muscle_map_Hall(str(muscle_points))
    finally:
        pd.read_excel = original_read_excel
    if not sheet_adapter_calls or Path.cwd() != caller_cwd:
        raise RuntimeError("sheet adapter or CWD restoration check failed")

    np.random.seed(args.seed)
    nn = classes_nv.CelegansWorm_NervousSystem_PPC_Julia(conn_gap_base, conn_syn_base)
    mb = classes_mb.CelegansWorm_MuscleBody_PPC_Julia(muscle_map)
    initial_state_hash = hashlib.sha256()
    initial_state_hash.update(np.asarray(nn.initcond, dtype="<f8").tobytes())
    initial_state_hash.update(np.asarray(mb.initcond, dtype="<f8").tobytes())
    if abs(float(nn.timescale) - dt) > 1e-12:
        raise RuntimeError(f"unexpected PPC timestep {nn.timescale}; expected {dt}")
    nn.network_Electrical = n_inter.init_network_Electrical(
        conn_map=conn_gap, conductance_map=np.ones((279, 279)) * 0.1,
        active_mask=np.ones(279, dtype=bool))
    nn.network_Chemical = n_inter.init_network_Chemical(
        conn_map=conn_syn, conductance_map=np.ones((279, 279)) * 0.1,
        polarity_map=n_params.CE.ei_map, active_mask=np.ones(279, dtype=bool))
    n_inter.init_vth_Linear(nn)
    mb.fluid_Viscosity = 0.001

    out = Path(args.out)
    if not out.is_absolute():
        out = PROJECT_ROOT / out
    if out.exists():
        raise FileExistsError(out)
    out.mkdir(parents=True)
    started = time.time()
    sensory_field = None
    if args.field_mode == "smooth_boundary":
        names = {n["name"]: int(n["index"]) for n in json.loads((VENDOR_ROOT / "modWorm/neurons.json").read_text())["neurons"]}
        nx, ny = args.field_normal_x, args.field_normal_y
        norm = float(np.hypot(nx, ny))
        if abs(norm - 1.0) > 1e-9 or args.field_width_native <= 0:
            raise ValueError("field normal must be unit length and width positive")
        sensory_field = {"enabled": True, "indices": [names["ASHL"], names["ASHR"]],
                         "gain_pA": args.sensory_gain_pA, "tau_s": 2.0, "alpha": 0.5,
                         "normal_x": nx, "normal_y": ny,
                         "boundary_native": args.field_boundary_native,
                         "width_native": args.field_width_native,
                         "coordinate_units": "Cook/PPC native body coordinates",
                         "q_definition": "logistic((normal dot head_position - boundary_native)/width_native)"}
    sol = ppc.run_network_julia(
        nn, mb, stim, rtol_nv=args.rtol_nv, atol_nv=args.atol_nv,
        rtol_mb=args.rtol_body, atol_mb=args.atol_body, sensory_field=sensory_field)
    voltage = np.asarray(sol["v_solution"])
    gate = np.asarray(sol["s_solution"])
    threshold = np.asarray(sol["v_threshold"])
    force = np.asarray(sol["muscle_force"])
    phi = np.asarray(sol["phi"])
    x = np.asarray(sol["x_solution"])
    y = np.asarray(sol["y_solution"])
    if voltage.shape != (nsteps, 279) or not all(np.isfinite(a).all() for a in (voltage, gate, threshold, force, phi, x, y)):
        raise RuntimeError("non-finite or malformed official solution")

    normalized = voltage - threshold
    muscle_input = m_dyn.fwd_muscle_Inputs(mb, normalized, False)
    calcium_proxy = m_dyn.fwd_muscle_Calcium(mb, muscle_input, False)
    activity = m_dyn.fwd_muscle_Activity(mb, calcium_proxy)
    replay_force = m_dyn.fwd_muscle_Force(mb, activity)
    # Upstream PPC loop computes force before each step, leaving its final
    # saved row zero; the final row is never applied to the body.
    force_replay_error = float(np.max(np.abs(replay_force[:-1] - force[:-1])))
    if force_replay_error > 1e-7:
        raise RuntimeError(f"official muscle force replay did not match: {force_replay_error}")
    lengths = np.asarray(mb.body_SegLength)
    body_length = float(lengths.sum())
    curvature = np.diff(phi, axis=1) / ((lengths[:-1] + lengths[1:])[None, :] / 2)
    head = np.column_stack((x[:, 0], y[:, 0]))
    com = np.column_stack((x.mean(axis=1), y.mean(axis=1)))
    tangent = x[0, 1] - x[0, 0], y[0, 1] - y[0, 0]
    forward = -np.asarray(tangent) / np.linalg.norm(tangent)

    def motion(a: float, b: float) -> dict:
        lo, hi = round(a / dt), min(nsteps - 1, round(b / dt))
        points = head[lo:hi + 1]
        center = com[lo:hi + 1]
        delta = np.diff(points, axis=0)
        cdelta = np.diff(center, axis=0)
        span = (hi - lo) * dt
        net = points[-1] - points[0]
        return {
            "window_s": [a, hi * dt], "path_length_over_L": float(np.linalg.norm(delta, axis=1).sum() / body_length),
            "net_displacement_over_L": float(np.linalg.norm(net) / body_length),
            "forward_axis_mean_velocity_over_L_s": float(np.dot(net, forward) / (span * body_length)),
            "com_path_length_native": float(np.linalg.norm(cdelta, axis=1).sum()),
            "com_net_displacement_native": float(np.linalg.norm(center[-1] - center[0])),
        }

    windows = []
    if duration > 5:
        windows.append(motion(5, min(10, duration)))
    if duration > 10:
        windows.append(motion(10, duration))
    out_npz = out / "timeseries.npz"
    dynamic_sensory = args.field_mode == "smooth_boundary"
    sensory_q_saved = np.asarray(sol["environment_q"]) if dynamic_sensory else sensory_q
    sensory_adaptation_saved = np.asarray(sol["environment_adaptation"]) if dynamic_sensory else sensory_adaptation
    sensory_current_saved = np.asarray(sol["environment_ash_current"]) if dynamic_sensory else sensory_current
    np.savez_compressed(
        out_npz, time_s=np.arange(nsteps) * dt, voltage_mV=voltage,
        synaptic_gate=gate, threshold_mV=threshold, input_current_pA=stim,
        muscle_input_native=muscle_input, calcium_proxy_native=calcium_proxy,
        muscle_activity_native=activity, muscle_force_native=force,
        phi_rad=phi, curvature_native_inverse_length=curvature,
        x_body_native=x, y_body_native=y, center_of_mass_native=com,
        head_forward_axis_unit=forward, sensory_q=sensory_q_saved,
        sensory_adaptation=sensory_adaptation_saved, sensory_current_pA=sensory_current_saved)
    manifest = {
        "status": "completed", "baseline_id": "worm_modworm_cook_1_0_42_ppc_v1",
        "profile_class": "official_components_composed_profile",
        "source_commit": "10912b4e09c72ba3430573f0b93a48c6e86b5614",
        "condition": args.input, "input_preset": str(preset_rel) if args.input != "no_input" else None, "protocol": args.protocol,
        "protocol_window": protocol_window,
        "effective_input_sha256": hashlib.sha256(np.asarray(stim, dtype="<f8").tobytes()).hexdigest(),
        "initial_state_sha256": initial_state_hash.hexdigest(),
        "environment_field": sensory_field,
        "input_preset_sha256": sha256(preset_path) if args.input != "no_input" else None,
        "input_original_duration_s": original_duration if args.input != "no_input" else None,
        "duration_s": duration, "zero_padded_after_preset": duration > original_duration,
        "dt_s": dt, "seed": args.seed, "solver": "official CVODE_BDF neural + official Tsit5 body with PPC loop",
        "rtol_nv": args.rtol_nv, "atol_nv": args.atol_nv,
        "rtol_body": args.rtol_body, "atol_body": args.atol_body,
        "official_notebook_settings": {"Cook_adjustments": True, "chemical_and_gap_nS_per_weight": 0.1,
            "official_polarity_map": True, "recomputed_Vth": True, "all_neurons_active": True,
            "proprioceptive_feedback": True, "fluid_viscosity": 0.001,
            "initial_body": "official sine-wave constructor; zero offset; zero degrees"},
        "sheet_adapter": sheet_adapter_calls,
        "body_length_native": body_length, "body_segment_count": int(mb.body_SegCount),
        "body_segment_lengths_native": lengths.tolist(),
        "shapes": {"voltage": list(voltage.shape), "muscle_input": list(muscle_input.shape),
            "calcium_proxy": list(calcium_proxy.shape), "activity": list(activity.shape),
            "force": list(force.shape), "curvature": list(curvature.shape), "body_xy": list(x.shape)},
        "muscle_force_replay_max_abs_error": force_replay_error,
        "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
        "windows_after_5s": windows,
        "voltage_range_mV": [float(voltage.min()), float(voltage.max())],
        "muscle_force_range_native": [float(force.min()), float(force.max())],
        "curvature_range_native_inverse_length": [float(curvature.min()), float(curvature.max())],
        "cwd_restored": str(Path.cwd()) == str(caller_cwd), "wall_s": time.time() - started,
        "timeseries_sha256": sha256(out_npz),
    }
    (out / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"out": str(out), "manifest": manifest}, indent=2))


if __name__ == "__main__":
    main()
