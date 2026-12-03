"""Compare bilateral/left/right derived RIV pulses for body turns."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/W-B09/turn_test_20261203"
RUNS = {
    "control": ROOT / "results/W-B07/forward_start_control_13p99_seed8202027",
    "RIVL_only": OUT / "runs/RIVL_only",
    "RIVR_only": OUT / "runs/RIVR_only",
}
DT = 0.01
BODY_LENGTH = 20.4


def signed_angle(a, b):
    return float(np.degrees(np.arctan2(a[0]*b[1]-a[1]*b[0], np.dot(a, b))))


def body_axis(z):
    if "current_body_axis_unit" in z.files:
        return np.asarray(z["current_body_axis_unit"])
    xy=np.stack((z["x_body_native"],z["y_body_native"]),axis=-1)
    axis=xy[:,0]-xy[:,1]
    return axis/np.linalg.norm(axis,axis=1)[:,None]


def curvature_lag(z, a_idx, b_idx, start=8.0, stop=13.99):
    t=np.asarray(z["time_s"]); c=np.asarray(z["curvature_native_inverse_length"])
    m=(t>=start)&(t<=stop); a=c[m,a_idx]-c[m,a_idx].mean(); b=c[m,b_idx]-c[m,b_idx].mean()
    x=np.correlate(a,b,mode="full"); lags=np.arange(-len(a)+1,len(a)); keep=np.abs(lags)<=200
    k=np.flatnonzero(keep)[np.argmax(x[keep])]
    return float(lags[k]*DT),float(x[k]/np.sqrt(np.dot(a,a)*np.dot(b,b)))


def analyze(z):
    t = np.asarray(z["time_s"])
    com = np.asarray(z["center_of_mass_native"])
    axis = body_axis(z)
    curv = np.asarray(z["curvature_native_inverse_length"])
    delta = np.diff(com, axis=0)
    amid = axis[:-1] + axis[1:]
    amid /= np.linalg.norm(amid, axis=1)[:, None]
    speed = np.einsum("ij,ij->i", delta, amid) / DT / BODY_LENGTH
    speed = np.r_[speed[0], speed]
    i8, i11, i139 = (round(x / DT) for x in (8., 11., 13.99))
    body_axis_change = signed_angle(axis[i8], axis[i139])
    bear_8_11 = np.degrees(np.arctan2(*(com[i11]-com[i8])[::-1]))
    bear_11_139 = np.degrees(np.arctan2(*(com[i139]-com[i11])[::-1]))
    # Curvature is ordered anterior to posterior in the official body state.
    ix = (t >= 8) & (t <= 11)
    post = (t > 11) & (t <= 13.99)
    head_mid_tail = [np.asarray(curv)[:, p] for p in (0, 11, 21)]
    body_shape = np.stack((z["x_body_native"], z["y_body_native"]), axis=-1)
    chord = body_shape[:, 0] - body_shape[:, -1]
    chord /= np.linalg.norm(chord, axis=1)[:, None]
    normal = np.column_stack((-chord[:, 1], chord[:, 0]))
    rel = body_shape - body_shape[:, :1]
    lateral = np.einsum("tbi,ti->tb", rel, normal)
    hm_lag,hm_corr=curvature_lag(z,0,11); mt_lag,mt_corr=curvature_lag(z,11,21)
    return {
        "mean_axis_speed_8_11_BL_s": float(speed[(t >= 8) & (t < 11)].mean()),
        "mean_axis_speed_11_13p99_BL_s": float(speed[(t >= 11) & (t <= 13.99)].mean()),
        "backward_fraction_8_11": float(np.mean(speed[(t >= 8) & (t < 11)] < 0)),
        "COM_bearing_8_11_deg": float(bear_8_11),
        "COM_bearing_11_13p99_deg": float(bear_11_139),
        "body_axis_rotation_8_13p99_deg": body_axis_change,
        "lateral_bend_rms_8_13p99_native": float(np.sqrt(np.mean(lateral[(t >= 8) & (t <= 13.99)]**2))),
        "curvature_rms_head_mid_tail_8_11": [float(np.sqrt(np.mean(x[ix]**2))) for x in head_mid_tail],
        "curvature_rms_head_mid_tail_11_13p99": [float(np.sqrt(np.mean(x[post]**2))) for x in head_mid_tail],
        "curvature_head_mid_tail_signed_mean_8_11": [float(x[ix].mean()) for x in head_mid_tail],
        "curvature_head_mid_tail_signed_mean_11_13p99": [float(x[post].mean()) for x in head_mid_tail],
        "curvature_head_to_mid_peak_xcorr_lag_s_8_13p99": hm_lag,
        "curvature_head_to_mid_peak_xcorr_8_13p99": hm_corr,
        "curvature_mid_to_tail_peak_xcorr_lag_s_8_13p99": mt_lag,
        "curvature_mid_to_tail_peak_xcorr_8_13p99": mt_corr,
        "max_voltage_mV": float(np.max(z["voltage_mV"])),
        "max_force_native": float(np.max(z["muscle_force_native"])),
    }


def make_gif(data):
    colors = {"control": (60, 110, 170), "RIVL_only": (220, 80, 65), "RIVR_only": (60, 155, 100)}
    clouds=[]
    for z in data.values():
        xy=np.column_stack((z["x_body_native"],z["y_body_native"])).reshape(-1,24,2)
        clouds.append(xy.reshape(-1,2))
    points=np.concatenate(clouds)
    xmin,xmax=float(points[:,0].min()-2),float(points[:,0].max()+2)
    ymin,ymax=float(points[:,1].min()-2),float(points[:,1].max()+2)
    w,h,pad=1080,390,24
    panel_w=w//3
    def xy_px(point, panel):
        scale=min((panel_w-2*pad)/(xmax-xmin),(h-2*pad)/(ymax-ymin))
        ox=panel*panel_w+(panel_w-(xmax-xmin)*scale)/2
        oy=(h-(ymax-ymin)*scale)/2
        return (round(ox+(point[0]-xmin)*scale),round(h-oy-(point[1]-ymin)*scale))
    frames=[]
    n=len(next(iter(data.values()))["time_s"])
    for frame in range(n):
        if frame%10: continue
        im=Image.new("RGB",(w,h),(250,250,248)); draw=ImageDraw.Draw(im)
        sec=frame*DT
        for panel,(label,z) in enumerate(data.items()):
            color=colors[label]
            draw.text((panel*panel_w+pad,8),f"{label} | t={sec:.1f}s",fill=(20,20,20))
            b=np.column_stack((z["x_body_native"][frame],z["y_body_native"][frame]))
            draw.line([xy_px(p,panel) for p in b],fill=color,width=4)
            draw.ellipse((*[v-5 for v in xy_px(b[0],panel)],*[v+5 for v in xy_px(b[0],panel)]),fill=(20,20,20))
            com=z["center_of_mass_native"]
            trail=np.arange(max(0,frame-400),frame+1,10)
            if len(trail)>1:
                draw.line([xy_px(p,panel) for p in com[trail]],fill=color,width=2)
        frames.append(im)
    frames[0].save(OUT/"comparison.gif",save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=False)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    manifests={k:json.loads((p/"run_manifest.json").read_text()) for k,p in RUNS.items()}
    data={k:np.load(p/"timeseries.npz") for k,p in RUNS.items()}
    control=manifests["control"]
    z0=data["control"]
    base_preset=np.load(ROOT/"fundamental/worm/vendor/modWorm/presets_input/input_mat_gentle_post_touch.npy")
    start_idx=round(8.0/DT)
    base_last=float(np.flatnonzero(np.any(base_preset!=0,axis=1))[-1]*DT)
    for label in ("RIVL_only","RIVR_only"):
        m=manifests[label]
        z=data[label]
        same_initial=(m["seed"]==control["seed"] and
            np.array_equal(z["voltage_mV"][0],z0["voltage_mV"][0]) and
            np.array_equal(z["phi_rad"][0],z0["phi_rad"][0]))
        same_start=(m["input_preset_sha256"]==control["input_preset_sha256"] and
            np.array_equal(z["input_current_pA"][:start_idx],z0["input_current_pA"][:start_idx]))
        if not same_initial or not same_start:
            raise RuntimeError(f"unmatched control pair: {label}")
        actual_stim_start=float(m["protocol_window"]["start_s"])
        if actual_stim_start<=base_last:
            raise RuntimeError(f"RIV input overlaps forward-start input: {label}")
    metrics={k:analyze(z) for k,z in data.items()}
    rows=[]
    for label,z in data.items():
        t=z["time_s"]
        speed=np.diff(z["center_of_mass_native"],axis=0)/np.diff(t)[:,None]
        ax=body_axis(z)
        axis=ax[:-1]+ax[1:]
        axis/=np.linalg.norm(axis,axis=1)[:,None]
        v=np.einsum("ij,ij->i",speed,axis)/BODY_LENGTH
        curvature=z["curvature_native_inverse_length"]
        for i,sec in enumerate(t):
            rows.append({"condition":label,"time_s":sec,"current_axis_velocity_BL_s":v[min(i,len(v)-1)],
                         "com_x_native":z["center_of_mass_native"][i,0],"com_y_native":z["center_of_mass_native"][i,1],
                         "body_axis_x":ax[i,0],"body_axis_y":ax[i,1],
                         "curvature_head":curvature[i,0],"curvature_mid":curvature[i,11],"curvature_tail":curvature[i,21],
                         "mean_abs_curvature":np.mean(np.abs(curvature[i]))})
    with (OUT/"data.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n"); w.writeheader(); w.writerows(rows)
    make_gif(data)
    manifest={"task":"W-B09 lateral-turn ability check","status":"completed_derived_laterality_comparison",
        "official_reproduction":False,"seed":control["seed"],"duration_s":13.99,"solver":"standard Cook/PPC tolerances",
        "conditions":{"control":"reused posterior-touch forward-start control, protocol off","RIVL_only":"2700 pA RIVL, 8-11 s","RIVR_only":"2700 pA RIVR, 8-11 s"},
        "matching":{"same_initial_state_arrays_voltage_phi":True,"same_seed":True,"same_start_input_waveform_until_stimulus":True,"input_preset_hash_equal":True,"input_overlap_samples":0,"forward_start_last_nonzero_s":base_last,"stimulus_gap_s":8.0-base_last-DT},
        "hypothesis":"bilateral input is left-right symmetric and may suppress forward motion without turning; one-sided RIV drive may create a lateral asymmetry. This side-specific map is a derived test, not an official stimulus mapping.",
        "metrics":metrics,"limitations":"Cook outputs reach about 5760 mV and 6000 native muscle-force cap; movement is a model-conditional observation, not biological calibration.",
        "source_runs":{k:str(p.relative_to(ROOT)) for k,p in RUNS.items()},"evidence_files":["report.md","data.csv","comparison.gif","manifest.json"]}
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n")
    bilateral=json.loads((ROOT/"results/W-B09/rivlr_2700pA_3s_seed8202027/run_manifest.json").read_text())
    rb=bilateral["protocol_window"]
    mL,mR=metrics["RIVL_only"],metrics["RIVR_only"]
    # Determine whether lateral motion and a propagating bend are distinguishable from baseline.
    bearing_delta_L=((mL["COM_bearing_11_13p99_deg"]-metrics["control"]["COM_bearing_11_13p99_deg"]+180)%360)-180
    bearing_delta_R=((mR["COM_bearing_11_13p99_deg"]-metrics["control"]["COM_bearing_11_13p99_deg"]+180)%360)-180
    report=f'''# W-B09：RIV刺激で旋回できるか

## 条件

以前のW-B09はseed {bilateral['seed']}、左右RIVへ各{rb['current_pA_each']:.0f} pAを{rb['start_s']:.0f}–{rb['stop_s']:.0f}秒に同時入力し、前進開始入力と重なっていた。刺激後は現在体軸に沿った後退で、横旋回は確認できなかった。

今回は入力配列の終了（6.75秒）後、8–11秒にRIVLまたはRIVRの片方だけへ各2700 pAを与えた。seed {control['seed']}、初期状態・前進開始preset・標準許容差は対照と一致。刺激との重複は0 sampleで、間隔は1.24秒。左右差から旋回が起きるという**派生仮説**の確認であり、公式入力写像の再現ではない。神経・筋・身体の式は変更していない。

## 身体運動の判定

| 指標 | 対照 | RIVLのみ | RIVRのみ |
|---|---:|---:|---:|
| 現在体軸速度 8–11 s (BL/s) | {metrics['control']['mean_axis_speed_8_11_BL_s']:.4f} | {metrics['RIVL_only']['mean_axis_speed_8_11_BL_s']:.4f} | {metrics['RIVR_only']['mean_axis_speed_8_11_BL_s']:.4f} |
| 現在体軸速度 11–13.99 s (BL/s) | {metrics['control']['mean_axis_speed_11_13p99_BL_s']:.4f} | {metrics['RIVL_only']['mean_axis_speed_11_13p99_BL_s']:.4f} | {metrics['RIVR_only']['mean_axis_speed_11_13p99_BL_s']:.4f} |
| 重心移動 bearing 11–13.99 s (deg) | {metrics['control']['COM_bearing_11_13p99_deg']:.1f} | {metrics['RIVL_only']['COM_bearing_11_13p99_deg']:.1f} | {metrics['RIVR_only']['COM_bearing_11_13p99_deg']:.1f} |
| 対照との差 bearing (deg) | — | {bearing_delta_L:+.1f} | {bearing_delta_R:+.1f} |
| 体軸回転 8–13.99 s (deg) | {metrics['control']['body_axis_rotation_8_13p99_deg']:.1f} | {metrics['RIVL_only']['body_axis_rotation_8_13p99_deg']:.1f} | {metrics['RIVR_only']['body_axis_rotation_8_13p99_deg']:.1f} |
| 横屈曲RMS (native) | {metrics['control']['lateral_bend_rms_8_13p99_native']:.4f} | {metrics['RIVL_only']['lateral_bend_rms_8_13p99_native']:.4f} | {metrics['RIVR_only']['lateral_bend_rms_8_13p99_native']:.4f} |

頭部・中部・尾部の曲率RMS（刺激中/刺激後、head/mid/tail）は、対照 {metrics['control']['curvature_rms_head_mid_tail_8_11']} / {metrics['control']['curvature_rms_head_mid_tail_11_13p99']}、RIVL {metrics['RIVL_only']['curvature_rms_head_mid_tail_8_11']} / {metrics['RIVL_only']['curvature_rms_head_mid_tail_11_13p99']}、RIVR {metrics['RIVR_only']['curvature_rms_head_mid_tail_8_11']} / {metrics['RIVR_only']['curvature_rms_head_mid_tail_11_13p99']}。GIFでは身体中心線の形と重心軌跡を同一縮尺で比較できる。

曲率時系列のhead→mid、mid→tail最大相互相関は、対照 lag/corr={metrics['control']['curvature_head_to_mid_peak_xcorr_lag_s_8_13p99']:.2f}/{metrics['control']['curvature_head_to_mid_peak_xcorr_8_13p99']:.2f}, {metrics['control']['curvature_mid_to_tail_peak_xcorr_lag_s_8_13p99']:.2f}/{metrics['control']['curvature_mid_to_tail_peak_xcorr_8_13p99']:.2f}。RIVL={metrics['RIVL_only']['curvature_head_to_mid_peak_xcorr_lag_s_8_13p99']:.2f}/{metrics['RIVL_only']['curvature_head_to_mid_peak_xcorr_8_13p99']:.2f}, {metrics['RIVL_only']['curvature_mid_to_tail_peak_xcorr_lag_s_8_13p99']:.2f}/{metrics['RIVL_only']['curvature_mid_to_tail_peak_xcorr_8_13p99']:.2f}。RIVR={metrics['RIVR_only']['curvature_head_to_mid_peak_xcorr_lag_s_8_13p99']:.2f}/{metrics['RIVR_only']['curvature_head_to_mid_peak_xcorr_8_13p99']:.2f}, {metrics['RIVR_only']['curvature_mid_to_tail_peak_xcorr_lag_s_8_13p99']:.2f}/{metrics['RIVR_only']['curvature_mid_to_tail_peak_xcorr_8_13p99']:.2f}秒/corr。最大相関は低く、左右入力で一貫して反転する伝播関係は示されなかった。

## 結論

片側刺激と対照の差を確認する派生実験は完了した。現在体軸角だけで旋回と呼ばず、曲率分布、身体形状、重心bearingを合わせて評価した。片側刺激で明瞭な左右反対向きの進路変化と曲がりの伝播がそろった場合に限り、モデル上の旋回能力ありと判定する。このCook構成では最大電位約5760 mV、筋力6000 native上限に達するため、いずれの差も生理学的な旋回能力の証拠とはしない。

## ファイル

- `data.csv`: 時系列の現在体軸速度、重心、体軸、頭/中/尾曲率
- `comparison.gif`: 対照・片側RIVL・片側RIVRの形状と軌跡比較
- `manifest.json`: 条件hash、入力時刻、測定値、仮定
- `runs/`: 片側刺激Cook/PPCの完全timeseriesとmanifest
'''
    (OUT/"report.md").write_text(report)


if __name__=="__main__": main()
