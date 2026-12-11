"""Summarize short 08-6 Cook/PPC integration probes into report/data/GIF."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
RUNS = ROOT / "results/08-6_diagnostics_20261203/integration"
OUT = ROOT / "results/08-6_integration_20261203"
NEURONS = json.loads((ROOT / "fundamental/worm/vendor/modWorm/neurons.json").read_text())["neurons"]
CELL = {n["name"]: int(n["index"]) for n in NEURONS}


def load(name: str):
    path = RUNS / name
    return json.loads((path / "run_manifest.json").read_text()), np.load(path / "timeseries.npz")


def metric_row(rows, comparison, condition, metric, value, unit="", cell="", notes="", evidence=""):
    rows.append({"comparison": comparison, "condition": condition, "metric": metric,
                 "cell_or_population": cell, "value": f"{float(value):.10g}", "unit": unit,
                 "notes": notes, "evidence": evidence})


def summary_pair(rows, evidence, comparison, label_off, label_on, m_off, z_off, m_on, z_on, cell_names):
    notes = (f"seed={m_on['seed']}; duration={m_on['duration_s']}s; same_init={m_off['initial_state_sha256']==m_on['initial_state_sha256']}; "
             f"same_input={m_off['effective_input_sha256']==m_on['effective_input_sha256']}")
    for cell in cell_names:
        i = CELL[cell]
        fields = [("voltage_mV", z_off["voltage_mV"][:, i], z_on["voltage_mV"][:, i], "mV"),
                  ("threshold_mV", z_off["threshold_mV"][:, i], z_on["threshold_mV"][:, i], "mV"),
                  ("voltage_minus_threshold_mV", z_off["voltage_mV"][:, i]-z_off["threshold_mV"][:, i], z_on["voltage_mV"][:, i]-z_on["threshold_mV"][:, i], "mV"),
                  ("synaptic_gate", z_off["synaptic_gate"][:, i], z_on["synaptic_gate"][:, i], "unitless")]
        for arr, a, b, unit in fields:
            metric_row(rows, comparison, label_off, f"{arr}_p2p", np.ptp(a), unit, cell, notes, evidence)
            metric_row(rows, comparison, label_on, f"{arr}_p2p", np.ptp(b), unit, cell, notes, evidence)
            metric_row(rows, comparison, "ON_minus_OFF", f"{arr}_rms_difference", np.sqrt(np.mean((b-a)**2)), unit, cell, notes, evidence)
    for arr, unit in (("muscle_activity_native", "native"), ("muscle_force_native", "native")):
        a, b = z_off[arr], z_on[arr]
        metric_row(rows, comparison, label_off, f"{arr}_mean", np.mean(a), unit, "all 48 channels", notes, evidence)
        metric_row(rows, comparison, label_on, f"{arr}_mean", np.mean(b), unit, "all 48 channels", notes, evidence)
        metric_row(rows, comparison, "ON_minus_OFF", f"{arr}_rms_difference", np.sqrt(np.mean((b-a)**2)), unit, "all 48 channels", notes, evidence)


def body_axis_velocity(z, dt=0.01, body_length=20.4):
    center = np.asarray(z["center_of_mass_native"])
    axis = np.asarray(z["current_body_axis_unit"])
    delta = np.diff(center, axis=0)
    mid = axis[:-1] + axis[1:]
    mid /= np.linalg.norm(mid, axis=1)[:, None]
    return np.einsum("ij,ij->i", delta, mid) / dt / body_length


def mean_window(z, start, stop):
    speed = body_axis_velocity(z)
    dt = float(np.median(np.diff(z["time_s"])))
    lo, hi = round(start / dt), min(len(speed), round(stop / dt))
    return float(np.mean(speed[lo:hi])) if hi > lo else float("nan")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    evidence_paths = {}
    no_m, no_z = load("v1_no_touch_live")
    touch_m, touch_z = load("v1_touch_live")
    evidence_paths["touch/no-touch"] = ["v1_no_touch_live", "v1_touch_live"]
    same_initial = no_m["initial_state_sha256"] == touch_m["initial_state_sha256"]
    for a, b in ((0, 2), (2, 4)):
        metric_row(rows, "V1 matched posterior-touch input", "no_touch", f"current_body_axis_speed_{a}_{b}s", mean_window(no_z, a, b), "body_lengths/s", notes=f"seed={no_m['seed']}; matched_init={same_initial}", evidence="v1_no_touch_live")
        metric_row(rows, "V1 matched posterior-touch input", "touch_prefix", f"current_body_axis_speed_{a}_{b}s", mean_window(touch_z, a, b), "body_lengths/s", notes=f"seed={touch_m['seed']}; matched_init={same_initial}; 4s preset prefix, derived condition", evidence="v1_touch_live")
    touch_current = touch_z["input_current_pA"]
    metric_row(rows, "V1 matched posterior-touch input", "touch_prefix", "input_current_abs_max", np.max(np.abs(touch_current)), "pA/cell", notes="same seed and initial state as no-touch; 4s preset prefix", evidence="v1_touch_live")

    off_m, off_z = load("m1_m3_off_live")
    m1_m, m1_z = load("m1_on_live")
    evidence_paths["M1 GLR adapter"] = ["m1_m3_off_live", "m1_on_live"]
    summary_pair(rows, "m1_m3_off_live;m1_on_live", "M1 ASH→AIB edge replacement", "OFF", "ON", off_m, off_z, m1_m, m1_z, ["ASHL", "AIBL", "AIBR", "AVAL", "AVBL", "VB01", "VD01"])
    for col, receptor in (("m1_glr1_receptor_state", "GLR-1"), ("m1_glr5_receptor_state", "GLR-5")):
        metric_row(rows, "M1 GLR ON/OFF", "ON", f"{receptor}_state_max", np.max(m1_z[col]), "unitless", receptor, "state is driven by ASH synaptic gate proxy", "m1_on_live")
    for label, z in (("OFF", off_z), ("ON", m1_z)):
        for a, b in ((0, 1), (1, 3), (3, 4)):
            metric_row(rows, "M1 GLR ON/OFF", label, f"current_body_axis_speed_{a}_{b}s", mean_window(z, a, b), "body_lengths/s", evidence="m1_m3_off_live" if label == "OFF" else "m1_on_live")

    m3_m, m3_z = load("m3_on_final")
    evidence_paths["M3 SAA→SMD adapter"] = ["m1_m3_off_live", "m3_on_final"]
    summary_pair(rows, "m1_m3_off_live;m3_on_final", "M3 SAA dorsal/ventral imbalance → SMD current", "OFF", "ON", off_m, off_z, m3_m, m3_z, ["SAADL", "SAAVL", "SMDDL", "SMDVL", "RIVL", "VB01", "VD01"])
    metric_row(rows, "M3 SAA→SMD adapter", "ON", "SAA_to_SMD_current_abs_max", np.max(np.abs(m3_z["m3_saa_smd_current_pA"])), "pA/cell", "SMDD/SMDV", "5 pA gain; locally signed live SAA population difference", "m3_on_final")
    for label, z in (("OFF", off_z), ("ON", m3_z)):
        for a, b in ((0, 1), (1, 3), (3, 4)):
            metric_row(rows, "M3 SAA→SMD adapter", label, f"current_body_axis_speed_{a}_{b}s", mean_window(z, a, b), "body_lengths/s", evidence="m1_m3_off_live" if label == "OFF" else "m3_on_final")

    inc_m, inc_z = load("v2_threshold_include_rerun")
    exc_m, exc_z = load("v2_threshold_exclude")
    evidence_paths["threshold replay"] = ["v2_threshold_include_rerun", "v2_threshold_exclude"]
    replay_equal = np.array_equal(inc_z["sensory_current_pA"], exc_z["sensory_current_pA"])
    metric_row(rows, "V2 saved-current replay", "pair", "same_initial_state", int(inc_m["initial_state_sha256"] == exc_m["initial_state_sha256"]), "boolean", notes="same 2s saved W-N03 sensory current; offline replay diagnostic")
    metric_row(rows, "V2 saved-current replay", "pair", "sensory_current_exactly_identical", int(replay_equal), "boolean", notes=f"max_abs_diff={np.max(np.abs(inc_z['sensory_current_pA']-exc_z['sensory_current_pA'])):.3g} pA")
    metric_row(rows, "V2 saved-current replay", "pair", "sensory_current_abs_max", np.max(np.abs(inc_z["sensory_current_pA"])), "pA/cell", notes="same saved W-N03 current trace")
    metric_row(rows, "V2 saved-current replay", "pair", "q_max", np.max(inc_z["sensory_q"]), "unitless", notes="q replay is diagnostic metadata; current is the matched neural input")
    for cell in ["ASHL", "ASHR", "AIBL", "AIBR", "AVAL", "AVBL", "VB01", "VD01"]:
        i = CELL[cell]
        for field in ("voltage_mV", "threshold_mV", "synaptic_gate"):
            metric_row(rows, "V2 saved-current replay", "include", f"{field}_p2p", np.ptp(inc_z[field][:, i]), "mV" if field != "synaptic_gate" else "unitless", cell, "same saved current fed to neural RHS; included in Vth", "v2_threshold_include_rerun")
            metric_row(rows, "V2 saved-current replay", "exclude", f"{field}_p2p", np.ptp(exc_z[field][:, i]), "mV" if field != "synaptic_gate" else "unitless", cell, "same saved current fed to neural RHS; omitted only from Vth", "v2_threshold_exclude")
            metric_row(rows, "V2 saved-current replay", "exclude_minus_include", f"{field}_rms_difference", np.sqrt(np.mean((exc_z[field][:, i]-inc_z[field][:, i])**2)), "mV" if field != "synaptic_gate" else "unitless", cell, evidence="v2_threshold_include_rerun;v2_threshold_exclude")
        inc_n = inc_z["voltage_mV"][:, i]-inc_z["threshold_mV"][:, i]
        exc_n = exc_z["voltage_mV"][:, i]-exc_z["threshold_mV"][:, i]
        metric_row(rows, "V2 saved-current replay", "exclude_minus_include", "voltage_minus_threshold_rms_difference", np.sqrt(np.mean((exc_n-inc_n)**2)), "mV", cell, evidence="v2_threshold_include_rerun;v2_threshold_exclude")

    fl_m, fl_z = load("florman_on_touch_final")
    evidence_paths["Florman 2022"] = ["v1_touch_live", "florman_on_touch_final"]
    summary_pair(rows, "v1_touch_live;florman_on_touch_final", "Florman RIM tyramine / FLP-18 derived adapters", "OFF", "ON", touch_m, touch_z, fl_m, fl_z, ["RIML", "AVAL", "AVBL", "VB01", "VD01"])
    for name, unit in (("florman_tyramine_state", "unitless"), ("florman_flp18_state", "unitless"), ("florman_avb_current_pA", "pA/cell")):
        metric_row(rows, "Florman escape cotransmission", "ON", f"{name}_max", np.max(np.abs(fl_z[name])), unit, notes="clipped normalized RIM/AVA gate-driven source-scoped proxy", evidence="florman_on_touch_final")
    for a, b in ((0, 1), (1, 3), (3, 4)):
        metric_row(rows, "Florman escape cotransmission", "OFF", f"current_body_axis_speed_{a}_{b}s", mean_window(touch_z, a, b), "body_lengths/s", evidence="v1_touch_live")
        metric_row(rows, "Florman escape cotransmission", "ON", f"current_body_axis_speed_{a}_{b}s", mean_window(fl_z, a, b), "body_lengths/s", evidence="florman_on_touch_final")

    # Ghosh projection: preserve its food-odor/high-osmolarity context and do not connect it to odor-field q.
    from module.worm.Ghosh_2016_Hunger_Dependent_Multisensory_Decisions.src.rim_ash_modulation import State as GhoshState, step as ghosh_step
    rim = np.clip(touch_z["synaptic_gate"][:, [CELL["RIML"], CELL["RIMR"]]], 0.0, 1.0).mean(axis=1)
    for deprivation in (0.0, 1.0):
        state, gains = GhoshState(), []
        for value in rim:
            state, out = ghosh_step(state, float(value), deprivation, 0.01)
            gains.append(out["ash_gain_candidate"])
        metric_row(rows, "Ghosh 2016 separate context projection", f"food_deprivation={deprivation:g}", "RIM_gate_max", np.max(rim), "unitless", "RIML/R", "Cook touch trace is only a drive input; no high-osmolarity/food-odor environment represented", "v1_touch_live")
        metric_row(rows, "Ghosh 2016 separate context projection", f"food_deprivation={deprivation:g}", "ASH_gain_candidate_max", np.max(gains), "unitless", "ASH", "component recurrence; illustrative gain/kinetics", "module/worm/Ghosh_2016_Hunger_Dependent_Multisensory_Decisions")

    # Verify Florman component recurrence against the adapter states logged by Cook/PPC.
    from module.worm.Florman_2022_Escape_Cotransmission.src.escape_cotransmission import State as FlState, step as fl_step
    fl_state = FlState()
    replay_ty, replay_pep = [0.0], [0.0]
    for k in range(len(fl_z["time_s"]) - 1):
        r = float(np.clip(fl_z["synaptic_gate"][k, [CELL["RIML"], CELL["RIMR"]]], 0.0, 1.0).mean())
        a = float(np.clip(fl_z["synaptic_gate"][k, [CELL["AVAL"], CELL["AVAR"]]], 0.0, 1.0).mean())
        fl_state, _ = fl_step(fl_state, r, a, 0.01)
        replay_ty.append(fl_state.tyramine)
        replay_pep.append(fl_state.flp18)
    metric_row(rows, "Florman escape cotransmission", "module-vs-integrated", "tyramine_state_max_abs_error", np.max(np.abs(np.asarray(replay_ty)-fl_z["florman_tyramine_state"])), "unitless", notes="same clipped RIM/AVA gate drive and discrete recurrence", evidence="florman_on_touch_final")
    metric_row(rows, "Florman escape cotransmission", "module-vs-integrated", "flp18_state_max_abs_error", np.max(np.abs(np.asarray(replay_pep)-fl_z["florman_flp18_state"])), "unitless", notes="same clipped RIM/AVA gate drive and discrete recurrence", evidence="florman_on_touch_final")

    csv_path = OUT / "data.csv"
    with csv_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["comparison", "condition", "metric", "cell_or_population", "value", "unit", "notes", "evidence"])
        writer.writeheader()
        writer.writerows(rows)

    create_gif(no_z, touch_z, off_z, m1_z, inc_z, exc_z, OUT / "result.gif")
    julia = m1_m["julia_runtime"]
    touch_vmax = float(np.max(np.abs(touch_z["voltage_mV"])))
    touch_force_max = float(np.max(np.abs(touch_z["muscle_force_native"])))
    report = f"""# 08-6 Cook/PPC integration diagnostics

## 要約

Juliaの起動経路を修正し、既存Julia 1.13.1でsolverから保存までの1秒smoke runを完了した。W-N02は最小達成を維持し再実行していない。M1・M3・Florman由来機構は短時間のON/OFF比較まで接続したが、作用係数は未校正で、生理学的妥当性や忌避完成は示していない。W-N03の環境依存回避は未確認。

**Julia:** `{julia['executable']}`, {julia['version']}; project `{julia['project']}`. The login shell had no `julia` on PATH. The launcher and Python entry now resolve `JULIA_EXECUTABLE`, then PATH, then `~/.juliaup/bin/julia`, prepend its directory before PyJulia import, and record this configuration in each run manifest. No reinstall was needed. A 1 s Cook/PPC no-input smoke completed through solver and saved timeseries/manifest.

## Matched short experiments

- **Touch/no-touch:** 4 s, seed {touch_m['seed']}, standard tolerances. Initial neural/body hash matches: `{same_initial}` (`{touch_m['initial_state_sha256']}`). The touch arm is a 4 s prefix of the gentle posterior preset, so it is explicitly a derived short-prefix condition, not a full official preset run. Forward/backward speed is projected onto the **instantaneous live head-to-tail body axis** using unsmoothed PPC coordinates. Critical limit: touch-arm maximum absolute voltage is {touch_vmax:.3f} mV and force is {touch_force_max:.3f} native units (force cap). This indicates a numerical/model-range pathology; the movement cannot establish a biologically meaningful touch effect. See `data.csv` rows under `V1 matched posterior-touch input`.
- **Threshold include/exclude:** 2 s offline replay of the same saved W-N03 ASH current in both arms. Exact current arrays identical: `{replay_equal}`. The neural RHS receives the current in both cases; only `compute_Vth` inclusion changes. This is a diagnostic model comparison, not a physiological claim. q/current source was an existing W-N03 output.
- **M1 GLR-1/GLR-5:** matched 4 s, same seed/input/init. The adapter resolves actual ASH→AIB chemical edges from the cell ledger and replaces each existing edge once. It uses ASH synaptic gate as release proxy, receptor states with distinct assumed thresholds/kinetics, and the retained Cook edge conductance with 0 mV reversal. Initial attempts exposed sign/post-voltage mistakes against Cook's receiver-side current expression; the final `m1_on_live` rerun contains the corrected `g*(Vpost−Erev)` replacement. The GLR-1/5 states and AIB/downstream voltage, threshold, gate, muscle and speed metrics are in `data.csv`.
- **M3 local action:** matched 4 s, same sensory input/init. A live SAAD-minus-SAAV gate difference drives opposite signed external currents to the bilateral SMDD and SMDV groups at an assumed 5 pA scale. Cook/PPC RHS and threshold path are connected. Realized current max was {np.max(np.abs(m3_z['m3_saa_smd_current_pA'])):.6g} pA/cell; 1–3 s mean current-axis speed changed from {mean_window(off_z, 1, 3):.6g} to {mean_window(m3_z, 1, 3):.6g} body lengths/s. The paper does not specify this direct mapping or gain: this is a source-informed derived hypothesis. No turn/avoidance success is claimed.
- **Florman 2022:** same 4 s touch-prefix input/init with adapter OFF/ON. RIM gate drives tyramine state and an AVB hyperpolarizing-current proxy; RIM/AVA gates drive FLP-18 state and a muscle-force multiplier. The module recurrence matches the integrated states (errors in `data.csv`). The touch-prefix baseline itself reaches {touch_vmax:.3f} mV and the muscle-force cap, so this pair verifies the implemented action path, not a meaningful behavior effect. LGC-55/NPR-5 receptor dynamics, tissue-specific muscle calcium and SER-2→VD are not modeled. This mechanical-escape mechanism remains separate from W-N03 odor avoidance.
- **Ghosh 2016:** the standalone component was advanced using the recorded RIM gates, with deprivation proxy 0/1. The source context (food odor competing with high osmolarity) is not present in these Cook runs, so this is a component projection only; it is not integrated into W-N03 or treated as equivalent to Florman's escape mechanism.

## Scope and remaining limits

All runs used one seed and short standard-tolerance windows. M1/M3/Florman parameters are uncalibrated hypotheses. W-N02 remains at its existing minimum-achieved status and was not rerun. The existing W-N03 dynamic-field connection remains in place; these short integrations do not demonstrate environment-dependent avoidance. W-N03 avoidance, biological validity, full paper reproductions, multi-seed robustness and long-duration persistence remain unverified.

## Evidence

Run-level `timeseries.npz` and `run_manifest.json` files are in `results/08-6_diagnostics_20261203/integration/`. This directory contains the three requested deliverables: this report, `data.csv`, and `result.gif`.

Primary sources: [Zou et al. 2018](https://doi.org/10.1038/s41467-018-06819-5), [Ghosh et al. 2016](https://doi.org/10.1016/j.neuron.2016.10.030), [Florman & Alkema 2022](https://doi.org/10.1371/journal.pgen.1010091), [Kramer et al. 2026](https://doi.org/10.1038/s41593-026-02257-5).
"""
    (OUT / "report.md").write_text(report)


def create_gif(no_z, touch_z, off_z, m1_z, inc_z, exc_z, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    ax_body, ax_neural, ax_thr = axes
    bodies = {}
    for z, label, color in ((no_z, "no-touch", "#777777"), (touch_z, "touch prefix", "#d24a43")):
        t = np.asarray(z["time_s"])
        com = np.asarray(z["center_of_mass_native"])
        ax_body.plot(com[:, 0], com[:, 1], color=color, alpha=.35, label=f"{label} COM")
        (bodies[label],) = ax_body.plot([], [], color=color, lw=2, label=label)
    ax_body.set_title("PPC body (instantaneous axis)")
    ax_body.set_aspect("equal", adjustable="datalim")
    ax_body.legend(fontsize=7, loc="best")
    line_neural = []
    for z, label, color in ((off_z, "M1 OFF AIBL", "#555555"), (m1_z, "M1 ON AIBL", "#377eb8")):
        (line,) = ax_neural.plot([], [], color=color, label=label)
        line_neural.append((line, z))
    ax_neural.set_xlim(0, 4)
    ax_neural.set_ylim(-10, 4)
    ax_neural.set_title("AIBL membrane potential")
    ax_neural.set_xlabel("time (s)")
    ax_neural.set_ylabel("mV")
    ax_neural.legend(fontsize=7)
    line_thr = []
    for z, label, color in ((inc_z, "Vth includes I_sens", "#984ea3"), (exc_z, "Vth excludes I_sens", "#ff7f00")):
        (line,) = ax_thr.plot([], [], color=color, label=label)
        line_thr.append((line, z))
    ax_thr.set_xlim(0, 2)
    ax_thr.set_title("ASHL replayed-current threshold test")
    ax_thr.set_xlabel("time (s)")
    ax_thr.set_ylabel("Vth (mV)")
    ax_thr.legend(fontsize=7)
    title = fig.suptitle("0.00 s")

    def update(frame):
        sec = frame / 10
        for label, z in (("no-touch", no_z), ("touch prefix", touch_z)):
            t = z["time_s"]
            i = min(len(t)-1, round(sec / .01))
            bodies[label].set_data(z["x_body_native"][i], z["y_body_native"][i])
        for line, z in line_neural:
            n = min(frame + 1, len(z["time_s"]))
            line.set_data(z["time_s"][:n], z["voltage_mV"][:n, CELL["AIBL"]])
        for line, z in line_thr:
            n = min(round(sec / .01)+1, len(z["time_s"]))
            line.set_data(z["time_s"][:n], z["threshold_mV"][:n, CELL["ASHL"]])
        title.set_text(f"08-6 matched Cook/PPC probes — {sec:.1f} s")
        return [*bodies.values(), *(x[0] for x in line_neural), *(x[0] for x in line_thr), title]

    anim = FuncAnimation(fig, update, frames=41, interval=100, blit=False)
    anim.save(path, writer=PillowWriter(fps=10))
    plt.close(fig)


if __name__ == "__main__":
    main()
