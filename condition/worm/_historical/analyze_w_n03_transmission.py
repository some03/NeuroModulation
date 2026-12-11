"""Compare saved W-N03 G=0/G=5 field runs along the sensory-to-movement path."""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
VENDOR = ROOT / "fundamental/worm/vendor/modWorm"
DATA = ROOT / "fundamental/data"
DEFAULT_OUT = ROOT / "results/W-N03/transmission_analysis"


def cook_direct_targets():
    import pandas as pd
    path = DATA / "41586_2019_1352_MOESM9_ESM.xlsx"
    df = pd.read_excel(path, sheet_name="hermaphrodite chemical", engine="openpyxl")
    a = df.to_numpy()
    row_names = a[2:-1, 2].astype(str)
    col_names = a[1, 3:-1].astype(str)
    mat = np.nan_to_num(a[2:-1, 3:-1].astype(float))
    ledger = {x["name"]: int(x["index"]) for x in json.loads((VENDOR / "neurons.json").read_text())["neurons"]}
    found = {}
    for src in ("ASHL", "ASHR"):
        row = mat[list(row_names).index(src)]
        found[src] = [(str(col_names[j]), float(row[j])) for j in np.flatnonzero(row > 0)
                      if str(col_names[j]) in ledger]
    outgoing = {str(src): [(str(col_names[j]), float(mat[i, j])) for j in np.flatnonzero(mat[i] > 0)
                           if str(col_names[j]) in ledger]
                for i, src in enumerate(row_names) if str(src) in ledger}
    return ledger, found, outgoing


def current_axis_series(z):
    t = z["time_s"]
    xy = np.stack((z["x_body_native"], z["y_body_native"]), axis=-1)
    axis = xy[:, 0] - xy[:, -1]
    axis /= np.linalg.norm(axis, axis=1)[:, None]
    mid = axis[:-1] + axis[1:]
    mid /= np.linalg.norm(mid, axis=1)[:, None]
    v = np.diff(z["center_of_mass_native"], axis=0) / np.diff(t)[:, None]
    return t[1:], np.sum(v * mid, axis=1) / 20.4, np.degrees(np.arctan2(axis[:, 1], axis[:, 0]))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--g0", type=Path, default=ROOT/"results/W-N03/field_g0_seed8202027/timeseries.npz")
    ap.add_argument("--g5", type=Path, default=ROOT/"results/W-N03/field_ash_g5_seed8202027/timeseries.npz")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    g0, g5 = np.load(args.g0), np.load(args.g5)
    if not np.array_equal(g0["time_s"], g5["time_s"]):
        raise ValueError("G=0 and G=5 grids do not match")
    t = g0["time_s"]
    ledger, direct, outgoing = cook_direct_targets()
    groups = {x["name"]: x["group"] for x in json.loads((VENDOR/"neurons.json").read_text())["neurons"]}
    names = ["ASHL", "ASHR"]
    direct_names = sorted({n for pairs in direct.values() for n, w in pairs
                           if n in ledger and groups.get(n) == "inter"})
    # Rank direct ASH targets by observed voltage response; retain strongest six.
    direct_rank = sorted(direct_names, key=lambda n: float(np.sqrt(np.mean((g5["voltage_mV"][:, ledger[n]]-g0["voltage_mV"][:, ledger[n]])**2))), reverse=True)
    selected_interneurons = direct_rank[:6]
    connected_motor_names = sorted({target for source in selected_interneurons
                                    for target, _ in outgoing.get(source, [])
                                    if groups.get(target) == "motor"})
    motor_names = connected_motor_names
    selected_motor = sorted(motor_names, key=lambda n: float(np.sqrt(np.mean((g5["voltage_mV"][:, ledger[n]]-g0["voltage_mV"][:, ledger[n]])**2))), reverse=True)[:4]

    times0, speed0, heading0 = current_axis_series(g0)
    times5, speed5, heading5 = current_axis_series(g5)
    ranges = [(0, 3), (3, 5), (5, 8), (8, 10), (10, 13.99)]
    rows = []
    def add(stage, window, metric, a, b, unit, note=""):
        rows.append({"stage":stage,"window_s":window,"metric":metric,"G0":float(a),"G5":float(b),"G5_minus_G0":float(b-a),"unit":unit,"note":note})
    def mask(tvec, lo, hi): return (tvec >= lo) & (tvec < hi)
    for lo, hi in ranges:
        w=f"{lo:g}-{hi:g}"
        m=mask(t,lo,hi); mv=mask(times0,lo,hi)
        for key, label in (("sensory_q","head_local_q"),("sensory_current_pA","sensory_current")):
            a=np.asarray(g0[key][m]); b=np.asarray(g5[key][m])
            if a.ndim>1: a=a.mean(axis=1); b=b.mean(axis=1)
            add("field/sensory",w,label+"_mean",a.mean(),b.mean(),"normalized q" if key=="sensory_q" else "pA/cell")
            if key=="sensory_q": add("field/sensory",w,"q_fraction_ge_0p5",np.mean(a>=.5),np.mean(b>=.5),"fraction")
        for n in names + selected_interneurons + selected_motor:
            i=ledger[n]
            if n in names:
                ci=names.index(n)
                add("sensory_neuron",w,n+"_sensory_current_mean",g0["sensory_current_pA"][m,ci].mean(),g5["sensory_current_pA"][m,ci].mean(),"pA/cell")
            add("sensory_neuron" if n in names else ("direct_interneuron" if n in selected_interneurons else "motor_neuron"),w,n+"_voltage_mean",g0["voltage_mV"][m,i].mean(),g5["voltage_mV"][m,i].mean(),"mV")
            add("sensory_neuron" if n in names else ("direct_interneuron" if n in selected_interneurons else "motor_neuron"),w,n+"_voltage_rms_delta",0.,np.sqrt(np.mean((g5["voltage_mV"][m,i]-g0["voltage_mV"][m,i])**2)),"mV RMS; G0 column is reference")
            add("sensory_neuron" if n in names else ("direct_interneuron" if n in selected_interneurons else "motor_neuron"),w,n+"_gate_mean",g0["synaptic_gate"][m,i].mean(),g5["synaptic_gate"][m,i].mean(),"model gate")
        add("movement",w,"current_body_axis_velocity",speed0[mv].mean(),speed5[mv].mean(),"body lengths/s")
        add("movement",w,"heading_mean_deg",np.rad2deg(np.angle(np.mean(np.exp(1j*np.deg2rad(heading0[m]))))),np.rad2deg(np.angle(np.mean(np.exp(1j*np.deg2rad(heading5[m]))))),"degrees")
        for side, cols in (("dorsal",slice(0,24)),("ventral",slice(24,48))):
            add("muscle",w,side+"_activity_mean",g0["muscle_activity_native"][m,cols].mean(),g5["muscle_activity_native"][m,cols].mean(),"model activity")
            add("muscle",w,side+"_force_mean",g0["muscle_force_native"][m,cols].mean(),g5["muscle_force_native"][m,cols].mean(),"native force")
        add("muscle",w,"dorsal_minus_ventral_activity",g0["muscle_activity_native"][m,:24].mean()-g0["muscle_activity_native"][m,24:].mean(),g5["muscle_activity_native"][m,:24].mean()-g5["muscle_activity_native"][m,24:].mean(),"model activity")
        add("muscle",w,"dorsal_minus_ventral_force",g0["muscle_force_native"][m,:24].mean()-g0["muscle_force_native"][m,24:].mean(),g5["muscle_force_native"][m,:24].mean()-g5["muscle_force_native"][m,24:].mean(),"native force")
    with (args.out/"stage_metrics.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n"); writer.writeheader(); writer.writerows(rows)

    # Cell-selection and source-connectivity evidence.
    conn_rows=[]
    for src,pairs in direct.items():
        for target,weight in pairs:
            if target in selected_interneurons:
                i=ledger[target]
                conn_rows.append({"source":src,"target":target,"Cook_chemical_weight":weight,"selected":True,
                                  "selection_reason":"direct ASH chemical target and among the six largest observed G5-vs-G0 voltage RMS differences"})
    for src in selected_interneurons:
        for target, weight in outgoing.get(src, []):
            if target in selected_motor:
                conn_rows.append({"source":src,"target":target,"Cook_chemical_weight":weight,"selected":True,
                                  "selection_reason":"Cook chemical edge from a selected direct ASH interneuron; among measured motor cells ranked by full-run voltage RMS difference"})
    with (args.out/"selected_neural_cells.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=["source","target","Cook_chemical_weight","selected","selection_reason"],lineterminator="\n"); writer.writeheader(); writer.writerows(conn_rows)

    metadata={"source_runs":[str(args.g0),str(args.g5)],"seed":8202027,"duration_s":float(t[-1]),
      "representative_interneurons_ranked_by_full_run_voltage_RMS_delta":selected_interneurons,
      "representative_motor_neurons_ranked_by_full_run_voltage_RMS_delta_with_selected_interneuron_Cook_input":selected_motor,
      "ASH_direct_targets_from_Cook_chemical_sheet":direct,
      "muscle_mapping":"48 activity/force columns: dorsal summed left/right segments 0-23; ventral summed left/right segments 24-47 per official muscle_dynamics.fwd_muscle_Calcium;" ,
      "body_axis":"instantaneous unit vector from saved tail endpoint to saved head endpoint; projects displacement of arithmetic mean of 192 resampled body points (not mass-weighted COM); saved x/y and thus axis are time-smoothed in upstream exporter",
      "head_position_caveat":"online q is saved at coupling steps from live unsmoothed body state; exported x/y are time-smoothed, so head-position comparison is approximate",
      "exposure":"q is dimensionless proxy, not calibrated physical concentration; exposure summary is time fraction q>=0.5",
      "stage_interpretation":"RMS voltage deltas measured across full run for ranking, stage means/deltas computed in stage_metrics.csv"}
    (args.out/"analysis_manifest.json").write_text(json.dumps(metadata,indent=2)+"\n")
    print(json.dumps({"out":str(args.out),"interneurons":selected_interneurons,"motor_neurons":selected_motor},indent=2))

if __name__=="__main__": main()
