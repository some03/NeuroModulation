"""Run the A/B/C sensory-current 500x diagnostic and compare with saved 1x runs."""
from __future__ import annotations

import argparse
import csv
import json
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
BASELINE = ROOT / "results/sensory_frontend_mellem_m1_20261204/data.csv"
FONT = ROOT / "fundamental/worm/assets/ipag.ttf"
NEURONS = ROOT / "fundamental/worm/vendor/modWorm/neurons.json"
OUT_DEFAULT = "results/sensory_frontend_abc_500x_20261204"
EXPECTED_INITIAL = "97cf40dc3ac3c58a91411d6ec3e651072b86e18bf64d1ce22fded7febfbd64df"
SEED, DURATION, DT, SCALE = 8202027, 22.0, 0.01, 500.0
FIELD_BOUNDARY, FIELD_WIDTH = 1.5, 2.0
ARMS = {
    "A": ("感覚フロントエンドのみ", False, False),
    "B": ("感覚フロントエンド＋Mellem（ASH→AVA）", True, False),
    "C": ("感覚フロントエンド＋M1（ASH→AIB）", False, True),
}
CELLS = ["ASHL", "ASHR", "AIBL", "AIBR", "AVAL", "AVAR", "AVBL", "AVBR",
         "RIAL", "RIAR", "RIVL", "RIVR", "VB01", "VD01"]


def run_condition(label: str, scratch: Path):
    title, mellem, m1 = ARMS[label]
    out = scratch / label
    cmd = [str(RUNNER), "--input", "gentle_posterior_touch", "--duration-s", str(DURATION),
           "--seed", str(SEED), "--field-mode", "smooth_boundary", "--field-width-native", str(FIELD_WIDTH),
           "--field-boundary-native", str(FIELD_BOUNDARY), "--field-normal-x", "-1", "--field-normal-y", "0",
           "--sensory-gain-pA", "5.0", "--sensory-adapter", "odor_module", "--sensory-threshold-mode", "include",
           "--record-sensory-pathway-currents", "--allow-live-sensory-scale-diagnostic",
           "--sensory-current-scale", str(SCALE), "--solver-backend", "gpu", "--out", str(out)]
    if mellem:
        cmd.append("--mellem-ash-ava-adapter")
    if m1:
        cmd.append("--m1-glr-adapter")
    logpath = scratch / f"{label}.log"
    with logpath.open("w") as log:
        proc = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    if proc.returncode:
        raise RuntimeError(f"condition {label} failed (exit={proc.returncode}):\n{logpath.read_text(errors='replace')[-12000:]}")
    manifest = json.loads((out / "run_manifest.json").read_text())
    if manifest.get("status") != "completed" or manifest.get("solver_backend_requested") != "gpu":
        raise RuntimeError(f"condition {label} did not complete with GPU solver")
    if manifest.get("initial_state_sha256") != EXPECTED_INITIAL:
        raise RuntimeError(f"condition {label} initial state differs from saved 1x runs")
    with np.load(out / "timeseries.npz") as z:
        data = {k: z[k] for k in z.files}
    return title, manifest, data


def load_baseline():
    with BASELINE.open(newline="") as f:
        r = csv.DictReader(f)
        rows, names = list(r), r.fieldnames
    t = np.asarray([float(row["time_s"]) for row in rows])
    cols = {}
    for label in ARMS:
        prefix = label + "."
        for name in names:
            if name.startswith(prefix):
                cols[f"1x.{name}"] = np.asarray([float(row[name]) for row in rows])
    return t, cols


def make_columns(manifest, raw, label):
    registry = json.loads(NEURONS.read_text())["neurons"]
    indices = {n["name"]: int(n["index"]) for n in registry}
    out = {}
    for cell in CELLS:
        i = indices[cell]
        out[f"500x.{label}.{cell}.V_mV"] = raw["voltage_mV"][:, i]
        out[f"500x.{label}.{cell}.Vth_mV"] = raw["threshold_mV"][:, i]
        out[f"500x.{label}.{cell}.V_minus_Vth_mV"] = raw["voltage_mV"][:, i] - raw["threshold_mV"][:, i]
        out[f"500x.{label}.{cell}.gate"] = raw["synaptic_gate"][:, i]
        out[f"500x.{label}.{cell}.I_external_pA"] = raw["input_current_pA"][:, i]
    out[f"500x.{label}.q_head"] = raw["sensory_q"]
    out[f"500x.{label}.adaptation"] = raw["sensory_adaptation"]
    out[f"500x.{label}.I_sensory_ASHL_pA"] = raw["sensory_current_pA"][:, 0]
    out[f"500x.{label}.I_sensory_ASHR_pA"] = raw["sensory_current_pA"][:, 1]
    out[f"500x.{label}.head_x_native"] = raw["x_body_native"][:, 0]
    out[f"500x.{label}.head_y_native"] = raw["y_body_native"][:, 0]
    out[f"500x.{label}.COM_x_native"] = raw["center_of_mass_native"][:, 0]
    out[f"500x.{label}.COM_y_native"] = raw["center_of_mass_native"][:, 1]
    axis = raw["current_body_axis_unit"]
    delta = np.diff(raw["center_of_mass_native"], axis=0)
    mid = axis[:-1] + axis[1:]
    mid /= np.linalg.norm(mid, axis=1)[:, None]
    speed = np.full(len(axis), np.nan)
    speed[:-1] = np.einsum("ij,ij->i", delta, mid) / (DT * float(manifest["body_length_native"]))
    out[f"500x.{label}.current_axis_speed_BL_s"] = speed
    for n, key in (("muscle_input_mean", "muscle_input_native"), ("muscle_activity_mean", "muscle_activity_native"),
                   ("muscle_force_mean", "muscle_force_native")):
        out[f"500x.{label}.{n}"] = np.mean(raw[key], axis=1)
    for j, (src, dst) in enumerate((manifest.get("sensory_pathway_current_diagnostic") or {}).get("chemical_edge_source_target", [])):
        out[f"500x.{label}.Iedge_{src}_to_{dst}_pA"] = raw["sensory_path_edge_current_pA"][:, j]
    for j, edge in enumerate(manifest.get("receptor_edge_models", [])):
        suffix = f"{edge['source']}_to_{edge['target']}"
        for key, source in (("GLR1_state", "m1_glr1_receptor_state"), ("GLR5_state", "m1_glr5_receptor_state"),
                            ("original_I_pA", "m1_original_edge_current_pA"), ("replaced_I_pA", "m1_replaced_edge_current_pA")):
            out[f"500x.{label}.receptor_{suffix}.{key}"] = raw[source][:, j]
    for j in range(raw["x_body_native"].shape[1]):
        out[f"500x.{label}.body_point_{j:02d}.x_native"] = raw["x_body_native"][:, j]
        out[f"500x.{label}.body_point_{j:02d}.y_native"] = raw["y_body_native"][:, j]
    return out


def summarize(t, base, scaled, raw_by_label):
    result = {}
    mask = (t >= 14) & (t <= 22)
    mask8 = (t >= 8) & (t <= 22)
    for label in ARMS:
        result[label] = {}
        for kind, cols in (("1x", base), ("500x", scaled)):
            p = f"{kind}.{label}."
            q, v = cols[p + "q_head"], cols[p + "current_axis_speed_BL_s"]
            result[label][kind] = {
                "q_mean_14_22": float(np.mean(q[mask])),
                "q_integral_8_22_qs": float(np.trapezoid(q[mask8], t[mask8])),
                "high_q_fraction_14_22": float(np.mean(q[mask] >= .5)),
                "mean_axis_speed_14_22_BL_s": float(np.nanmean(v[mask])),
                "backward_fraction_14_22": float(np.nanmean(v[mask] < -1e-5)),
                "forward_fraction_14_22": float(np.nanmean(v[mask] > 1e-5)),
                "sensory_current_max_abs_pA": float(np.max(np.abs(cols[p + "I_sensory_ASHL_pA"]))),
                "q_change_8_22": float(q[-1] - q[np.searchsorted(t, 8)]),
            }
        max_v = -1.0
        max_g = 0.0
        for cell in CELLS:
            k = f"500x.{label}.{cell}.V_mV"
            if k in scaled:
                max_v = max(max_v, float(np.max(np.abs(scaled[k]))))
                g = f"500x.{label}.{cell}.gate"
                b = f"1x.{label}.{cell}.gate"
                max_g = max(max_g, float(np.max(np.abs(scaled[g] - base[b]))))
        result[label]["500x"]["selected_cells_max_abs_V_mV"] = max_v
        result[label]["500x"]["selected_cells_max_abs_gate_delta_vs_1x"] = max_g
        result[label]["500x"]["mean_abs_muscle_activity_delta_vs_1x"] = float(np.mean(np.abs(
            scaled[f"500x.{label}.muscle_activity_mean"] - base[f"1x.{label}.muscle_activity_mean"])))
        result[label]["500x"]["mean_abs_speed_delta_vs_1x_BL_s"] = float(np.nanmean(np.abs(
            scaled[f"500x.{label}.current_axis_speed_BL_s"] - base[f"1x.{label}.current_axis_speed_BL_s"])))
    return result


def make_gif(path, t, baseline, scaled, raws):
    idx = np.arange(0, len(t), 10)
    allx = np.concatenate([*([d["x_body_native"].ravel() for d in raws.values()]),
                           *([baseline[f"1x.{label}.head_x_native"] for label in ARMS])])
    ally = np.concatenate([*([d["y_body_native"].ravel() for d in raws.values()]),
                           *([baseline[f"1x.{label}.head_y_native"] for label in ARMS])])
    pad_x, pad_y = max(.5, np.ptp(allx)*.08), max(.5, np.ptp(ally)*.15)
    ext = (allx.min()-pad_x, allx.max()+pad_x, ally.min()-pad_y, ally.max()+pad_y)
    xx, yy = np.meshgrid(np.linspace(ext[0], ext[1], 70), np.linspace(ext[2], ext[3], 70))
    qf = 1/(1+np.exp(-((-xx-FIELD_BOUNDARY)/FIELD_WIDTH)))
    font = FontProperties(fname=str(FONT))
    fig, axes = plt.subplots(1, 3, figsize=(15, 6), constrained_layout=True)
    artists = []
    for ax, label in zip(axes, ARMS):
        ax.contourf(xx, yy, qf, levels=np.linspace(0, 1, 11), cmap="YlOrRd", alpha=.25)
        l0, = ax.plot([], [], color="#506070", linewidth=2, label="1倍（頭部軌跡）")
        l1, = ax.plot([], [], color="#b22222", linewidth=2, label="500倍（身体形状）")
        h0, = ax.plot([], [], "o", color="#506070", ms=5)
        h1, = ax.plot([], [], "o", color="#b22222", ms=5)
        tx = ax.text(.02, .98, "", transform=ax.transAxes, va="top", fontproperties=font, fontsize=10,
                     bbox={"facecolor":"white", "alpha":.82, "edgecolor":"none"})
        ax.set(xlim=ext[:2], ylim=ext[2:]); ax.set_aspect("equal", adjustable="box")
        ax.set_title(f"{label}：{ARMS[label][0]}", fontproperties=font, fontsize=12)
        ax.set_xlabel("x（Cook/PPC座標）", fontproperties=font); ax.set_ylabel("y（Cook/PPC座標）", fontproperties=font)
        ax.legend(loc="lower right", prop=font)
        artists.append((label, l0, l1, h0, h1, tx))
    def update(frame):
        k = int(idx[frame])
        out = []
        for label, l0, l1, h0, h1, tx in artists:
            r = raws[label]
            l0.set_data(baseline[f"1x.{label}.head_x_native"][:k+1], baseline[f"1x.{label}.head_y_native"][:k+1])
            x, y = r["x_body_native"][k], r["y_body_native"][k]
            l1.set_data(x, y)
            h0.set_data([baseline[f"1x.{label}.head_x_native"][k]], [baseline[f"1x.{label}.head_y_native"][k]])
            h1.set_data([x[0]], [y[0]])
            tx.set_text(f"t={t[k]:.1f}s　q 1×={baseline[f'1x.{label}.q_head'][k]:.3f} / 500×={r['sensory_q'][k]:.3f}")
            out.extend((l0,l1,h0,h1,tx))
        return out
    anim = FuncAnimation(fig, update, frames=len(idx), interval=100, blit=False)
    anim.save(path, writer=PillowWriter(fps=10), dpi=120)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT_DEFAULT)
    a = ap.parse_args()
    final = Path(a.out); final = final if final.is_absolute() else ROOT / final
    if final.exists():
        raise FileExistsError(final)
    t, baseline = load_baseline()
    scratch = Path(tempfile.mkdtemp(prefix="sensory_abc_500x_"))
    (scratch / "runs").mkdir()
    stage = scratch / "deliverables"; stage.mkdir()
    raws, manifests, scaled = {}, {}, {}
    try:
        for label in ARMS:
            title, manifests[label], raws[label] = run_condition(label, scratch / "runs")
            scaled.update(make_columns(manifests[label], raws[label], label))
            if not np.allclose(t, raws[label]["time_s"], atol=1e-12, rtol=0):
                raise RuntimeError(f"time axis mismatch for {label}")
        metrics = summarize(t, baseline, scaled, raws)
        data = {**baseline, **scaled}
        with (stage / "data.csv").open("w", newline="") as f:
            w = csv.writer(f); w.writerow(["time_s", *data])
            for i in range(len(t)):
                w.writerow([f"{t[i]:.3f}", *(f"{v[i]:.17g}" for v in data.values())])
        make_gif(stage / "result.gif", t, baseline, scaled, raws)
        first = manifests["A"]
        rows = ["# 感覚入力500倍：A/B/C比較", "", "## 条件", "",
                f"- 保存済み1倍A/B/Cを再利用し、500倍条件を同一seed {SEED}、同一初期状態、22秒、標準許容差、GPU solverで追加実行。初期状態hash `{first['initial_state_sha256']}`。",
                f"- 共通入力は公式gentle posterior touch preset SHA256 `{first['input_preset_sha256']}`。感覚フロントエンド、場、閾値方針、身体/PPC方程式は固定し、感覚電流スケールだけを500倍にした診断条件。",
                "- A=感覚フロントエンド、B=A+Mellem（ASH→AVA）、C=A+M1（ASH→AIB）。後退・旋回制御なし。500倍は生理学的校正ではない。", "",
                "## 14–22秒の観測", "",
                "| 条件 | 倍率 | q平均 | q≥0.5割合 | 現在体軸速度平均 (BL/s) | 後退割合 | 前進割合 | 8–22秒 q積分 |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for label in ARMS:
            for kind in ("1x", "500x"):
                m=metrics[label][kind]
                rows.append(f"| {label}：{ARMS[label][0]} | {kind} | {m['q_mean_14_22']:.4f} | {m['high_q_fraction_14_22']:.3f} | {m['mean_axis_speed_14_22_BL_s']:.4f} | {m['backward_fraction_14_22']:.3f} | {m['forward_fraction_14_22']:.3f} | {m['q_integral_8_22_qs']:.4f} |")
        rows += ["", "## 伝達と解釈", ""]
        for label in ARMS:
            m=metrics[label]["500x"]
            rows.append(f"- {label}: 500倍の最大|ASHL感覚電流|={m['sensory_current_max_abs_pA']:.4g} pA、選定細胞の最大|V|={m['selected_cells_max_abs_V_mV']:.4g} mV、最大ゲート差={m['selected_cells_max_abs_gate_delta_vs_1x']:.4g}、筋活動差={m['mean_abs_muscle_activity_delta_vs_1x']:.4g}、体軸速度差={m['mean_abs_speed_delta_vs_1x_BL_s']:.4g} BL/s。")
        rows += ["- 500倍条件は非常に大きな膜電位逸脱を生じた場合、動き・q変化を生理学的忌避と判定しない。q低下は1倍対照との比較で示し、単独では回避成立としない。各時系列はdata.csv。",
                 "- 1 seedの感度診断であり、500倍の生理学的妥当性・一般化は示さない。", "", "## 実行追跡", ""]
        for label, m in manifests.items():
            rows.append(f"- {label}: GPU `{m.get('solver_metadata')}`, scale={m['condition_derivation']['sensory_current_scale_diagnostic_only']}, initial state `{m['initial_state_sha256']}`.")
        rows.append("- GIFは全22秒、10fps、共通縮尺で1倍（灰、保存された頭部軌跡）と500倍（赤、身体形状）を並べる。結果フォルダはreport.md、data.csv、result.gifの3ファイル。")
        (stage / "report.md").write_text("\n".join(rows)+"\n")
        final.parent.mkdir(parents=True, exist_ok=True); shutil.move(str(stage), str(final))
    except Exception:
        print(f"incomplete scratch retained at {scratch}", flush=True); raise
    shutil.rmtree(scratch)
    print(json.dumps({"out":str(final),"metrics":metrics,"files":sorted(p.name for p in final.iterdir())},ensure_ascii=False),flush=True)

if __name__ == "__main__":
    main()
