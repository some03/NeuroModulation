"""Short component and existing-output diagnostics for task 08-6.

This script does not connect candidate mechanisms to Cook/PPC or run a
behavioral controller. It reuses W-N03/W-B07 saved outputs and independently
executes explicit, assumption-bearing component probes.
"""
from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/08-6_diagnostics_20261203"
DELIVER = OUT / "deliverables"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


glr = load_module("glutamate_receptors", ROOT / "module/worm/Zou_2018_Decoding_Sensory_Input_by_Two_Glutamate_Receptors/src/glutamate_receptors.py")
rim = load_module("rim_ash_modulation", ROOT / "module/worm/Ghosh_2016_Hunger_Dependent_Multisensory_Decisions/src/rim_ash_modulation.py")
seq = load_module("sequence_observer", ROOT / "module/worm/Kramer_2026_Neural_Sequences_Directed_Olfactory_Turning/src/sequence_observer.py")


def append(rows, record_type, **kwargs):
    rows.append({"record_type": record_type, **kwargs})


def main():
    DELIVER.mkdir(parents=True, exist_ok=True)
    rows = []
    dt = 0.05
    t = np.arange(0.0, 12.0 + dt / 2, dt)
    q = np.piecewise(t, [t < 2, (t >= 2) & (t < 5), (t >= 5) & (t < 8), t >= 8],
                     [0.30, lambda x: 0.30 + (x - 2) * 0.20,
                      lambda x: 0.90 - (x - 5) * 0.20, 0.30])
    q = np.clip(q, 0, 1)
    b = np.zeros_like(q)
    current = np.zeros_like(q)
    for i in range(len(t)):
        if i:
            b[i] = b[i - 1] + dt * (q[i - 1] - b[i - 1]) / 2.0
        current[i] = 5.0 * max(q[i] - 0.5 * b[i], 0.0)
        append(rows, "V3_adaptation", time_s=float(t[i]), q=float(q[i]), dq_proxy_per_s=(float(q[i]-q[i-1])/dt if i else 0.0),
               adaptation_b=float(b[i]), sensory_current_pA_proxy=float(current[i]), input_profile="constant-ramp-up-ramp-down-constant")

    # M1: identical low/high normalized release pulses, receptor channels separate.
    m1_trace = []
    for amp, label in ((0.25, "low"), (0.90, "high")):
        state = glr.ReceptorState()
        for ti in np.arange(0.0, 6.0 + dt / 2, dt):
            drive = amp if 1.0 <= ti < 3.0 else 0.0
            state, out = glr.step(state, drive, dt)
            m1_trace.append((ti, label, drive, out["glr1_drive"], out["glr5_drive"], out["store_ca_proxy"]))
            append(rows, "M1_GLR_component", time_s=float(ti), condition=label, glutamate_drive=drive,
                   glr1_drive=out["glr1_drive"], glr5_drive=out["glr5_drive"], store_ca_proxy=out["store_ca_proxy"],
                   scale="dimensionless_assumption", target="AIB_proxy_not_Cook")

    # M2: same RIM trace and dt; fed-like vs deprived-like assumption.
    m2_trace = []
    for deprivation, label in ((0.0, "fed_like"), (1.0, "deprived_like")):
        state = rim.State()
        for ti in np.arange(0.0, 6.0 + dt / 2, dt):
            rim_activity = 0.7 if 1.0 <= ti < 4.0 else 0.0
            state, out = rim.step(state, rim_activity, deprivation, dt)
            m2_trace.append((ti, label, rim_activity, out["tyramine_proxy"], out["tyra2_occupancy_proxy"], out["ash_gain_candidate"]))
            append(rows, "M2_RIM_ASH_component", time_s=float(ti), condition=label, rim_activity=rim_activity,
                   tyramine_proxy=out["tyramine_proxy"], tyra2_occupancy_proxy=out["tyra2_occupancy_proxy"],
                   ash_gain_candidate=out["ash_gain_candidate"], scale="dimensionless_assumption", target="ASH_proxy_not_Cook")

    # M3: a deliberately synthetic, ordered activity pattern for the observer.
    m3_trace = []
    observer_state = seq.ObserverState()
    for ti in np.arange(0.0, 8.0 + dt / 2, dt):
        activity = {"SMB": float(ti < 2 or ti >= 6),
                    "SAA": float((2 <= ti < 4.5) or (4.5 <= ti < 5)),
                    "RMD": float(2 <= ti < 6),
                    "SMD": float(4.5 <= ti < 6),
                    "RIV": float(4.5 <= ti < 6)}
        qi = 0.4 + 0.3 * (ti / 8.0)
        result = seq.observe(observer_state, qi, qi - (0.01 if ti else 0.0), activity, dt)
        m3_trace.append((ti, result["observed_phase"], result["dq_proxy_per_s"], activity))
        append(rows, "M3_sequence_observer", time_s=float(ti), condition="synthetic_ordered_activity_trace",
               q=qi, dq_proxy_per_s=result["dq_proxy_per_s"], observed_phase=result["observed_phase"],
               ordered_transition=result["ordered_transition"], sequence_index=result["sequence_index"],
               smb=activity["SMB"], saa=activity["SAA"], rmd=activity["RMD"], smd=activity["SMD"], riv=activity["RIV"],
               scale="normalized_synthetic", target="read_only_no_motor_output")

    # W-N03 exact existing saved outputs, not rerun. Include q/current, ASH and
    # one downstream interneuron/motor chain plus muscle/body quantities.
    existing = OUT / "existing_output_extract.csv"
    source_specs = [
        ("G0", ROOT / "results/W-N03/field_g0_seed8202027/timeseries.npz"),
        ("G5", ROOT / "results/W-N03/field_ash_g5_seed8202027/timeseries.npz"),
    ]
    neuron_rows = json.loads((ROOT / "fundamental/worm/vendor/modWorm/neurons.json").read_text())["neurons"]
    neuron_index = {entry["name"]: int(entry["index"]) for entry in neuron_rows}
    selected_cells = ("ASHL", "AIBL", "AVAL", "AVDL", "AVEL", "AVBL", "PVCL", "ADAL", "SMBVR")
    selected_indices = {name: neuron_index[name] for name in selected_cells}
    motor_indices = np.array([int(entry["index"]) for entry in neuron_rows if entry.get("group") == "motor"], dtype=int)
    for condition, file in source_specs:
        with np.load(file) as d:
            time = d["time_s"]
            volts, vth, gate = d["voltage_mV"], d["threshold_mV"], d["synaptic_gate"]
            inp, act, force = d["input_current_pA"], d["muscle_activity_native"], d["muscle_force_native"]
            qs = d["sensory_q"]
            sens = d["sensory_current_pA"]
            for i, ti in enumerate(time):
                append(rows, "W-N03_existing_trace", time_s=float(ti), condition=condition,
                       q=float(qs[i]), sensory_current_pA_mean=float(sens[i].mean()), ASHL_sensory_current_pA=float(sens[i,0]), ASHR_sensory_current_pA=float(sens[i,1]),
                       exogenous_input_pA=float(np.abs(inp[i]).sum()), dorsal_activity=float(act[i,:24].mean()), ventral_activity=float(act[i,24:48].mean()),
                       dorsal_force=float(force[i,:24].mean()), ventral_force=float(force[i,24:48].mean()),
                       current_axis_speed_L_s="not_recomputed_here; see transmission_diagnostic_20261203/stage_comparison.csv")
                for name, cell_i in selected_indices.items():
                    append(rows, "W-N03_existing_cell_trace", time_s=float(ti), condition=condition,
                           cell=name, V_mV=float(volts[i,cell_i]), Vth_mV=float(vth[i,cell_i]),
                           VminusVth_mV=float(volts[i,cell_i]-vth[i,cell_i]), gate=float(gate[i,cell_i]),
                           current_axis_speed_L_s="see stage metric rows; body-axis velocity is not a native field in NPZ")
                append(rows, "W-N03_existing_cell_trace", time_s=float(ti), condition=condition,
                       cell="motor_population_mean", V_mV=float(volts[i,motor_indices].mean()),
                       Vth_mV=float(vth[i,motor_indices].mean()),
                       VminusVth_mV=float((volts[i,motor_indices]-vth[i,motor_indices]).mean()),
                       gate=float(gate[i,motor_indices].mean()), motor_cell_count=int(len(motor_indices)),
                       current_axis_speed_L_s="see stage metric rows; body-axis velocity is not a native field in NPZ")

    # Reuse the earlier same-seed 60 s no-input run to inspect the opening
    # transient, but calculate and expose initial-state mismatches before any
    # causal comparison: this run is not the matched W-N03 touch control.
    no_touch_path = ROOT / "results/locomotion08_5/no_input_seed8202027/timeseries.npz"
    with np.load(no_touch_path) as no_touch, np.load(source_specs[0][1]) as touch_g0:
        for label, d in (("prior_no_touch", no_touch), ("W-N03_touch_G0", touch_g0)):
            t_saved = d["time_s"]
            x, y = d["x_body_native"], d["y_body_native"]
            head, tail = np.column_stack((x[:, 0], y[:, 0])), np.column_stack((x[:, -1], y[:, -1]))
            direction = head - tail
            direction /= np.maximum(np.linalg.norm(direction, axis=1, keepdims=True), 1e-12)
            center = d["center_of_mass_native"]
            dt_saved = float(np.median(np.diff(t_saved)))
            velocity = np.diff(center, axis=0) / dt_saved
            current_axis_speed = np.sum(velocity * direction[:-1], axis=1) / 20.4
            for lo, hi in ((0.0, 1.0), (1.0, 2.0), (0.0, 2.0)):
                mask = (t_saved[1:] >= lo) & (t_saved[1:] < hi)
                append(rows, "V1_existing_opening_summary", condition=label, start_s=lo, end_s=hi,
                       current_axis_speed_mean_L_s=float(current_axis_speed[mask].mean()),
                       backward_fraction=float((current_axis_speed[mask] < 0).mean()),
                       data_role="descriptive_only_initial_state_mismatch_not_matched_pair")
        initial_diff = {
            key: float(np.max(np.abs(no_touch[key][0] - touch_g0[key][0])))
            for key in ("voltage_mV", "phi_rad", "x_body_native", "y_body_native", "muscle_activity_native")
        }
        for variable, difference in initial_diff.items():
            append(rows, "V1_initial_state_mismatch", condition="prior_no_touch_vs_WN03_touch_G0",
                   variable=variable, max_abs_difference_at_t0=difference,
                   data_role="same_seed_not_same_full_initial_state")

    # Reuse stage-level body-axis and B07 touch comparison already computed
    # from the raw saved output files by the previous diagnostic.
    import pandas as pd
    stage_csv = ROOT / "results/W-N03/transmission_diagnostic_20261203/stage_comparison.csv"
    for record in pd.read_csv(stage_csv).to_dict(orient="records"):
        append(rows, "existing_stage_metric", source="W-N03_or_W-B07_existing_output", **record)

    data_path = DELIVER / "data.csv"
    columns = sorted({key for row in rows for key in row})
    with data_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader(); writer.writerows(rows)

    # Four-panel short animation. Existing W-N03 transmission is presented as
    # static source summary, while panels animate component probes.
    fig, axes = plt.subplots(2, 2, figsize=(10, 7))
    axq, ax1, ax2, ax3 = axes.ravel()
    axq.plot(t, q, color="#1967a3", label="q"); axq.plot(t, b, color="#f28e2b", label="adaptation b")
    axq2 = axq.twinx(); axq2.plot(t, current, color="#159947", alpha=.8, label="sensory current proxy")
    axq.set_title("V3 · concentration history"); axq.set_xlabel("time (s)"); axq.set_ylabel("q / b"); axq2.set_ylabel("pA proxy"); axq.legend(loc="upper left")
    for label in ("low", "high"):
        arr = [x for x in m1_trace if x[1] == label]
        ax1.plot([x[0] for x in arr], [x[3] for x in arr], label=f"GLR-1 {label}")
        ax1.plot([x[0] for x in arr], [x[5] for x in arr], linestyle="--", label=f"store Ca {label}")
    ax1.set_title("M1 · AIB receptor proxies"); ax1.set_xlabel("time (s)"); ax1.set_ylabel("unitless"); ax1.legend(fontsize=7)
    for label in ("fed_like", "deprived_like"):
        arr = [x for x in m2_trace if x[1] == label]
        ax2.plot([x[0] for x in arr], [x[3] for x in arr], label=f"tyramine {label}")
        ax2.plot([x[0] for x in arr], [x[5] for x in arr], linestyle="--", label=f"ASH gain {label}")
    ax2.set_title("M2 · RIM/TYRA-2 hypothesis"); ax2.set_xlabel("time (s)"); ax2.set_ylabel("unitless"); ax2.legend(fontsize=7)
    phase_colors = {"unclassified": "#999999", "forward-head-swing-associated": "#2ca02c", "reversal-associated": "#ff7f0e", "turn-associated": "#d62728"}
    for ti, phase, dq, _ in m3_trace:
        ax3.scatter(ti, dq, color=phase_colors[phase], s=9)
    ax3.set_title("M3 · observed synthetic sequence labels"); ax3.set_xlabel("time (s)"); ax3.set_ylabel("dq proxy (s⁻¹)")
    fig.suptitle("08-6 independent components (not Cook-integrated behavior)")
    fig.tight_layout(rect=(0, 0, 1, .95))
    gif_path = DELIVER / "result.gif"
    frames = 60
    marker = [ax.axvline(0, color="black", alpha=.25) for ax in (axq, ax1, ax2, ax3)]
    def update(frame):
        x = 12.0 * frame / (frames - 1)
        for line in marker: line.set_xdata([x, x])
        return marker
    anim = FuncAnimation(fig, update, frames=frames, interval=100, blit=True)
    anim.save(gif_path, writer=PillowWriter(fps=10))
    plt.close(fig)

    # Compact machine-readable provenance for the retained evidence folder.
    manifest = {
        "date": "2026-12-03", "seed": 8202027,
        "baseline": "modWorm Cook/PPC 10912b4e09c72ba3430573f0b93a48c6e86b5614",
        "w_n03": "existing G=0/G=5 outputs reused; no W-N03 rerun",
        "v1_no_touch_attempt": "blocked before solver start: Julia executable not found in execution PATH",
        "v2": "existing W-N03 transmission_diagnostic_20261203/stage_comparison.csv reused; B07 direct-touch comparison remains separate path",
        "v3": {"dt_s": dt, "profile": "constant 0.3 -> ramp 0.3..0.9 -> ramp 0.9..0.3 -> constant 0.3", "gain_pA": 5.0, "tau_s": 2.0, "alpha": 0.5, "status": "standalone frontend probe; not closed-loop behavior"},
        "m1": "synthetic normalized release low=0.25/high=0.9, 2 s pulse; component only",
        "m2": "same RIM pulse under deprivation proxy 0 vs 1; component only; all scales assumed",
        "m3": "synthetic SMB/SAA/RMD/SMD/RIV order passed through read-only observer",
        "outputs": ["deliverables/report.md", "deliverables/data.csv", "deliverables/result.gif"],
        "not_claimed": ["official example reproduction", "Cook/PPC integration of M1-M3", "odor avoidance success", "biological validation"]
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"rows": len(rows), "data": str(data_path), "gif": str(gif_path), "manifest": str(OUT / "manifest.json")}, indent=2))


if __name__ == "__main__":
    main()
