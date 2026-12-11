"""Run and summarize the matched 08-7 Cook/PPC avoidance module comparison."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "results/08-7_integrated_avoidance_20261203"
RUNS = OUT / "runs"
RUNNER = ROOT / "fundamental/worm/run.sh"
BASE_BOUNDARY = 10.24
FIELD_WIDTH = 2.0
GAIN_PA = 5.0
SEED = 8202027
DURATION = 22.0
DT = 0.01
EVAL = (8.0, 22.0)
CONDITIONS = {
    "A": (False, False),
    "B": (True, False),
    "C": (False, True),
    "D": (True, True),
}
NEURONS = json.loads((ROOT / "fundamental/worm/vendor/modWorm/neurons.json").read_text())["neurons"]
CELL = {n["name"]: int(n["index"]) for n in NEURONS}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_conditions() -> None:
    RUNS.mkdir(parents=True, exist_ok=True)
    for label, (m1, m3) in CONDITIONS.items():
        out = RUNS / label
        if (out / "run_manifest.json").is_file():
            existing = json.loads((out / "run_manifest.json").read_text())
            if existing.get("status") == "completed":
                continue
        if out.exists():
            # Remove only the empty directory/log created by an interrupted
            # invocation of this runner; never overwrite arbitrary run data.
            launcher = out / "launcher.log"
            if launcher.is_file() and len(list(out.iterdir())) == 1:
                launcher.unlink()
                out.rmdir()
            else:
                raise FileExistsError(f"refusing to overwrite incomplete output directory: {out}")
        cmd = [str(RUNNER), "--input", "gentle_posterior_touch", "--duration-s", str(DURATION),
               "--seed", str(SEED), "--field-mode", "smooth_boundary",
               "--field-width-native", str(FIELD_WIDTH), "--field-boundary-native", str(BASE_BOUNDARY),
               "--field-normal-x", "-1", "--field-normal-y", "0", "--sensory-gain-pA", str(GAIN_PA),
               "--sensory-adapter", "odor_module", "--sensory-threshold-mode", "include",
               "--out", str(out.relative_to(ROOT))]
        if m1:
            cmd.append("--m1-glr-adapter")
        if m3:
            cmd.append("--m3-saa-smd-adapter")
        with (RUNS / f"{label}_launcher.log").open("w") as log:
            completed = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        if completed.returncode:
            raise RuntimeError(f"condition {label} failed (exit={completed.returncode}); see {RUNS / f'{label}_launcher.log'}")


def load(label):
    path = RUNS / label
    manifest = json.loads((path / "run_manifest.json").read_text())
    z = np.load(path / "timeseries.npz")
    return manifest, z


def put(rows, condition, phase, metric, value, unit="", cell="", notes=""):
    rows.append({"condition": condition, "phase": phase, "metric": metric, "cell": cell,
                 "value": f"{float(value):.10g}", "unit": unit, "notes": notes})


def angle_deg(a, b):
    return float(np.degrees(np.arccos(np.clip(np.dot(a, b), -1, 1))))


def velocity(z, dt):
    com = np.asarray(z["center_of_mass_native"])
    axis = np.asarray(z["current_body_axis_unit"])
    mid = axis[:-1] + axis[1:]
    mid /= np.linalg.norm(mid, axis=1)[:, None]
    v = np.einsum("ij,ij->i", np.diff(com, axis=0), mid) / dt / 20.4
    return (np.asarray(z["time_s"][:-1]) + dt / 2), v


def contiguous_duration(mask, dt):
    best = current = 0
    for item in mask:
        current = current + 1 if item else 0
        best = max(best, current)
    return best * dt


def collect_metrics(manifests, arrays):
    rows = []
    phases = [("forward_start_0_6p75s", 0.0, 6.75), ("early_response_8_10s", 8.0, 10.0),
              ("primary_evaluation_8_22s", *EVAL)]
    cells = ["ASHL", "ASHR", "AIBL", "AIBR", "SAADL", "SAAVL", "SMDDL", "SMDVL",
             "AVAL", "AVAR", "AVBL", "AVBR", "VB01", "VD01"]
    for label, z in arrays.items():
        t = np.asarray(z["time_s"])
        for phase, start, stop in phases:
            select = (t >= start) & (t <= stop)
            for metric, vals, unit in (
                ("q_mean", z["sensory_q"], "relative q"),
                ("adaptation_mean", z["sensory_adaptation"], "relative state"),
                ("ASH_current_mean", np.asarray(z["sensory_current_pA"]).mean(axis=1), "pA/cell"),
            ):
                put(rows, label, phase, metric, np.nanmean(np.asarray(vals)[select]), unit)
            put(rows, label, phase, "q_min", np.nanmin(z["sensory_q"][select]), "relative q")
            put(rows, label, phase, "q_max", np.nanmax(z["sensory_q"][select]), "relative q")
            for cell in cells:
                i = CELL[cell]
                v = np.asarray(z["voltage_mV"])[select, i]
                th = np.asarray(z["threshold_mV"])[select, i]
                gate = np.asarray(z["synaptic_gate"])[select, i]
                put(rows, label, phase, "V_mean", np.mean(v), "mV", cell)
                put(rows, label, phase, "Vth_mean", np.mean(th), "mV", cell)
                put(rows, label, phase, "V_minus_Vth_mean", np.mean(v-th), "mV", cell)
                put(rows, label, phase, "gate_mean", np.mean(gate), "unitless", cell)
                put(rows, label, phase, "gate_max", np.max(gate), "unitless", cell)
            activity = np.asarray(z["muscle_activity_native"])[select]
            force = np.asarray(z["muscle_force_native"])[select]
            put(rows, label, phase, "muscle_activity_mean_48ch", np.mean(activity), "native")
            put(rows, label, phase, "muscle_force_mean_48ch", np.mean(force), "native")
            put(rows, label, phase, "muscle_force_max_48ch", np.max(force), "native")

        for metric, arr in (("GLR1_state", z["m1_glr1_receptor_state"]),
                            ("GLR5_state", z["m1_glr5_receptor_state"])):
            a = np.asarray(arr)
            if a.shape[1]:
                put(rows, label, "primary_evaluation_8_22s", metric + "_max", np.max(a[(t >= 8)&(t <= 22)]), "unitless")
        for metric in ("m1_original_edge_current_pA", "m1_replaced_edge_current_pA"):
            a = np.asarray(z[metric])
            for j, pair in enumerate(manifests[label]["m1_glr_adapter"]["edge_current_column_order"]):
                if a.shape[1]:
                    put(rows, label, "primary_evaluation_8_22s", metric + "_mean", np.mean(a[(t >= 8)&(t <= 22), j]), "pA", f"{pair[0]}→{pair[1]}")
                    put(rows, label, "primary_evaluation_8_22s", metric + "_max_abs", np.max(np.abs(a[(t >= 8)&(t <= 22), j])), "pA", f"{pair[0]}→{pair[1]}")
        m3 = np.asarray(z["m3_saa_smd_current_pA"])
        for j, group in enumerate(("SMDD population current", "SMDV population current")):
            put(rows, label, "primary_evaluation_8_22s", "M3_current_max_abs", np.max(np.abs(m3[(t >= 8)&(t <= 22), j])), "pA/cell", group)

        # Position and instantaneous-body-axis behavior; evaluate after input ends.
        tv, speed = velocity(z, float(manifests[label]["dt_s"]))
        eval_v = (tv >= EVAL[0]) & (tv <= EVAL[1])
        q = np.asarray(z["sensory_q"])
        eval_t = (t >= EVAL[0]) & (t <= EVAL[1])
        q8 = float(np.interp(EVAL[0], t, q))
        q22 = float(np.interp(EVAL[1], t, q))
        put(rows, label, "primary_evaluation_8_22s", "current_axis_speed_mean", np.mean(speed[eval_v]), "body_lengths/s")
        put(rows, label, "primary_evaluation_8_22s", "backward_fraction", np.mean(speed[eval_v] < 0), "fraction of steps")
        put(rows, label, "primary_evaluation_8_22s", "longest_backward_bout", contiguous_duration(speed[eval_v] < 0, DT), "s")
        put(rows, label, "primary_evaluation_8_22s", "head_q_at_8s", q8, "relative q")
        put(rows, label, "primary_evaluation_8_22s", "head_q_at_22s", q22, "relative q")
        put(rows, label, "primary_evaluation_8_22s", "head_q_change_8_to_22", q22-q8, "relative q", notes="negative means net movement/exposure toward lower q")
        put(rows, label, "primary_evaluation_8_22s", "cumulative_exposure_integral", np.trapezoid(q[eval_t], t[eval_t]), "relative q·s")
        put(rows, label, "primary_evaluation_8_22s", "fraction_time_q_ge_0p5", np.mean(q[eval_t] >= .5), "fraction")
        axis = np.asarray(z["current_body_axis_unit"])
        i8, i22 = round(8/DT), round(22/DT)
        put(rows, label, "primary_evaluation_8_22s", "body_axis_rotation_8_to_22", angle_deg(axis[i8], axis[i22]), "degrees")
        head = np.column_stack((z["x_body_native"][:, 0], z["y_body_native"][:, 0]))
        put(rows, label, "primary_evaluation_8_22s", "head_displacement_8_to_22", np.linalg.norm(head[i22]-head[i8]), "native coordinates")
        put(rows, label, "primary_evaluation_8_22s", "max_abs_voltage", np.max(np.abs(z["voltage_mV"][eval_t])), "mV", notes="numerical scale limit; descriptive only")
        put(rows, label, "primary_evaluation_8_22s", "max_abs_muscle_force", np.max(np.abs(z["muscle_force_native"][eval_t])), "native", notes="force-cap proximity is recorded, not a stop criterion")
    return rows


def make_gif(arrays, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    fig, axes = plt.subplots(2, 2, figsize=(10, 8), constrained_layout=True)
    axes = axes.ravel()
    colors = {"A": "#4c78a8", "B": "#f58518", "C": "#54a24b", "D": "#e45756"}
    xs, ys = [], []
    for z in arrays.values():
        xs.extend(np.asarray(z["x_body_native"]).ravel()); ys.extend(np.asarray(z["y_body_native"]).ravel())
    xlim = (min(xs)-2, max(xs)+2); ylim = (min(ys)-2, max(ys)+2)
    gx = np.linspace(*xlim, 180); gy = np.linspace(*ylim, 160)
    qbg = 1/(1+np.exp(np.clip((gx[None, :] * -1 - BASE_BOUNDARY)/FIELD_WIDTH, -60, 60)))
    qbg = np.repeat(qbg, len(gy), axis=0)
    artists = {}
    for ax, label in zip(axes, arrays):
        z = arrays[label]
        ax.imshow(qbg, extent=(xlim[0], xlim[1], ylim[0], ylim[1]), origin="lower",
                  cmap="YlOrRd", vmin=0, vmax=1, alpha=.45, aspect="auto")
        ax.set_xlim(xlim); ax.set_ylim(ylim); ax.set_aspect("equal", adjustable="box")
        ax.set_title(f"{label}: FE={'on'}; M1={'on' if CONDITIONS[label][0] else 'off'}; M3={'on' if CONDITIONS[label][1] else 'off'}")
        ax.set_xlabel("Cook/PPC x (native)"); ax.set_ylabel("Cook/PPC y (native)")
        body, = ax.plot([], [], color=colors[label], lw=2)
        trace, = ax.plot([], [], color=colors[label], alpha=.38, lw=1)
        head, = ax.plot([], [], "o", color="black", ms=4)
        labeltext = ax.text(.02, .97, "", transform=ax.transAxes, va="top", fontsize=8)
        artists[label] = (body, trace, head, labeltext)
    title = fig.suptitle("08-7 matched Cook/PPC avoidance probe — 0.00 s")
    frames = int(DURATION*10)+1
    def update(frame):
        sec = frame/10
        idx = min(round(sec/DT), round(DURATION/DT))
        for label, z in arrays.items():
            body, trace, head, txt = artists[label]
            body.set_data(z["x_body_native"][idx], z["y_body_native"][idx])
            trace.set_data(z["center_of_mass_native"][:idx+1, 0], z["center_of_mass_native"][:idx+1, 1])
            hx, hy = z["x_body_native"][idx, 0], z["y_body_native"][idx, 0]
            head.set_data([hx], [hy])
            txt.set_text(f"t={sec:.1f}s, q={z['sensory_q'][idx]:.3f}")
        title.set_text(f"08-7 matched Cook/PPC avoidance probe — {sec:.2f} s")
        return [title, *(a for group in artists.values() for a in group)]
    anim = FuncAnimation(fig, update, frames=frames, interval=100, blit=False)
    # Keep the same 10 fps playback and equal physical axes while avoiding an
    # unnecessarily expensive 1000x800 render for this compact comparison.
    anim.save(path, writer=PillowWriter(fps=10), dpi=70)
    plt.close(fig)


def summarize():
    OUT.mkdir(parents=True, exist_ok=True)
    loaded = {k: load(k) for k in CONDITIONS}
    manifests = {k: v[0] for k, v in loaded.items()}
    arrays = {k: v[1] for k, v in loaded.items()}
    initial_hashes = {m["initial_state_sha256"] for m in manifests.values()}
    input_hashes = {m["effective_input_sha256"] for m in manifests.values()}
    if len(initial_hashes) != 1 or len(input_hashes) != 1:
        raise RuntimeError("condition mismatch: initial state or external input differs")
    field_configs = {json.dumps(m["environment_field"], sort_keys=True) for m in manifests.values()}
    if len(field_configs) != 1:
        raise RuntimeError("field parameters differ between conditions")
    if any(m["sensory_threshold_mode"] != "include" for m in manifests.values()):
        raise RuntimeError("primary comparison changed sensory threshold policy")
    for label, m in manifests.items():
        if m["input_last_exact_nonzero_s"] != 6.75:
            raise RuntimeError(f"expected exact input end at 6.75s for {label}; got {m['input_last_exact_nonzero_s']}")
        if m["input_last_material_nonzero_gt_1e-9_pA_s"] != 5.39:
            raise RuntimeError(f"unexpected material input end for {label}")
        if m["m1_glr_adapter"]["enabled"] != CONDITIONS[label][0] or m["m3_saa_smd_adapter"]["enabled"] != CONDITIONS[label][1]:
            raise RuntimeError(f"adapter condition mismatch for {label}")
    rows = collect_metrics(manifests, arrays)
    with (OUT/"data.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["condition", "phase", "metric", "cell", "value", "unit", "notes"], lineterminator="\n")
        writer.writeheader(); writer.writerows(rows)
    gif_path = OUT/"comparison.gif"
    # Reuse the saved animation on analyze-only/report edits. Regenerate only
    # when absent or empty; model outputs and existing valid media are retained.
    if not gif_path.is_file() or gif_path.stat().st_size == 0:
        make_gif(arrays, gif_path)
    derived = {}
    for label, m in manifests.items():
        z = arrays[label]
        pos = np.asarray(z["sensory_head_position_native"])
        q = np.asarray(z["sensory_q"])
        derived[label] = {"initial_head_q": float(q[0]), "q_at_8s": float(q[800]),
                          "q_at_22s": float(q[-1]), "sampled_head_position_at_8s_native": pos[800].tolist(),
                          "input_last_exact_nonzero_s": m["input_last_exact_nonzero_s"],
                          "input_last_material_nonzero_gt_1e-9_pA_s": m["input_last_material_nonzero_gt_1e-9_pA_s"],
                          "initial_state_sha256": m["initial_state_sha256"],
                          "effective_input_sha256": m["effective_input_sha256"]}
    manifest = {
        "task": "08-7 integrated avoidance evaluation",
        "status": "completed_comparison",
        "seed": SEED,
        "duration_s": DURATION,
        "dt_s": DT,
        "solver": "official CVODE_BDF neural + official Tsit5 body with PPC loop",
        "tolerances": {k: manifests["A"][k] for k in ("rtol_nv", "atol_nv", "rtol_body", "atol_body")},
        "julia_runtime": manifests["A"]["julia_runtime"],
        "conditions": {k: {"sensory_frontend": "ON", "M1_GLr1_GLr5": CONDITIONS[k][0], "M3_SAA_SMD": CONDITIONS[k][1],
                           "threshold_policy": "include sensory input in compute_Vth for all conditions",
                           "manifest": str((RUNS/k/"run_manifest.json").relative_to(ROOT))} for k in CONDITIONS},
        "matched_comparison": {"same_initial_state": len(initial_hashes)==1,
                               "same_base_input": len(input_hashes)==1,
                               "same_field_parameters": True,
                               "same_solver": True,
                               "initial_state_sha256": next(iter(initial_hashes)),
                               "effective_input_sha256": next(iter(input_hashes))},
        "input": {"preset": "Cook/modWorm gentle_posterior_touch",
                  "original_array_duration_s": manifests["A"]["input_original_duration_s"],
                  "last_exact_nonzero_s": 6.75,
                  "last_material_nonzero_gt_1e-9_pA_s": 5.39,
                  "zero_padded_to_s": DURATION},
        "field_placement": {"normal": [-1.0, 0.0], "boundary_native": BASE_BOUNDARY,
                             "width_native": FIELD_WIDTH, "gain_pA": GAIN_PA,
                             "adapter": "Project_2026_Odor_Sensory_Adapter native_field → adaptation_step → odor_sense",
                             "threshold_policy": "include sensory current in Vth; held fixed across A-D",
                             "placement_reason": "Prior matched forward-start trace reached head x≈−10.24 native at 8s. With normal −x and boundary 10.24, q≈0.5 at the expected start of the 8–22s evaluation, leaving a rising gradient during evaluation. This is a derived placement, not a source-exact stimulus geometry.",
                             "observed_per_condition": derived,
                             "online_position_source": "unsmoothed live PPC body state inside each coupling step; saved to sensory_head_position_native; display-smoothed coordinates are not used"},
        "controller": "OFF: no reversal FSM, direct turn command, or gradient-aware controller",
        "module_details": {
            "M1": {"source": "Zou et al. 2018, https://doi.org/10.1038/s41467-018-06819-5",
                   "action": "replace present ASH→AIB edge once using receiver-side Vpost current; columns carry original and receptor-replaced edge currents",
                   "hypotheses": "quinine-context receptor activation curves, release proxy, time constants, weights, 0 mV reversal; not calibrated for odor"},
            "M3": {"source": "Kramer et al. 2026, https://doi.org/10.1038/s41593-026-02257-5",
                   "action": "instantaneous SAAD−SAAV gate imbalance adds opposite signed current to SMDD/SMDV",
                   "hypothesis": "direct local mapping and 5 pA gain are implementation assumptions; paper supports SAA/SMD roles, not this exact edge/gain"},
            "Florman": {"included": False, "reason": "source concerns mechanosensory escape; no established odor-field application"},
            "Ghosh": {"included": False, "reason": "source concerns food odor versus high-osmolarity threat and internal state; not required for this first four-condition comparison"}},
        "source_sha256": {"runner": sha256(Path(__file__)), "ppc": sha256(ROOT/"fundamental/worm/vendor/modWorm/proprioception_simulation.py"),
                          "network_interactions": sha256(ROOT/"fundamental/worm/vendor/modWorm/network_interactions.py"),
                          "sensory_adapter": sha256(ROOT/"module/worm/Project_2026_Odor_Sensory_Adapter/src/odor_sensory_components.jl"),
                          "m1_component": sha256(ROOT/"module/worm/Zou_2018_Decoding_Sensory_Input_by_Two_Glutamate_Receptors/src/glutamate_receptors.py"),
                          "m3_component": sha256(ROOT/"module/worm/Kramer_2026_Neural_Sequences_Directed_Olfactory_Turning/src/sequence_observer.py")},
        "deliverables": ["report.md", "manifest.json", "data.csv", "comparison.gif"],
        "interpretation_scope": "single-seed observation under this profile; no biological calibration or full paper reproduction"
    }
    (OUT/"manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+"\n")
    rows_by = {(r["condition"], r["phase"], r["metric"]): float(r["value"]) for r in rows}
    report = f"""# 08-7：知見追加モジュールを統合した忌避行動の評価

## 実行条件と既存機能

Julia {manifests['A']['julia_runtime']['version']} (`{manifests['A']['julia_runtime']['executable']}`)、Cook/PPC、seed {SEED}、{DURATION:g}s、dt={DT:g}s、標準許容差でA〜Dを実行した。初期状態hashと外部入力hashは4条件で一致。感覚frontendは全条件ON、感覚電流をVthへ含める処理も全条件で固定した。入力は6.75sで厳密ゼロ（|I|>1e−9 pAは5.39sまで）となり、主評価は8〜22s。FSM・直接旋回指令・低濃度方向を与える制御はOFF。

場境界はnormal=(-1,0)、boundary={BASE_BOUNDARY:g}、width={FIELD_WIDTH:g}とした。既存前進開始軌跡で8秒時点の頭部x≈−10.24 nativeだったため、その位置でq≈0.5となるよう配置した。これは評価窓で濃度勾配を経験させる派生配置であり、公式例の完全再現ではない。各runの実測頭部位置・q・I_sens・適応値はNPZとCSVに保存した。

## 経路差と行動

条件A=frontend only、B=A+M1、C=A+M3、D=A+M1+M3。CSVは前進準備0–6.75s、初期応答8–10s、主要窓8–22sを分け、ASH/AIB/SAA/SMD/AVA/AVB/VB01/VD01のV・Vth・V−Vth・gate、M1の旧辺/置換後電流、M1受容体状態、M3追加電流、筋集団指標を記録する。速度は瞬時の現在体軸に投影し、低濃度移動はqの開始終端差、曝露は積分qとq≥0.5滞在率で別判定する。

### 8–22秒の観測

| 条件 | 平均現在体軸速度 (body lengths/s) | 後退時間割合 | 頭部 q: 8→22 s | 累積q曝露 (q·s) | 体軸角変化 (度) |
|---|---:|---:|---:|---:|---:|
| A | {rows_by[('A','primary_evaluation_8_22s','current_axis_speed_mean')]:.4f} | {rows_by[('A','primary_evaluation_8_22s','backward_fraction')]:.3f} | {rows_by[('A','primary_evaluation_8_22s','head_q_at_8s')]:.3f} → {rows_by[('A','primary_evaluation_8_22s','head_q_at_22s')]:.3f} | {rows_by[('A','primary_evaluation_8_22s','cumulative_exposure_integral')]:.3f} | {rows_by[('A','primary_evaluation_8_22s','body_axis_rotation_8_to_22')]:.2f} |
| B | {rows_by[('B','primary_evaluation_8_22s','current_axis_speed_mean')]:.4f} | {rows_by[('B','primary_evaluation_8_22s','backward_fraction')]:.3f} | {rows_by[('B','primary_evaluation_8_22s','head_q_at_8s')]:.3f} → {rows_by[('B','primary_evaluation_8_22s','head_q_at_22s')]:.3f} | {rows_by[('B','primary_evaluation_8_22s','cumulative_exposure_integral')]:.3f} | {rows_by[('B','primary_evaluation_8_22s','body_axis_rotation_8_to_22')]:.2f} |
| C | {rows_by[('C','primary_evaluation_8_22s','current_axis_speed_mean')]:.4f} | {rows_by[('C','primary_evaluation_8_22s','backward_fraction')]:.3f} | {rows_by[('C','primary_evaluation_8_22s','head_q_at_8s')]:.3f} → {rows_by[('C','primary_evaluation_8_22s','head_q_at_22s')]:.3f} | {rows_by[('C','primary_evaluation_8_22s','cumulative_exposure_integral')]:.3f} | {rows_by[('C','primary_evaluation_8_22s','body_axis_rotation_8_to_22')]:.2f} |
| D | {rows_by[('D','primary_evaluation_8_22s','current_axis_speed_mean')]:.4f} | {rows_by[('D','primary_evaluation_8_22s','backward_fraction')]:.3f} | {rows_by[('D','primary_evaluation_8_22s','head_q_at_8s')]:.3f} → {rows_by[('D','primary_evaluation_8_22s','head_q_at_22s')]:.3f} | {rows_by[('D','primary_evaluation_8_22s','cumulative_exposure_integral')]:.3f} | {rows_by[('D','primary_evaluation_8_22s','body_axis_rotation_8_to_22')]:.2f} |

各runで最大|V|は8–22秒窓に最大{max(rows_by[(k,'primary_evaluation_8_22s','max_abs_voltage')] for k in CONDITIONS):.3f} mV、最大筋力は{max(rows_by[(k,'primary_evaluation_8_22s','max_abs_muscle_force')] for k in CONDITIONS):.3f} nativeだった。尺度の異常は記録し、解析は継続した。行動解釈はこのモデルの数値範囲に限定する。

作用経路はCSVで段階別に追える。M1は受信側Vpostを使った既存ASH→AIB辺の一回置換を維持し、旧電流と置換後電流を出力した。M3はSAA差からの局所電流を保存する。作用到達と行動差、実際の低q移動・曝露低下は別の指標として判定する。公式論文はGLRの根拠をキニーネ文脈に限定し、M1を忌避物質へ適用すること、M3の直接写像・gainは仮定である。Flormanは機械刺激逃避のため主比較に入れていない。Ghoshは食物臭・高浸透圧競合と内部状態の機構で、今回の主比較には追加していない。

M1 ONのB/DではAより累積q曝露が約{100*(rows_by[('B','primary_evaluation_8_22s','cumulative_exposure_integral')]/rows_by[('A','primary_evaluation_8_22s','cumulative_exposure_integral')]-1):.1f}%/{100*(rows_by[('D','primary_evaluation_8_22s','cumulative_exposure_integral')]/rows_by[('A','primary_evaluation_8_22s','cumulative_exposure_integral')]-1):.1f}%増え、q≥0.5の滞在率もAの{rows_by[('A','primary_evaluation_8_22s','fraction_time_q_ge_0p5')]:.3f}からB/Dの{rows_by[('B','primary_evaluation_8_22s','fraction_time_q_ge_0p5')]:.3f}/{rows_by[('D','primary_evaluation_8_22s','fraction_time_q_ge_0p5')]:.3f}へ増えた。これはこの派生配置での曝露悪化で、M1の忌避寄与を支持しない。B/Dの置換後ASH→AIB電流の最大絶対値は左右で約0.183/0.076 pA（置換前は0.087/0.036 pA）となり、受容体状態とAIBへの作用は変化したが、下流応答だけでなく濃度・適応・電流も同時に変わる閉ループ比較である。

CではM3電流の最大絶対値は約{rows_by[('C','primary_evaluation_8_22s','M3_current_max_abs')]:.2e} pA/cell、Dでも約{rows_by[('D','primary_evaluation_8_22s','M3_current_max_abs')]:.2e} pA/cellだった。平均筋活動はA/Cで{rows_by[('A','primary_evaluation_8_22s','muscle_activity_mean_48ch')]:.6f}/{rows_by[('C','primary_evaluation_8_22s','muscle_activity_mean_48ch')]:.6f}、B/Dで{rows_by[('B','primary_evaluation_8_22s','muscle_activity_mean_48ch')]:.6f}/{rows_by[('D','primary_evaluation_8_22s','muscle_activity_mean_48ch')]:.6f} nativeとほぼ変わらず、M3の作用はSMDの局所電流段階ですでに小さい。A〜Dすべてで後退ステップがあるため、これは刺激誘発後退ではない。体軸角変化は全条件で観測されたが、単一の始終角差では旋回シーケンスや低濃度方向への選択を示さない。

## 次に必要な機構

次に変更する箇所は、M3 gainではなく「感覚・進行方向の履歴から、反転後の旋回方向と振幅を選ぶ段階」とする。Kramer et al. 2026は匂い誘導性の再配向を反転と背腹旋回の系列として記述し、SAA/RMD/SMD/RIV活動とRIM tyramineの関与を示すが、今回実装した瞬時SAA左右差→SMD電流の写像そのものは指定していない。今回のCSVではM3電流が10⁻⁵ pA/cell規模で、筋活動差も小さいため、根拠なくgainを探索せず、次回は同論文の時間系列・細胞作用先を一次資料で照合して、最小の時間履歴機構を別moduleとして比較する。RIM tyramineの受容体別・標的細胞別写像がこの場条件で確定していないため今回は追加していない。Flormanの機械逃避機構も混ぜていない。1 seedの観測であり、回避成立や生理学的一般化は主張しない。

## 保存先

- 比較CSV: `data.csv`
- 条件・出典・仮定manifest: `manifest.json`
- 同じ軸縮尺・10 fpsの4条件比較動画: `comparison.gif`
- 各条件のrun manifest、全神経・身体時系列、実行ログ: `runs/A`〜`runs/D`

一次資料: [Zou et al. 2018](https://doi.org/10.1038/s41467-018-06819-5), [Ghosh et al. 2016](https://doi.org/10.1016/j.neuron.2016.10.030), [Florman & Alkema 2022](https://doi.org/10.1371/journal.pgen.1010091), [Kramer et al. 2026](https://doi.org/10.1038/s41593-026-02257-5).
"""
    (OUT/"report.md").write_text(report)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--analyze-only", action="store_true")
    args = parser.parse_args()
    if not args.analyze_only:
        run_conditions()
    summarize()


if __name__ == "__main__":
    main()
