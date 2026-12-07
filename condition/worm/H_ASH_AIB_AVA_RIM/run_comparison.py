"""Run experiment recipes for the four candidate reversal modules on the allocated GPU."""
from __future__ import annotations

import csv
import json
import os
import shutil
import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
CONDITION_FILE = Path(os.environ.get("REVERSAL_CONDITION_FILE", ROOT / "experiments/worm/H_ASH_AIB_AVA_RIM/conditions/reversal_module_candidates.json"))
OUT = Path(os.environ.get("REVERSAL_RESULT_DIR", ROOT / "results/reversal_module_candidates_20261204"))
RUN_CACHE = Path(os.environ.get("REVERSAL_RUN_CACHE", "/tmp/reversal_module_candidates_runs"))
SENSORY_SCALE = float(os.environ.get("REVERSAL_SENSORY_SCALE", "500"))
SOLVER_BACKEND = os.environ.get("REVERSAL_SOLVER_BACKEND", "gpu")
BASELINE = ROOT / "fundamental/worm/run.sh"
CELLS = ("ASHL", "AIBL", "RIML", "AVAL", "AVBL", "RIAL", "RIVL", "VB01", "VD01")


def main() -> None:
    conditions = json.loads(CONDITION_FILE.read_text())
    ledger = json.loads((ROOT / "fundamental/worm/vendor/modWorm/neurons.json").read_text())["neurons"]
    indices = {n["name"]: int(n["index"]) for n in ledger}
    arrays: dict[str, dict[str, np.ndarray]] = {}
    manifests: dict[str, dict] = {}
    RUN_CACHE.mkdir(parents=True, exist_ok=True)
    for condition in conditions["conditions"]:
        cid = condition["id"]
        run_dir = RUN_CACHE / cid
        if not (run_dir / "timeseries.npz").exists() or not (run_dir / "run_manifest.json").exists():
            if run_dir.exists():
                shutil.rmtree(run_dir)
            run_dir.parent.mkdir(parents=True, exist_ok=True)
            cmd = [str(BASELINE), "--input", "gentle_posterior_touch", "--duration-s", str(conditions["duration_s"]),
                   "--allow-truncated-preset", "--seed", str(conditions["seed"]), "--field-mode", "smooth_boundary",
                   "--sensory-adapter", "odor_module", "--sensory-current-scale", str(SENSORY_SCALE),
                   "--sensory-threshold-mode", "include",
                   "--m1-glr-adapter", "--record-sensory-pathway-currents", "--solver-backend", SOLVER_BACKEND,
                   "--out", str(run_dir)]
            if SOLVER_BACKEND == "gpu":
                cmd += ["--gpu-vth-policy", os.environ.get("REVERSAL_GPU_VTH_POLICY", "base")]
            if SENSORY_SCALE != 1.0:
                cmd += ["--allow-live-sensory-scale-diagnostic"]
            if condition["reversal_modules"]:
                cmd += ["--reversal-module-set", ",".join(condition["reversal_modules"])]
            print(f"RUN {cid}: {' '.join(cmd)}", flush=True)
            subprocess.run(cmd, cwd=ROOT, check=True)
        with np.load(run_dir / "timeseries.npz") as z:
            arrays[cid] = {key: z[key].copy() for key in z.files}
        manifests[cid] = json.loads((run_dir / "run_manifest.json").read_text())
        if manifests[cid]["solver_backend_requested"] != SOLVER_BACKEND:
            raise RuntimeError(f"{cid} used {manifests[cid]['solver_backend_requested']}, expected {SOLVER_BACKEND}")
        if SOLVER_BACKEND == "gpu" and "CUDA.jl GPU" not in manifests[cid]["solver_metadata"].get("backend", ""):
            raise RuntimeError(f"{cid} did not complete on the requested CUDA solver")
        if SOLVER_BACKEND == "cpu" and "CPU CVODE_BDF" not in manifests[cid]["solver_metadata"].get("backend", ""):
            raise RuntimeError(f"{cid} did not complete on the requested CPU solver")
        if cid != conditions["conditions"][0]["id"]:
            baseline_manifest = manifests[conditions["conditions"][0]["id"]]
            for key in ("initial_state_sha256", "effective_input_sha256"):
                if manifests[cid][key] != baseline_manifest[key]:
                    raise RuntimeError(f"paired condition mismatch in {key}: {cid}")
    OUT.mkdir(parents=True, exist_ok=True)
    write_outputs(conditions, arrays, manifests, indices)
    shutil.rmtree(RUN_CACHE)


def write_outputs(conditions: dict, arrays: dict[str, dict[str, np.ndarray]],
                  manifests: dict[str, dict], indices: dict[str, int]) -> None:
    dt = float(conditions["dt_s"])
    body_lengths = [float(m["body_length_native"]) for m in manifests.values()]
    if max(body_lengths) - min(body_lengths) > 1e-10:
        raise RuntimeError("body length differs between paired conditions")
    body_length = body_lengths[0]
    time_s = next(iter(arrays.values()))["time_s"]
    if any(not np.array_equal(a["time_s"], time_s) for a in arrays.values()):
        raise RuntimeError("time grids differ")
    trajectories: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    speeds: dict[str, np.ndarray] = {}
    for cid, a in arrays.items():
        x, y = a["x_body_native"], a["y_body_native"]
        if x.shape != y.shape or x.shape[0] != len(time_s):
            raise RuntimeError(f"bad body shape for {cid}")
        center = np.column_stack((x.mean(axis=1), y.mean(axis=1)))
        axis = -np.column_stack((x[:, 1] - x[:, 0], y[:, 1] - y[:, 0]))
        axis /= np.maximum(np.linalg.norm(axis, axis=1)[:, None], 1e-12)
        midpoint_axis = axis[:-1] + axis[1:]
        midpoint_axis /= np.maximum(np.linalg.norm(midpoint_axis, axis=1)[:, None], 1e-12)
        v = np.full(len(time_s), np.nan)
        v[1:] = np.einsum("ij,ij->i", np.diff(center, axis=0), midpoint_axis) / (dt * body_length)
        speeds[cid] = v
        trajectories[cid] = (x, y)

    OUT.mkdir(parents=True, exist_ok=True)
    csv_path = OUT / "data.csv"
    columns = ["time_s"]
    for cid in arrays:
        columns += [f"{cid}.q", f"{cid}.adaptation", f"{cid}.ASH_sensory_current_mean_pA",
                    f"{cid}.current_axis_speed_BL_s", f"{cid}.head_x", f"{cid}.head_y",
                    f"{cid}.COM_x", f"{cid}.COM_y", f"{cid}.muscle_activity_mean",
                    f"{cid}.module_external_current_mean_pA", f"{cid}.AVR14_edge_replacement_current_mean_pA",
                    f"{cid}.NMR1_slow_state_mean"]
        for cell in CELLS:
            idx = indices[cell]
            columns += [f"{cid}.{cell}.V_mV", f"{cid}.{cell}.Vth_mV", f"{cid}.{cell}.V_minus_Vth_mV", f"{cid}.{cell}.gate"]
    with csv_path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(columns)
        for k, t in enumerate(time_s):
            row: list[float | str] = [float(t)]
            for cid, a in arrays.items():
                x, y = a["x_body_native"], a["y_body_native"]
                module_cur = a["reversal_external_current_pA"][k]
                avr = a["reversal_avr14_edge_current_pA"]
                nmr = a["reversal_nmr1_state"]
                row += [float(a["sensory_q"][k]), float(a["sensory_adaptation"][k]),
                        float(np.mean(a["sensory_current_pA"][k])), float(speeds[cid][k]),
                        float(x[k, 0]), float(y[k, 0]), float(x[k].mean()), float(y[k].mean()),
                        float(np.mean(a["muscle_activity_native"][k])), float(np.mean(module_cur)),
                        float(np.mean(avr[k])) if avr.shape[1] else 0.0,
                        float(np.mean(nmr[k])) if nmr.shape[1] else 0.0]
                for cell in CELLS:
                    idx = indices[cell]
                    v = float(a["voltage_mV"][k, idx]); th = float(a["threshold_mV"][k, idx])
                    row += [v, th, v-th, float(a["synaptic_gate"][k, idx])]
            writer.writerow(row)

    colors = {cid: color for cid, color in zip(arrays, ("#333333", "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"))}
    summaries = []
    for condition in conditions["conditions"]:
        cid = condition["id"]
        speed = speeds[cid]
        sensory_i = np.mean(arrays[cid]["sensory_current_pA"], axis=1)
        mask = (time_s >= 8.0) & (time_s <= 22.0) & np.isfinite(speed)
        neg = speed[mask] < 0
        max_bout = longest_run(neg, dt)
        above_001 = np.flatnonzero(sensory_i > 0.01)
        above_1 = np.flatnonzero(sensory_i > 1.0)
        summaries.append({"id": cid, "mean_speed": float(np.mean(speed[mask])),
                          "backward_fraction": float(np.mean(neg)), "longest_backward_bout_s": max_bout,
                          "q_integral": float(np.sum(.5 * (arrays[cid]["sensory_q"][mask][1:] + arrays[cid]["sensory_q"][mask][:-1]) * np.diff(time_s[mask]))),
                          "max_abs_voltage_mV": float(np.max(np.abs(arrays[cid]["voltage_mV"]))),
                          "sensory_current_peak_pA": float(np.max(sensory_i)),
                          "sensory_current_peak_time_s": float(time_s[int(np.argmax(sensory_i))]),
                          "sensory_gt_0_01_pA_total_s": float(len(above_001)*dt),
                          "sensory_gt_0_01_pA_last_s": float(time_s[above_001[-1]]) if len(above_001) else None,
                          "sensory_gt_1_pA_total_s": float(len(above_1)*dt),
                          "sensory_gt_1_pA_last_s": float(time_s[above_1[-1]]) if len(above_1) else None,
                          "manifest": manifests[cid]})

    render_gif(arrays, time_s, trajectories, colors)
    scale = float(conditions["sensory_frontend"]["current_scale"])
    solver_label = "GPU CUDA.jl neural Tsit5 + CPU body/PPC" if SOLVER_BACKEND == "gpu" else "CPU CVODE_BDF neural + CPU Tsit5 body/PPC"
    lines = ["# 感覚入力から後退候補機構への比較", "",
             f"Cook/PPCへ4候補をすべて接続した条件。入力は仮定を含み、公式modWorm実験の再現ではない。M1 ON、感覚電流{scale:g}倍、seed {conditions['seed']}、22秒、smooth-boundary field、標準許容差、{solver_label}。追加行動制御なし。", "",
             f"感覚電流{scale:g}倍は{'診断的な非生理的スケール' if scale != 1 else '基準換算（未校正）'}。電位逸脱や筋力飽和があれば、生理的忌避の証明とは扱わない。", "",
             "## 8–22秒の現在体軸速度による後退指標", "",
             "| 条件 | 追加機構 | 平均速度 (BL/s) | 後退時間割合 | 最長連続後退 (s) | q積分 | 最大|V| (mV) |", "|---|---|---:|---:|---:|---:|---:|"]
    module_names = {"A_control": "なし（M1のみ）", "B_avr14": "AVR-14", "C_twk40": "TWK-40様リーク", "D_nmr1": "NMR-1様遅い電流", "E_rim_state": "RIM状態依存proxy", "F_all": "4候補すべて"}
    for s in summaries:
        lines.append(f"| {s['id']} | {module_names[s['id']]} | {s['mean_speed']:.4f} | {s['backward_fraction']:.3f} | {s['longest_backward_bout_s']:.2f} | {s['q_integral']:.3f} | {s['max_abs_voltage_mV']:.1f} |")
    lines += ["", "## ASHへ実際に入った感覚電流の時間", "",
              "ASH平均電流は場からのオンライン入力値。場は全22秒サンプリングするが、濃度・適応・身体位置に応じて電流値は変化し、0にもなる。0.01 pAと1 pAは時間を比較するための表示閾値で、生理学的な作動閾値ではない。累積時間は10 msサンプルを合算。", "",
              "| 条件 | ピーク (pA) | ピーク時刻 (s) | >0.01 pA累積 (s) | 最終時刻 (s) | >1 pA累積 (s) | 最終時刻 (s) |", "|---|---:|---:|---:|---:|---:|---:|"]
    for s in summaries:
        lines.append(f"| {s['id']} | {s['sensory_current_peak_pA']:.4g} | {s['sensory_current_peak_time_s']:.2f} | {s['sensory_gt_0_01_pA_total_s']:.2f} | {s['sensory_gt_0_01_pA_last_s'] if s['sensory_gt_0_01_pA_last_s'] is not None else '—'} | {s['sensory_gt_1_pA_total_s']:.2f} | {s['sensory_gt_1_pA_last_s'] if s['sensory_gt_1_pA_last_s'] is not None else '—'} |")
    lines += ["", "負の速度はその時刻の頭部体軸へのCOM変位投影で定義した。後退割合は速度<0のサンプル比。持続性を主張する指標ではない。GIFは全22秒を10 fpsで並べ、同じ座標縮尺で表示する。", "",
              "## 作用の切り分け", "",
              "- AVR-14: AIB→RIMの既存辺がある場合のみ、そのCook電流をAVR-14様の抑制性電流へ置換。" ,
              "- TWK-40: AVAに仮定のオーム性リーク電流を加算。既存神経・筋・身体方程式は変更していない。",
              "- NMR-1: AVAへの候補興奮性Cook辺の25%を遅いゲートproxyへ置換。対象辺と kinetics は仮定。",
              "- RIM状態: RIMゲート由来の遅い状態からAVBへ仮定電流を加算。Cookのnative化学辺とgap辺は保持。",
              "- `data.csv`は10 msの入力、q、代表細胞V/Vth/V−Vth/gate、感覚・候補モジュール電流、筋活動、現在体軸速度、位置を含む。", "",
              "## 判定", "",
              ("この出力は4候補ONの単一条件のみで、同じ1倍のOFF対照は実行していない。ここでの後退指標は実行内の運動方向を要約し、4機構が後退を生じさせた因果比較ではない。" if len(summaries) == 1 else "最小判定は対照と比べて後退サンプル割合または連続後退区間が増えたか。全条件1 seedであり一般化しない。"), "",
              "## 実行設定", "",
              f"初期状態hash: `{summaries[0]['manifest']['initial_state_sha256']}`。実行メタデータ: `{summaries[0]['manifest']['solver_metadata']}`。入力hash: `{summaries[0]['manifest']['effective_input_sha256']}`。run manifestは一時領域で解析後に削除し、結果フォルダはreport.md/data.csv/result.gifの3ファイルのみ。",
              "", "## 出典", "", "一次資料とモデル化仮定は[`experiments/worm/H_ASH_AIB_AVA_RIM/sources.md`](../../experiments/worm/H_ASH_AIB_AVA_RIM/sources.md)に記録。"]
    (OUT / "report.md").write_text("\n".join(lines) + "\n")
    actual = sorted(p.name for p in OUT.iterdir())
    if actual != ["data.csv", "report.md", "result.gif"]:
        raise RuntimeError(f"result directory must contain exactly 3 files, found {actual}")


def longest_run(values: np.ndarray, dt: float) -> float:
    best = current = 0
    for value in values:
        current = current + 1 if value else 0
        best = max(best, current)
    return best * dt


def render_gif(arrays: dict, time_s: np.ndarray, trajectories: dict, colors: dict) -> None:
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import FontProperties
    from matplotlib.animation import FuncAnimation, PillowWriter

    ids = list(arrays)
    all_x = np.concatenate([trajectories[i][0].ravel() for i in ids])
    all_y = np.concatenate([trajectories[i][1].ravel() for i in ids])
    pad_x = max(np.ptp(all_x) * .04, .05); pad_y = max(np.ptp(all_y) * .04, .05)
    xmin, xmax = all_x.min()-pad_x, all_x.max()+pad_x
    ymin, ymax = all_y.min()-pad_y, all_y.max()+pad_y
    ncols = min(3, len(ids)); nrows = int(np.ceil(len(ids)/ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(4*ncols, 3.5*nrows), constrained_layout=True, squeeze=False)
    jp = FontProperties(fname=str(ROOT / "fundamental/worm/assets/ipag.ttf"))
    title_by_id = {"A_control": "対照：追加機構OFF", "B_avr14": "AVR-14", "C_twk40": "TWK-40様リーク", "D_nmr1": "NMR-1様遅い電流", "E_rim_state": "RIM状態依存", "F_all": "候補4種すべて"}
    lines = []; bodies = []
    for ax, cid in zip(axes.flat, ids):
        x, y = trajectories[cid]
        ax.set_title(title_by_id[cid], fontsize=11, fontproperties=jp)
        ax.set_xlim(xmin, xmax); ax.set_ylim(ymin, ymax); ax.set_aspect("equal", adjustable="box")
        ax.grid(alpha=.2); ax.set_xlabel("Cook/PPC x"); ax.set_ylabel("Cook/PPC y")
        track, = ax.plot([], [], color=colors[cid], alpha=.6, linewidth=1)
        body, = ax.plot([], [], "o-", color=colors[cid], linewidth=1.4, markersize=2.5)
        lines.append(track); bodies.append(body)
    for ax in axes.flat[len(ids):]:
        ax.set_visible(False)
    stamp = fig.suptitle("後退候補機構の比較 | t=0.00 s", fontsize=13, fontproperties=jp)
    frames = np.arange(0, len(time_s), max(1, round(.1/(time_s[1]-time_s[0]))))
    def update(frame: int):
        for i, cid in enumerate(ids):
            x, y = trajectories[cid]
            lines[i].set_data(x[:frame+1, 0], y[:frame+1, 0])
            bodies[i].set_data(x[frame], y[frame])
        stamp.set_text(f"後退候補機構の比較 | t={time_s[frame]:.2f} s")
        return [*lines, *bodies, stamp]
    FuncAnimation(fig, update, frames=frames, interval=100, blit=False).save(
        OUT / "result.gif", writer=PillowWriter(fps=10), dpi=90)
    plt.close(fig)


if __name__ == "__main__":
    main()
