"""Run matched GPU closed-loop comparisons of W-N02/03, Mellem and M1."""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.font_manager import FontProperties
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
RUNNER = ROOT / "fundamental/worm/run.sh"
NEURONS = ROOT / "fundamental/worm/vendor/modWorm/neurons.json"
FONT = ROOT / "fundamental/worm/assets/ipag.ttf"
SEED = 8202027
DURATION = 22.0
DT = 0.01
FIELD_BOUNDARY = 1.5
FIELD_WIDTH = 2.0
FIELD_NORMAL = (-1.0, 0.0)

ARMS = [
    ("A", "感覚フロントエンドのみ", False, False),
    ("B", "感覚フロントエンド＋Mellem（ASH→AVA）", True, False),
    ("C", "感覚フロントエンド＋M1（ASH→AIB）", False, True),
    ("D", "3モジュール統合", True, True),
]
CELLS = ["ASHL", "ASHR", "AIBL", "AIBR", "AVAL", "AVAR", "AVBL", "AVBR",
         "RIAL", "RIAR", "RIVL", "RIVR", "VB01", "VD01"]


def run_arms(scratch: Path) -> dict[str, tuple[dict, dict[str, np.ndarray]]]:
    outputs = {}
    for label, _title, mellem, m1 in ARMS:
        out = scratch / label
        if out.exists() and (out / "run_manifest.json").is_file() and (out / "timeseries.npz").is_file():
            manifest = json.loads((out / "run_manifest.json").read_text())
            if manifest.get("status") != "completed" or manifest.get("solver_backend_requested") != "gpu":
                raise RuntimeError(f"refusing to reuse incomplete/non-GPU condition {label}: {out}")
            print(f"REUSE {label}: {out}", flush=True)
            archive = np.load(out / "timeseries.npz")
            outputs[label] = (manifest, {key: archive[key] for key in archive.files})
            archive.close()
            continue
        if out.exists():
            if any(out.iterdir()):
                raise RuntimeError(f"incomplete condition {label} has files; preserve and inspect {out}")
            out.rmdir()
        command = [str(RUNNER), "--input", "gentle_posterior_touch", "--duration-s", str(DURATION),
                   "--seed", str(SEED), "--field-mode", "smooth_boundary",
                   "--field-width-native", str(FIELD_WIDTH), "--field-boundary-native", str(FIELD_BOUNDARY),
                   "--field-normal-x", str(FIELD_NORMAL[0]), "--field-normal-y", str(FIELD_NORMAL[1]),
                   "--sensory-gain-pA", "5.0", "--sensory-adapter", "odor_module",
                   "--sensory-threshold-mode", "include", "--record-sensory-pathway-currents",
                   "--solver-backend", "gpu", "--out", str(out)]
        if mellem:
            command.append("--mellem-ash-ava-adapter")
        if m1:
            command.append("--m1-glr-adapter")
        print(f"RUN {label}: {' '.join(command)}", flush=True)
        subprocess.run(command, cwd=ROOT, check=True)
        manifest = json.loads((out / "run_manifest.json").read_text())
        archive = np.load(out / "timeseries.npz")
        outputs[label] = (manifest, {key: archive[key] for key in archive.files})
        archive.close()
        if manifest.get("solver_backend_requested") != "gpu" or manifest.get("status") != "completed":
            raise RuntimeError(f"condition {label} did not complete on requested GPU solver")
    return outputs


def make_columns(runs: dict[str, tuple[dict, dict[str, np.ndarray]]], writer) -> dict:
    registry = json.loads(NEURONS.read_text())["neurons"]
    index = {n["name"]: int(n["index"]) for n in registry}
    first = runs["A"][1]
    time_s = first["time_s"]
    n = len(time_s)
    cols: dict[str, np.ndarray] = {}

    for label, (_manifest, d) in runs.items():
        if len(d["time_s"]) != n or not np.allclose(d["time_s"], time_s, atol=1e-12, rtol=0):
            raise RuntimeError(f"time axis mismatch in condition {label}")
        v, vth, gate = d["voltage_mV"], d["threshold_mV"], d["synaptic_gate"]
        for cell in CELLS:
            i = index[cell]
            cols[f"{label}.{cell}.V_mV"] = v[:, i]
            cols[f"{label}.{cell}.Vth_mV"] = vth[:, i]
            cols[f"{label}.{cell}.V_minus_Vth_mV"] = v[:, i] - vth[:, i]
            cols[f"{label}.{cell}.gate"] = gate[:, i]
            cols[f"{label}.{cell}.I_external_pA"] = d["input_current_pA"][:, i]
        cols[f"{label}.q_head"] = d["sensory_q"]
        cols[f"{label}.adaptation"] = d["sensory_adaptation"]
        cols[f"{label}.I_sensory_ASHL_pA"] = d["sensory_current_pA"][:, 0]
        cols[f"{label}.I_sensory_ASHR_pA"] = d["sensory_current_pA"][:, 1]
        cols[f"{label}.head_x_native"] = d["x_body_native"][:, 0]
        cols[f"{label}.head_y_native"] = d["y_body_native"][:, 0]
        cols[f"{label}.COM_x_native"] = d["center_of_mass_native"][:, 0]
        cols[f"{label}.COM_y_native"] = d["center_of_mass_native"][:, 1]
        axis = d["current_body_axis_unit"]
        delta = np.diff(d["center_of_mass_native"], axis=0)
        mid_axis = axis[:-1] + axis[1:]
        mid_axis /= np.linalg.norm(mid_axis, axis=1)[:, None]
        speed = np.full(n, np.nan)
        speed[:-1] = np.einsum("ij,ij->i", delta, mid_axis) / (DT * float(d["body_length_native"]) if "body_length_native" in d else DT)
        # body_length_native is kept in run_manifest; set physical normalization below.
        speed[:-1] /= float(runs[label][0]["body_length_native"])
        cols[f"{label}.current_axis_speed_BL_s"] = speed
        cols[f"{label}.mean_abs_curvature_native_inv"] = np.mean(np.abs(d["curvature_native_inverse_length"]), axis=1)
        cols[f"{label}.muscle_input_mean"] = np.mean(d["muscle_input_native"], axis=1)
        cols[f"{label}.muscle_activity_mean"] = np.mean(d["muscle_activity_native"], axis=1)
        cols[f"{label}.muscle_force_mean"] = np.mean(d["muscle_force_native"], axis=1)
        path = d["sensory_path_edge_current_pA"]
        edges = runs[label][0].get("sensory_pathway_current_diagnostic", {}).get("chemical_edge_source_target", [])
        for j, edge in enumerate(edges):
            cols[f"{label}.Iedge_{edge[0]}_to_{edge[1]}_pA"] = path[:, j]
        receptor = runs[label][0].get("receptor_edge_models", [])
        for j, edge in enumerate(receptor):
            suffix = f"{edge['source']}_to_{edge['target']}"
            cols[f"{label}.receptor_{suffix}.GLR1_state"] = d["m1_glr1_receptor_state"][:, j]
            cols[f"{label}.receptor_{suffix}.GLR5_state"] = d["m1_glr5_receptor_state"][:, j]
            cols[f"{label}.receptor_{suffix}.original_I_pA"] = d["m1_original_edge_current_pA"][:, j]
            cols[f"{label}.receptor_{suffix}.replaced_I_pA"] = d["m1_replaced_edge_current_pA"][:, j]

    writer.writerow(["time_s", *cols.keys()])
    for row in range(n):
        writer.writerow([f"{time_s[row]:.3f}", *(f"{np.asarray(v)[row]:.17g}" for v in cols.values())])
    return {"time_s": time_s, "columns": cols, "cell_index": index}


def summarize(runs, assembled):
    t, cols = assembled["time_s"], assembled["columns"]
    metrics = {}
    for label, title, _mellem, _m1 in ARMS:
        speed = cols[f"{label}.current_axis_speed_BL_s"]
        q = cols[f"{label}.q_head"]
        late = (t >= 14.0) & (t <= 22.0)
        metrics[label] = {
            "title": title,
            "q_mean_8_22": float(np.mean(q[(t >= 8) & (t <= 22)])),
            "q_mean_14_22": float(np.mean(q[late])),
            "q_integral_8_22_qs": float(np.trapezoid(q[(t >= 8) & (t <= 22)], t[(t >= 8) & (t <= 22)])),
            "high_q_fraction_14_22": float(np.mean(q[late] >= 0.5)),
            "axis_speed_mean_14_22_BL_s": float(np.nanmean(speed[late])),
            "backward_fraction_14_22": float(np.nanmean(speed[late] < -1e-5)),
            "forward_fraction_14_22": float(np.nanmean(speed[late] > 1e-5)),
            "q_change_8_to_22": float(q[np.searchsorted(t, 22)] - q[np.searchsorted(t, 8)]),
            "max_abs_axis_speed_BL_s": float(np.nanmax(np.abs(speed))),
            "max_abs_curvature_native_inv": float(np.max(cols[f"{label}.mean_abs_curvature_native_inv"])),
            "ASHL_sensory_current_mean_8_22_pA": float(np.mean(cols[f"{label}.I_sensory_ASHL_pA"][(t >= 8) & (t <= 22)])),
            "ASHL_gate_mean_8_22": float(np.mean(cols[f"{label}.ASHL.gate"][(t >= 8) & (t <= 22)])),
            "AVA_gate_mean_8_22": float(np.mean(np.vstack([cols[f"{label}.AVAL.gate"], cols[f"{label}.AVAR.gate"]])[:, (t >= 8) & (t <= 22)])),
            "AIB_gate_mean_8_22": float(np.mean(np.vstack([cols[f"{label}.AIBL.gate"], cols[f"{label}.AIBR.gate"]])[:, (t >= 8) & (t <= 22)])),
            "body_curvature_mean_8_22_native_inv": float(np.mean(cols[f"{label}.mean_abs_curvature_native_inv"][(t >= 8) & (t <= 22)])),
        }
        target_edges = runs[label][0].get("receptor_edge_models", [])
        edge_deltas = []
        for j, edge in enumerate(target_edges):
            suffix = f"{edge['source']}_to_{edge['target']}"
            edge_deltas.append(np.abs(
                runs[label][1]["m1_replaced_edge_current_pA"][:, j] -
                runs[label][1]["m1_original_edge_current_pA"][:, j]))
        metrics[label]["receptor_edge_current_delta_meanabs_pA"] = (
            float(np.mean(np.stack(edge_deltas))) if edge_deltas else 0.0)
        metrics[label]["receptor_edge_current_delta_maxabs_pA"] = (
            float(np.max(np.stack(edge_deltas))) if edge_deltas else 0.0)
        if label != "A":
            cell_v = [np.abs(cols[f"{label}.{cell}.V_mV"] - cols[f"A.{cell}.V_mV"]) for cell in CELLS]
            cell_gate = [np.abs(cols[f"{label}.{cell}.gate"] - cols[f"A.{cell}.gate"]) for cell in CELLS]
            metrics[label]["selected_cell_V_delta_maxabs_mV"] = float(np.max(np.stack(cell_v)))
            metrics[label]["selected_cell_gate_delta_maxabs"] = float(np.max(np.stack(cell_gate)))
            metrics[label]["muscle_activity_delta_meanabs"] = float(np.mean(np.abs(
                cols[f"{label}.muscle_activity_mean"] - cols["A.muscle_activity_mean"])))
            metrics[label]["axis_speed_delta_meanabs_BL_s"] = float(np.nanmean(np.abs(
                cols[f"{label}.current_axis_speed_BL_s"] - cols["A.current_axis_speed_BL_s"])))
    return metrics


def render_gif(path: Path, runs, assembled):
    t = assembled["time_s"]
    # One frame per 0.1 s gives exactly 10 fps and uses unsmoothed body coordinates.
    frame_idx = np.arange(0, len(t), max(1, round(0.1 / DT)))
    datasets = [runs[label][1] for label, *_ in ARMS]
    all_x = np.concatenate([d["x_body_native"].ravel() for d in datasets])
    all_y = np.concatenate([d["y_body_native"].ravel() for d in datasets])
    padx = max(0.5, (all_x.max() - all_x.min()) * 0.08)
    pady = max(0.5, (all_y.max() - all_y.min()) * 0.15)
    extent = (all_x.min() - padx, all_x.max() + padx, all_y.min() - pady, all_y.max() + pady)
    xg = np.linspace(extent[0], extent[1], 80)
    yg = np.linspace(extent[2], extent[3], 80)
    xx, yy = np.meshgrid(xg, yg)
    field = 1.0 / (1.0 + np.exp(-((FIELD_NORMAL[0] * xx + FIELD_NORMAL[1] * yy - FIELD_BOUNDARY) / FIELD_WIDTH)))
    jp = FontProperties(fname=str(FONT))
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), constrained_layout=True)
    axes = axes.ravel()
    lines, heads, labels = [], [], []
    for ax, (label, title, mellem, m1), d in zip(axes, ARMS, datasets):
        ax.contourf(xx, yy, field, levels=np.linspace(0, 1, 11), cmap="YlOrRd", alpha=0.24)
        (line,) = ax.plot([], [], color="#163a63", linewidth=2.5)
        (head,) = ax.plot([], [], marker="o", color="#007c91", markersize=6)
        text = ax.text(0.02, 0.98, "", transform=ax.transAxes, ha="left", va="top", fontproperties=jp, fontsize=10,
                       bbox={"facecolor": "white", "alpha": 0.8, "edgecolor": "none"})
        ax.set_xlim(extent[0], extent[1]); ax.set_ylim(extent[2], extent[3]); ax.set_aspect("equal", adjustable="box")
        ax.set_title(f"{label}：{title}", fontproperties=jp, fontsize=12)
        ax.set_xlabel("x（Cook/PPC座標）", fontproperties=jp); ax.set_ylabel("y（Cook/PPC座標）", fontproperties=jp)
        lines.append(line); heads.append(head); labels.append(text)

    def update(frame_no):
        k = int(frame_idx[frame_no])
        for i, ((label, _title, mellem, m1), d) in enumerate(zip(ARMS, datasets)):
            x, y = d["x_body_native"][k], d["y_body_native"][k]
            lines[i].set_data(x, y); heads[i].set_data([x[0]], [y[0]])
            q = float(d["sensory_q"][k])
            labels[i].set_text(f"t={t[k]:.1f} s　q(head)={q:.3f}\nMellem={'ON' if mellem else 'OFF'}　M1={'ON' if m1 else 'OFF'}")
        return [*lines, *heads, *labels]

    anim = FuncAnimation(fig, update, frames=len(frame_idx), interval=100, blit=False)
    anim.save(path, writer=PillowWriter(fps=10), dpi=120)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="results/sensory_frontend_mellem_m1_20261204")
    parser.add_argument("--scratch", default=None, help="resume from a previously retained scratch run")
    args = parser.parse_args()
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    if out.exists():
        raise FileExistsError(out)
    scratch = Path(args.scratch) if args.scratch else Path(tempfile.mkdtemp(prefix="sensory_mellem_m1_"))
    scratch.mkdir(parents=True, exist_ok=True)
    deliverables = scratch / "deliverables"
    if deliverables.exists():
        shutil.rmtree(deliverables)
    deliverables.mkdir()
    try:
        runs = run_arms(scratch / "runs")
        with (deliverables / "data.csv").open("w", newline="") as f:
            writer = csv.writer(f)
            assembled = make_columns(runs, writer)
        metrics = summarize(runs, assembled)
        render_gif(deliverables / "result.gif", runs, assembled)
    except Exception:
        print(f"Incomplete run scratch retained at {scratch}", flush=True)
        raise

    a = runs["A"][0]
    b = runs["D"][0]
    report = [
        "# 感覚入力から回避行動まで：W-N02/N03＋Mellem＋M1",
        "",
        "## 条件と実装",
        "",
        f"- Cook/PPC閉ループ、GPU神経solver、seed {SEED}、{DURATION:.0f}秒、標準許容差、dt={DT:.2f}秒。身体・PPC方程式と回路係数は固定。",
        f"- 全条件でW-N02/N03感覚入口ON：{a['environment_field']['adapter_equation']}。局所qはライブの未平滑化頭部位置から各結合段で再計算。感覚電流はASH外部入力へ1回加算し、全条件でVthにも含めた。",
        f"- 共通入力は公式gentle posterior touch preset（SHA256 `{a['input_preset_sha256']}`）。前進開始入力はこのpreset配列をそのまま使用し、22秒までゼロ埋め。初期状態hash `{a['initial_state_sha256']}`。",
        f"- 場：q=logistic((−x_head−{FIELD_BOUNDARY})/{FIELD_WIDTH})、感覚電流gain 5 pA/cell。場・感覚換算はW-N03既存条件を維持し、電流換算は未校正。",
        "- 後退／旋回FSM、方向操舵、閾値除外、感覚倍率診断はOFF。Aは追加モジュールなし、BはMellemのみ、CはM1のみ、Dは両方ON。",
        "- MellemはCookの既存ASH→AVA辺を置換してfast linear receptor proxyを作用。GLR-1/2関係は鼻接触・ASH活性化文脈の報告に基づき、受容体動態・線形ゲート・0.15秒・保持 conductance・0mVは実装仮定。",
        "- M1は既存ASH→AIB辺を一度置換し、GLR-1/GLR-5の速い／遅い状態を接続。Zou et al. 2018のキニーネ条件に根拠を限定する。他物質への適用、Hill形、時定数、重みは仮定で、今回の忌避物質に対する生理学的妥当性や校正を示さない。",
        "- Cookで置換した既存辺：ASHL→AVAL、ASHL→AVAR、ASHR→AVAR（Mellem）；ASHL→AIBL、ASHR→AIBR（M1）。左右・対象は細胞台帳名から解決し、存在するCook辺のみを置換。両者を同時ONにしても辺は重複しない。",
        "- Mellem代理受容体：τ=0.15秒、GLR-1重み1、線形gate、GLR-5重み0。M1：τ1=0.15秒、τ5=1.5秒、重み0.7/0.3、GLR-1はdrive/(0.25+drive)、GLR-5はHill型。全て未校正のモデル仮定。最終GPU実行前に、2面Cook行列のconductance/reversal索引を対象辺とassert照合した。",
        "- 関連する一次資料：[Mellem et al. 2002](https://doi.org/10.1016/S0896-6273(02)01004-2)、[Piggott et al. 2011](https://doi.org/10.1016/j.neuron.2011.03.001)、[Zou et al. 2018](https://doi.org/10.1016/j.neuron.2018.08.004)。",
        "",
        "## 条件ごとの観測（14–22秒）",
        "",
        "| 条件 | q平均 | q≥0.5割合 | 現在体軸速度平均 (BL/s) | 後退割合 | 前進割合 | 8→22秒 Δq |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for label, *_ in ARMS:
        m = metrics[label]
        report.append(f"| {label} | {m['q_mean_14_22']:.4f} | {m['high_q_fraction_14_22']:.3f} | {m['axis_speed_mean_14_22_BL_s']:.4f} | {m['backward_fraction_14_22']:.3f} | {m['forward_fraction_14_22']:.3f} | {m['q_change_8_to_22']:+.4f} |")
    report += [
        "",
        "## 伝達差と運動差（Aとの差）",
        "",
        "| 条件 | 置換辺電流差 mean abs (pA) | 選定細胞V差 max abs (mV) | ゲート差 max abs | 筋活動平均差 | 現在体軸速度差 mean abs (BL/s) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for label in ("B", "C", "D"):
        m = metrics[label]
        report.append(f"| {label} | {m['receptor_edge_current_delta_meanabs_pA']:.6g} | {m['selected_cell_V_delta_maxabs_mV']:.6g} | {m['selected_cell_gate_delta_maxabs']:.6g} | {m['muscle_activity_delta_meanabs']:.6g} | {m['axis_speed_delta_meanabs_BL_s']:.6g} |")
    report += [
        "",
        "## 行動判定",
        "",
        f"Mellem単独B・M1単独C・統合Dはいずれも現在体軸速度が主に正で、後退割合はA={metrics['A']['backward_fraction_14_22']:.3f}、B={metrics['B']['backward_fraction_14_22']:.3f}、C={metrics['C']['backward_fraction_14_22']:.3f}、D={metrics['D']['backward_fraction_14_22']:.3f}。持続的な後退への切替は確認しなかった。",
        f"Aの14–22秒q平均は{metrics['A']['q_mean_14_22']:.4f}、高濃度側(q≥0.5)滞在率は{metrics['A']['high_q_fraction_14_22']:.3f}。B/C/Dはq平均{metrics['B']['q_mean_14_22']:.4f}/{metrics['C']['q_mean_14_22']:.4f}/{metrics['D']['q_mean_14_22']:.4f}、高q滞在率{metrics['B']['high_q_fraction_14_22']:.3f}/{metrics['C']['high_q_fraction_14_22']:.3f}/{metrics['D']['high_q_fraction_14_22']:.3f}となり、この配置・seedでは追加モジュール条件の曝露指標は対照より高かった。",
        "qはAを含む全条件で8秒から22秒へ低下した。したがって低濃度側への移動は基盤の前進でも生じており、追加モジュールによる回避とは判定しない。M1/Mellemはエッジ電流、選定神経、筋活動、軌跡に差を生じさせたが、低濃度曝露の抑制にはつながらなかった。",
        "",
        "## 判定",
        "",
        "各段の伝達量・V/Vth/V−Vth・ゲート、ASH→AVA/AIBエッジの元／置換電流、筋集約量、未平滑化身体座標、q・適応・感覚電流・現在体軸速度は `data.csv` に同一時間軸で保存した。動画は10 fps、全条件で同縮尺。",
        "後退・方向変化・q低下・高濃度曝露を別々に評価する。統合条件のq曝露が対照より下がらない場合、回避成立とはしない。単一seedでの観測で、忌避行動完成や一般化を意味しない。",
        "W-N02/N03の場・感覚換算とM1/Mellemの追加作用がどの段まで到達したかを、記録時系列とともに評価した。M1結果はキニーネ知見の他物質適用仮説、Mellemも受容体動態・写像仮説を含む。",
        "",
        "## 実行追跡",
        "",
        f"- Python runner SHA256: `{a['runner_source_sha256']}`; Julia: `{a['julia_runtime']}`; GPU solver metadata: `{a.get('solver_metadata')}`。",
        f"- PPC/GPU solver source SHA256: `{a['ppc_source_sha256']}`; chemical current source SHA256: `{a['network_interactions_source_sha256']}`; Odor sensory component SHA256: `{a['odor_sensory_component_sha256']}`。",
        f"- GPU allocation `{os.environ.get('SLURM_JOB_ID', 'recorded in launch context')}`: CUDA neural solver + CPU body ODE/PPC 10 ms coupling。A–Dの実効入力hash一致: `{len({runs[x][0]['effective_input_sha256'] for x in runs}) == 1}`; 初期状態hash一致: `{len({runs[x][0]['initial_state_sha256'] for x in runs}) == 1}`。",
        "- CSVには各runのモジュール状態・実効指標を全時刻保存。今回の成果物ディレクトリは report.md、data.csv、result.gif の3ファイル。",
    ]
    (deliverables / "report.md").write_text("\n".join(report) + "\n")
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(deliverables), str(out))
    shutil.rmtree(scratch)
    print(json.dumps({"out": str(out), "metrics": metrics, "files": sorted(p.name for p in out.iterdir())}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
