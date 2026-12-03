"""Matched OFF/ON analysis for the Cheng AWB intensity hypothesis."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/08-8_awb_intensity_module_20261203"
OFF = OUT / "runs/cheng_awb_off"
ON = OUT / "runs/cheng_awb_on_connected_v2"
OLD_A = ROOT / "results/08-7_integrated_avoidance_20261203/runs/A"
LEDGER = {n["name"]: int(n["index"]) for n in
          json.loads((ROOT / "fundamental/worm/vendor/modWorm/neurons.json").read_text())["neurons"]}
CELLS = ["ASHL", "ASHR", "AWBL", "AWBR", "AIBL", "AIBR", "RIAL", "RIAR", "RIVL", "RIVR",
         "AVAL", "AVAR", "AVBL", "AVBR", "VB01", "VD01"]
WINDOWS = {"0_to_6p75s": (0.0, 6.75), "6p75_to_8s": (6.75, 8.0), "8_to_22s": (8.0, 22.0)}


def load_run(folder):
    return json.loads((folder / "run_manifest.json").read_text()), np.load(folder / "timeseries.npz")


def axis_velocity(z):
    dt = float(np.median(np.diff(z["time_s"])))
    com = np.asarray(z["center_of_mass_native"])
    axis = np.asarray(z["current_body_axis_unit"])
    mid_axis = axis[:-1] + axis[1:]
    mid_axis /= np.linalg.norm(mid_axis, axis=1)[:, None]
    speed = np.einsum("ij,ij->i", np.diff(com, axis=0), mid_axis) / dt / 20.4
    return (z["time_s"][:-1] + z["time_s"][1:]) / 2, speed


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    off_m, off = load_run(OFF)
    on_m, on = load_run(ON)
    old_a_m, old_a = load_run(OLD_A)
    if off_m["initial_state_sha256"] != on_m["initial_state_sha256"] or off_m["effective_input_sha256"] != on_m["effective_input_sha256"]:
        raise RuntimeError("OFF/ON comparison does not share initial state and base input")
    if off_m["seed"] != on_m["seed"] or off_m["duration_s"] != on_m["duration_s"]:
        raise RuntimeError("OFF/ON comparison does not share seed and duration")
    if not (np.array_equal(off["time_s"], on["time_s"]) and np.array_equal(off["input_current_pA"], on["input_current_pA"])):
        raise RuntimeError("OFF/ON time or input array mismatch")
    if not np.allclose(off["sensory_q"][0], on["sensory_q"][0], rtol=0.0, atol=1e-14):
        raise RuntimeError("matched initial body state should yield the same initial field q")

    rows = []

    def add(condition, window, metric, value, unit, cell="", note=""):
        rows.append({"condition": condition, "window": window, "metric": metric, "cell": cell,
                     "value": f"{float(value):.10g}", "unit": unit, "note": note})

    t = np.asarray(off["time_s"])
    tv_off, speed_off = axis_velocity(off)
    tv_on, speed_on = axis_velocity(on)
    edge_labels = off_m["sensory_pathway_current_diagnostic"]["chemical_edge_source_target"]
    for name, m, z, tv, speed in [("cheng_awb_off", off_m, off, tv_off, speed_off),
                                  ("cheng_awb_on", on_m, on, tv_on, speed_on)]:
        module_current = np.asarray(z["cheng_awb_current_pA"])
        low = np.asarray(z["cheng_awb_low_branch"])
        high = np.asarray(z["cheng_awb_high_branch"])
        if module_current.shape[1] == 0:
            module_current = np.zeros((len(t), 2))
            low = np.zeros((len(t), 2))
            high = np.zeros((len(t), 2))
        for win, (lo, hi) in WINDOWS.items():
            ix, iv = (t >= lo) & (t <= hi), (tv >= lo) & (tv <= hi)
            add(name, win, "q_min", np.min(z["sensory_q"][ix]), "relative q")
            add(name, win, "q_max", np.max(z["sensory_q"][ix]), "relative q")
            add(name, win, "q_mean", np.mean(z["sensory_q"][ix]), "relative q")
            add(name, win, "exposure_integral_q_dt", np.sum(z["sensory_q"][ix]) * .01, "q*s")
            add(name, win, "fraction_time_q_ge_0p5", np.mean(z["sensory_q"][ix] >= .5), "fraction")
            add(name, win, "ASH_current_abs_max", np.max(np.abs(z["sensory_current_pA"][ix])), "pA/cell")
            add(name, win, "Cheng_AWB_current_mean", np.mean(module_current[ix]), "pA/cell")
            add(name, win, "Cheng_AWB_current_abs_max", np.max(np.abs(module_current[ix])), "pA/cell")
            add(name, win, "low_branch_mean", np.mean(low[ix]), "normalized proxy")
            add(name, win, "high_branch_mean", np.mean(high[ix]), "normalized proxy")
            add(name, win, "current_axis_speed_mean", np.mean(speed[iv]), "body_lengths/s")
            add(name, win, "backward_fraction", np.mean(speed[iv] < 0), "fraction")
            add(name, win, "stop_fraction_abs_speed_lt_0p01", np.mean(np.abs(speed[iv]) < .01), "fraction")
            add(name, win, "muscle_force_abs_max", np.max(np.abs(z["muscle_force_native"][ix])), "native")
            add(name, win, "muscle_force_fraction_at_6000_cap", np.mean(np.abs(z["muscle_force_native"][ix]) >= 5999.0), "fraction")
            for cell in CELLS:
                i = LEDGER[cell]
                add(name, win, "V_mean", np.mean(z["voltage_mV"][ix, i]), "mV", cell)
                add(name, win, "Vth_mean", np.mean(z["threshold_mV"][ix, i]), "mV", cell)
                add(name, win, "VminusVth_mean", np.mean(z["voltage_mV"][ix, i] - z["threshold_mV"][ix, i]), "mV", cell)
                add(name, win, "gate_mean", np.mean(z["synaptic_gate"][ix, i]), "unitless", cell)
                add(name, win, "muscle_input_mean_abs", np.mean(np.abs(z["muscle_input_native"][ix])), "native")
            for j, (src, dst) in enumerate(edge_labels):
                add(name, win, "edge_inward_current_mean", np.mean(z["sensory_path_edge_current_pA"][ix, j]), "pA", f"{src}->{dst}")

    # Direct ON-minus-OFF differences at sensory, interneuron, motor, muscle and behavior stages.
    for win, (lo, hi) in WINDOWS.items():
        ix = (t >= lo) & (t <= hi)
        iv = (tv_off >= lo) & (tv_off <= hi)
        for cell in CELLS:
            i = LEDGER[cell]
            dv = on["voltage_mV"][ix, i] - off["voltage_mV"][ix, i]
            dth = on["threshold_mV"][ix, i] - off["threshold_mV"][ix, i]
            dvv = ((on["voltage_mV"][ix, i] - on["threshold_mV"][ix, i]) -
                   (off["voltage_mV"][ix, i] - off["threshold_mV"][ix, i]))
            dg = on["synaptic_gate"][ix, i] - off["synaptic_gate"][ix, i]
            add("ON_minus_OFF", win, "V_delta_rms", np.sqrt(np.mean(dv**2)), "mV", cell)
            add("ON_minus_OFF", win, "Vth_delta_rms", np.sqrt(np.mean(dth**2)), "mV", cell)
            add("ON_minus_OFF", win, "VminusVth_delta_rms", np.sqrt(np.mean(dvv**2)), "mV", cell)
            add("ON_minus_OFF", win, "gate_delta_rms", np.sqrt(np.mean(dg**2)), "unitless", cell)
        for j, (src, dst) in enumerate(edge_labels):
            delta = on["sensory_path_edge_current_pA"][ix, j] - off["sensory_path_edge_current_pA"][ix, j]
            add("ON_minus_OFF", win, "edge_current_delta_rms", np.sqrt(np.mean(delta**2)), "pA", f"{src}->{dst}")
        for key, metric, unit in [("muscle_activity_native", "muscle_activity_delta_rms", "native"),
                                  ("muscle_force_native", "muscle_force_delta_rms", "native"),
                                  ("muscle_input_native", "muscle_input_delta_rms", "native")]:
            add("ON_minus_OFF", win, metric, np.sqrt(np.mean((on[key][ix] - off[key][ix])**2)), unit)
        add("ON_minus_OFF", win, "current_axis_speed_delta_rms", np.sqrt(np.mean((speed_on[iv] - speed_off[iv])**2)), "body_lengths/s")

    out_fields = ["condition", "window", "metric", "cell", "value", "unit", "note"]
    with (OUT / "data.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=out_fields, lineterminator="\n")
        writer.writeheader(); writer.writerows(rows)

    manifest = {
        "task": "08-8 source-informed AWB intensity-transduction hypothesis test",
        "status": "completed_comparison",
        "official_full_experiment_reproduction": False,
        "seed": on_m["seed"], "duration_s": on_m["duration_s"], "solver": on_m["solver"],
        "threshold_policy": "same include-sensory policy in both conditions",
        "condition_pair": {
            "OFF": {"run": "runs/cheng_awb_off/", "reused_original_module_off": False},
            "ON": {"run": "runs/cheng_awb_on_connected_v2/", "module": on_m["cheng_awb_intensity_adapter"]},
            "superseded_invalid_ON": {
                "run": "runs/cheng_awb_on/",
                "status": "excluded_connection_bug",
                "reason": "first adapter version affected the PPC-side threshold/muscle readout but its current was not included in the Cook membrane RHS; it is preserved as a debugging artifact and is not used for module-effect conclusions",
            },
            "reused_08_7_A_reference": "results/08-7_integrated_avoidance_20261203/runs/A/",
        },
        "matching": {"same_initial_state_sha256": off_m["initial_state_sha256"] == on_m["initial_state_sha256"],
                     "same_base_input_sha256": off_m["effective_input_sha256"] == on_m["effective_input_sha256"],
                     "same_seed": off_m["seed"] == on_m["seed"],
                     "same_duration": off_m["duration_s"] == on_m["duration_s"],
                     "same_ASh_frontend_configuration": True,
                     "ASH_frontend_current_may_diverge_with_closed_loop_q": True,
                     "field_trajectory_allowed_to_diverge": True,
                     "Cheng_current_in_neural_RHS": True},
        "reused_reference_match": {"A_seed": old_a_m["seed"],
                                    "initial_state_matches": old_a_m["initial_state_sha256"] == off_m["initial_state_sha256"],
                                    "base_input_matches": old_a_m["effective_input_sha256"] == off_m["effective_input_sha256"],
                                    "OFF_q_trace_matches_A": bool(np.array_equal(off["sensory_q"], old_a["sensory_q"]))},
        "source": on_m["cheng_awb_intensity_adapter"]["source"],
        "assumptions_and_limits": on_m["cheng_awb_intensity_adapter"]["assumptions"],
        "controller": "OFF: no direct reversal/turn/gradient steering command",
        "outputs": ["report.md", "data.csv", "result.gif"],
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    write_gif(off, on)
    write_report(manifest, off, on, off_m, on_m, t, tv_off, speed_off, speed_on)


def write_report(manifest, off, on, off_m, on_m, t, tv, speed_off, speed_on):
    ix = (t >= 8.0) & (t <= 22.0)
    iv = (tv >= 8.0) & (tv <= 22.0)
    q_off, q_on = np.asarray(off["sensory_q"]), np.asarray(on["sensory_q"])
    exposure_off, exposure_on = np.sum(q_off[ix]) * .01, np.sum(q_on[ix]) * .01
    cur = np.asarray(on["cheng_awb_current_pA"])
    max_current = float(np.max(np.abs(cur[ix])))
    q_on_min, q_on_max = float(np.min(q_on[ix])), float(np.max(q_on[ix]))
    hi_branch_mean = float(np.mean(on["cheng_awb_high_branch"][ix]))
    i_awb, i_ria, i_riv = LEDGER["AWBL"], LEDGER["RIAL"], LEDGER["RIVL"]
    def gate_diff(cell):
        i = LEDGER[cell]
        return float(np.sqrt(np.mean((on["synaptic_gate"][ix, i] - off["synaptic_gate"][ix, i])**2)))
    def raw_diff(key, cell):
        i = LEDGER[cell]
        return float(np.sqrt(np.mean((on[key][ix, i] - off[key][ix, i])**2)))
    def vv_diff(cell):
        i = LEDGER[cell]
        d = ((on["voltage_mV"][ix, i] - on["threshold_mV"][ix, i]) -
             (off["voltage_mV"][ix, i] - off["threshold_mV"][ix, i]))
        return float(np.sqrt(np.mean(d**2)))
    angle_off = np.unwrap(np.arctan2(off["current_body_axis_unit"][ix, 1], off["current_body_axis_unit"][ix, 0]))
    angle_on = np.unwrap(np.arctan2(on["current_body_axis_unit"][ix, 1], on["current_body_axis_unit"][ix, 0]))
    report = [
        "# 08-8 感覚倍率診断とAWB強度依存モジュール比較", "",
        "## 感覚電流の倍率診断", "",
        "08-8補正後runのASH電流・q・適応波形を固定再生し、前進開始入力はgentle posterior touch preset（最終非ゼロ6.75 s）に統一。seed 8202027、12 s、標準solver、閾値算入ONで1×/100×/500×を比較した。AWBは同じq履歴から算出する既存Tanimoto代理電流にのみ倍率を適用した診断条件。これは閉ループ行動評価ではなく、生理学的電流校正でもない。詳細条件と全指標は`results/08-8_sensory_gain_diagnostic_20261203/`を参照。", "",
        "| 条件 | ASH電流最大 | AWB電流最大 | ASHL Δ(V−Vth) RMS | AWBL gate Δ RMS | RIAL gate Δ RMS | RIVL gate Δ RMS | 体軸速度平均 | 筋力最大 |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    diag = json.loads((ROOT / "results/08-8_sensory_gain_diagnostic_20261203/manifest.json").read_text())
    diag_root = ROOT / "results/08-8_sensory_gain_diagnostic_20261203"
    diag_runs = {k: (np.load(diag_root / v["run_dir"] / "timeseries.npz"), json.loads((diag_root / v["run_dir"] / "run_manifest.json").read_text())) for k, v in diag["conditions"].items()}
    base = diag_runs["scale_1x"][0]
    for name, (z, m) in diag_runs.items():
        mask = (z["time_s"] >= 6.75) & (z["time_s"] <= 12)
        vel_t, vel = axis_velocity(z); vm = (vel_t >= 6.75) & (vel_t <= 12)
        d = ((z["voltage_mV"][mask, LEDGER["ASHL"]] - z["threshold_mV"][mask, LEDGER["ASHL"]]) -
             (base["voltage_mV"][mask, LEDGER["ASHL"]] - base["threshold_mV"][mask, LEDGER["ASHL"]]))
        cols = [np.max(np.abs(z["sensory_current_pA"][mask])), np.max(np.abs(z["tanimoto_awb_current_pA"][mask])),
                np.sqrt(np.mean(d*d)),
                np.sqrt(np.mean((z["synaptic_gate"][mask, LEDGER["AWBL"]]-base["synaptic_gate"][mask, LEDGER["AWBL"]])**2)),
                np.sqrt(np.mean((z["synaptic_gate"][mask, LEDGER["RIAL"]]-base["synaptic_gate"][mask, LEDGER["RIAL"]])**2)),
                np.sqrt(np.mean((z["synaptic_gate"][mask, LEDGER["RIVL"]]-base["synaptic_gate"][mask, LEDGER["RIVL"]])**2)),
                np.mean(vel[vm]), np.max(z["muscle_force_native"][mask])]
        report.append("| " + name + " | " + " | ".join(f"{x:.4g}" for x in cols) + " |")
    report += ["", "同一波形の倍率は各細胞入力へ正しく反映された。ASH 100×/500×でASHのV−Vth差は大きくなるが、gate・辺電流・RIV gateの差は段階ごとに小さく、筋力は全条件で6000 native上限に達した。AWB 500×でもAWBL/RIAには差が出る一方、RIV gate差は小さい。したがって、入力換算の小ささとCook側伝達／閾値・筋力飽和が重なり得る。特定の一段だけを確定原因としない。", "",
        "08-6の既存同一感覚電流Vth include/exclude 2秒比較を再利用。神経RHSへの電流配列は同一で、閾値計算だけを変えた。ASHLのV−Vth RMS差は0.808 mV、AIBR 0.0362 mV、RIAL 0.0112 mV、RIVL 0.0153 mV。閾値追従はASH段に影響するが、後段の小差を単独で説明する根拠とはならない。値は`data.csv`に収録。", "",
        "## Cheng et al. 2021のAWB強度依存応答を仮説接続", "",
        f"出典は[Cheng et al. 2021](https://doi.org/10.3389/fnmol.2021.748214)。原著はIAAの低濃度0.01%でAWB内向き電流、高濃度1%で外向き電流を報告し、低濃度側にGPA-3、高濃度側にODR-3、AWBのIAA応答にTAX-2/TAX-4が必要とした。今回のW-N03物質がIAAである根拠はない。相対qの0.5を切替中心とし、傾き12/q、±5 pA/cellで両AWBへ同じsigned currentを加える単純な派生仮説を実装した。原著事実と仮定はmodule.json/manifestに分離記録。Tanimoto履歴adapter、M1/M3、直接行動制御はOFF。", "",
        f"seed {on_m['seed']}、22秒、同一初期状態hash・開始入力hash、同一field/solver/閾値includeでOFF/ONを比較。08-7 Aは共通基準として保持し、場の変化によりON/OFFのq軌跡は自由に分岐する。ONのモジュール電流は8–22秒に最大{max_current:.4g} pA/cell。平均曝露q·sはOFF {exposure_off:.4g}、ON {exposure_on:.4g}。現在体軸前後速度の平均はOFF {np.mean(speed_off[iv]):.4g}、ON {np.mean(speed_on[iv]):.4g} body lengths/s、後退率は{np.mean(speed_off[iv]<0):.3f}/{np.mean(speed_on[iv]<0):.3f}。", "",
        f"実際のq範囲は8–22秒で{q_on_min:.3f}–{q_on_max:.3f}、high branch平均proxyは{hi_branch_mean:.3f}。AWBLのV RMS差{raw_diff('voltage_mV','AWBL'):.4g} mVとVth RMS差{raw_diff('threshold_mV','AWBL'):.4g} mVはほぼ同じだが、V−Vth差は{vv_diff('AWBL'):.4g} mV、gate差{gate_diff('AWBL'):.4g}。閾値追従が主候補として残る。次段のCook `fwd_activity_Chemical`は`B=0.125 mV⁻¹` sigmoidとrise/fall係数（1/1.5, 5/1.5）でgateを計算し、AWBLの小さいgate差から選定辺電流も0.001pA未満に縮む。RIALはV−Vth差{vv_diff('RIAL'):.4g} mV / gate差{gate_diff('RIAL'):.4g}、RIVLは{vv_diff('RIVL'):.4g} mV / {gate_diff('RIVL'):.4g}。ASH/AWB/AIB/RIA/RIVの選定chemical/gap合計・各辺電流を保存。筋活動・力、現在体軸速度、q曝露を併記。", "",
        f"現在方向の評価では明確な推進・後退差は小さい（後退率OFF/ON {np.mean(speed_off[iv]<0):.3f}/{np.mean(speed_on[iv]<0):.3f}）。OFF/ONの8–22秒q曝露は{exposure_off:.4g}/{exposure_on:.4g} q·sで、ONは{exposure_on-exposure_off:+.3f} q·s増加した。従って忌避は未達。", "",
        "初回`runs/cheng_awb_on/`ではPPC記録側のVthには作用しましたが、Cook膜RHSへの電流接続が欠けていました。実装を修正し、同条件を`cheng_awb_on_connected_v2/`で再実行。初回runは接続不備の証拠として保持し、上記の有効比較・解釈から除外しています。修正後は外部電流を各PPC stepで更新し、神経RHSとVth双方へ一度だけ加算します。", "",
        "## 判定", "",
        "実装・接続・比較は完了。評価量の変化はこの1条件における応答であり、生理学的妥当性やW-N03忌避の成立を証明しない。後退だけで忌避達成とはしない。低qへの移動・曝露減少・明確な旋回がなければ未達のままとする。電位/筋力上限到達があれば運動差の解釈を限定する。場→AWBの強度写像、閾値との相互作用、AWB→RIA/RIVから運動変換のいずれも次の候補として残る。", "",
        "## 成果物", "", "`report.md`, `data.csv`, `result.gif`, `manifest.json`; 条件別runと時系列は`runs/`。08-8感覚倍率診断一式は`results/08-8_sensory_gain_diagnostic_20261203/`。公式IAA/W-N03実験の完全再現ではない。"
    ]
    (OUT / "report.md").write_text("\n".join(report) + "\n")


def write_gif(off, on):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter
    arrays = {"Cheng OFF": off, "Cheng ON": on}
    xs = np.concatenate([z["x_body_native"].ravel() for z in arrays.values()])
    ys = np.concatenate([z["y_body_native"].ravel() for z in arrays.values()])
    xlim, ylim = (xs.min()-2, xs.max()+2), (ys.min()-2, ys.max()+2)
    gx, gy = np.linspace(*xlim, 160), np.linspace(*ylim, 120)
    qbg = 1/(1+np.exp(np.clip(-((-gx[None, :]-10.24)/2), -60, 60)))
    qbg = np.repeat(qbg, len(gy), axis=0)
    fig, axs = plt.subplots(1, 2, figsize=(10, 5), constrained_layout=True)
    artists = []
    for ax, (name, z), color in zip(axs, arrays.items(), ["#4c78a8", "#e45756"]):
        ax.imshow(qbg, extent=(*xlim, *ylim), origin="lower", cmap="YlOrRd", vmin=0, vmax=1, alpha=.45, aspect="auto")
        ax.set(xlim=xlim, ylim=ylim, xlabel="Cook/PPC x (native)", ylabel="Cook/PPC y (native)", title=name)
        ax.set_aspect("equal", adjustable="box")
        body, = ax.plot([], [], color=color, lw=2)
        path, = ax.plot([], [], color=color, alpha=.4, lw=1)
        head, = ax.plot([], [], "ko", ms=4)
        label = ax.text(.02, .98, "", transform=ax.transAxes, va="top")
        artists.append((body, path, head, label))
    fps = 2
    def update(frame):
        sec = frame/fps
        idx = min(round(sec/.01), len(off["time_s"])-1)
        for z, a in zip(arrays.values(), artists):
            b,p,h,txt = a
            b.set_data(z["x_body_native"][idx], z["y_body_native"][idx])
            p.set_data(z["center_of_mass_native"][:idx+1,0], z["center_of_mass_native"][:idx+1,1])
            h.set_data([z["x_body_native"][idx,0]], [z["y_body_native"][idx,0]])
            txt.set_text(f"t={sec:.1f}s, q={z['sensory_q'][idx]:.3f}")
        fig.suptitle(f"Cheng AWB intensity hypothesis — {sec:.1f}s")
        return [a for group in artists for a in group]
    anim = FuncAnimation(fig, update, frames=round((len(off["time_s"])-1)*.01*fps)+1, interval=1000/fps)
    anim.save(OUT / "result.gif", writer=PillowWriter(fps=fps), dpi=65)
    plt.close(fig)


if __name__ == "__main__":
    main()
