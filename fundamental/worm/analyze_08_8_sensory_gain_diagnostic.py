"""Analyze 08-8 fixed-waveform input-scale probes and reused threshold pair."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/08-8_sensory_gain_diagnostic_20261203"
DT_S = 0.01
DURATION_S = 12.0
SEED = 8202027
LEDGER = {n["name"]: int(n["index"]) for n in
          json.loads((ROOT / "fundamental/worm/vendor/modWorm/neurons.json").read_text())["neurons"]}
WINDOWS = {"input_0_to_6p75s": (0.0, 6.75), "post_input_6p75_to_12s": (6.75, 12.0)}
CELLS = ["ASHL", "ASHR", "AWBL", "AWBR", "AIBR", "RIAR", "RIAL", "RIVL", "RIVR",
         "AVAL", "AVAR", "AVBL", "AVBR", "VB01", "VD01"]


def velocity(z):
    dt = float(np.median(np.diff(z["time_s"])))
    com = np.asarray(z["center_of_mass_native"])
    axis = np.asarray(z["current_body_axis_unit"])
    mid = axis[:-1] + axis[1:]
    mid /= np.linalg.norm(mid, axis=1)[:, None]
    return (z["time_s"][:-1] + z["time_s"][1:]) / 2, np.einsum("ij,ij->i", np.diff(com, axis=0), mid) / dt / 20.4


def main():
    root_manifest = json.loads((OUT / "manifest.json").read_text())
    conditions = root_manifest["conditions"]
    runs = {k: (json.loads((OUT / v["run_dir"] / "run_manifest.json").read_text()),
                np.load(OUT / v["run_dir"] / "timeseries.npz"))
            for k, v in conditions.items()
            if (OUT / v["run_dir"] / "run_manifest.json").is_file()
            and json.loads((OUT / v["run_dir"] / "run_manifest.json").read_text()).get("status") == "completed"}
    if "scale_1x" not in runs:
        raise RuntimeError("1x reference run is missing")
    base_m, base = runs["scale_1x"]
    rows = []

    def put(condition, window, metric, value, unit, cell="", note=""):
        rows.append({"condition": condition, "window": window, "metric": metric, "cell": cell,
                     "value": f"{float(value):.10g}", "unit": unit, "note": note})

    # Existing same-current include/exclude runs: reuse, do not rerun.
    inc = np.load(ROOT / "results/08-6_diagnostics_20261203/integration/v2_threshold_include_rerun/timeseries.npz")
    exc = np.load(ROOT / "results/08-6_diagnostics_20261203/integration/v2_threshold_exclude/timeseries.npz")
    threshold_pair_equal = np.array_equal(inc["sensory_current_pA"], exc["sensory_current_pA"])
    put("existing_threshold_pair", "0_to_2s", "sensory_current_identical", threshold_pair_equal, "boolean",
        note="same sensory waveform reaches neural RHS; Vth inclusion alone differs")
    put("existing_threshold_pair", "0_to_2s", "sensory_current_abs_max", np.max(np.abs(inc["sensory_current_pA"])), "pA/cell")
    for cell in CELLS:
        i = LEDGER[cell]
        for metric, field, unit, transform in (
            ("V_rms_exclude_minus_include", "voltage_mV", "mV", lambda a, b: b-a),
            ("Vth_rms_exclude_minus_include", "threshold_mV", "mV", lambda a, b: b-a),
            ("VminusVth_rms_exclude_minus_include", "voltage_mV", "mV",
             lambda a, b: (b-exc["threshold_mV"][:, i])-(a-inc["threshold_mV"][:, i])),
            ("gate_rms_exclude_minus_include", "synaptic_gate", "unitless", lambda a, b: b-a)):
            delta = transform(inc[field][:, i], exc[field][:, i])
            put("existing_threshold_pair", "0_to_2s", metric, np.sqrt(np.mean(delta**2)), unit, cell,
                "same 2 s replay pair from 08-6; model-diagnostic threshold policy")

    # Verify exact fixed waveforms and compare sensory, neural, synaptic, muscle and body stages.
    t = np.asarray(base["time_s"])
    _, base_speed = velocity(base)
    tv, _ = velocity(base)
    pathway_meta = base_m["sensory_pathway_current_diagnostic"]
    path_cells = pathway_meta["cells"]
    path_edges = pathway_meta["chemical_edge_source_target"]
    for name, (manifest, z) in runs.items():
        _, speed = velocity(z)
        q_equal = np.array_equal(z["sensory_q"], base["sensory_q"])
        adapt_equal = np.array_equal(z["sensory_adaptation"], base["sensory_adaptation"])
        scale_ash = float(manifest["sensory_replay"]["diagnostic_current_scale"])
        scale_awb = float(manifest["tanimoto_temporal_odor_adapter"]["diagnostic_current_scale"])
        ash_error = float(np.max(np.abs(z["sensory_current_pA"] - base["sensory_current_pA"] * scale_ash)))
        awb_error = float(np.max(np.abs(z["tanimoto_awb_current_pA"] - base["tanimoto_awb_current_pA"] * scale_awb)))
        for win, (lo, hi) in WINDOWS.items():
            m = (t >= lo) & (t <= hi)
            mv = (tv >= lo) & (tv <= hi)
            put(name, win, "q_min", np.min(z["sensory_q"][m]), "relative q")
            put(name, win, "q_max", np.max(z["sensory_q"][m]), "relative q")
            put(name, win, "ASH_current_mean", np.mean(z["sensory_current_pA"][m]), "pA/cell")
            put(name, win, "ASH_current_max_abs", np.max(np.abs(z["sensory_current_pA"][m])), "pA/cell")
            put(name, win, "AWB_current_mean", np.mean(z["tanimoto_awb_current_pA"][m]), "pA/cell")
            put(name, win, "AWB_current_max_abs", np.max(np.abs(z["tanimoto_awb_current_pA"][m])), "pA/cell")
            for cell in CELLS:
                i = LEDGER[cell]
                v, th, gate = z["voltage_mV"][m, i], z["threshold_mV"][m, i], z["synaptic_gate"][m, i]
                b_v, b_th, b_g = base["voltage_mV"][m, i], base["threshold_mV"][m, i], base["synaptic_gate"][m, i]
                put(name, win, "V_mean", v.mean(), "mV", cell)
                put(name, win, "Vth_mean", th.mean(), "mV", cell)
                put(name, win, "VminusVth_mean", np.mean(v-th), "mV", cell)
                put(name, win, "gate_mean", gate.mean(), "unitless", cell)
                put(name, win, "VminusVth_rms_vs_1x", np.sqrt(np.mean(((v-th)-(b_v-b_th))**2)), "mV", cell)
                put(name, win, "gate_rms_vs_1x", np.sqrt(np.mean((gate-b_g)**2)), "unitless", cell)
            for idx, cell in enumerate(path_cells):
                for metric, key in (("net_chemical_inward_current_rms", "sensory_path_cell_chemical_current_pA"),
                                    ("net_gap_inward_current_rms", "sensory_path_cell_gap_current_pA")):
                    arr = np.asarray(z[key])[m, idx]
                    base_arr = np.asarray(base[key])[m, idx]
                    put(name, win, metric, np.sqrt(np.mean(arr**2)), "pA", cell,
                        f"delta_vs_1x_rms={np.sqrt(np.mean((arr-base_arr)**2)):.8g} pA")
            for idx, (src, dst) in enumerate(path_edges):
                arr = np.asarray(z["sensory_path_edge_current_pA"])[m, idx]
                b_arr = np.asarray(base["sensory_path_edge_current_pA"])[m, idx]
                put(name, win, "edge_inward_current_mean", arr.mean(), "pA", f"{src}->{dst}")
                put(name, win, "edge_inward_current_rms", np.sqrt(np.mean(arr**2)), "pA", f"{src}->{dst}",
                    f"delta_vs_1x_rms={np.sqrt(np.mean((arr-b_arr)**2)):.8g} pA")
            muscle_input = z["muscle_input_native"][m]
            put(name, win, "muscle_input_mean_abs_96ch", np.mean(np.abs(muscle_input)), "native")
            put(name, win, "muscle_activity_mean_48ch", np.mean(z["muscle_activity_native"][m]), "native")
            put(name, win, "muscle_force_mean_48ch", np.mean(z["muscle_force_native"][m]), "native")
            put(name, win, "muscle_force_max_48ch", np.max(z["muscle_force_native"][m]), "native")
            put(name, win, "current_axis_speed_mean", np.mean(speed[mv]), "body_lengths/s")
            put(name, win, "backward_fraction", np.mean(speed[mv] < 0), "fraction")
            put(name, win, "stop_fraction_abs_speed_lt_0p01", np.mean(np.abs(speed[mv]) < .01), "fraction")
        # Store condition-level matching and waveform checks as explicit rows.
        put(name, "all_samples", "q_trace_identical_to_1x", q_equal, "boolean")
        put(name, "all_samples", "adaptation_trace_identical_to_1x", adapt_equal, "boolean")
        put(name, "all_samples", "ASH_trace_scale_max_abs_error", ash_error, "pA")
        put(name, "all_samples", "AWB_trace_scale_max_abs_error", awb_error, "pA")
        put(name, "all_samples", "initial_state_hash_matches_1x",
            manifest["initial_state_sha256"] == base_m["initial_state_sha256"], "boolean")
        put(name, "all_samples", "base_input_hash_matches_1x",
            manifest["effective_input_sha256"] == base_m["effective_input_sha256"], "boolean")

    fields = ["condition", "window", "metric", "cell", "value", "unit", "note"]
    with (OUT / "data.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader(); writer.writerows(rows)

    write_gif(runs)
    report_lines = [
        "# 08-8 感覚入力スケール診断",
        "",
        "## 条件と対照",
        "",
        f"有効な固定波形は補正後の08-8 runから切り出した{DURATION_S:g}秒（dt={DT_S:g}秒）。ASH電流、q、適応履歴を全条件で再生し、AWBは同じq履歴から同じ時間波形を作ってscaleだけ変更。初期seed={SEED}、前進開始入力、Cook初期化、標準solver、感覚電流のVth算入は共通。再生中は身体からqへの帰還を切り、行動による曝露差を評価しない診断比較とした。",
        "",
        "| 条件 | ASH電流scale | AWB電流scale | 状態 |",
        "|---|---:|---:|---|",
    ]
    for name, spec in conditions.items():
        has_run = name in runs
        report_lines.append(f"| {name} | {spec['ash_sensory_current_scale']}× | {spec['awb_current_scale']}× | {spec.get('status', 'completed' if has_run else '未完了/失敗')} |")
    report_lines += ["", "## 主な比較", "", "| 条件 | ASH pA max | AWB pA max | ASHL Δ(V−Vth) RMS | AWBL gate Δ RMS | RIAL gate Δ RMS | RIVL gate Δ RMS | motor speed mean | force max |",
                     "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name, (_, z) in runs.items():
        post = (t >= 6.75) & (t <= DURATION_S)
        i_ash, i_awb = LEDGER["ASHL"], LEDGER["AWBL"]
        gate_diff = {cell: np.asarray(z["synaptic_gate"])[post, LEDGER[cell]] - np.asarray(base["synaptic_gate"])[post, LEDGER[cell]] for cell in ["AWBL", "RIAL", "RIVL"]}
        vv_diff = (z["voltage_mV"][post, i_ash]-z["threshold_mV"][post, i_ash]) - (base["voltage_mV"][post, i_ash]-base["threshold_mV"][post, i_ash])
        _, v = velocity(z); mv = (tv >= 6.75) & (tv <= 12)
        report_lines.append(f"| {name} | {np.max(np.abs(z['sensory_current_pA'][post])):.4g} | {np.max(np.abs(z['tanimoto_awb_current_pA'][post])):.4g} | {np.sqrt(np.mean(vv_diff**2)):.3e} | {np.sqrt(np.mean(gate_diff['AWBL']**2)):.3e} | {np.sqrt(np.mean(gate_diff['RIAL']**2)):.3e} | {np.sqrt(np.mean(gate_diff['RIVL']**2)):.3e} | {np.mean(v[mv]):.4g} | {np.max(z['muscle_force_native'][post]):.4g} |")
    report_lines += [
        "",
        "値は基準1×条件との差（または条件自体の最大/平均）。固定再生中のq/適応/ASH波形が一致することと、実際の電流配列が指定倍率に一致することをdata.csvに記録した。経路電流はCook式から選定したASH→RIA/AIB、AWB→RIA、AIB/RIA→RIV edgeごとの受信側有効 inward pA、および選定細胞への全化学・gap合計を保存。細胞電位とgateは別指標で評価する。",
        "",
        "## 閾値処理の既存診断（再実行なし）",
        "",
        f"08-6の2秒保存再生比較を再利用。ASH電流配列はinclude/excludeで完全一致={threshold_pair_equal}。感覚電流は神経RHSに同じまま加え、Vth計算だけを変えた診断で、ASHL/AIBR/RIAL/RIVLのV−Vthおよびgate差をdata.csvに記録。これはモデル処理への感度であり、生理学的妥当性の根拠ではない。",
        "",
        "## 解釈範囲と次の機構",
        "",
        "100×/500×は入力scale感度をみる派生診断であり、生理学的較正ではない。固定q再生なので行動による濃度低下・曝露減少の主張はしない。筋力上限/電位の非生理的数値も各条件で記録し、飽和で運動が隠れる可能性を区別する。低倍率から運動まで差が届けばtransduction/current operating rangeを優先し、感覚段でVth追従が続けば基準電位/threshold接続を優先する。エッジ電流が届いて下流gateが縮む場合のみ、その辺に対応する受容体/膜/時間応答のmodule候補を一次資料と照合する。",
        "",
        "## 成果物",
        "",
        "`report.md`, `data.csv`, `result.gif`。条件別timeseriesとrun manifestは`runs/`配下。全条件は08-8の固定感覚時系列からの派生実験で、公式実験完全再現ではない。",
    ]
    (OUT / "report.md").write_text("\n".join(report_lines) + "\n")


def write_gif(runs):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    arrays = {k: v[1] for k, v in runs.items()}
    xs = np.concatenate([z["x_body_native"].ravel() for z in arrays.values()])
    ys = np.concatenate([z["y_body_native"].ravel() for z in arrays.values()])
    xlim, ylim = (xs.min()-2, xs.max()+2), (ys.min()-2, ys.max()+2)
    gx, gy = np.linspace(*xlim, 130), np.linspace(*ylim, 100)
    qbg = 1 / (1 + np.exp(np.clip((-gx[None, :] - 10.24) / 2.0, -60, 60)))
    qbg = np.repeat(qbg, len(gy), axis=0)
    fig, axs = plt.subplots(3, 2, figsize=(10, 12), constrained_layout=True)
    names = list(arrays)
    colors = ["#4c78a8", "#f58518", "#54a24b", "#e45756", "#b279a2"]
    artists = []
    for ax, name, color in zip(axs.ravel(), names, colors):
        z = arrays[name]
        ax.imshow(qbg, extent=(*xlim, *ylim), origin="lower", cmap="YlOrRd", vmin=0, vmax=1, alpha=.35, aspect="auto")
        ax.set(xlim=xlim, ylim=ylim, xlabel="Cook/PPC x (native)", ylabel="Cook/PPC y (native)", title=name)
        ax.set_aspect("equal", adjustable="box")
        body, = ax.plot([], [], color=color, lw=2)
        trace, = ax.plot([], [], color=color, lw=1, alpha=.4)
        head, = ax.plot([], [], "ko", ms=4)
        text = ax.text(.02, .98, "", transform=ax.transAxes, va="top")
        artists.append((body, trace, head, text))
    axs.ravel()[-1].axis("off")
    title = fig.suptitle("08-8 fixed-waveform gain diagnostic")
    fps = 2
    def update(frame):
        sec = frame / fps
        idx = min(round(sec / DT_S), len(arrays[names[0]]["time_s"])-1)
        for name, z, group in zip(names, arrays.values(), artists):
            body, trace, head, txt = group
            body.set_data(z["x_body_native"][idx], z["y_body_native"][idx])
            trace.set_data(z["center_of_mass_native"][:idx+1, 0], z["center_of_mass_native"][:idx+1, 1])
            head.set_data([z["x_body_native"][idx, 0]], [z["y_body_native"][idx, 0]])
            txt.set_text(f"t={sec:.1f}s, q(replay)={z['sensory_q'][idx]:.3f}")
        title.set_text(f"08-8 fixed-waveform gain diagnostic — {sec:.1f}s")
        return [title, *(a for group in artists for a in group)]
    anim = FuncAnimation(fig, update, frames=round((len(arrays[names[0]]["time_s"])-1)*DT_S*fps)+1,
                         interval=1000/fps, blit=False)
    anim.save(OUT / "result.gif", writer=PillowWriter(fps=fps), dpi=55)
    plt.close(fig)


if __name__ == "__main__":
    main()
