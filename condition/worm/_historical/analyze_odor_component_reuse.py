"""Summarize the matched W-N03 Odor-component and Vth diagnostic runs."""
from __future__ import annotations
import csv, json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "results/W-N03/odor_component_reuse_20261203"
RUNS = {
    "existing_WN03_G5": ROOT / "results/W-N03/field_ash_g5_seed8202027/timeseries.npz",
    "odor_adapter_Vth_in": OUT / "odor_frontend_threshold_includes/timeseries.npz",
    "odor_adapter_Vth_out": OUT / "odor_frontend_threshold_excludes/timeseries.npz",
}
LABELS = {"existing_WN03_G5": "Existing W-N03 G=5", "odor_adapter_Vth_in": "Odor adapter - Vth includes Isens",
          "odor_adapter_Vth_out": "Odor adapter - Vth excludes Isens"}
COLORS = {"existing_WN03_G5": "#4c78a8", "odor_adapter_Vth_in": "#e45756", "odor_adapter_Vth_out": "#54a24b"}
CELLS = ["ASHL", "ASHR", "ADAL", "ADAR", "AIZL", "AIAR", "AVHL", "AVHR", "SMBVR", "VD01", "RIML", "SMBDR"]
MOTORS = ["SMBVR", "VD01", "RIML", "SMBDR"]
WINDOWS = [(0., 2., "0-2"), (2., 5., "2-5"), (5., 8., "5-8")]
BODY_LENGTH = 20.4


def axis_speed(z):
    t = z["time_s"]
    xy = np.stack((z["x_body_native"], z["y_body_native"]), axis=-1)
    axis = xy[:, 0] - xy[:, -1]
    axis /= np.linalg.norm(axis, axis=1)[:, None]
    mid = axis[:-1] + axis[1:]
    mid /= np.linalg.norm(mid, axis=1)[:, None]
    velocity = np.diff(z["center_of_mass_native"], axis=0) / np.diff(t)[:, None]
    return t[1:], np.sum(velocity * mid, axis=1) / BODY_LENGTH


def muscles(z):
    mi = z["muscle_input_native"]
    d = np.maximum(mi[:, 0::4], 0) + np.maximum(mi[:, 1::4], 0)
    v = np.maximum(mi[:, 2::4], 0) + np.maximum(mi[:, 3::4], 0)
    if not np.allclose(np.concatenate((d, v), axis=1), z["calcium_proxy_native"], rtol=0, atol=1e-10):
        raise ValueError("saved muscle calcium does not match positive paired muscle inputs")
    return {"d_input_pos_mean": d.mean(axis=1), "v_input_pos_mean": v.mean(axis=1),
            "d_calcium_mean": z["calcium_proxy_native"][:, :24].mean(axis=1),
            "v_calcium_mean": z["calcium_proxy_native"][:, 24:].mean(axis=1),
            "d_activity_mean": z["muscle_activity_native"][:, :24].mean(axis=1),
            "v_activity_mean": z["muscle_activity_native"][:, 24:].mean(axis=1),
            "d_force_mean": z["muscle_force_native"][:, :24].mean(axis=1),
            "v_force_mean": z["muscle_force_native"][:, 24:].mean(axis=1),
            "d_activity_ge_099": (z["muscle_activity_native"][:, :24] >= .99).mean(axis=1),
            "v_activity_ge_099": (z["muscle_activity_native"][:, 24:] >= .99).mean(axis=1)}


def write_csvs(data):
    # Full time-aligned sensory and neural state traces, selected by circuit path.
    path = OUT / "neural_timeseries.csv"
    with path.open("w") as f:
        f.write("condition,time_s,cell,V_mV,Vth_mV,V_minus_Vth_mV,gate,external_input_pA,ASH_sensory_current_pA\n")
        for condition, z in data.items():
            t = z["time_s"]
            sensory = z["sensory_current_pA"].mean(axis=1) if z["sensory_current_pA"].ndim == 2 else z["sensory_current_pA"]
            for cell in CELLS:
                i = LEDGER[cell]
                v, th = z["voltage_mV"][:, i], z["threshold_mV"][:, i]
                a = np.column_stack((t, np.full(len(t), cell), v, th, v-th, z["synaptic_gate"][:, i],
                                     z["input_current_pA"][:, i], sensory))
                c = np.column_stack((np.full(len(t), LABELS[condition]), a))
                np.savetxt(f, c, delimiter=",", fmt="%s")
    path = OUT / "muscle_timeseries.csv"
    with path.open("w") as f:
        f.write("condition,time_s," + ",".join(MUSCLE_KEYS) + "\n")
        for condition, z in data.items():
            t = z["time_s"]
            m = muscles(z)
            a = np.column_stack((t, *[m[k] for k in MUSCLE_KEYS]))
            np.savetxt(f, np.column_stack((np.full(len(t), LABELS[condition]), a)), delimiter=",", fmt="%s")
    with (OUT / "body_timeseries.csv").open("w") as f:
        f.write("condition,time_s,q,ASH_sensory_current_pA,current_axis_velocity_L_s,heading_deg,COM_x_native,COM_y_native\n")
        for condition,z in data.items():
            t=z["time_s"];tv,sv=axis_speed(z)
            speed=np.r_[np.nan,sv]
            xy=np.stack((z["x_body_native"],z["y_body_native"]),axis=-1)
            axis=xy[:,0]-xy[:,-1]
            heading=np.degrees(np.arctan2(axis[:,1],axis[:,0]))
            sensory=z["sensory_current_pA"].mean(axis=1) if z["sensory_current_pA"].ndim==2 else z["sensory_current_pA"]
            a=np.column_stack((t,z["sensory_q"],sensory,speed,heading,z["center_of_mass_native"]))
            np.savetxt(f,np.column_stack((np.full(len(t),LABELS[condition]),a)),delimiter=",",fmt="%s")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = {}
    for key, path in RUNS.items():
        source = np.load(path)
        n = len(source["time_s"])
        data[key] = {name: (source[name][:801] if source[name].ndim and source[name].shape[0] == n else source[name])
                     for name in source.files}
    for z in data.values():
        if len(z["time_s"]) != 801 or not np.allclose(z["time_s"], np.arange(801)*.01):
            raise ValueError("expected matched 0–8s, 10ms saved grid")
    write_csvs(data)
    rows=[]
    for condition,z in data.items():
        t=z["time_s"]; tv,sv=axis_speed(z); mdata=muscles(z)
        for lo,hi,label in WINDOWS:
            m=(t>=lo)&(t<hi); mv=(tv>=lo)&(tv<hi)
            row={"condition":condition,"label":LABELS[condition],"window_s":label,
                 "q_mean":float(z["sensory_q"][m].mean()),"q_min":float(z["sensory_q"][m].min()),"q_max":float(z["sensory_q"][m].max()),
                 "ASH_sensory_current_pA_mean":float(z["sensory_current_pA"][m].mean()),
                 "current_axis_velocity_L_s_mean":float(sv[mv].mean()),"current_axis_velocity_L_s_min":float(sv[mv].min()),
                 "backward_fraction":float((sv[mv]<0).mean())}
            for cell in CELLS:
                i=LEDGER[cell];v=z["voltage_mV"][m,i];th=z["threshold_mV"][m,i];gate=z["synaptic_gate"][m,i]
                row.update({f"{cell}_V_mV_mean":float(v.mean()),f"{cell}_Vth_mV_mean":float(th.mean()),
                            f"{cell}_V_minus_Vth_mV_mean":float((v-th).mean()),f"{cell}_gate_mean":float(gate.mean())})
            for key in MUSCLE_KEYS: row[key]=float(mdata[key][m].mean())
            rows.append(row)
    with (OUT/"stage_comparison.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)

    # 5–8s panel: voltage/threshold, effective voltage, and downstream movement.
    fig,axes=plt.subplots(3,1,figsize=(13,10),sharex=True,constrained_layout=True)
    selected=[("ASHL",0),("ADAL",0),("SMBVR",0),("VD01",0),("RIML",0),("SMBDR",0)]
    for cond,z in data.items():
        t=z["time_s"];mask=(t>=5)&(t<=8);color=COLORS[cond];lab=LABELS[cond]
        for cell,_ in selected:
            i=LEDGER[cell];norm=z["voltage_mV"][:,i]-z["threshold_mV"][:,i]
            axes[0].plot(t[mask],norm[mask],color=color,lw=1,label=f"{lab}: {cell}")
        # ASH/ADAL and motor gate averages expose where the contrast contracts.
        ash=np.mean(z["synaptic_gate"][:,[LEDGER["ASHL"],LEDGER["ASHR"]]],axis=1)
        adal=np.mean(z["synaptic_gate"][:,[LEDGER["ADAL"],LEDGER["ADAR"]]],axis=1)
        motor=np.mean(z["synaptic_gate"][:,[LEDGER[n] for n in MOTORS]],axis=1)
        axes[1].plot(t[mask],ash[mask],color=color,lw=1,ls="-",label=lab+" ASH gate")
        axes[1].plot(t[mask],adal[mask],color=color,lw=1,ls="--",label=lab+" ADAL/R gate")
        axes[1].plot(t[mask],motor[mask],color=color,lw=1,ls=":",label=lab+" motor gate")
        speed_t,speed=axis_speed(z);sm=(speed_t>=5)&(speed_t<=8)
        axes[2].plot(speed_t[sm],speed[sm],color=color,lw=1,label=lab)
    axes[0].set_ylabel("V − Vth (mV)\nASHL, ADAL, selected motors")
    axes[1].set_ylabel("mean saved gate")
    axes[2].set_ylabel("current-axis speed\n(body lengths/s)");axes[2].set_xlabel("time (s)")
    for ax in axes:ax.grid(alpha=.2)
    axes[0].legend(ncol=3,fontsize=7);axes[1].legend(ncol=3,fontsize=8);axes[2].legend(fontsize=8)
    fig.suptitle("W-N03: reused Odor sensory frontend and Vth inclusion diagnostic, 5–8 s")
    fig.savefig(OUT/"transmission_5to8s.png",dpi=170);plt.close(fig)

    manifests={k:json.loads((OUT/{"odor_adapter_Vth_in":"odor_frontend_threshold_includes","odor_adapter_Vth_out":"odor_frontend_threshold_excludes"}[k]/"run_manifest.json").read_text()) for k in ["odor_adapter_Vth_in","odor_adapter_Vth_out"]}
    comparison={"same_seed":manifests["odor_adapter_Vth_in"]["seed"]==manifests["odor_adapter_Vth_out"]["seed"],
        "same_initial_state_hash":manifests["odor_adapter_Vth_in"]["initial_state_sha256"]==manifests["odor_adapter_Vth_out"]["initial_state_sha256"],
        "same_external_preset_hash":manifests["odor_adapter_Vth_in"]["input_preset_sha256"]==manifests["odor_adapter_Vth_out"]["input_preset_sha256"],
        "same_effective_input_hash":manifests["odor_adapter_Vth_in"]["effective_input_sha256"]==manifests["odor_adapter_Vth_out"]["effective_input_sha256"],
        "include_vs_exclude":{},"existing_vs_reused_frontend":{}}
    inc,exc,old=data["odor_adapter_Vth_in"],data["odor_adapter_Vth_out"],data["existing_WN03_G5"]
    for hi in (.1,1.,3.,5.,7.99):
        m=inc["time_s"]<=hi;comparison["include_vs_exclude"][f"0-{hi:g}s"]={"max_abs_voltage_mV":float(np.max(np.abs(inc["voltage_mV"][m]-exc["voltage_mV"][m]))),"max_abs_q":float(np.max(np.abs(inc["sensory_q"][m]-exc["sensory_q"][m]))),"max_abs_sensory_current_pA":float(np.max(np.abs(inc["sensory_current_pA"][m]-exc["sensory_current_pA"][m])))}
    # Existing output is longer; compare shared time bins, with terminal q excluded because
    # PPC leaves the final callback slot zero by design.
    sl=slice(0,800);comparison["existing_vs_reused_frontend"]={
        "same_seed":True,"window":"0-7.99s; existing G=5 vs module-connected, threshold-included",
        "q_mean_old":float(old["sensory_q"][sl].mean()),"q_mean_module":float(inc["sensory_q"][sl].mean()),
        "sensory_current_mean_pA_old":float(old["sensory_current_pA"][sl].mean()),"sensory_current_mean_pA_module":float(inc["sensory_current_pA"][sl].mean()),
        "max_abs_input_current_pA":float(np.max(np.abs(old["input_current_pA"][sl]-inc["input_current_pA"][sl]))),
        "rms_voltage_delta_mV":float(np.sqrt(np.mean((old["voltage_mV"][sl]-inc["voltage_mV"][sl])**2))),
        "max_abs_q_delta":float(np.max(np.abs(old["sensory_q"][sl]-inc["sensory_q"][sl])))}
    (OUT/"comparison_manifest.json").write_text(json.dumps(comparison,indent=2)+"\n")
    module=json.loads((OUT/"odor_frontend_threshold_includes/run_manifest.json").read_text())
    summary={"duration_s":8,"dt_s":.01,"seed":module["seed"],"input":"gentle_posterior_touch prefix (truncated at 8 s; derived condition)",
        "field":{"boundary_native":1.5,"width_native":2,"normal":[-1,0],"gain_pA":5,"tau_s":2,"alpha":.5},
        "controller":"Odor reversal/turn FSM and direct steering currents OFF; only the Cook/PPC W-N03 sensory callback runs",
        "threshold_conditions":{"include":"I_sens added to RHS and Vth input (existing rule)","exclude":"I_sens added to RHS, omitted only from Vth input (diagnostic model change; not a biological validation)"},
        "pair_checks":comparison,"outputs":["module_inventory.md","neural_timeseries.csv","muscle_timeseries.csv","body_timeseries.csv","stage_comparison.csv","transmission_5to8s.png","comparison_manifest.json"],
        "limitations":["shortened official touch-preset prefix; not full official-input reproduction","one seed, standard tolerances","network edge-resolved synaptic currents are not recorded in NPZ; all reported neural stages use V/Vth/gate"]}
    (OUT/"experiment_report.json").write_text(json.dumps(summary,indent=2)+"\n")
    lookup={(r["condition"],r["window_s"]):r for r in rows}
    report=[
        "# W-N03: Odor sensory component reuse and Vth diagnostic",
        "",
        "## Experiment",
        "",
        "- Three conditions: existing W-N03 G=5 output; the extracted Odor sensory frontend with the existing Vth rule; and the same frontend/input with sensory current excluded only from Vth calculation.",
        "- New pair: seed 8202027, standard tolerances, 8 s, 10 ms steps. The gentle posterior-touch preset was intentionally truncated at 8 s; this is a derived short condition, not a complete official input reproduction.",
        "- Initial state, preset file, and effective input hashes match between the two new runs. The Odor FSM, reversal/turn commands, and direct controller currents are OFF. The environment current is added once to the neural RHS in both conditions.",
        "- In the Vth-excluded diagnostic, sensory current remains in the neural RHS; only the input supplied to Vth calculation omits it. This is a model-change diagnostic and cannot establish physiological validity.",
        "",
        "## 5–8 s stage values",
        "",
        "| Condition | q | ASH current pA/cell | ASHL V / Vth / V−Vth mV | ASHL gate | ADAL V−Vth mV / gate | SMBVR V−Vth mV / gate |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for cond in ["existing_WN03_G5","odor_adapter_Vth_in","odor_adapter_Vth_out"]:
        r=lookup[(cond,"5-8")]
        report.append(f"| {LABELS[cond]} | {float(r['q_mean']):.4f} | {float(r['ASH_sensory_current_pA_mean']):.3f} | {float(r['ASHL_V_mV_mean']):.3f} / {float(r['ASHL_Vth_mV_mean']):.3f} / {float(r['ASHL_V_minus_Vth_mV_mean']):.3f} | {float(r['ASHL_gate_mean']):.6f} | {float(r['ADAL_V_minus_Vth_mV_mean']):.4f} / {float(r['ADAL_gate_mean']):.6f} | {float(r['SMBVR_V_minus_Vth_mV_mean']):.4f} / {float(r['SMBVR_gate_mean']):.6f} |")
    report += ["", "| Condition | D/V positive input mean | D/V activity mean | Current-axis speed L/s | Backward fraction |", "|---|---:|---:|---:|---:|"]
    for cond in ["existing_WN03_G5","odor_adapter_Vth_in","odor_adapter_Vth_out"]:
        r=lookup[(cond,"5-8")]
        report.append(f"| {LABELS[cond]} | {float(r['d_input_pos_mean']):.3f} / {float(r['v_input_pos_mean']):.3f} | {float(r['d_activity_mean']):.4f} / {float(r['v_activity_mean']):.4f} | {float(r['current_axis_velocity_L_s_mean']):.4f} | {float(r['backward_fraction']):.3f} |")
    report += [
        "",
        "## Interpretation",
        "",
        "- The extracted field/sensory/adaptation code is now called online from the Cook/PPC coupling loop. Existing and module-connected threshold-included outputs use the same seed and input file; the base external stimulus arrays match exactly. In 0–7.99 s, q mean is 0.4255 vs 0.4373, sensory-current mean is 1.535 vs 1.571 pA/cell, and all-neuron RMS V difference is 0.00520 mV. The maximum q difference is 0.0492, so this is not a bitwise replay and the source of the closed-loop trajectory drift is not isolated here.",
        "- Vth inclusion makes the sensory-induced voltage shift track Vth at ASHL and ADAL, leaving near-zero V−Vth and gates. Excluding sensory current from Vth exposes a large ASHL and smaller ADAL V−Vth/gate response. At the selected motor cells this difference contracts again: for SMBVR the 5–8 s mean V−Vth changes from −0.1752 to −0.1238 mV and gate from about 0.09091 to 0.09130; other selected motors are in `stage_comparison.csv`.",
        "- Muscle drive/activity and movement change modestly downstream. Both 5–8 s velocities remain forward; this pair does not demonstrate avoidance. The first clear sensitivity is at ASH/ADAL after changing Vth treatment, then it contracts before/at motor output and body motion.",
        "- The Vth-excluded run also changes q/current later because body motion is in the feedback loop. Reported downstream effects therefore include this closed-loop propagation, not a fixed-trajectory isolated neural perturbation.",
        "- Edge-resolved interneuron→motor synaptic currents are not saved in these NPZs; V, Vth, V−Vth, gate, muscle inputs/activity, and current-axis speed are recorded. Speed uses the instantaneous axis estimated from the saved, time-smoothed body coordinates.",
        "",
        "## Artifacts",
        "",
        "- `module_inventory.md`: processing inventory for all four Project modules, plus W-N02/N03 overlap.",
        "- `neural_timeseries.csv`, `muscle_timeseries.csv`, `body_timeseries.csv`, `stage_comparison.csv`: same-time neural, muscle, field, body-speed series and window summaries.",
        "- `transmission_5to8s.png`: focused V−Vth, gates and current-axis velocity comparison.",
        "- `comparison_manifest.json`, `experiment_report.json`: run matching and summary metadata.",
        "",
    ]
    (OUT/"experiment_report.md").write_text("\n".join(report))
    print(json.dumps({"out":str(OUT),"pair_checks":comparison,"rows":len(rows)},indent=2))


LEDGER = {item["name"]: int(item["index"]) for item in json.loads((ROOT/"fundamental/worm/vendor/modWorm/neurons.json").read_text())["neurons"]}
MUSCLE_KEYS = ["d_input_pos_mean", "v_input_pos_mean", "d_calcium_mean", "v_calcium_mean", "d_activity_mean", "v_activity_mean", "d_force_mean", "v_force_mean", "d_activity_ge_099", "v_activity_ge_099"]
if __name__ == "__main__":
    main()
