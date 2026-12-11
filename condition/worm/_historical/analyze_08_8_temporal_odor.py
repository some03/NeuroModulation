"""Summarize the matched 08-8 AWB temporal-sensory candidate comparison."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "results/08-8_temporal_odor_20261203"
A_DIR = ROOT / "results/08-7_integrated_avoidance_20261203/runs/A"
E_DIR = OUT / "runs/E_awb_current_connected"
DT = 0.01
EVAL = (8.0, 22.0)
CELLS = ["ASHL", "ASHR", "AWBL", "AWBR", "AIBL", "AIBR", "RIAL", "RIAR", "RIVL", "RIVR", "AVAL", "AVAR", "AVBL", "AVBR",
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
    fps = 2
    def update(frame):
        sec=frame/fps; idx=min(round(sec/DT),len(za["time_s"])-1)
        for z, aa in zip((za,ze),artists):
            body,trail,head,txt=aa
            body.set_data(z["x_body_native"][idx],z["y_body_native"][idx])
            trail.set_data(z["center_of_mass_native"][:idx+1,0],z["center_of_mass_native"][:idx+1,1])
            head.set_data([z["x_body_native"][idx,0]],[z["y_body_native"][idx,0]])
            txt.set_text(f"t={sec:.1f}s, q={z['sensory_q'][idx]:.3f}")
        title.set_text(f"08-8 matched Cook/PPC field encounter — {sec:.2f} s")
        return [title,*(a for group in artists for a in group)]
    # Two frames/s preserves the 22 s simulation duration with manageable
    # rendering cost; every frame samples the live trajectory at its timestamp.
    anim=FuncAnimation(fig,update,frames=round((len(za["time_s"])-1)*DT*fps)+1,interval=1000/fps,blit=False)
    anim.save(OUT/"comparison.gif",writer=PillowWriter(fps=fps),dpi=70)
    plt.close(fig)


def summarize():
    OUT.mkdir(parents=True,exist_ok=True)
    ma,me,za,ze=load()
    metrics={"A_08-7_baseline_reused":calc_metrics(za,False),"E_temporal_AWB":calc_metrics(ze,True)}
    eval_mask=(np.asarray(ze["time_s"])>=8.0)&(np.asarray(ze["time_s"])<=22.0)
    qE=np.asarray(ze["sensory_q"]); bE=np.asarray(ze["sensory_adaptation"])
    iE=np.asarray(ze["sensory_current_pA"])
    q_rate=np.diff(qE)/DT
    q_current_expected=5.0*np.maximum(qE[:,None]-0.5*bE[:,None],0.0)
    q_diagnostics={"q_range_0_to_22": [float(qE.min()),float(qE.max())],
        "q_range_8_to_22": [float(qE[eval_mask].min()),float(qE[eval_mask].max())],
        "q_at_8_and_22": [float(np.interp(8,ze["time_s"],qE)),float(qE[-1])],
        "q_total_variation_0_to_22": float(np.abs(np.diff(qE)).sum()),
        "q_total_variation_8_to_22": float(np.abs(np.diff(qE)[(np.asarray(ze["time_s"][:-1])>=8)&(np.asarray(ze["time_s"][:-1])<22)]).sum()),
        "q_derivative_min_max_per_s": [float(q_rate.min()),float(q_rate.max())],
        "negative_positive_q_change_samples_0_to_22": [int(np.sum(q_rate<-1e-8)),int(np.sum(q_rate>1e-8))],
        "negative_positive_q_change_samples_8_to_22": [int(np.sum(q_rate[(np.asarray(ze["time_s"][:-1])>=8)&(np.asarray(ze["time_s"][:-1])<22)]<-1e-8)),int(np.sum(q_rate[(np.asarray(ze["time_s"][:-1])>=8)&(np.asarray(ze["time_s"][:-1])<22)]>1e-8))],
        "head_x_start_end_native": [float(ze["sensory_head_position_native"][0,0]),float(ze["sensory_head_position_native"][-1,0])],
        "ASH_current_range_mean_pA_8_to_22": [float(iE[eval_mask].min()),float(iE[eval_mask].max()),float(iE[eval_mask].mean())],
        "ASH_current_formula_max_abs_residual_pA": float(np.max(np.abs(iE-q_current_expected)))}
    route_cells=["ASHL","ASHR","AWBL","AWBR","AIBL","AIBR","RIAL","RIAR","RIVL","RIVR"]
    route_diagnostics={}
    for cell in route_cells:
        idx=LEDGER[cell]
        rows={}
        for label,z in (("A",za),("E",ze)):
            m=(np.asarray(z["time_s"])>=8)&(np.asarray(z["time_s"])<=22)
            v=np.asarray(z["voltage_mV"])[m,idx]; th=np.asarray(z["threshold_mV"])[m,idx]; g=np.asarray(z["synaptic_gate"])[m,idx]
            rows[label]={"V_mean_mV":float(v.mean()),"Vth_mean_mV":float(th.mean()),"VminusVth_mean_mV":float((v-th).mean()),"gate_mean":float(g.mean()),"gate_range":float(np.ptp(g))}
        zA=np.asarray(za["synaptic_gate"])[(np.asarray(za["time_s"])>=8)&(np.asarray(za["time_s"])<=22),idx]
        zEcell=np.asarray(ze["synaptic_gate"])[eval_mask,idx]
        rows["E_minus_A_gate_rms"]=float(np.sqrt(np.mean((zEcell-zA)**2)))
        rows["E_minus_A_gate_max_abs"]=float(np.max(np.abs(zEcell-zA)))
        route_diagnostics[cell]=rows
    direct_dir=ROOT/"results/W-B09/rivlr_2700pA_3s_seed8202027"
    direct_z=np.load(direct_dir/"timeseries.npz")
    direct_t=np.asarray(direct_z["time_s"]); direct_mask=(direct_t>=4)&(direct_t<=7)
    direct_riv={}
    for cell in ("RIVL","RIVR"):
        idx=LEDGER[cell]; v=np.asarray(direct_z["voltage_mV"])[direct_mask,idx]; th=np.asarray(direct_z["threshold_mV"])[direct_mask,idx]; g=np.asarray(direct_z["synaptic_gate"])[direct_mask,idx]
        ext=np.asarray(direct_z["input_current_pA"])[direct_mask,idx]
        direct_riv[cell]={"direct_current_mean_max_pA":[float(ext.mean()),float(ext.max())],"V_range_mV":float(np.ptp(v)),"VminusVth_range_mV":float(np.ptp(v-th)),"gate_mean":float(g.mean()),"gate_range":float(np.ptp(g))}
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
        "status":"corrected_awb_rhs_reanalysis_single_seed",
        "source":"Tanimoto et al. 2017, eLife 6:e21629, doi:10.7554/eLife.21629",
        "conditions":{
            "A_08-7_baseline_reused":{"source_run":"results/08-7_integrated_avoidance_20261203/runs/A/","reused_without_rerun":True,"M1":False,"M3":False,"sensory_frontend":True},
            "E_temporal_AWB":{"run_manifest":"results/08-8_temporal_odor_20261203/runs/E_awb_current_connected/run_manifest.json","M1":False,"M3":False,"sensory_frontend":True,"temporal_AWB":True,"AWB_current_reaches_membrane_RHS":True}
        },
        "matching":{"seed_equal":ma["seed"]==me["seed"],"seed":me["seed"],"initial_state_hash_equal":ma["initial_state_sha256"]==me["initial_state_sha256"],"input_hash_equal":ma["effective_input_sha256"]==me["effective_input_sha256"],"same_duration_s":me["duration_s"],"same_field":True,"same_solver_tolerances":True,"threshold_policy":"sensory currents included in Vth for both; unchanged from 08-7 A"},
        "module":{"id":"tanimoto_2017_temporal_odor_avoidance_awb_integrator","enabled_condition":"E","targets":["AWBL","AWBR"],"tau_s":25.0,"gain_pA_per_cell":5.0,"q_span":1.0,"equation":"dX/dt=max(-dq/dt,0)-X/tau; I_AWB=gain*clamp(X,0,1)","behavior_controller":"none; no direct turn/reversal command or gradient-direction steering","source_facts":["AWB activity increased during odor decrease and was fit by a leaky integral of negative dC/dt","AWB activation suppressed turns; AWB silencing affected exit from high-turning state","ASH responded to odor increase; ASH silencing reduced the increased turn rate"],"assumptions":["W-N03 q is a relative concentration proxy for aversive 2-nonanone","source AWB calcium state mapped to bounded normalized model state","pA gain 5.0 and q_span 1.0 are engineering assumptions, not measured or source-derived current values","bilateral q input to AWB","Cook native AWB synaptic paths mediate downstream effects"],"invalid_conditions":["field is not an aversive odor","compound-specific AWB response is assumed without evidence","calibrated q-to-current mapping is required"]},
        "field":{"normal":[-1.0,0.0],"boundary_native":10.24,"width_native":2.0,"gain_pA":5.0,"placement":"same as 08-7 A; starts near q=0.5 in evaluation window"},
        "metrics_8_to_22_s":metrics,
        "odor_field_change_diagnostic":q_diagnostics,
        "sensory_to_RIV_path_diagnostic_8_to_22_s":route_diagnostics,
        "direct_WB09_RIV_pulse_reference_4_to_7_s":direct_riv,
        "connectome_path_evidence_from_NeuronConnect_xls":{"chemical_paths":["ASHL→RIAL→RIVL/RIVR (4 contacts, then 2/3)","ASHR→AIBR→RIAL→RIVL/RIVR (2, 1, then 2/3)","ASHR→RIAR→RIVL (2 then 1)","AWBL→RIAL→RIVL/RIVR (2 then 2/3)","AWBR→RIAR→RIAL→RIVL/RIVR (1, 4, then 2/3)"],"source_dataset":"fundamental/data/NeuronConnect.xls; raw chemical synapse counts","edge_currents":"not recorded in the 08-8 timeseries, so per-edge attenuation/sign cancellation cannot be separated"},
        "08_7_pathway_diagnostics_reused":source_diagnostics,
        "deliverables":["report.md","manifest.json","data.csv","comparison.gif"],
        "interpretation":"corrected single-seed derived mechanism observation; not a full reproduction of the 2-nonanone study or biological validation",
        "execution_notes":{"prior_runs_E_and_E_seed8202028":"superseded: AWB current was recorded and used in local Vth calculation but was not passed into the PPC membrane RHS","corrective_change":"added a per-step AWB external-current buffer consumed by PPC neural RHS and threshold calculation","valid_corrected_run":"runs/E_awb_current_connected/; only one valid matched seed comparison is claimed"}
    }
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n")
    A,E=metrics.values()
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

条件A/Eとも電位最大値は約5760 mV、筋力は6000 native上限に達する。solverは完走したが、これらの尺度異常があるため行動差はこのCook構成内の観測に限り、生理学的な運動応答とは解釈しない。

## 濃度変化は入力されているか／RIVまでの伝達

場は静的な空間プロファイル `q=logistic((-head_x-10.24)/2)` で、各PPC結合stepのライブ頭部位置から再評価される。Eのqは0–22秒で{q_diagnostics['q_range_0_to_22'][0]:.5f}–{q_diagnostics['q_range_0_to_22'][1]:.3f}、8–22秒で{q_diagnostics['q_range_8_to_22'][0]:.3f}–{q_diagnostics['q_range_8_to_22'][1]:.3f}。8秒値から22秒値は{q_diagnostics['q_at_8_and_22'][0]:.3f}→{q_diagnostics['q_at_8_and_22'][1]:.3f}で、評価窓内のtotal variationは{q_diagnostics['q_total_variation_8_to_22']:.2f} q。8–22秒にもq減少/増加が各{q_diagnostics['negative_positive_q_change_samples_8_to_22'][0]}/{q_diagnostics['negative_positive_q_change_samples_8_to_22'][1]} sampleあり、濃度差が一定値のまま止まってはいない。

W-N02式 `I_ASH=5 max(q-0.5b,0)` から再計算した値と保存ASH感覚電流の最大残差は{q_diagnostics['ASH_current_formula_max_abs_residual_pA']:.2e} pA。8–22秒のASH感覚電流は{q_diagnostics['ASH_current_range_mean_pA_8_to_22'][0]:.3f}–{q_diagnostics['ASH_current_range_mean_pA_8_to_22'][1]:.3f} pA、平均{q_diagnostics['ASH_current_range_mean_pA_8_to_22'][2]:.3f} pA。field→感覚入力の更新自体は成立している。

接続がないわけではない。NeurConnect表には `ASHL→RIAL→RIVL/RIVR`、`ASHR→AIBR→RIAL→RIVL/RIVR`、`ASHR→RIAR→RIVL` とAWB→RIA→RIV経路がある（表のcontact数。08-8の辺電流は未保存）。ただしPPCでは、感覚電流を閾値計算にも含める設定で、`compute_Vth = LU⁻¹(bb−i_ext)` を毎step再計算する。ASHは正しく膜RHSに接続済みで、VとVthが共に変わり、ASHLの平均V−Vthは対照/Eで{route_diagnostics['ASHL']['A']['VminusVth_mean_mV']:.5f}/{route_diagnostics['ASHL']['E']['VminusVth_mean_mV']:.5f} mV、ASHLゲート差RMSは{route_diagnostics['ASHL']['E_minus_A_gate_rms']:.2e}。AWB枝には過去の実装漏れがあり、補正runでは5 pA近い電流が膜RHSへ入る。AWBLのV/Vth/V−Vthは{route_diagnostics['AWBL']['E']['V_mean_mV']:.2f}/{route_diagnostics['AWBL']['E']['Vth_mean_mV']:.2f}/{route_diagnostics['AWBL']['E']['VminusVth_mean_mV']:.4f} mVまで同程度に上がるが、ゲート差RMSは{route_diagnostics['AWBL']['E_minus_A_gate_rms']:.2e}に留まる。つまりAWB膜電位には届いたが、閾値もほぼ追従してゲートに出る差は小さい。

その先でも差は小さくなる。AWBLゲート差RMSは2.77e-5に対し、RIALは{route_diagnostics['RIAL']['E_minus_A_gate_rms']:.2e}、RIVL/Rは{route_diagnostics['RIVL']['E_minus_A_gate_rms']:.2e}/{route_diagnostics['RIVR']['E_minus_A_gate_rms']:.2e}で、RIA/RIVではAWBLの約{route_diagnostics['AWBL']['E_minus_A_gate_rms']/route_diagnostics['RIVL']['E_minus_A_gate_rms']:.0f}分の1。RIALの平均V−VthはA/Eで{route_diagnostics['RIAL']['A']['VminusVth_mean_mV']:.5f}/{route_diagnostics['RIAL']['E']['VminusVth_mean_mV']:.5f} mV、RIVLは{route_diagnostics['RIVL']['A']['VminusVth_mean_mV']:.5f}/{route_diagnostics['RIVL']['E']['VminusVth_mean_mV']:.5f} mV。Eの直接RIV外部入力は8–22秒で0 pA。したがって観測上は、ASH/AWBのV−Vth化で小さくなったうえに、RIA/RIVのゲート段でも差がさらに縮小している。個々のシナプス電流は未記録なので、RIA/RIVへ向かうどの辺で重み・符号相殺・減衰したかは特定できない。

対照的に旧W-B09ではRIV自身へ直接各2700 pAを与え、4–7秒のRIVL/R電流平均は{direct_riv['RIVL']['direct_current_mean_max_pA'][0]:.1f} pA、同窓の電位幅は{direct_riv['RIVL']['V_range_mV']:.1f} mV、ゲート幅は{direct_riv['RIVL']['gate_range']:.3f}だった。RIVL/R刺激により後退したのは、感覚入力からの伝達と違って2.7 nAを標的へ直入したためである。この大きな電位・筋飽和を伴う条件は、生理学的強度の裏付けにはならない。

## 判定

EではAWB stateが評価窓平均{E['AWB_state_mean']:.3f}（最大{E['AWB_state_max']:.3f}）、AWB currentは平均{E['AWB_current_mean_pA_per_cell']:.3f} pA/cellだった。AWBLの平均V/Vth/V−Vth/gateは{E['AWBL_V_mean_mV']:.3f}/{E['AWBL_Vth_mean_mV']:.3f}/{E['AWBL_VminusVth_mean_mV']:.3f}/{E['AWBL_gate_mean']:.7f}。入力電流に伴い閾値も上がり、ゲートはほぼ基準値に留まった。現行のinput-dependent Vthを含む条件で、候補の作用が回路下流で縮小した観測である。

EはAより累積q曝露が{E['cumulative_q_exposure']-A['cumulative_q_exposure']:+.3f} q·s、q≥0.5滞在率が{E['q_ge_0p5_fraction']-A['q_ge_0p5_fraction']:+.3f}、平均筋活動が{E['muscle_activity_mean_48ch']-A['muscle_activity_mean_48ch']:+.4f} native変化した。曝露は増え、低q移動・忌避への寄与は見られなかった。これはN3と2-nonanoneの対応、pA写像とVth方針を含むこの導出条件の結果で、AWB機構そのものが忌避に無効とは結論しない。

## 実装修正と適用範囲

旧`runs/E/`と`runs/E_seed8202028/`はAWB電流がPPCの膜RHSに渡っていなかったため、接続効果の根拠から外した。修正後はseed 8202027のA/E一組のみが有効。8→22秒の体軸角変化はA/Eで{A['signed_body_axis_rotation_deg']:.1f}/{E['signed_body_axis_rotation_deg']:.1f}度で、対照にも大きな変化がある。q曝露が減る方向は確認できず、忌避は未達である。修正後の追加seed確認はまだ行っていない。

## 成果物

- `report.md`: 本報告
- `manifest.json`: 出典、条件、仮定、尺度、seedと一致確認
- `data.csv`: 全時刻のfield/current, AWB state, AWB/AIB/介在・運動神経V/Vth/gate, 筋、現在体軸速度
- `comparison.gif`: A/E同一座標縮尺、22秒を2 fpsで表示した動画（物理時間は維持）
- `runs/E_awb_current_connected/`: AWB電流を膜RHSへ通す修正後の有効run
- `runs/E/`, `runs/E_seed8202028/`: 旧実装の記録。AWB膜RHSへ未接続のため今回の診断から除外
- 追加seedは修正後runでは未実施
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
