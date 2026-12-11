"""Compare the integrated W-N02/03+Mellem+M1 model at 1x vs 500x sensory current."""
from __future__ import annotations

import argparse
import csv
import json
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
BASELINE = ROOT / "results/sensory_frontend_mellem_m1_20261204/data.csv"
FONT = ROOT / "fundamental/worm/assets/ipag.ttf"
OUT_DEFAULT = "results/sensory_frontend_mellem_m1_500x_20261204"
SEED, DURATION, DT = 8202027, 22.0, 0.01
SCALE, FIELD_BOUNDARY, FIELD_WIDTH = 500.0, 1.5, 2.0
CELLS = ["ASHL", "ASHR", "AIBL", "AIBR", "AVAL", "AVAR", "AVBL", "AVBR",
         "RIAL", "RIAR", "RIVL", "RIVR", "VB01", "VD01"]


def execute_run(out: Path, scratch: Path) -> tuple[dict, dict[str, np.ndarray]]:
    run_out = scratch / "run_500x"
    cmd = [
        str(RUNNER), "--input", "gentle_posterior_touch", "--duration-s", str(DURATION),
        "--seed", str(SEED), "--field-mode", "smooth_boundary",
        "--field-width-native", str(FIELD_WIDTH), "--field-boundary-native", str(FIELD_BOUNDARY),
        "--field-normal-x", "-1", "--field-normal-y", "0", "--sensory-gain-pA", "5.0",
        "--sensory-adapter", "odor_module", "--sensory-threshold-mode", "include",
        "--record-sensory-pathway-currents", "--mellem-ash-ava-adapter", "--m1-glr-adapter",
        "--allow-live-sensory-scale-diagnostic", "--sensory-current-scale", str(SCALE),
        "--solver-backend", "gpu", "--out", str(run_out),
    ]
    log_path = scratch / "run_500x.log"
    with log_path.open("w") as log:
        p = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    if p.returncode:
        tail = log_path.read_text(errors="replace")[-16000:]
        raise RuntimeError(f"GPU 500x run failed (exit={p.returncode}):\n{tail}")
    manifest = json.loads((run_out / "run_manifest.json").read_text())
    if manifest.get("status") != "completed" or manifest.get("solver_backend_requested") != "gpu":
        raise RuntimeError("500x run did not complete with GPU solver")
    if manifest.get("initial_state_sha256") != "97cf40dc3ac3c58a91411d6ec3e651072b86e18bf64d1ce22fded7febfbd64df":
        raise RuntimeError("initial state does not match the saved 1x comparison")
    with np.load(run_out / "timeseries.npz") as z:
        arrays = {k: z[k] for k in z.files}
    return manifest, arrays


def load_baseline() -> tuple[list[str], dict[str, np.ndarray]]:
    if not BASELINE.is_file():
        raise FileNotFoundError(f"saved 1x D comparison not found: {BASELINE}")
    with BASELINE.open(newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        cols = reader.fieldnames
    result: dict[str, np.ndarray] = {}
    for name in cols:
        if name.startswith("D.") or name == "time_s":
            key = "1x." + name[2:] if name.startswith("D.") else name
            result[key] = np.asarray([float(row[name]) for row in rows], dtype=float)
    return list(result), result


def series_500x(manifest, d) -> dict[str, np.ndarray]:
    index = {n["name"]: int(n["index"]) for n in json.loads(NEURONS.read_text())["neurons"]}
    out: dict[str, np.ndarray] = {"time_s": np.asarray(d["time_s"])}
    for cell in CELLS:
        j = index[cell]
        out[f"500x.{cell}.V_mV"] = d["voltage_mV"][:, j]
        out[f"500x.{cell}.Vth_mV"] = d["threshold_mV"][:, j]
        out[f"500x.{cell}.V_minus_Vth_mV"] = d["voltage_mV"][:, j] - d["threshold_mV"][:, j]
        out[f"500x.{cell}.gate"] = d["synaptic_gate"][:, j]
        out[f"500x.{cell}.I_external_pA"] = d["input_current_pA"][:, j]
    out["500x.q_head"] = d["sensory_q"]
    out["500x.adaptation"] = d["sensory_adaptation"]
    out["500x.I_sensory_ASHL_pA"] = d["sensory_current_pA"][:, 0]
    out["500x.I_sensory_ASHR_pA"] = d["sensory_current_pA"][:, 1]
    out["500x.head_x_native"] = d["x_body_native"][:, 0]
    out["500x.head_y_native"] = d["y_body_native"][:, 0]
    out["500x.COM_x_native"] = d["center_of_mass_native"][:, 0]
    out["500x.COM_y_native"] = d["center_of_mass_native"][:, 1]
    axis = d["current_body_axis_unit"]
    delta = np.diff(d["center_of_mass_native"], axis=0)
    mid_axis = axis[:-1] + axis[1:]
    mid_axis /= np.linalg.norm(mid_axis, axis=1)[:, None]
    speed = np.full(len(axis), np.nan)
    speed[:-1] = np.einsum("ij,ij->i", delta, mid_axis) / (DT * float(manifest["body_length_native"]))
    out["500x.current_axis_speed_BL_s"] = speed
    out["500x.mean_abs_curvature_native_inv"] = np.mean(np.abs(d["curvature_native_inverse_length"]), axis=1)
    out["500x.muscle_input_mean"] = np.mean(d["muscle_input_native"], axis=1)
    out["500x.muscle_activity_mean"] = np.mean(d["muscle_activity_native"], axis=1)
    out["500x.muscle_force_mean"] = np.mean(d["muscle_force_native"], axis=1)
    path_cfg = manifest.get("sensory_pathway_current_diagnostic") or {}
    for j, cell in enumerate(path_cfg.get("cells", [])):
        out[f"500x.{cell}.Ichemical_pA"] = d["sensory_path_cell_chemical_current_pA"][:, j]
        out[f"500x.{cell}.Igap_pA"] = d["sensory_path_cell_gap_current_pA"][:, j]
    for j, (src, dst) in enumerate(path_cfg.get("chemical_edge_source_target", [])):
        out[f"500x.Iedge_{src}_to_{dst}_pA"] = d["sensory_path_edge_current_pA"][:, j]
    for j, edge in enumerate(manifest.get("receptor_edge_models", [])):
        suffix = f"{edge['source']}_to_{edge['target']}"
        out[f"500x.receptor_{suffix}.GLR1_state"] = d["m1_glr1_receptor_state"][:, j]
        out[f"500x.receptor_{suffix}.GLR5_state"] = d["m1_glr5_receptor_state"][:, j]
        out[f"500x.receptor_{suffix}.original_I_pA"] = d["m1_original_edge_current_pA"][:, j]
        out[f"500x.receptor_{suffix}.replaced_I_pA"] = d["m1_replaced_edge_current_pA"][:, j]
    for j in range(d["x_body_native"].shape[1]):
        out[f"500x.body_point_{j:02d}.x_native"] = d["x_body_native"][:, j]
        out[f"500x.body_point_{j:02d}.y_native"] = d["y_body_native"][:, j]
    return out


def summarize(series, baseline, one_x_columns):
    t = series["time_s"]
    m = {}
    for label, d in (("1x", baseline), ("500x", series)):
        q = d[f"{label}.q_head"]
        v = d[f"{label}.current_axis_speed_BL_s"]
        mask = (t >= 14) & (t <= 22)
        mask8 = (t >= 8) & (t <= 22)
        m[label] = {
            "q_mean_14_22": float(np.mean(q[mask])),
            "high_q_fraction_14_22": float(np.mean(q[mask] >= 0.5)),
            "q_integral_8_22_qs": float(np.trapezoid(q[mask8], t[mask8])),
            "mean_axis_speed_14_22_BL_s": float(np.nanmean(v[mask])),
            "backward_fraction_14_22": float(np.nanmean(v[mask] < -1e-5)),
            "forward_fraction_14_22": float(np.nanmean(v[mask] > 1e-5)),
            "q_change_8_22": float(q[np.searchsorted(t, 22)] - q[np.searchsorted(t, 8)]),
            "ASHL_sensory_current_mean_8_22_pA": float(np.mean(d[f"{label}.I_sensory_ASHL_pA"][mask8])),
            "ASHL_gate_mean_8_22": float(np.mean(d[f"{label}.ASHL.gate"][mask8])),
            "AVA_gate_mean_8_22": float(np.mean(np.vstack([d[f"{label}.AVAL.gate"], d[f"{label}.AVAR.gate"]])[:, mask8])),
            "AIB_gate_mean_8_22": float(np.mean(np.vstack([d[f"{label}.AIBL.gate"], d[f"{label}.AIBR.gate"]])[:, mask8])),
        }
    # Summarize observable path changes while excluding the unrecorded full 279-cell array.
    vdiff = [np.abs(series[f"500x.{c}.V_mV"] - baseline[f"1x.{c}.V_mV"]) for c in CELLS]
    gdiff = [np.abs(series[f"500x.{c}.gate"] - baseline[f"1x.{c}.gate"]) for c in CELLS]
    m["delta"] = {
        "selected_V_max_abs_mV": float(np.max(np.stack(vdiff))),
        "selected_gate_max_abs": float(np.max(np.stack(gdiff))),
        "mean_abs_muscle_activity": float(np.mean(np.abs(series["500x.muscle_activity_mean"] - baseline["1x.muscle_activity_mean"]))),
        "mean_abs_axis_speed_BL_s": float(np.nanmean(np.abs(series["500x.current_axis_speed_BL_s"] - baseline["1x.current_axis_speed_BL_s"]))),
        "sensory_current_max_abs_pA": float(np.max(np.abs(series["500x.I_sensory_ASHL_pA"]))),
    }
    return m


def render_gif(path, d):
    t = d["time_s"]
    idx = np.arange(0, len(t), 10)
    x = d["x_body_native"]
    y = d["y_body_native"]
    xmin, xmax = float(np.min(x)), float(np.max(x))
    ymin, ymax = float(np.min(y)), float(np.max(y))
    padx, pady = max(0.5, (xmax-xmin)*0.08), max(0.5, (ymax-ymin)*0.14)
    extent = (xmin-padx, xmax+padx, ymin-pady, ymax+pady)
    xx, yy = np.meshgrid(np.linspace(extent[0], extent[1], 80), np.linspace(extent[2], extent[3], 80))
    qfield = 1 / (1 + np.exp(-((-xx - FIELD_BOUNDARY) / FIELD_WIDTH)))
    font = FontProperties(fname=str(FONT))
    fig, ax = plt.subplots(figsize=(12, 8), constrained_layout=True)
    ax.contourf(xx, yy, qfield, levels=np.linspace(0, 1, 11), cmap="YlOrRd", alpha=0.28)
    (line,) = ax.plot([], [], color="#163a63", linewidth=2.5)
    (head,) = ax.plot([], [], marker="o", color="#007c91", markersize=7)
    label = ax.text(0.02, 0.98, "", transform=ax.transAxes, ha="left", va="top", fontproperties=font, fontsize=16,
                    bbox={"facecolor":"white", "alpha":0.82, "edgecolor":"none"})
    ax.set_xlim(extent[0], extent[1]); ax.set_ylim(extent[2], extent[3]); ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("x（Cook/PPC座標）", fontproperties=font, fontsize=13)
    ax.set_ylabel("y（Cook/PPC座標）", fontproperties=font, fontsize=13)
    ax.set_title("感覚入力500倍・W-N02/N03＋Mellem＋M1（診断条件）", fontproperties=font, fontsize=18)

    def update(frame):
        k = int(idx[frame])
        line.set_data(x[k], y[k]); head.set_data([x[k, 0]], [y[k, 0]])
        label.set_text(f"t={t[k]:.1f} s　q(head)={d['sensory_q'][k]:.3f}\n入力scale=500×　後退・旋回制御なし")
        return line, head, label

    anim = FuncAnimation(fig, update, frames=len(idx), interval=100, blit=False)
    anim.save(path, writer=PillowWriter(fps=10), dpi=120)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT_DEFAULT)
    ap.add_argument("--reuse-run-dir", default=None, help="reuse a completed GPU run directory instead of rerunning")
    args = ap.parse_args()
    final = Path(args.out)
    if not final.is_absolute():
        final = ROOT / final
    if final.exists():
        raise FileExistsError(final)
    _, baseline = load_baseline()
    scratch = Path(tempfile.mkdtemp(prefix="sensory_current_500x_"))
    stage = scratch / "deliverables"
    stage.mkdir()
    try:
        if args.reuse_run_dir:
            run_out = Path(args.reuse_run_dir)
            manifest = json.loads((run_out / "run_manifest.json").read_text())
            if manifest.get("status") != "completed" or manifest.get("solver_backend_requested") != "gpu":
                raise RuntimeError("reused run is not a completed GPU run")
            if manifest.get("initial_state_sha256") != "97cf40dc3ac3c58a91411d6ec3e651072b86e18bf64d1ce22fded7febfbd64df":
                raise RuntimeError("reused run initial state does not match saved 1x comparison")
            with np.load(run_out / "timeseries.npz") as z:
                raw = {k: z[k] for k in z.files}
        else:
            manifest, raw = execute_run(final, scratch)
        one_x_dcols = {k: v for k, v in baseline.items() if k.startswith("1x.")}
        new = series_500x(manifest, raw)
        t = np.asarray(raw["time_s"])
        if not np.allclose(t, baseline["time_s"], atol=1e-12, rtol=0):
            raise RuntimeError("1x and 500x time axes differ")
        series = {**new}
        metrics = summarize(series, baseline, one_x_dcols)
        columns = ["time_s", *one_x_dcols.keys(), *(k for k in series if k != "time_s")]
        with (stage / "data.csv").open("w", newline="") as f:
            w = csv.writer(f); w.writerow(columns)
            for i in range(len(t)):
                w.writerow([f"{t[i]:.3f}", *(f"{one_x_dcols[k][i]:.17g}" for k in one_x_dcols),
                            *(f"{series[k][i]:.17g}" for k in series if k != "time_s")])
        render_gif(stage / "result.gif", raw)
        lowhash = manifest["initial_state_sha256"]
        preset_hash = manifest["input_preset_sha256"]
        m1 = metrics["1x"]; m500 = metrics["500x"]; delta = metrics["delta"]
        report = [
            "# 感覚電流500倍の診断比較",
            "",
            "## 条件",
            "",
            f"- 1倍対照は保存済み統合D（{BASELINE.relative_to(ROOT)}）を再利用。新規500倍条件は同じCook/PPC、seed {SEED}、22秒、dt={DT:.2f}秒、標準許容差、GPU allocation `{os.environ.get('SLURM_JOB_ID','unknown')}` で実行。",
            f"- 初期状態hashは対照と一致（`{lowhash}`）。公式gentle posterior touch preset hashは`{preset_hash}`。presetは同一、前進開始入力後の追加刺激はなし。",
            "- W-N02/N03場・適応・ASH感覚応答、Mellem ASH→AVA、M1 ASH→AIBをON。M1/Mellemの係数、身体・PPC式、場配置、閾値方針（感覚電流をVth計算に含む）は1倍対照から変更せず、感覚電流にだけ×500を適用。",
            "- 500倍は`--allow-live-sensory-scale-diagnostic`で有効にした入力感度診断。生理学的な電流換算や増幅機構を表さない。物質・qから電流への変換も未校正。後退／旋回FSMと方向操舵はOFF。",
            "- 解析窓14–22秒は開始preset（最終非ゼロ6.75秒、配列長13.99秒）が終わった後。現在体軸速度はその時点の体軸へ投影。",
            "",
            "## 14–22秒の比較",
            "",
            "| 条件 | q平均 | q≥0.5割合 | 現在体軸速度平均 (BL/s) | 後退割合 | 前進割合 | 8–22秒 q積分 |",
            "|---|---:|---:|---:|---:|---:|---:|",
            f"| 1×（保存D） | {m1['q_mean_14_22']:.4f} | {m1['high_q_fraction_14_22']:.3f} | {m1['mean_axis_speed_14_22_BL_s']:.4f} | {m1['backward_fraction_14_22']:.3f} | {m1['forward_fraction_14_22']:.3f} | {m1['q_integral_8_22_qs']:.4f} |",
            f"| 500× | {m500['q_mean_14_22']:.4f} | {m500['high_q_fraction_14_22']:.3f} | {m500['mean_axis_speed_14_22_BL_s']:.4f} | {m500['backward_fraction_14_22']:.3f} | {m500['forward_fraction_14_22']:.3f} | {m500['q_integral_8_22_qs']:.4f} |",
            "",
            "## 伝達・行動の範囲",
            "",
            f"- ASHLの感覚電流は500倍条件で最大絶対値{delta['sensory_current_max_abs_pA']:.6g} pA。選定細胞では最大|ΔV|={delta['selected_V_max_abs_mV']:.6g} mV、最大|Δgate|={delta['selected_gate_max_abs']:.6g}、筋活動平均絶対差={delta['mean_abs_muscle_activity']:.6g}、現在体軸速度の平均絶対差={delta['mean_abs_axis_speed_BL_s']:.6g} BL/s。詳細なASH/AIB/AVA・Vth・gate・受容体辺電流・筋・未平滑化身体座標はdata.csv。",
            f"- 1×から500×への14–22秒q平均差は{m500['q_mean_14_22']-m1['q_mean_14_22']:+.4f}、高q滞在率差は{m500['high_q_fraction_14_22']-m1['high_q_fraction_14_22']:+.3f}。行動の判定はこの比較条件に限る。qが下がっても、1倍でも同様に下がるなら500倍による回避とはしない。",
            "- 500倍は診断上の倍率であり、実測・生理学的妥当性・他seedへの一般化を示さない。M1の忌避物質への適用はキニーネからの仮説、Mellemの受容体動態・電流写像も実装仮定。",
            "",
            "## 実行追跡",
            "",
            f"- Julia `{manifest['julia_runtime']['executable']}` ({manifest['julia_runtime']['version']}); GPU solver `{manifest.get('solver_metadata')}`。",
            f"- 500× run manifest: sensory scale={manifest['condition_derivation']['sensory_current_scale_diagnostic_only']}, `official_full_condition_reproduction={manifest['condition_derivation']['official_full_condition_reproduction']}`, runner SHA256 `{manifest['runner_source_sha256']}`。",
            "- GIFは500倍条件の22秒を10fps、1440×960で表示。今回の結果フォルダはreport.md、data.csv、result.gifの3ファイル。",
        ]
        (stage / "report.md").write_text("\n".join(report) + "\n")
        final.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(stage), str(final))
    except Exception:
        print(f"incomplete scratch retained at {scratch}", flush=True)
        raise
    shutil.rmtree(scratch)
    print(json.dumps({"out": str(final), "metrics": metrics, "files": sorted(p.name for p in final.iterdir())}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
