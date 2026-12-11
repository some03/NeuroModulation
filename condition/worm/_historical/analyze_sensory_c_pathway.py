"""Analyze paired saved GPU runs for sensory-to-locomotor transmission."""
from __future__ import annotations

import csv, json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.font_manager import FontProperties

ROOT = Path(__file__).resolve().parents[3]
SCRATCH = Path("/tmp/sensory_c_path_detail_20261204")
OUT = ROOT / "results/sensory_c_pathway_1x_vs_500x_20261204"
if OUT.exists() and not any(OUT.iterdir()): OUT.rmdir()
OUT.mkdir(parents=True, exist_ok=False)
DT, BODY_LENGTH = 0.01, 20.4
FONT = ROOT / "fundamental/worm/assets/ipag.ttf"

def load(scale):
    d = SCRATCH / scale
    m = json.loads((d / "run_manifest.json").read_text())
    with np.load(d / "timeseries.npz") as z: a = {k: z[k] for k in z.files}
    return m, a

def speed(a):
    ax = a["current_body_axis_unit"]
    mid = ax[:-1] + ax[1:]
    norm = np.linalg.norm(mid, axis=1)
    mid /= norm[:, None]
    delta = np.diff(a["center_of_mass_native"], axis=0)
    v = np.full(len(ax), np.nan)
    v[:-1] = np.einsum("ij,ij->i", delta, mid) / (DT * BODY_LENGTH)
    return v

def series(m, a, tag):
    t = a["time_s"]
    names = m["sensory_pathway_current_diagnostic"]["cells"]
    cols = {"time_s": t}
    for n, k in (("sensory_q", "sensory_q"), ("sensory_adaptation", "sensory_adaptation")):
        cols[f"{tag}.{n}"] = a[k]
    cols[f"{tag}.sensory_head_x_native"] = a["sensory_head_position_native"][:, 0]
    cols[f"{tag}.sensory_head_y_native"] = a["sensory_head_position_native"][:, 1]
    cols[f"{tag}.I_sensory_ASHL_pA"] = a["sensory_current_pA"][:, 0]
    cols[f"{tag}.I_sensory_ASHR_pA"] = a["sensory_current_pA"][:, 1]
    for j, n in enumerate(names):
        ix = int(m["sensory_pathway_current_diagnostic"]["cell_indices_zero_based"][j])
        cols[f"{tag}.{n}.V_mV"] = a["voltage_mV"][:, ix]
        cols[f"{tag}.{n}.Vth_mV"] = a["threshold_mV"][:, ix]
        cols[f"{tag}.{n}.V_minus_Vth_mV"] = a["voltage_mV"][:, ix] - a["threshold_mV"][:, ix]
        cols[f"{tag}.{n}.gate"] = a["synaptic_gate"][:, ix]
        cols[f"{tag}.{n}.I_external_pA"] = a["input_current_pA"][:, ix]
        cols[f"{tag}.{n}.I_chemical_received_pA"] = a["sensory_path_cell_chemical_current_pA"][:, j]
        cols[f"{tag}.{n}.I_gap_received_pA"] = a["sensory_path_cell_gap_current_pA"][:, j]
    for j, (src,dst) in enumerate(m["sensory_pathway_current_diagnostic"]["chemical_edge_source_target"]):
        label = "original_pre_M1" if (src,dst) in (("ASHL","AIBL"),("ASHR","AIBR")) else "received"
        cols[f"{tag}.I_edge_{src}_to_{dst}_{label}_pA"] = a["sensory_path_edge_current_pA"][:,j]
    for j,e in enumerate(m["receptor_edge_models"]):
        s=f"{e['source']}_to_{e['target']}"
        for nm,k in (("GLR1_state","m1_glr1_receptor_state"),("GLR5_state","m1_glr5_receptor_state"),
                     ("original_edge_current_pA","m1_original_edge_current_pA"),("replaced_edge_current_pA","m1_replaced_edge_current_pA")):
            cols[f"{tag}.M1_{s}.{nm}"] = a[k][:,j]
    mi=a["muscle_input_native"]
    # Native four-channel ordering per segment: dorsal L/R, then ventral L/R.
    din=np.maximum(mi[:,0::4],0)+np.maximum(mi[:,1::4],0)
    vin=np.maximum(mi[:,2::4],0)+np.maximum(mi[:,3::4],0)
    act=a["muscle_activity_native"]; force=a["muscle_force_native"]
    for nm,x in (("dorsal_muscle_input_sum_native",din),("ventral_muscle_input_sum_native",vin),
                 ("dorsal_muscle_activity",act[:,:24]),("ventral_muscle_activity",act[:,24:]),
                 ("dorsal_muscle_force_native",force[:,:24]),("ventral_muscle_force_native",force[:,24:])):
        cols[f"{tag}.{nm}_mean"] = np.mean(x,axis=1)
        cols[f"{tag}.{nm}_sum"] = np.sum(x,axis=1)
        for j in range(x.shape[1]): cols[f"{tag}.{nm}_{j+1:02d}"] = x[:,j]
    cols[f"{tag}.dorsal_minus_ventral_activity"] = cols[f"{tag}.dorsal_muscle_activity_mean"]-cols[f"{tag}.ventral_muscle_activity_mean"]
    cols[f"{tag}.dorsal_minus_ventral_force_native"] = cols[f"{tag}.dorsal_muscle_force_native_mean"]-cols[f"{tag}.ventral_muscle_force_native_mean"]
    cols[f"{tag}.current_axis_speed_BL_s"] = speed(a)
    cols[f"{tag}.COM_x_native"] = a["center_of_mass_native"][:,0]
    cols[f"{tag}.COM_y_native"] = a["center_of_mass_native"][:,1]
    # The saved head-forward vector is a constant 2-vector; instantaneous body
    # direction is available per sample as current_body_axis_unit.
    cols[f"{tag}.current_body_axis_x"] = a["current_body_axis_unit"][:,0]
    cols[f"{tag}.current_body_axis_y"] = a["current_body_axis_unit"][:,1]
    cols[f"{tag}.mean_abs_curvature_native_inverse_length"] = np.mean(np.abs(a["curvature_native_inverse_length"]),axis=1)
    return cols

def stats(cols, tag):
    t=cols["time_s"]; v=cols[f"{tag}.current_axis_speed_BL_s"]
    out={}
    for lo,hi,label in ((0,6.75,"0_6p75s"),(6.75,14,"6p75_14s"),(14,22,"14_22s"),(8,22,"8_22s")):
        mask=(t>=lo)&(t<hi); vv=v[mask]
        out[label]={"mean_speed_BL_s":float(np.nanmean(vv)),"backward_fraction":float(np.nanmean(vv < -1e-5)),"forward_fraction":float(np.nanmean(vv > 1e-5))}
    backward=np.where(v < -1e-5)[0]
    runs=[]
    for ix in backward:
        if not runs or ix>runs[-1][-1]+1:runs.append([ix])
        else:runs[-1].append(ix)
    out["backward_bouts"]=[{"start_s":float(t[r[0]]),"end_s":float(t[r[-1]]),"min_speed_BL_s":float(np.nanmin(v[r]))} for r in runs if len(r)>=3]
    out["means_8_22"]={k:float(np.nanmean(x[(t>=8)&(t<22)])) for k,x in cols.items() if k.startswith(f"{tag}.") and any(z in k for z in ("I_sensory_ASH","V_minus_Vth",".gate","I_chemical_received","I_gap_received","I_edge_ASH","I_edge_AIBR_to_RIAL","I_edge_RIAL_to_RIV","I_edge_ASHL_to_AVAL","M1_ASHL_to_AIBL.replaced","dorsal_minus_ventral","muscle_activity_mean","muscle_force_native_mean"))}
    return out

def render(t, a1, a5):
    idx=np.arange(0,len(t),10)
    xall=np.r_[a1["x_body_native"].ravel(),a5["x_body_native"].ravel()]
    yall=np.r_[a1["y_body_native"].ravel(),a5["y_body_native"].ravel()]
    pad=max(.5,np.ptp(xall)*.08); pady=max(.5,np.ptp(yall)*.16)
    ext=(xall.min()-pad,xall.max()+pad,yall.min()-pady,yall.max()+pady)
    xx,yy=np.meshgrid(np.linspace(ext[0],ext[1],100),np.linspace(ext[2],ext[3],100))
    q=1/(1+np.exp(-((-xx-1.5)/2.0)))
    font=FontProperties(fname=str(FONT))
    fig,axs=plt.subplots(1,2,figsize=(15,7),constrained_layout=True)
    art=[]
    for ax,a,title,color in zip(axs,(a1,a5),("感覚入力 1倍","感覚入力 500倍（感度診断）"),("#235789","#bd2d28")):
        ax.contourf(xx,yy,q,levels=np.linspace(0,1,11),cmap="YlOrRd",alpha=.27)
        ln,=ax.plot([],[],color=color,lw=3); hd,=ax.plot([],[],"o",color="#111111",ms=6)
        tx=ax.text(.02,.98,"",transform=ax.transAxes,va="top",fontproperties=font,fontsize=12,bbox={"facecolor":"white","alpha":.84,"edgecolor":"none"})
        ax.set(xlim=ext[:2],ylim=ext[2:],xlabel="x（身体座標）",ylabel="y（身体座標）",title=title)
        ax.set_aspect("equal",adjustable="box")
        for z in (ax.title,ax.xaxis.label,ax.yaxis.label):z.set_fontproperties(font)
        art.append((ln,hd,tx,a))
    fig.suptitle("感覚入力から筋・身体までの比較",fontproperties=font,fontsize=18)
    def update(i):
        k=idx[i]; out=[]
        for ln,hd,tx,a in art:
            ln.set_data(a["x_body_native"][k],a["y_body_native"][k]); hd.set_data([a["x_body_native"][k,0]],[a["y_body_native"][k,0]])
            tx.set_text(f"時刻 {t[k]:.1f} 秒　局所 q={a['sensory_q'][k]:.3f}\nASH入力={a['sensory_current_pA'][k].mean():.2f} pA　体軸速度={speed(a)[k]:.3f} BL/s")
            out.extend([ln,hd,tx])
        return out
    anim=FuncAnimation(fig,update,frames=len(idx),interval=100,blit=False)
    anim.save(OUT/"result.gif",writer=PillowWriter(fps=10),dpi=140)
    plt.close(fig)

def main():
    m1,a1=load("1x"); m5,a5=load("500x")
    assert m1["initial_state_sha256"]==m5["initial_state_sha256"]
    assert m1["input_preset_sha256"]==m5["input_preset_sha256"]
    assert np.array_equal(a1["time_s"],a5["time_s"])
    t=a1["time_s"]; c1=series(m1,a1,"1x"); c5=series(m5,a5,"500x")
    allc={**c1,**{k:v for k,v in c5.items() if k!="time_s"}}
    with (OUT/"data.csv").open("w",newline="") as f:
        w=csv.writer(f); keys=list(allc); w.writerow(keys)
        for i in range(len(t)): w.writerow([allc[k][i] for k in keys])
    render(t,a1,a5)
    summary={"1x":stats(c1,"1x"),"500x":stats(c5,"500x")}
    # Time-matched change by stages (RMS and peak absolute differences over 8-22s).
    mask=(t>=8)&(t<22); deltas={}
    for stage, patterns in {
      "sensory_neurons":["ASHL.V_mV","ASHL.Vth_mV","ASHL.V_minus_Vth_mV","ASHL.gate","I_sensory_ASH"],
      "downstream_received_currents":["I_chemical_received_pA","I_gap_received_pA","I_edge_ASH","I_edge_AIBR_to_RIAL","I_edge_RIAL_to_RIV"],
      "motor_and_muscle":["AVAL.V_minus_Vth_mV","AVAL.gate","dorsal_minus_ventral","muscle_activity_mean","muscle_force_native_mean","current_axis_speed"]}.items():
        deltas[stage]={}
        for k,x in c1.items():
            if any(p in k for p in patterns):
                key=k.replace("1x.","")
                y=c5.get("500x."+key)
                if y is not None:
                    d=y-x; deltas[stage][key]={"mean_delta":float(np.mean(d[mask])),"mean_abs_delta":float(np.mean(np.abs(d[mask]))),"max_abs_delta":float(np.max(np.abs(d[mask])))}
    def key_cell(tag,cell,var):return c1[f"{tag}.{cell}.{var}"]
    lines=["# 感覚入力1倍・500倍の伝達経路比較","", "## 条件", "",
      "- 同一seed 8202027、同じ初期状態、公式gentle posterior touch、22秒、標準許容差、Cook/PPC＋W-N02/N03＋M1、GPU神経solver。独自の後退・旋回制御器なし。変更は感覚電流スケール（1倍／500倍）のみ。閉ループのため身体軌跡が分岐した後は、同じ濃度波形を受けているわけではない。",
      f"- 初期状態SHA256 `{m1['initial_state_sha256']}`、開始入力SHA256 `{m1['input_preset_sha256']}`。両runの時刻列は一致。受信電流の正値は受信細胞を脱分極させる向き。", "",
      "## 1倍と500倍での観測（8–22秒）", "",
      "| 指標 | 1倍 | 500倍 |", "|---|---:|---:|"]
    for tag,mm in (("1x",summary["1x"]),("500x",summary["500x"])):
        pass
    for lab,tag in (("平均現在体軸速度（BL/s）","mean_speed_BL_s"),("後退割合","backward_fraction"),("前進割合","forward_fraction")):
        lines.append(f"| {lab} | {summary['1x']['8_22s'][tag]:.5g} | {summary['500x']['8_22s'][tag]:.5g} |")
    lines += ["", "後退bout（速度 < −1e−5 BL/s が3サンプル以上）:"]
    for s in ("1x","500x"):lines.append(f"- {s}: `{summary[s]['backward_bouts']}`")
    lines += ["", "## 段階別診断", "",
      "- **感覚神経**：ASHのV、Vth、V−Vth、gateと、感覚電流を時系列に保存。500倍は電流だけでなく膜電位も大きく逸脱し得るため、発生した差は生理的な増幅機構の証拠ではない。",
      "- **下流回路**：各選定細胞の受信化学電流・gap電流、各化学辺の受信側電流を個別記録。ASH→AVA、ASH→AIB(R)の辺とM1置換電流、AIB→RIA→RIV経路を区別する。M1はASH→AIB辺を置換するので、その辺の通常化学電流と置換後電流は別系列。",
      "- **筋・身体**：24体節の背側／腹側入力・活動・力、左右和を出力し、体軸速度・COM・頭部方向・曲率も同じ時間列へ保存。",
      "- 判定の次の比較箇所は、下表の電流変化を用いて受信化学／gap電流から運動出力へ変化が保たれる段階を確認すること。単一のgate差だけで伝達を評価していない。", "",
      "### 8–22秒での各系列の1倍→500倍差", "",
      "| 段階 | 系列 | 平均絶対差 | 最大絶対差 |", "|---|---|---:|---:|"]
    # Most useful handful: sensory, incoming and outgoing edges, downstream, muscles.
    wanted=["ASHL.V_minus_Vth_mV","ASHL.gate","ASHL.I_chemical_received_pA","ASHL.I_gap_received_pA","I_sensory_ASHL_pA",
      "I_edge_ASHL_to_AVAL_received_pA","I_edge_ASHR_to_AIBR_received_pA","AIBR.I_chemical_received_pA","AIBR.I_gap_received_pA",
      "I_edge_AIBR_to_RIAL_received_pA","RIAL.I_chemical_received_pA","I_edge_RIAL_to_RIVL_received_pA","RIVL.I_chemical_received_pA",
      "AVAL.V_minus_Vth_mV","AVAL.gate","dorsal_minus_ventral_activity","dorsal_minus_ventral_force_native","current_axis_speed_BL_s"]
    for st,dd in deltas.items():
        for k,v in dd.items():
            if k in wanted:lines.append(f"| {st} | `{k}` | {v['mean_abs_delta']:.5g} | {v['max_abs_delta']:.5g} |")
    lines += ["", "## 制約と証拠", "", "同一初期条件の1 seed比較。500倍は感度診断であり、生理学的スケールの主張ではない。500倍と1倍では閉ループ軌跡が異なるため、時刻対応は維持されるが、実現したqと感覚電流も結果の一部として比較する。筋活動nativeの尺度は基盤依存。", "",
      "- 入力・V/Vth/gate・受信電流・辺電流・筋24体節・体軸速度等：`data.csv`（全10 msサンプル）。",
      "- 1倍・500倍の身体形状と濃度場：`result.gif`（全22秒、10 fps、日本語タイトル）。",
      "- 元GPU run manifestとNPZは割当GPUノードの一時領域 `/tmp/sensory_c_path_detail_20261204/{1x,500x}/` にあり、本結果CSVへ判定用系列を展開済み。"]
    (OUT/"report.md").write_text("\n".join(lines)+"\n")
    print(json.dumps({"out":str(OUT),"summary":summary,"sizes":{p.name:p.stat().st_size for p in OUT.iterdir()}},indent=2))

if __name__=="__main__":main()
