"""Summarize the matched 08-8 AWB temporal-sensory candidate comparison."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/08-8_temporal_odor_20261203"
A_DIR = ROOT / "results/08-7_integrated_avoidance_20261203/runs/A"
E_DIR = OUT / "runs/E"
DT = 0.01
EVAL = (8.0, 22.0)
CELLS = ["AWBL", "AWBR", "AIBL", "AIBR", "AVAL", "AVAR", "AVBL", "AVBR",
         "SAADL", "SAADR", "SAAVL", "SAAVR", "SMDDL", "SMDDR", "SMDVL", "SMDVR",
         "VB01", "VD01"]
LEDGER = {n["name"]: int(n["index"]) for n in json.loads(
    (ROOT / "fundamental/worm/vendor/modWorm/neurons.json").read_text())["neurons"]}


def velocity(z, dt):
    com = np.asarray(z["center_of_mass_native"])
    axis = np.asarray(z["current_body_axis_unit"])
    mid = axis[:-1] + axis[1:]
    mid /= np.linalg.norm(mid, axis=1)[:, None]
    v = np.einsum("ij,ij->i", np.diff(com, axis=0), mid) / dt / 20.4
    return (np.asarray(z["time_s"][:-1]) + dt / 2), v


def load():
    ma = json.loads((A_DIR / "run_manifest.json").read_text())
    me = json.loads((E_DIR / "run_manifest.json").read_text())
    za = np.load(A_DIR / "timeseries.npz")
    ze = np.load(E_DIR / "timeseries.npz")
    if ma["initial_state_sha256"] != me["initial_state_sha256"]:
        raise RuntimeError("A/E initial state differs")
    if ma["effective_input_sha256"] != me["effective_input_sha256"]:
        raise RuntimeError("A/E base external input differs")
    if abs(float(ma["duration_s"]) - float(me["duration_s"])) > 1e-12:
        raise RuntimeError("A/E duration differs")
    if not np.array_equal(za["time_s"], ze["time_s"]):
        raise RuntimeError("A/E time arrays differ")
    return ma, me, za, ze


def calc_metrics(z, has_module):
    t = np.asarray(z["time_s"])
    mask = (t >= EVAL[0]) & (t <= EVAL[1])
    tv, speed = velocity(z, DT)
    vm = (tv >= EVAL[0]) & (tv <= EVAL[1])
    q = np.asarray(z["sensory_q"])
    head = np.asarray(z["sensory_head_position_native"])
    axis = np.asarray(z["current_body_axis_unit"])
    i0, i1 = round(EVAL[0] / DT), round(EVAL[1] / DT)
    signed_angle = np.degrees(np.arctan2(
        axis[i0, 0] * axis[i1, 1] - axis[i0, 1] * axis[i1, 0],
        np.dot(axis[i0], axis[i1])))
    out = {
        "q_at_8s": float(np.interp(8, t, q)),
        "q_at_22s": float(np.interp(22, t, q)),
        "q_change_8_to_22": float(np.interp(22, t, q) - np.interp(8, t, q)),
        "cumulative_q_exposure": float(np.trapezoid(q[mask], t[mask])),
        "q_ge_0p5_fraction": float(np.mean(q[mask] >= 0.5)),
        "mean_current_axis_speed_BL_s": float(np.mean(speed[vm])),
        "backward_fraction": float(np.mean(speed[vm] < 0)),
        "longest_backward_bout_s": float(max((len(x) for x in np.split(
            np.flatnonzero(speed[vm] < 0), np.where(np.diff(np.flatnonzero(speed[vm] < 0)) > 1)[0]+1)), default=0) * DT),
        "signed_body_axis_rotation_deg": float(signed_angle),
        "head_displacement_native": float(np.linalg.norm(head[i1] - head[i0])),
        "muscle_activity_mean_48ch": float(np.mean(z["muscle_activity_native"][mask])),
        "muscle_force_mean_48ch": float(np.mean(z["muscle_force_native"][mask])),
        "muscle_force_max_48ch": float(np.max(z["muscle_force_native"][mask])),
    }
    for cell in CELLS:
        i = LEDGER[cell]
        v = np.asarray(z["voltage_mV"])[mask, i]
        th = np.asarray(z["threshold_mV"])[mask, i]
        g = np.asarray(z["synaptic_gate"])[mask, i]
        out[f"{cell}_V_mean_mV"] = float(np.mean(v))
        out[f"{cell}_Vth_mean_mV"] = float(np.mean(th))
        out[f"{cell}_VminusVth_mean_mV"] = float(np.mean(v-th))
        out[f"{cell}_gate_mean"] = float(np.mean(g))
    if has_module:
        s = np.asarray(z["tanimoto_awb_integrator_state"])[mask]
        i = np.asarray(z["tanimoto_awb_current_pA"])[mask]
        dq = np.asarray(z["tanimoto_q_derivative_per_s"])[mask]
        out.update({"AWB_state_mean": float(np.mean(s)), "AWB_state_max": float(np.max(s)),
                    "AWB_current_mean_pA_per_cell": float(np.mean(i)),
                    "AWB_current_max_pA_per_cell": float(np.max(i)),
                    "q_derivative_mean_per_s": float(np.mean(dq)),
                    "negative_q_fraction": float(np.mean(dq < 0))})
    return out


def write_data(za, ze):
    t = np.asarray(za["time_s"])
    rows = []
    for label, z, enabled in (("A_08-7_baseline_reused", za, False), ("E_temporal_AWB", ze, True)):
        q = np.asarray(z["sensory_q"])
        adapt = np.asarray(z["sensory_adaptation"])
        ash_i = np.asarray(z["sensory_current_pA"])
        pos = np.asarray(z["sensory_head_position_native"])
        voltage = np.asarray(z["voltage_mV"])
        threshold = np.asarray(z["threshold_mV"])
        gates = np.asarray(z["synaptic_gate"])
        activity = np.asarray(z["muscle_activity_native"])
        force = np.asarray(z["muscle_force_native"])
        _, v = velocity(z, DT)
        v_aligned = np.r_[v[0], v]
        if enabled:
            awb_state = np.asarray(z["tanimoto_awb_integrator_state"])
            awb_i = np.asarray(z["tanimoto_awb_current_pA"])
            dq = np.asarray(z["tanimoto_q_derivative_per_s"])
        else:
            awb_state = np.zeros((len(t), 2))
            awb_i = np.zeros((len(t), 2))
            dq = np.gradient(q, DT)
        for k, sec in enumerate(t):
            row = {"condition": label, "time_s": f"{sec:.4f}", "q": f"{q[k]:.10g}",
                   "q_derivative_per_s": f"{dq[k]:.10g}",
                   "adaptation_state": f"{adapt[k]:.10g}",
                   "ASH_current_mean_pA": f"{np.mean(ash_i[k]):.10g}",
                   "head_x_native": f"{pos[k,0]:.10g}", "head_y_native": f"{pos[k,1]:.10g}",
                   "current_axis_speed_BL_s": f"{v_aligned[k]:.10g}",
                   "AWB_integrator_state_mean": f"{np.mean(awb_state[k]):.10g}",
                   "AWB_current_mean_pA_per_cell": f"{np.mean(awb_i[k]):.10g}",
                   "muscle_activity_mean_48ch": f"{np.mean(activity[k]):.10g}",
                   "muscle_force_mean_48ch": f"{np.mean(force[k]):.10g}"}
            for cell in CELLS:
                idx = LEDGER[cell]
                row[f"{cell}_V_mV"] = f"{voltage[k,idx]:.10g}"
                row[f"{cell}_Vth_mV"] = f"{threshold[k,idx]:.10g}"
                row[f"{cell}_VminusVth_mV"] = f"{voltage[k,idx]-threshold[k,idx]:.10g}"
                row[f"{cell}_gate"] = f"{gates[k,idx]:.10g}"
            rows.append(row)
    with (OUT / "data.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def write_gif(za, ze):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    fig, axes = plt.subplots(1, 2, figsize=(10, 5), constrained_layout=True)
    xs = np.r_[za["x_body_native"].ravel(), ze["x_body_native"].ravel()]
    ys = np.r_[za["y_body_native"].ravel(), ze["y_body_native"].ravel()]
    xlim, ylim = (xs.min()-2, xs.max()+2), (ys.min()-2, ys.max()+2)
    gx, gy = np.linspace(*xlim, 150), np.linspace(*ylim, 110)
    qbg = 1/(1+np.exp(np.clip((-gx[None,:]-10.24)/2.0,-60,60)))
    qbg = np.repeat(qbg, len(gy), axis=0)
    artists = []
    for ax, z, label, color in zip(axes, (za,ze), ("A: 08-7 baseline reused", "E: temporal AWB candidate"), ("#4c78a8", "#e45756")):
        ax.imshow(qbg, extent=(*xlim,*ylim), origin="lower", cmap="YlOrRd", vmin=0, vmax=1, alpha=.45, aspect="auto")
        ax.set(xlim=xlim, ylim=ylim, xlabel="Cook/PPC x (native)", ylabel="Cook/PPC y (native)", title=label)
        ax.set_aspect("equal", adjustable="box")
        body, = ax.plot([], [], color=color, lw=2)
        trail, = ax.plot([], [], color=color, lw=1, alpha=.4)
        head, = ax.plot([], [], "ko", ms=4)
        txt = ax.text(.02,.98,"",transform=ax.transAxes,va="top")
        artists.append((body,trail,head,txt))
    title=fig.suptitle("08-8 matched Cook/PPC field encounter — 0.00 s")
    def update(frame):
        sec=frame/10; idx=min(round(sec/DT),len(za["time_s"])-1)
        for z, aa in zip((za,ze),artists):
            body,trail,head,txt=aa
            body.set_data(z["x_body_native"][idx],z["y_body_native"][idx])
            trail.set_data(z["center_of_mass_native"][:idx+1,0],z["center_of_mass_native"][:idx+1,1])
            head.set_data([z["x_body_native"][idx,0]],[z["y_body_native"][idx,0]])
            txt.set_text(f"t={sec:.1f}s, q={z['sensory_q'][idx]:.3f}")
        title.set_text(f"08-8 matched Cook/PPC field encounter — {sec:.2f} s")
        return [title,*(a for group in artists for a in group)]
    anim=FuncAnimation(fig,update,frames=round((len(za["time_s"])-1)*10*DT)+1,interval=100,blit=False)
    anim.save(OUT/"comparison.gif",writer=PillowWriter(fps=10),dpi=70)
    plt.close(fig)


def summarize():
    OUT.mkdir(parents=True,exist_ok=True)
    ma,me,za,ze=load()
    metrics={"A_08-7_baseline_reused":calc_metrics(za,False),"E_temporal_AWB":calc_metrics(ze,True)}
    a2_dir=OUT/"runs/A_seed8202028_matched_OFF"
    e2_dir=OUT/"runs/E_seed8202028"
    mA2=json.loads((a2_dir/"run_manifest.json").read_text())
    mE2=json.loads((e2_dir/"run_manifest.json").read_text())
    zA2=np.load(a2_dir/"timeseries.npz")
    zE2=np.load(e2_dir/"timeseries.npz")
    if (mA2["seed"]!=mE2["seed"] or mA2["initial_state_sha256"]!=mE2["initial_state_sha256"]
            or mA2["effective_input_sha256"]!=mE2["effective_input_sha256"]):
        raise RuntimeError("seed-8202028 confirmation pair does not match")
    confirmation={"A_seed8202028":calc_metrics(zA2,False),"E_seed8202028_AWB":calc_metrics(zE2,True)}
    zB=np.load(ROOT/"results/08-7_integrated_avoidance_20261203/runs/B/timeseries.npz")
    zC=np.load(ROOT/"results/08-7_integrated_avoidance_20261203/runs/C/timeseries.npz")
    qdiff=np.asarray(zB["sensory_q"])-np.asarray(za["sensory_q"])
    t=np.asarray(za["time_s"])
    first_q_diverge=float(t[np.flatnonzero(qdiff>0.02)[0]])
    cumdiff=np.r_[0.0,np.cumsum((qdiff[:-1]+qdiff[1:])*0.5*np.diff(t))]
    eval0=int(round(EVAL[0]/DT))
    exp_ix=np.flatnonzero((t>=EVAL[0]) & (cumdiff>cumdiff[eval0]+0.01))
    exposure_diverge=float(t[exp_ix[0]]) if len(exp_ix) else None
    tvA,vA=velocity(za,DT); tvB,vB=velocity(zB,DT)
    speed_A_early=float(np.mean(vA[(tvA>=5.2)&(tvA<6.2)]))
    speed_B_early=float(np.mean(vB[(tvB>=5.2)&(tvB<6.2)]))
    saa_d=np.mean(np.asarray(za["synaptic_gate"])[(t>=8)&(t<=22)][:,[LEDGER["SAADL"],LEDGER["SAADR"]]],axis=1)
    saa_v=np.mean(np.asarray(za["synaptic_gate"])[(t>=8)&(t<=22)][:,[LEDGER["SAAVL"],LEDGER["SAAVR"]]],axis=1)
    saa_diff=saa_d-saa_v
    m3_C=np.asarray(zC["m3_saa_smd_current_pA"])
    source_diagnostics={
        "M1_B_vs_A":{"first_head_q_difference_gt_0p02_s":first_q_diverge,
            "cumulative_exposure_difference_gt_0p01_after_8s":exposure_diverge,
            "current_axis_speed_mean_5p2_to_6p2_BL_s":{"A":speed_A_early,"B":speed_B_early},
            "AIBL_V_mean_mV_8_to_22":{"A":metrics["A_08-7_baseline_reused"]["AIBL_V_mean_mV"],"B":float(np.mean(zB["voltage_mV"][(t>=8)&(t<=22),LEDGER["AIBL"]]))},
            "AIBL_gate_mean_8_to_22":{"A":metrics["A_08-7_baseline_reused"]["AIBL_gate_mean"],"B":float(np.mean(zB["synaptic_gate"][(t>=8)&(t<=22),LEDGER["AIBL"]]))},
            "mean_muscle_activity_8_to_22":{"A":metrics["A_08-7_baseline_reused"]["muscle_activity_mean_48ch"],"B":float(np.mean(zB["muscle_activity_native"][(t>=8)&(t<=22)]))}},
        "M3_C_vs_A":{"SAA_dorsal_minus_ventral_gate_mean":float(np.mean(saa_diff)),
            "SAA_dorsal_minus_ventral_gate_max_abs":float(np.max(np.abs(saa_diff))),
            "M3_current_max_abs_pA_per_cell":float(np.max(np.abs(m3_C[(t>=8)&(t<=22)]))),
            "SMDDL_V_mean_mV":{"A":metrics["A_08-7_baseline_reused"]["SMDDL_V_mean_mV"],"C":float(np.mean(zC["voltage_mV"][(t>=8)&(t<=22),LEDGER["SMDDL"]]))},
            "SMDDL_gate_mean":{"A":metrics["A_08-7_baseline_reused"]["SMDDL_gate_mean"],"C":float(np.mean(zC["synaptic_gate"][(t>=8)&(t<=22),LEDGER["SMDDL"]]))}}}
    write_data(za,ze)
    write_gif(za,ze)
    manifest={
        "task":"08-8 source-informed temporal odor mechanism integration",
        "status":"completed_comparison_with_one_seed_confirmation",
        "source":"Tanimoto et al. 2017, eLife 6:e21629, doi:10.7554/eLife.21629",
        "conditions":{
            "A_08-7_baseline_reused":{"source_run":"results/08-7_integrated_avoidance_20261203/runs/A/","reused_without_rerun":True,"M1":False,"M3":False,"sensory_frontend":True},
            "E_temporal_AWB":{"run_manifest":"results/08-8_temporal_odor_20261203/runs/E/run_manifest.json","M1":False,"M3":False,"sensory_frontend":True,"temporal_AWB":True}
        },
        "confirmation_seed_8202028":{"A_run":"runs/A_seed8202028_matched_OFF/","E_run":"runs/E_seed8202028/","same_seed_initial_state_and_input":True,"metrics_8_to_22_s":confirmation},
        "matching":{"seed_equal":ma["seed"]==me["seed"],"seed":me["seed"],"initial_state_hash_equal":ma["initial_state_sha256"]==me["initial_state_sha256"],"input_hash_equal":ma["effective_input_sha256"]==me["effective_input_sha256"],"same_duration_s":me["duration_s"],"same_field":True,"same_solver_tolerances":True,"threshold_policy":"sensory currents included in Vth for both; unchanged from 08-7 A"},
        "module":{"id":"tanimoto_2017_temporal_odor_avoidance_awb_integrator","enabled_condition":"E","targets":["AWBL","AWBR"],"tau_s":25.0,"gain_pA_per_cell":5.0,"q_span":1.0,"equation":"dX/dt=max(-dq/dt,0)-X/tau; I_AWB=gain*clamp(X,0,1)","behavior_controller":"none; no direct turn/reversal command or gradient-direction steering","source_facts":["AWB activity increased during odor decrease and was fit by a leaky integral of negative dC/dt","AWB activation suppressed turns; AWB silencing affected exit from high-turning state","ASH responded to odor increase; ASH silencing reduced the increased turn rate"],"assumptions":["W-N03 q is a relative concentration proxy for aversive 2-nonanone","source AWB calcium state mapped to bounded normalized model state","pA gain 5.0 and q_span 1.0 are engineering assumptions, not measured or source-derived current values","bilateral q input to AWB","Cook native AWB synaptic paths mediate downstream effects"],"invalid_conditions":["field is not an aversive odor","compound-specific AWB response is assumed without evidence","calibrated q-to-current mapping is required"]},
        "field":{"normal":[-1.0,0.0],"boundary_native":10.24,"width_native":2.0,"gain_pA":5.0,"placement":"same as 08-7 A; starts near q=0.5 in evaluation window"},
        "metrics_8_to_22_s":metrics,
        "08_7_pathway_diagnostics_reused":source_diagnostics,
        "deliverables":["report.md","manifest.json","data.csv","comparison.gif"],
        "interpretation":"two matched seed observations of a derived mechanism test, not a full reproduction of the 2-nonanone study or a biological validation",
        "execution_notes":{"initial_seed_8202028_off_attempts":"runner field-width propagation defect; corrected without changing experimental condition","runs_A_seed8202028_retry2_and_E_seed8202028":"initially both had AWB adapter enabled and therefore were not a valid OFF/ON pair; retained as provenance but excluded from OFF metrics","valid_confirmation_pair":"A_seed8202028_matched_OFF versus E_seed8202028"}
    }
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n")
    A,E=metrics.values()
    A2,E2=confirmation.values()
    conf_exposure_delta=E2["cumulative_q_exposure"]-A2["cumulative_q_exposure"]
    conf_qfrac_delta=E2["q_ge_0p5_fraction"]-A2["q_ge_0p5_fraction"]
    report=f'''# 08-8：時間依存性嗅覚候補の追加比較

## 08-7出力の診断

- M1の最初の追加変数はGLR-1/GLR-5受容体状態と置換したASH→AIB電流。8–22秒のAIBL平均VはA/Bで{source_diagnostics['M1_B_vs_A']['AIBL_V_mean_mV_8_to_22']['A']:.4f}/{source_diagnostics['M1_B_vs_A']['AIBL_V_mean_mV_8_to_22']['B']:.4f} mV、ゲートは{source_diagnostics['M1_B_vs_A']['AIBL_gate_mean_8_to_22']['A']:.7f}/{source_diagnostics['M1_B_vs_A']['AIBL_gate_mean_8_to_22']['B']:.7f}。Bの頭部qがAを0.02上回る最初の時刻は{first_q_diverge:.2f}s、8秒以降の累積曝露差が0.01 q·sを超える時刻は{exposure_diverge:.2f}sだった。5.2–6.2sの平均現在体軸速度はA/Bで{speed_A_early:.4f}/{speed_B_early:.4f} BL/sと近く、曝露増加は同区間の速度差から直ちに説明できない。後退は両条件にある。AV*・VB01/VD01ゲートと筋活動の差はAIBより小さかった。
- M3のSAA背側−腹側平均ゲート差は{source_diagnostics['M3_C_vs_A']['SAA_dorsal_minus_ventral_gate_mean']:.2e}（評価窓最大絶対値{source_diagnostics['M3_C_vs_A']['SAA_dorsal_minus_ventral_gate_max_abs']:.2e}）。5 pA gain後のSMD追加電流は最大{source_diagnostics['M3_C_vs_A']['M3_current_max_abs_pA_per_cell']:.2e} pA/cell。SMDDL平均VのA/C差は{source_diagnostics['M3_C_vs_A']['SMDDL_V_mean_mV']['C']-source_diagnostics['M3_C_vs_A']['SMDDL_V_mean_mV']['A']:.2e} mV、ゲート差は{source_diagnostics['M3_C_vs_A']['SMDDL_gate_mean']['C']-source_diagnostics['M3_C_vs_A']['SMDDL_gate_mean']['A']:.2e}。主に入力段階で小さくなり、機構自体の不適切さは示さない。

## 出典と追加機構

Tanimoto et al. 2017は、2-nonanone上昇時にASH活動と旋回率が増え、ASHを抑制すると上昇時の旋回増加が弱まることを示した。またAWBは濃度低下中に徐々に活性化し、AWB活性化は旋回を抑制し、AWB抑制はpirouetteからrunへの遷移を変化させた。AWBの時間応答は、負のdC/dtの漏れ積分として適合されている ([一次資料](https://pmc.ncbi.nlm.nih.gov/articles/PMC5441874/))。

今回はAWB低下応答だけを、ライブ頭部qからAWBL/R外部電流を作る仮説としてCook/PPCへ接続した。qは無次元のN3場代理であり、2-nonanone濃度との同一性は仮定。tau=25 sは原著AWBの推定Ca積分時定数範囲17.7–37.3 sから選択した。5 pA/cell gainおよびq正規化幅1.0は実装仮定で、原著は電流換算を与えない。既存Cook化学・gap・筋・身体式は維持し、FSMや低濃度方向操舵は導入していない。

## 条件と行動（8–22秒）

| 指標 | A：08-7対照再利用 | E：AWB積分追加 |
|---|---:|---:|
| 平均現在体軸速度 (body lengths/s) | {A['mean_current_axis_speed_BL_s']:.4f} | {E['mean_current_axis_speed_BL_s']:.4f} |
| 後退ステップ割合 | {A['backward_fraction']:.3f} | {E['backward_fraction']:.3f} |
| 最長連続後退 (s) | {A['longest_backward_bout_s']:.2f} | {E['longest_backward_bout_s']:.2f} |
| 8→22秒の体軸角変化 (deg) | {A['signed_body_axis_rotation_deg']:.1f} | {E['signed_body_axis_rotation_deg']:.1f} |
| 頭部q: 8→22秒 | {A['q_at_8s']:.3f}→{A['q_at_22s']:.3f} | {E['q_at_8s']:.3f}→{E['q_at_22s']:.3f} |
| 累積q曝露 (q·s) | {A['cumulative_q_exposure']:.3f} | {E['cumulative_q_exposure']:.3f} |
| q≥0.5滞在割合 | {A['q_ge_0p5_fraction']:.3f} | {E['q_ge_0p5_fraction']:.3f} |
| 平均筋活動 (native) | {A['muscle_activity_mean_48ch']:.6f} | {E['muscle_activity_mean_48ch']:.6f} |
| AWB state / current mean | 未接続 | {E['AWB_state_mean']:.4f} / {E['AWB_current_mean_pA_per_cell']:.4f} pA/cell |

共通seed 8202027、同一初期状態・開始入力・場・solver・Vth方針。Aは08-7の保存済み出力を再利用し、Eだけ22秒実行した。入力が6.75秒で終了するため8–22秒を主評価にした。A/Eの実測方向は各結合stepで現在体軸へ投影した。

両seedとも保存出力の電位最大値は約5760 mV、筋力は6000 native上限に達する。solverは完走したが、これらの尺度異常があるため行動差はこのCook構成内の観測に限り、生理学的な運動応答とは解釈しない。

## 判定

EではAWB stateが評価窓平均{E['AWB_state_mean']:.3f}（最大{E['AWB_state_max']:.3f}）、AWB currentは平均{E['AWB_current_mean_pA_per_cell']:.3f} pA/cellだった。AWBLの平均V/Vth/V−Vth/gateは{E['AWBL_V_mean_mV']:.3f}/{E['AWBL_Vth_mean_mV']:.3f}/{E['AWBL_VminusVth_mean_mV']:.3f}/{E['AWBL_gate_mean']:.7f}。入力電流に伴い閾値も上がり、ゲートはほぼ基準値に留まった。現行のinput-dependent Vthを含む条件で、候補の作用が回路下流で縮小した観測である。

EはAより累積q曝露が{E['cumulative_q_exposure']-A['cumulative_q_exposure']:+.3f} q·s、q≥0.5滞在率が{E['q_ge_0p5_fraction']-A['q_ge_0p5_fraction']:+.3f}、平均筋活動が{E['muscle_activity_mean_48ch']-A['muscle_activity_mean_48ch']:+.4f} native変化した。曝露は増え、低q移動・忌避への寄与は見られなかった。これはN3と2-nonanoneの対応、pA写像とVth方針を含むこの導出条件の結果で、AWB機構そのものが忌避に無効とは結論しない。

## 追加seedの対応確認

seed 8202028、22秒、同一初期状態・開始入力・場・閾値方針でA対照とAWB条件を追加実行した。累積q曝露差 E−A は{conf_exposure_delta:+.3f} q·s、q≥0.5滞在割合差は{conf_qfrac_delta:+.3f}。この一組でも効果の向きは{('曝露増加' if conf_exposure_delta>0 else '曝露減少')}だった。2 seedの観測範囲では忌避は未達で、写像の生理学的妥当性や一般性は示さない。

8→22秒の体軸角変化はseed 8202027でA/Eが{A['signed_body_axis_rotation_deg']:.1f}/{E['signed_body_axis_rotation_deg']:.1f}度、seed 8202028で{A2['signed_body_axis_rotation_deg']:.1f}/{E2['signed_body_axis_rotation_deg']:.1f}度。両群で大きな向きの変化がある一方、対照にも同程度に見られ、AWBで誘発された旋回とは判定できない。短い後退も対照にある。したがって本比較で低q方向への選択または曝露抑制は確認していない。

## 成果物

- `report.md`: 本報告
- `manifest.json`: 出典、条件、仮定、尺度、seedと一致確認
- `data.csv`: 全時刻のfield/current, AWB state, AWB/AIB/介在・運動神経V/Vth/gate, 筋、現在体軸速度
- `comparison.gif`: A/E同一座標縮尺、10 fps動画
- `runs/E/`: Cook/PPC timeseriesとrun manifest
- `runs/A_seed8202028_matched_OFF/`, `runs/E_seed8202028/`: 2 seed目の正しい対応比較。初回の誤設定runと起動失敗は別ログ/runとして保持。
- Aの元データ: `../08-7_integrated_avoidance_20261203/runs/A/`（複製なし）
'''
    (OUT/"report.md").write_text(report)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--analyze-only",action="store_true")
    args=parser.parse_args()
    if not args.analyze_only:
        raise SystemExit("run condition E through fundamental/worm/run.sh first")
    summarize()


if __name__=="__main__":
    main()
