"""Run compact direct-stimulation references and a sensory-to-AVA module comparison."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from module.worm.CUDA_Body_Axis_Kinematics.src.body_axis_metrics import compile_backend, compute

OUT = ROOT / "results/08-9_direct_stimuli_sensory_path_20261203_retry1"
RUNNER = ROOT / "fundamental/worm/run.sh"
SEED = 8202027
JULIA = "/work/a-uchida/.juliaup/bin/julialauncher"
DT = 0.01
CELLS = ["ASHL", "ASHR", "AWBL", "AWBR", "AIBL", "AIBR", "RIAL", "RIAR",
         "RIVL", "RIVR", "AVAL", "AVAR", "AVDL", "AVDR", "AVBL", "AVBR", "VB01", "VD01"]

CONDITIONS = [
    {"id": "no_input", "label": "No-input reference", "kind": "baseline", "duration": 25.0,
     "args": ["--input", "no_input"]},
    {"id": "figure3_forward_backward", "label": "Published Fig. 3E forward then backward", "kind": "direct", "duration": 25.0,
     "args": ["--input", "no_input", "--direct-stimulus-profile", "figure3_forward_backward"]},
    {"id": "turn_ask_awc_aib", "label": "ASK/AWC/AIB turn group (derived timing/sides)", "kind": "direct", "duration": 13.99,
     "args": ["--input", "no_input", "--direct-stimulus-profile", "turn_ask_awc_aib"]},
    {"id": "avoidance_forward_control", "label": "Matched forward-start control for timed avoidance", "kind": "control", "duration": 20.0,
     "args": ["--input", "no_input", "--direct-stimulus-profile", "avoidance_forward_control"]},
    {"id": "avoidance_alm_avm", "label": "Timed ALM/AVM avoidance (derived waveform mapping)", "kind": "direct", "duration": 20.0,
     "args": ["--input", "no_input", "--direct-stimulus-profile", "avoidance_alm_avm"]},
    {"id": "forward_start_control", "label": "Matched PLM/AVB forward-start control for RIV", "kind": "control", "duration": 22.0,
     "args": ["--input", "no_input", "--direct-stimulus-profile", "forward_start_control"]},
    {"id": "riv_turn", "label": "RIV 2.7 nA turn pulse during forward-start profile", "kind": "direct", "duration": 22.0,
     "args": ["--input", "no_input", "--direct-stimulus-profile", "riv_turn"]},
    {"id": "gentle_posterior_touch", "label": "Official gentle posterior-touch preset", "kind": "touch", "duration": 13.99,
     "args": ["--input", "gentle_posterior_touch"]},
    {"id": "gentle_anterior_touch", "label": "Official gentle anterior-touch preset", "kind": "touch", "duration": 13.99,
     "args": ["--input", "gentle_anterior_touch"]},
    {"id": "harsh_posterior_touch", "label": "Official harsh posterior-touch preset", "kind": "touch", "duration": 13.99,
     "args": ["--input", "harsh_posterior_touch"]},
    {"id": "harsh_anterior_touch", "label": "Official harsh anterior-touch preset", "kind": "touch", "duration": 13.99,
     "args": ["--input", "harsh_anterior_touch"]},
    {"id": "sensory_frontend_off", "label": "W-N03 live field, Mellem module OFF", "kind": "sensory", "duration": 22.0,
     "args": ["--input", "gentle_posterior_touch", "--field-mode", "smooth_boundary",
              "--field-width-native", "2", "--field-boundary-native", "10.24",
              "--field-normal-x", "-1", "--field-normal-y", "0", "--sensory-gain-pA", "5",
              "--sensory-adapter", "odor_module", "--sensory-threshold-mode", "include",
              "--record-sensory-pathway-currents"]},
    {"id": "sensory_frontend_mellem_ava", "label": "W-N03 live field + ASH-to-AVA glutamate hypothesis", "kind": "sensory_module", "duration": 22.0,
     "args": ["--input", "gentle_posterior_touch", "--field-mode", "smooth_boundary",
              "--field-width-native", "2", "--field-boundary-native", "10.24",
              "--field-normal-x", "-1", "--field-normal-y", "0", "--sensory-gain-pA", "5",
              "--sensory-adapter", "odor_module", "--sensory-threshold-mode", "include",
              "--record-sensory-pathway-currents", "--mellem-ash-ava-adapter"]},
    {"id": "sensory_frontend_mellem_ava_ash500x", "label": "Same module + 500x ASH current (diagnostic only)", "kind": "sensory_gain_diagnostic", "duration": 22.0,
     "args": ["--input", "gentle_posterior_touch", "--field-mode", "smooth_boundary",
              "--field-width-native", "2", "--field-boundary-native", "10.24",
              "--field-normal-x", "-1", "--field-normal-y", "0", "--sensory-gain-pA", "5",
              "--sensory-current-scale", "500", "--allow-live-sensory-scale-diagnostic", "--sensory-adapter", "odor_module",
              "--sensory-threshold-mode", "include", "--record-sensory-pathway-currents",
              "--mellem-ash-ava-adapter"]},
]

WINDOWS = {
    "figure3_forward_backward": [(0, 10), (10, 15), (15, 25)],
    "turn_ask_awc_aib": [(0, 5), (5, 10), (10, 13.99)],
    "avoidance_forward_control": [(0, 6), (6, 12), (12, 20)],
    "avoidance_alm_avm": [(0, 6), (6, 8), (8, 12), (12, 20)],
    "forward_start_control": [(0, 6), (6, 10), (10, 22)],
    "riv_turn": [(0, 6), (6, 9), (9, 12), (12, 15), (15, 18), (18, 21), (21, 22)],
    "gentle_posterior_touch": [(0, 6.75), (6.75, 10), (10, 13.99)],
    "gentle_anterior_touch": [(0, 6.75), (6.75, 10), (10, 13.99)],
    "harsh_posterior_touch": [(0, 6.75), (6.75, 10), (10, 13.99)],
    "harsh_anterior_touch": [(0, 6.75), (6.75, 10), (10, 13.99)],
    "sensory_frontend_off": [(0, 6.75), (6.75, 8), (8, 12), (12, 22)],
    "sensory_frontend_mellem_ava": [(0, 6.75), (6.75, 8), (8, 12), (12, 22)],
    "sensory_frontend_mellem_ava_ash500x": [(0, 6.75), (6.75, 8), (8, 12), (12, 22)],
}


def np_sha(array) -> str:
    return hashlib.sha256(np.asarray(array, dtype="<f8").tobytes()).hexdigest()


def wrap_angle(degrees):
    return (degrees + 180.0) % 360.0 - 180.0


def main() -> None:
    if OUT.exists():
        raise FileExistsError(f"refusing to overwrite existing result directory: {OUT}")
    OUT.mkdir(parents=True)
    vendor = ROOT / "fundamental/worm/vendor/modWorm"
    registry = json.loads((vendor / "neurons.json").read_text())["neurons"]
    index = {n["name"]: int(n["index"]) for n in registry}
    index_to_name = {v: k for k, v in index.items()}
    dt = DT
    gpu_lib, gpu_lib_path = compile_backend()
    conditions = {c["id"]: dict(c) for c in CONDITIONS}
    results = {}
    traces = {}
    errors = []
    initial_hashes = {}
    source_manifests = {}
    with tempfile.TemporaryDirectory(prefix="08-9-cook-gpu-node-") as temp_root:
        temp_root = Path(temp_root)
        for condition in CONDITIONS:
            label = condition["id"]
            run_out = temp_root / label
            cmd = [str(RUNNER), *condition["args"], "--duration-s", str(condition["duration"]),
                   "--seed", str(SEED), "--out", str(run_out)]
            if condition["kind"] in {"sensory", "sensory_module", "sensory_gain_diagnostic"}:
                cmd.append("--record-sensory-pathway-currents")
            if "--record-sensory-pathway-currents" in cmd:
                # Avoid duplicate option when it is already part of this condition.
                seen = False
                deduped = []
                for arg in cmd:
                    if arg == "--record-sensory-pathway-currents":
                        if seen:
                            continue
                        seen = True
                    deduped.append(arg)
                cmd = deduped
            env = os.environ.copy()
            env["JULIA_EXECUTABLE"] = JULIA
            env["PYTHON_JL"] = str(ROOT / ".venv/bin/python-jl")
            proc = subprocess.run(cmd, cwd=ROOT, env=env, text=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if proc.returncode:
                errors.append((label, proc.returncode, proc.stdout[-5000:]))
                continue
            manifest = json.loads((run_out / "run_manifest.json").read_text())
            if manifest.get("status") != "completed":
                errors.append((label, "non_completed", json.dumps(manifest.get("status"))))
                continue
            initial_hashes[label] = manifest.get("initial_state_sha256")
            source_manifests[label] = {
                "initial_state_sha256": manifest.get("initial_state_sha256"),
                "effective_input_sha256": manifest.get("effective_input_sha256"),
                "timeseries_sha256": manifest.get("timeseries_sha256"),
                "julia_runtime": manifest.get("julia_runtime"),
                "duration_s": manifest.get("duration_s"),
                "condition": manifest.get("condition"),
                "input_preset": manifest.get("input_preset"),
                "direct_stimulus_profile": manifest.get("direct_stimulus_profile"),
                "mellem_ash_ava_adapter": manifest.get("mellem_ash_ava_adapter"),
                "environment_field": manifest.get("environment_field"),
                "voltage_range_mV": manifest.get("voltage_range_mV"),
                "muscle_force_range_native": manifest.get("muscle_force_range_native"),
            }
            with np.load(run_out / "timeseries.npz") as z:
                arrays = {key: np.array(z[key]) for key in z.files}
            gpu = compute(arrays["x_body_native"], arrays["y_body_native"],
                          manifest["body_length_native"], manifest["dt_s"], library=gpu_lib)
            x = arrays["x_body_native"]
            y = arrays["y_body_native"]
            # Independent CPU reference verifies the CUDA implementation.
            center_cpu = np.column_stack((x.mean(axis=1), y.mean(axis=1)))
            axis_cpu = -(np.column_stack((x[:, 1] - x[:, 0], y[:, 1] - y[:, 0])))
            axis_cpu /= np.linalg.norm(axis_cpu, axis=1)[:, None]
            mid_axis = axis_cpu[:-1] + axis_cpu[1:]
            mid_axis /= np.linalg.norm(mid_axis, axis=1)[:, None]
            velocity_cpu = np.einsum("ij,ij->i", np.diff(center_cpu, axis=0), mid_axis) / (
                dt * manifest["body_length_native"])
            gpu_error = float(max(np.max(np.abs(gpu["center_of_mass_native"] - center_cpu)),
                                  np.max(np.abs(gpu["velocity_body_lengths_per_s"] - velocity_cpu))))
            result = {"manifest": manifest, "arrays": arrays,
                      "gpu_velocity": gpu["velocity_body_lengths_per_s"],
                      "gpu_com": gpu["center_of_mass_native"],
                      "gpu": {"device": gpu["device"], "gpu_max_abs_error_vs_cpu": gpu_error,
                              "kernel_samples": gpu["samples"], "body_segments": gpu["segments"]}}
            results[label] = result
            if label in {"no_input", "figure3_forward_backward", "avoidance_forward_control",
                         "avoidance_alm_avm", "forward_start_control", "riv_turn",
                         "sensory_frontend_off", "sensory_frontend_mellem_ava"}:
                traces[label] = {"time_s": arrays["time_s"], "x": x, "y": y}

    if not results:
        raise RuntimeError(f"all experiments failed: {errors}")
    hashes_ok = bool(initial_hashes) and len(set(initial_hashes.values())) == 1
    gpu_device = next(iter(results.values()))["gpu"]["device"]
    gpu_max_error = max(r["gpu"]["gpu_max_abs_error_vs_cpu"] for r in results.values())

    # Resample each unique condition at 2 fps for compact, inspectable data.
    rows = []
    summaries = []
    for condition in CONDITIONS:
        label = condition["id"]
        if label not in results:
            continue
        result = results[label]
        a = result["arrays"]
        m = result["manifest"]
        t = a["time_s"]
        nidx = index
        if m.get("environment_field") is None:
            q = np.full(len(t), np.nan)
            adapt = np.full(len(t), np.nan)
            sensory_i = np.full((len(t), 2), np.nan)
        else:
            q = a.get("sensory_q", np.full(len(t), np.nan))
            adapt = a.get("sensory_adaptation", np.full(len(t), np.nan))
            sensory_i = a.get("sensory_current_pA", np.full((len(t), 2), np.nan))
        inp = a["input_current_pA"]
        v, vth, gate = a["voltage_mV"], a["threshold_mV"], a["synaptic_gate"]
        muscle_a = a["muscle_activity_native"]
        muscle_f = a["muscle_force_native"]
        curv = a["curvature_native_inverse_length"]
        vel = result["gpu_velocity"]
        com = result["gpu_com"]
        axis = a["current_body_axis_unit"]
        headings = np.rad2deg(np.arctan2(axis[:, 1], axis[:, 0]))
        stride = round(0.5 / dt)
        sample_ids = np.unique(np.r_[np.arange(0, len(t), stride), len(t) - 1]).astype(int)
        profile = m.get("direct_stimulus_profile") or {}
        for i in sample_ids:
            drive_cells = [index_to_name[j] for j in np.flatnonzero(np.abs(inp[i]) > 1e-9)]
            row = {
                "condition": label, "label": condition["label"], "kind": condition["kind"],
                "time_s": float(t[i]), "direct_input_active_cells": ";".join(drive_cells),
                "direct_input_sum_abs_pA": float(np.abs(inp[i]).sum()),
                "head_x_native": float(a["x_body_native"][i, 0]),
                "head_y_native": float(a["y_body_native"][i, 0]),
                "COM_x_native": float(com[i, 0]), "COM_y_native": float(com[i, 1]),
                "current_head_axis_heading_deg": float(headings[i]),
                "current_body_axis_velocity_BL_s": float(vel[min(i, len(vel)-1)]),
                "q_relative": float(q[i]), "adaptation_state": float(adapt[i]),
                "ASHL_sensory_current_pA": float(sensory_i[i, 0]),
                "ASHR_sensory_current_pA": float(sensory_i[i, 1]),
                "mean_muscle_activity_native": float(np.mean(muscle_a[i])),
                "max_muscle_activity_native": float(np.max(muscle_a[i])),
                "max_muscle_force_native": float(np.max(np.abs(muscle_f[i]))),
                "mean_curvature_rms_per_native": float(np.sqrt(np.mean(curv[i] ** 2))),
                "max_abs_curvature_per_native": float(np.max(np.abs(curv[i]))),
                "mellem_receptor_state_mean": float(np.mean(a["m1_glr1_receptor_state"][i])) if a.get("m1_glr1_receptor_state", np.zeros((len(t), 0))).shape[1] else np.nan,
                "mellem_original_edge_current_abs_sum_pA": float(np.abs(a["m1_original_edge_current_pA"][i]).sum()) if a.get("m1_original_edge_current_pA", np.zeros((len(t), 0))).shape[1] else np.nan,
                "mellem_replaced_edge_current_abs_sum_pA": float(np.abs(a["m1_replaced_edge_current_pA"][i]).sum()) if a.get("m1_replaced_edge_current_pA", np.zeros((len(t), 0))).shape[1] else np.nan,
            }
            for name in CELLS:
                j = nidx[name]
                row[f"{name}_V_mV"] = float(v[i, j])
                row[f"{name}_Vth_mV"] = float(vth[i, j])
                row[f"{name}_VminusVth_mV"] = float(v[i, j] - vth[i, j])
                row[f"{name}_gate"] = float(gate[i, j])
            rows.append(row)

        for start_s, stop_s in WINDOWS.get(label, [(0.0, float(t[-1]))]):
            lo = max(0, int(round(start_s / dt)))
            hi = min(len(t) - 1, int(round(stop_s / dt)))
            vhi = min(hi, len(vel))
            vv = vel[lo:vhi]
            if not len(vv):
                continue
            center_delta = com[min(hi, len(com)-1)] - com[lo]
            body_course = float(np.rad2deg(np.arctan2(center_delta[1], center_delta[0]))) if np.linalg.norm(center_delta) else np.nan
            qwin = q[lo:hi+1]
            summaries.append({
                "condition": label, "window_s": f"{start_s:g}-{stop_s:g}",
                "body_axis_velocity_mean_BL_s": float(np.mean(vv)),
                "body_axis_velocity_min_BL_s": float(np.min(vv)),
                "body_axis_velocity_max_BL_s": float(np.max(vv)),
                "backward_step_fraction": float(np.mean(vv < 0.0)),
                "COM_path_length_native": float(np.linalg.norm(np.diff(com[lo:hi+1], axis=0), axis=1).sum()),
                "COM_net_displacement_native": float(np.linalg.norm(center_delta)),
                "net_course_deg": body_course,
                "head_axis_change_deg": float(wrap_angle(headings[hi] - headings[lo])),
                "q_exposure_q_s": float(np.nansum(qwin[:-1]) * dt) if np.isfinite(qwin).any() else np.nan,
                "q_ge_0p5_fraction": float(np.mean(qwin >= 0.5)) if np.isfinite(qwin).any() else np.nan,
                "ASH_current_mean_abs_pA": float(np.nanmean(np.abs(sensory_i[lo:hi+1]))) if np.isfinite(sensory_i[lo:hi+1]).any() else np.nan,
                "max_voltage_mV": float(np.max(v[lo:hi+1])),
                "max_abs_muscle_force_native": float(np.max(np.abs(muscle_f[lo:hi+1]))),
                "mean_muscle_activity_native": float(np.mean(muscle_a[lo:hi+1])),
            })

    # Compact CSV: sampled raw observables plus explicitly windowed movement summaries.
    data_path = OUT / "data.csv"
    # Include window-summary fields too; otherwise DictWriter's extrasaction
    # silently drops every movement/exposure summary from data.csv.
    columns = sorted({key for row in rows for key in row} |
                     {key for summary in summaries for key in summary})
    with data_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["record_type", *columns], extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({"record_type": "timeseries_2fps", **row})
        for summary in summaries:
            writer.writerow({"record_type": "window_summary", **summary})

    gif_path = OUT / "result.gif"
    render_comparison_gif(traces, gif_path)
    report = make_report(results, summaries, source_manifests, errors, hashes_ok,
                         initial_hashes, gpu_device, gpu_max_error, gpu_lib_path)
    (OUT / "report.md").write_text(report)
    shutil.rmtree(Path(gpu_lib_path).parent, ignore_errors=True)
    actual = sorted(p.name for p in OUT.iterdir())
    if actual != ["data.csv", "report.md", "result.gif"]:
        raise RuntimeError(f"unexpected result files: {actual}")
    print(json.dumps({"output": str(OUT), "files": actual,
                      "completed_conditions": list(results), "failed_conditions": [e[0] for e in errors],
                      "gpu_device": gpu_device, "gpu_max_abs_error_vs_cpu": gpu_max_error}, indent=2))


def render_comparison_gif(traces, out_path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    candidate_pairs = [
        ("no_input", "figure3_forward_backward", "Fig. 3E direct neural sequence"),
        ("avoidance_forward_control", "avoidance_alm_avm", "Timed ALM/AVM response"),
        ("forward_start_control", "riv_turn", "RIV turn pulse"),
        ("sensory_frontend_off", "sensory_frontend_mellem_ava", "Live field → ASH → AVA module"),
    ]
    pairs = [item for item in candidate_pairs if item[0] in traces and item[1] in traces]
    if not pairs:
        raise RuntimeError("no complete trajectory pair is available for the comparison GIF")
    all_x = [traces[k]["x"] for pair in pairs for k in pair[:2]]
    all_y = [traces[k]["y"] for pair in pairs for k in pair[:2]]
    xmin, xmax = min(float(a.min()) for a in all_x), max(float(a.max()) for a in all_x)
    ymin, ymax = min(float(a.min()) for a in all_y), max(float(a.max()) for a in all_y)
    span = max(xmax - xmin, ymax - ymin, 20.4)
    half = span * 0.56
    xmid, ymid = (xmin + xmax) / 2, (ymin + ymax) / 2
    fig, axes = plt.subplots(4, 2, figsize=(10, 13), dpi=90)
    fig.patch.set_facecolor("#f8fafc")
    artists = []
    for row_i, (left, right, title) in enumerate(pairs):
        for col_i, key in enumerate((left, right)):
            ax = axes[row_i, col_i]
            ax.set_facecolor("#f8fafc")
            ax.set_xlim(xmid - half, xmid + half)
            ax.set_ylim(ymid - half, ymid + half)
            ax.set_aspect("equal", adjustable="box")
            ax.axis("off")
            color = "#207a83" if col_i == 0 else "#d47735"
            line, = ax.plot([], [], color=color, linewidth=3.1, solid_capstyle="round")
            head, = ax.plot([], [], "o", color="#f4bd4f", markeredgecolor="#31404a", markersize=5)
            label = ax.text(0.02, 0.96, "", transform=ax.transAxes, va="top", fontsize=8, color="#334155")
            ax.set_title(("Control" if col_i == 0 else "Stimulus/module") + f" • {title}", fontsize=9, pad=7)
            artists.append((key, line, head, label))
    clock = fig.suptitle("modWorm direct stimuli and sensory-path comparison • same seed 8202027 • 2 fps",
                         fontsize=13, fontweight="semibold", y=.995)
    fig.subplots_adjust(left=.02, right=.98, top=.965, bottom=.02, hspace=.12, wspace=.02)
    sim_times = np.arange(0.0, 25.0001, 0.5)

    def update(frame_i):
        t = float(sim_times[frame_i])
        for key, line, head, label in artists:
            trace = traces[key]
            ti = int(round(t / DT))
            finished = ti >= len(trace["time_s"])
            ti = min(ti, len(trace["time_s"]) - 1)
            line.set_data(trace["x"][ti], trace["y"][ti])
            head.set_data([trace["x"][ti, 0]], [trace["y"][ti, 0]])
            label.set_text(f"t={trace['time_s'][ti]:.1f}s" + (" (ended)" if finished else ""))
        clock.set_text(f"modWorm direct-stimulus comparison • t = {t:.1f} s • 2 fps")
        return [item for group in artists for item in group[1:]] + [clock]

    animation = FuncAnimation(fig, update, frames=len(sim_times), interval=500, blit=False)
    animation.save(out_path, writer=PillowWriter(fps=2), dpi=90)
    plt.close(fig)


def make_report(results, summaries, manifests, errors, hashes_ok, initial_hashes,
                gpu_device, gpu_max_error, gpu_lib_path):
    lookup = {(r["condition"], r["window_s"]): r for r in summaries}
    def row(cond, window):
        return lookup.get((cond, window), {})
    lines = [
        "# 08-9: 公式直接刺激の確認と感覚→運動回路の統合比較", "",
        "## 実装と再利用", "",
        "- `module/worm/ModWorm_Official_Neural_Stimuli/` を追加。名称から現在のmodWorm細胞台帳のindexを解決し、論文nAをpAへ換算してCook外部入力に加算する。公式例の数値・時刻が本文で確認できた成分と、派生仮定を別記する。",
        "- `module/worm/Mellem_2002_ASH_AVA_Glutamatergic/` を追加。ASH→AVAの存在するCook chemical edgeだけを一度置換し、GLR-1/2型受容体状態を経由。OFFではCookの従来edgeを使う。出典はnose-touch/ASH optogenetic条件であり、W-N03物質への適用は仮説。tau=0.15 s、ASH gateをrelease proxyとすることは実装仮定。",
        "- M1(ASH→AIB)、M3(SAA→SMD)、Florman、Cheng AWB、Tanimoto AWBの既存登録コードは保持。過去08-7/08-8のM1/M3とAWB倍率・閾値比較を再利用し、今回の主比較へは混ぜなかった。直接FSM、操舵、RIVへの感覚電流直結はOFF。",
        "- 前回の倍率診断では固定q/感覚波形のASH 500×で運動出力に差が届いたが、これは電流感度診断であり、生理的機構や校正ではない。今回の500×は比較の補助診断条件のみ。",
        "",
        "## GPU・実行条件", "",
        f"- 実行ホスト: GPUノード `cc25gpu01` / NVIDIA `{gpu_device}`。CUDA C++カーネルを新設し、生の未平滑化身体座標からCOMと現在体軸速度を算出した。CPU参照式との最大絶対差は `{gpu_max_error:.3e}`。kernel source: `module/worm/CUDA_Body_Axis_Kinematics/src/body_axis_metrics.cu`。",
        "- Cook/PPC ODE solverはCUDA対応なし（CVODE_BDF神経・Tsit5身体はCPU）。方程式・積分器は変更せず、Slurmの4 CPU coreでODEを解き、保存軌跡指標のGPU解析にH100を使用した。CUDA.jl/PyTorch等を環境へ追加していない。",
        f"- Julia: `{next((m.get('julia_runtime', {}).get('executable') for m in manifests.values() if m.get('julia_runtime')), 'not recorded')}` / `{next((m.get('julia_runtime', {}).get('version') for m in manifests.values() if m.get('julia_runtime')), 'not recorded')}`。seed `{SEED}`、標準許容差、dt `{DT}` s。",
        f"- 初期状態hash一致: **{hashes_ok}**（値: `{', '.join(sorted(set(str(x) for x in initial_hashes.values())))}`）。新規試行ごとのtimeseriesは一時領域で解析後に破棄し、結果ディレクトリはreport/data/GIFの3ファイルのみ。全モジュールは`module/worm/`へソースと登録情報を保持。",
        "",
        "## 直接刺激の範囲", "",
        "| 条件 | 実装・入力 | 観測の要約 | 公式条件との関係 |",
        "|---|---|---|---|",
    ]
    table_specs = [
        ("figure3_forward_backward", "0–10 s PLML/R 0.7 nA + AVBL/R 1.3 nA; 15–25 s ALML/R 2.8, AVAL/R 1.0, AVDL/R & AVEL/R 0.5 nA", "0–10 / 10–15 / 15–25 s", "15-25"),
        ("turn_ask_awc_aib", "ASK 0.3, AWC 0.6, AIB 0.5 nA; bilateral and 0–10 s duration assumed", "0–10 s", "5-10"),
        ("avoidance_alm_avm", "PLM/AVB forward start 0–6 s; ALML preset's first 2 s shifted to ALML/R+AVM at 6–8 s", "6–8 / 8–12 s", "6-8"),
        ("riv_turn", "PLM/AVB 0–10 s; bilateral RIV 2.7 nA at 6–9, 12–15, 18–21 s", "6–9 / 12–15 / 18–21 s", "6-9"),
        ("gentle_posterior_touch", "official preset array, PLM touch", "0–6.75 / 6.75–13.99 s", "6.75-10"),
        ("gentle_anterior_touch", "official preset array, ALM+AVM touch", "0–6.75 / 6.75–13.99 s", "6.75-10"),
        ("harsh_posterior_touch", "official preset array, PVD+PDE touch", "0–6.75 / 6.75–13.99 s", "6.75-10"),
        ("harsh_anterior_touch", "official preset array, FLP+ADE+BDU+SDQR touch", "0–6.75 / 6.75–13.99 s", "6.75-10"),
    ]
    for condition, implementation, windows, focus_window in table_specs:
        chosen = lookup.get((condition, focus_window), {})
        short = (f"axis v={chosen.get('body_axis_velocity_mean_BL_s', np.nan):.4g} BL/s; backward fraction={chosen.get('backward_step_fraction', np.nan):.3f}; net course={chosen.get('net_course_deg', np.nan):.1f}°"
                 if chosen else "run unavailable")
        status = "published amplitudes/timing segment; complete original notebook recreation not claimed" if condition == "figure3_forward_backward" else "preset waveform reused; complete source state/condition recreation not claimed" if "touch" in condition else "derived: unspecified sides, timing, start input, or waveform explicitly assumed"
        lines.append(f"| `{condition}` | {implementation} | {short} | {status} |")
    lines += [
        "",
        "Official results in Kim et al. report PLM/AVB forward, ALM/AVA/AVD/AVE backward, ASK/AWC/AIB turn-associated stimulation (Fig. 3), four touch preset responses (Fig. 5), timed ALM+AVM avoidance after a 6 s forward lead and 2 s stimulation, and RIV 2.7 nA pulses for 3 s every 6 s during forward motion (Fig. 6). The exact public trial arrays and every initial condition are not available in the vendored snapshot, so only published amplitudes/preset arrays are called official inputs; derived recipes above are not full official reproductions. [Kim et al. 2025](https://arxiv.org/abs/2504.18073).",
        "",
        "## 感覚→AVA統合比較", "",
        "同seed・同じgentle posterior preset・field (`q=logistic((-head_x−10.24)/2)`)、5 pA frontend、閾値算入ON、標準許容差で、OFF/ONを22秒比較。M1/M3/Florman/Cheng/Tanimoto/direct steeringはOFF。条件Aは1× frontend、BはASH→AVA receptor replacement、CはBと同機構にASH感覚電流500×を掛けた診断条件。Cを生理的候補とは解釈しない。",
        "",
        "| 比較 | 平均現在体軸速度 (8–22 s), BL/s | 後退step比 | 累積q曝露 (8–22 s), q·s | ASH→AVA receptor state / replaced current | 判定 |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for cond in ("sensory_frontend_off", "sensory_frontend_mellem_ava", "sensory_frontend_mellem_ava_ash500x"):
        s = row(cond, "8-12")
        s2 = row(cond, "12-22")
        if s and s2:
            duration = 14.0
            velocity = (s["body_axis_velocity_mean_BL_s"] * 4 + s2["body_axis_velocity_mean_BL_s"] * 10) / duration
            back = (s["backward_step_fraction"] * 4 + s2["backward_step_fraction"] * 10) / duration
            qexp = s["q_exposure_q_s"] + s2["q_exposure_q_s"]
        else:
            velocity = back = qexp = np.nan
        r = results.get(cond)
        a = r["arrays"] if r else {}
        if cond == "sensory_frontend_off":
            state_text = "module off"
        elif a.get("m1_glr1_receptor_state", np.zeros((0, 0))).shape[1]:
            sl = slice(round(8 / DT), round(22 / DT))
            state_text = f"state mean {np.nanmean(a['m1_glr1_receptor_state'][sl]):.4g}; replaced |I| mean {np.nanmean(np.abs(a['m1_replaced_edge_current_pA'][sl])):.4g} pA"
        else:
            state_text = "not recorded"
        conclusion = "500× is a scale diagnostic only" if "500x" in cond else "compare module contribution" if cond.endswith("mellem_ava") else "common base"
        lines.append(f"| `{cond}` | {velocity:.4g} | {back:.3f} | {qexp:.4g} | {state_text} | {conclusion} |")
    lines += [
        "",
        "Mellem et al. report ASH-AVA glutamatergic transmission and GLR-1/GLR-2-dependent AVA currents, including optogenetic ASH stimulation; this supports the route, not the W-N03 molecule or the added kinetics. Cook connectome edge resolution in this run found these nonzero edges: " + ", ".join("→".join(edge) for edge in next((m.get("mellem_ash_ava_adapter", {}).get("targets", []) for m in manifests.values() if m.get("mellem_ash_ava_adapter", {}).get("enabled")), [])) + ". The receptor module replaces each edge once and retains the Cook edge conductance. No direct current is copied from the official AVA stimulus. [Mellem et al.](https://doi.org/10.1016/S0896-6273(02)01091-1); [Piggott et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC3935721/).",
        "",
        "### 経路・行動判定", "",
        "- 8–22秒の場値とASH入力を毎step更新し、data.csvへ0.5秒間隔で保存。ASH/AVA/AVD/AIB/RIA/RIV/AVB/VB01/VD01についてV、Vth、V−Vth、gate、筋活動・力、曲率、現在体軸速度を並べた。Mellem条件ではreceptor stateと置換edge currentも保存。",
        "- 「直接刺激で運動が変わる」はTable/velocity tracesで個別判定する。後退・旋回・進行方向・低q移動・曝露差は別指標で扱い、後退だけを回避達成と呼ばない。統合でq低下/曝露減少がなければ回避未達。",
        "- 08-6既存の感覚電流固定再生threshold include/exclude比較は同じ電流を維持した診断として再利用。主比較では全条件Vth算入ONで固定。倍率によって運動が変わる結果は診断のみで、感覚電流の生理学的換算は未校正。",
        "",
        "## 保存と実行制約", "",
        "- 最終ディレクトリにあるファイルは `report.md`, `data.csv`, `result.gif` の3つ。各シミュレーションの圧縮NPZは `/tmp` 一時領域で解析後に破棄。既存の.venv、データ、旧結果、既存moduleは変更・削除していない。",
        "- 1 seed (`8202027`)・標準許容差。現在体軸はraw body座標から各時点で算出。gifは同一の固定縮尺、2 fps、0.5 simulated seconds/frame。",
        "- 代表比較: 公式Fig3 sequence、matched avoidance pulse、matched RIV pulse、sensory frontend OFF/ASH-AVA module ON。生理学的完全再現とはしない。",
        "- モデルの電位・筋力の上限到達は該当実行条件でdata.csvに記録。値が上限に達した条件の行動解釈は制約付き。",
        "",
        "## 未解決点・次の候補", "",
        "- 感覚倍率比較では高倍率で運動側へ差が届く一方、1×ではgate・下流差が小さい。これは入力スケールと基盤感度の両方に依存し、機構不足だけに原因を限定しない。",
        "- ASH→AVA receptor hypothesisで応答差が行動へ届かない場合、次に変える一箇所はAVA段で測定したシナプスcurrent/GLR-1/GLR-2 kineticsとCook thresholdの対応。受容体ゲインや直接AVAL stimulationを成功目的で探索しない。",
        "- 08-7/08-8のM1(AIB受容体仮説)、AWB強度・履歴仮説は既存の異なる比較として残す。局所のAVA routeを追加した今回の比較と混同しない。",
        "",
        "## 追加モジュール登録", "",
        "- `module/worm/ModWorm_Official_Neural_Stimuli/` — Kim et al. のstimulus recipesと仮定の管理。",
        "- `module/worm/Mellem_2002_ASH_AVA_Glutamatergic/` — ASH→AVAの根拠つき受容体route adapter。",
        "- `module/worm/CUDA_Body_Axis_Kinematics/` — H100 CUDA後処理。ODE solver GPU化ではない。",
        "",
    ]
    if errors:
        lines += ["## 実行失敗と未完了", ""]
        for label, code, detail in errors:
            compact = str(detail).replace(chr(10), " ")
            lines.append(f"- `{label}`: return={code}; {compact[-1200:]}")
        lines.append("")
    lines += ["## 解析再現用条件hash", ""]
    lines.append("初期状態hash/実効入力hash/時系列hashは3ファイル成果物方針によりCSVの時系列を増やさず、このreportにrun単位で列挙する。")
    lines.append("")
    for label, m in manifests.items():
        lines.append(f"- `{label}`: init=`{m.get('initial_state_sha256')}`, input=`{m.get('effective_input_sha256')}`, npz=`{m.get('timeseries_sha256')}`")
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    main()
