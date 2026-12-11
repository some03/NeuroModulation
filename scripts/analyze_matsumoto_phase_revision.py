#!/usr/bin/env python3
"""Aggregate matched Matsumoto SMBD phase runs into report/data/GIF outputs."""
import argparse,csv,json,math,hashlib
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
LEDGER=ROOT/"fundamental/worm/vendor/modWorm/neurons.json"

def neck_angle(x,y):
    arc=np.r_[0.,np.cumsum(np.hypot(np.diff(x),np.diff(y)))]
    local=.8*arc[-1];i=min(int(np.searchsorted(arc,local,side="left")),len(x)-1)
    f=(local-arc[i-1])/max(arc[i]-arc[i-1],1e-15)
    xs=np.r_[x[:i],x[i-1]+f*(x[i]-x[i-1])];ys=np.r_[y[:i],y[i-1]+f*(y[i]-y[i-1])]
    ar=np.r_[arc[:i],local]
    def pt(fr):
        z=fr*local;j=max(0,min(int(np.searchsorted(ar,z,side="right")-1),len(ar)-2));a=(z-ar[j])/max(ar[j+1]-ar[j],1e-15)
        return np.array([xs[j]+a*(xs[j+1]-xs[j]),ys[j]+a*(ys[j+1]-ys[j])])
    A,B,C=pt(1.5/12),pt(5.5/12),pt(8.5/12);cb=B-C;ba=A-B
    return math.atan2(cb[0]*ba[1]-cb[1]*ba[0],float(cb@ba))

def load(label,experience,mode,path):
    p=Path(path);m=json.loads((p/"run_manifest.json").read_text());z=np.load(p/"timeseries.npz")
    names={r["name"]:int(r["index"]) for r in json.loads(LEDGER.read_text())["neurons"]}
    t=z["time_s"];dt=m["dt_s"];x=z["x_body_native"];y=z["y_body_native"]
    derived=np.array([neck_angle(a,b) for a,b in zip(x,y)])
    angle_trace=np.asarray(z["salt_matsumoto_neck_angle_rad"]) if "salt_matsumoto_neck_angle_rad" in z else np.full(len(t),np.nan)
    velocity_trace=np.asarray(z["salt_matsumoto_neck_velocity_rad_s"]) if "salt_matsumoto_neck_velocity_rad_s" in z else np.full(len(t),np.nan)
    phase_trace=np.asarray(z["salt_matsumoto_phase_gate"]) if "salt_matsumoto_phase_gate" in z else np.full(len(t),np.nan)
    angle=np.where(np.isfinite(angle_trace),angle_trace,derived)
    velocity=np.where(np.isfinite(velocity_trace),velocity_trace,np.r_[0,np.diff(angle)/dt])
    phase=phase_trace
    if mode=="legacy":phase=np.where(np.isfinite(phase),phase,np.maximum(np.sin(z["phi_rad"][:,0]),0))
    axis=z["current_body_axis_unit"];heading=np.unwrap(np.arctan2(axis[:,1],axis[:,0]));heading0=heading-heading[0]
    com=z["center_of_mass_native"];distance=np.r_[0,np.cumsum(np.linalg.norm(np.diff(com,axis=0),axis=1))]
    lag=max(1,round(.5/dt));lo=np.maximum(np.arange(len(t))-lag,0);hi=np.minimum(np.arange(len(t))+lag,len(t)-1)
    path_heading=np.unwrap(np.arctan2(com[hi,1]-com[lo,1],com[hi,0]-com[lo,0]));path_heading0=path_heading-path_heading[0]
    q=z["sensory_q"];salt=z["salt_nacl_mM"];speed=z["axis_speed_BL_s"];v=z["voltage_mV"];vth=z["threshold_mV"];gate=z["synaptic_gate"]
    act=z["muscle_activity_native"];force=z["muscle_force_native"];mi=z["muscle_input_native"].reshape(len(t),24,4)
    curvature=z["curvature_native_inverse_length"];sensor_head=z["sensory_head_position_native"]
    nidx=[names["SMBDL"],names["SMBDR"]];current=z["salt_smbd_current_pA"]
    metrics={"condition":label,"experience_NaCl_mM":experience,"Matsumoto_mode":mode,"seed":m["seed"],"duration_s":float(t[-1]),
      "effective_experienced_mM":float(m.get("salt_context",{}).get("effective_experienced_mM",experience)),
      "mean_head_q":float(np.nanmean(q)),"fraction_time_q_below_0_5":float(np.mean(q<.5)),"fraction_time_q_above_0_5":float(np.mean(q>.5)),
      "head_NaCl_mean_mM":float(np.nanmean(salt)),"head_NaCl_min_mM":float(np.nanmin(salt)),"head_NaCl_max_mM":float(np.nanmax(salt)),
      "net_heading_change_deg":float(np.rad2deg(path_heading0[-1])),"cumulative_absolute_heading_change_deg":float(np.rad2deg(np.abs(np.diff(path_heading)).sum())),
      "cumulative_absolute_body_axis_heading_change_deg":float(np.rad2deg(np.abs(np.diff(heading)).sum())),
      "COM_path_over_net_displacement":float(distance[-1]/max(np.linalg.norm(com[-1]-com[0]),1e-12)),"mean_axis_speed_BL_s":float(np.nanmean(speed)),
      "positive_speed_fraction":float(np.mean(speed>0)),"negative_speed_fraction":float(np.mean(speed<0)),
      "SMBD_current_abs_max_pA":float(np.nanmax(np.abs(current))),"neck_angle_range_rad":float(np.ptp(angle)),
      "anterior_dorsal_activity_mean":float(np.mean(act[:,:4])),"anterior_ventral_activity_mean":float(np.mean(act[:,24:28])),
      "anterior_dorsal_force_mean":float(np.mean(force[:,:4])),"anterior_ventral_force_mean":float(np.mean(force[:,24:28])),
      "initial_state_sha256":m.get("initial_state_sha256"),"effective_input_sha256":m.get("effective_input_sha256"),
      "timeseries_sha256":m.get("timeseries_sha256"),"source_run":m.get("condition_path") or str(p),
      "condition_sha256":m.get("condition_sha256"),"runner_source_sha256":m.get("runner_source_sha256"),"wall_s":m.get("wall_s")}
    return dict(label=label,experience=experience,mode=mode,path=p,m=m,z=z,t=t,x=x,y=y,angle=angle,velocity=velocity,phase=phase,
      heading=heading,heading0=heading0,path_heading=path_heading,path_heading0=path_heading0,com=com,distance=distance,q=q,salt=salt,speed=speed,act=act,force=force,mi=mi,curvature=curvature,sensor_head=sensor_head,v=v,vth=vth,gate=gate,
      current=current,names=names,nidx=nidx,metrics=metrics)

def export_csv(runs,path):
    fields=["condition","experience_NaCl_mM","effective_experienced_mM","Matsumoto_mode","seed","time_s","q_head","NaCl_head_mM","dNaCl_dt_mM_s","context_state","ASER_release_proxy",
      "AIB_current_pA","AIY_current_pA","DAG_state","PKC_state","UNC64_state","neck_angle_rad","neck_angle_velocity_rad_s","phase_gate",
      "NaCl_response_proxy","SMBD_activity","SMBD_baseline_activity","SMBD_activity_excess","SMBD_assumed_current_pA"]
    for n in ("SMBDL","SMBDR"):fields += [f"{n}_V_mV",f"{n}_Vth_mV",f"{n}_V_minus_Vth_mV",f"{n}_gate"]
    fields += ["PLML_input_pA","PLMR_input_pA","AVBL_input_pA","AVBR_input_pA","anterior_dorsal_activity","anterior_ventral_activity","anterior_dorsal_force",
      "anterior_ventral_force","anterior_neck_curvature_mean","anterior_dorsal_input","anterior_ventral_input","axis_speed_BL_s","head_forward_x","head_forward_y","heading_rad",
      "cumulative_heading_change_rad","trajectory_heading_1s_rad","trajectory_cumulative_heading_change_rad","COM_x","COM_y","head_x","head_y","field_sample_head_x","field_sample_head_y"]+[f"body_x_{i+1:02d}" for i in range(24)]+[f"body_y_{i+1:02d}" for i in range(24)]
    with open(path,"w",newline="",encoding="utf-8") as f:
      w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
      for r in runs:
        z=r["z"];n=len(r["t"]);dt=r["m"]["dt_s"];get=lambda k:np.asarray(z[k]) if k in z else np.full(n,np.nan)
        salt=get("salt_nacl_mM");ds=np.r_[np.nan,np.diff(salt)/dt];inp=z["input_current_pA"];mi=r["mi"]
        keys=("salt_context_state","salt_aser_release","salt_aib_current_pA","salt_aiy_current_pA","salt_dag_state","salt_pkc_state","salt_unc64_state",
          "salt_matsumoto_nacl_response","salt_matsumoto_activity","salt_matsumoto_base_activity","salt_matsumoto_activity_excess")
        aliases=("context_state","ASER_release_proxy","AIB_current_pA","AIY_current_pA","DAG_state","PKC_state","UNC64_state",
          "NaCl_response_proxy","SMBD_activity","SMBD_baseline_activity","SMBD_activity_excess")
        for i in range(n):
          row={"condition":r["label"],"experience_NaCl_mM":r["experience"],"effective_experienced_mM":r["metrics"]["effective_experienced_mM"],"Matsumoto_mode":r["mode"],"seed":r["m"]["seed"],"time_s":r["t"][i],
            "q_head":r["q"][i],"NaCl_head_mM":salt[i],"dNaCl_dt_mM_s":ds[i],"neck_angle_rad":r["angle"][i],"neck_angle_velocity_rad_s":r["velocity"][i],
            "phase_gate":r["phase"][i],"SMBD_assumed_current_pA":r["current"][i],"anterior_dorsal_activity":r["act"][i,:4].mean(),
            "anterior_ventral_activity":r["act"][i,24:28].mean(),"anterior_dorsal_force":r["force"][i,:4].mean(),"anterior_ventral_force":r["force"][i,24:28].mean(),"anterior_neck_curvature_mean":r["curvature"][i,:4].mean(),
            "anterior_dorsal_input":mi[i,:4,:2].mean(),"anterior_ventral_input":mi[i,:4,2:].mean(),"axis_speed_BL_s":r["speed"][i],
            "head_forward_x":np.cos(r["heading"][i]),"head_forward_y":np.sin(r["heading"][i]),"heading_rad":r["heading"][i],
            "cumulative_heading_change_rad":r["heading0"][i],"trajectory_heading_1s_rad":r["path_heading"][i],"trajectory_cumulative_heading_change_rad":r["path_heading0"][i],
            "COM_x":r["com"][i,0],"COM_y":r["com"][i,1],"head_x":r["x"][i,0],"head_y":r["y"][i,0],"field_sample_head_x":r["sensor_head"][i,0],"field_sample_head_y":r["sensor_head"][i,1]}
          for key,alias in zip(keys,aliases):row[alias]=get(key)[i]
          for name,idx in zip(("SMBDL","SMBDR"),r["nidx"]):
            row[f"{name}_V_mV"]=r["v"][i,idx];row[f"{name}_Vth_mV"]=r["vth"][i,idx];row[f"{name}_V_minus_Vth_mV"]=r["v"][i,idx]-r["vth"][i,idx];row[f"{name}_gate"]=r["gate"][i,idx]
          for name in ("PLML","PLMR","AVBL","AVBR"):row[f"{name}_input_pA"]=inp[i,r["names"][name]]
          row.update({f"body_x_{j+1:02d}":r["x"][i,j] for j in range(24)});row.update({f"body_y_{j+1:02d}":r["y"][i,j] for j in range(24)})
          w.writerow(row)

def export_gif(runs,path):
    ts=runs[0]["t"];ix=np.clip(np.rint(np.arange(0,ts[-1]+1e-9,.5)/(ts[1]-ts[0])).astype(int),0,len(ts)-1)
    fig=plt.figure(figsize=(12,9),dpi=90);gs=fig.add_gridspec(4,2,height_ratios=[1,1,1,.7],hspace=.32,wspace=.18)
    axes=[];images=[];bodies=[];heads=[];tails=[];labels=[];centers=[]
    for j,r in enumerate(runs):
      ax=fig.add_subplot(gs[j//2,j%2]);axes.append(ax)
      cx,cy=r["com"][0];extent=[cx-16,cx+16,cy-16,cy+16]
      X,Y=np.meshgrid(np.linspace(extent[0],extent[1],120),np.linspace(extent[2],extent[3],120))
      qmap=.5+.3*(1/(1+np.exp(np.clip((-X+1.33)/2,-60,60)))-.5)
      images.append(ax.imshow(qmap,extent=extent,origin="lower",cmap="RdYlBu_r",vmin=.35,vmax=.65,aspect="auto"))
      ax.set(xlim=(cx-16,cx+16),ylim=(cy-16,cy+16),xticks=[],yticks=[]);ax.set_aspect("equal",adjustable="box")
      exp="Experience A (25 mM)" if r["experience"]==25 else "Experience B (100 mM)"
      mode={"off":"Matsumoto OFF","legacy":"Legacy","relative_neck_v1":"Corrected"}[r["mode"]]
      ax.set_title(f"{exp} / {mode}",fontsize=9)
      body,=ax.plot(r["x"][0],r["y"][0],color="#353535",lw=2,solid_capstyle="round")
      head=ax.scatter([r["x"][0,0]],[r["y"][0,0]],s=20,color="#d7191c",zorder=4)
      tail=ax.scatter([r["x"][0,-1]],[r["y"][0,-1]],s=14,color="#2166ac",zorder=4)
      label=ax.text(.02,.96,"",transform=ax.transAxes,va="top",fontsize=7,bbox=dict(facecolor="white",alpha=.8,edgecolor="none",pad=2))
      bodies.append(body);heads.append(head);tails.append(tail);labels.append(label)
    qax=fig.add_subplot(gs[3,:]);qax.set(xlim=(0,ts[-1]),ylim=(.35,.65),xlabel="Time (s)",ylabel="Head concentration q");qax.grid(alpha=.2)
    cols={"off":"#555555","legacy":"#e67e22","relative_neck_v1":"#178e69"}
    for r in runs:qax.plot(r["t"],r["q"],lw=.7,color=cols[r["mode"]],alpha=.75,label=f"{'A' if r['experience']==25 else 'B'} {dict(off='OFF',legacy='Legacy',relative_neck_v1='Relative-neck')[r['mode']]}")
    qax.legend(ncol=6,fontsize=7,loc="upper right");cursor=qax.axvline(0,color="black",lw=1);frames=[]
    for k in ix:
      for j,(ax,r) in enumerate(zip(axes,runs)):
        cx,cy=r["com"][k];extent=[cx-16,cx+16,cy-16,cy+16]
        X=np.linspace(extent[0],extent[1],120);qmap=.5+.3*(1/(1+np.exp(np.clip((-X+1.33)/2,-60,60)))-.5)
        images[j].set_data(np.tile(qmap,(120,1)));images[j].set_extent(extent)
        ax.set_xlim(extent[:2]);ax.set_ylim(extent[2:])
        bx,by=r["x"][k],r["y"][k];bodies[j].set_data(bx,by);heads[j].set_offsets([[bx[0],by[0]]]);tails[j].set_offsets([[bx[-1],by[-1]]])
        labels[j].set_text(f"t={r['t'][k]:.1f}s  q={r['q'][k]:.3f}  C={r['salt'][k]:.1f} mM\nSMBD={r['current'][k]:.4g} pA")
      cursor.set_xdata([ts[k],ts[k]])
      fig.suptitle("Matsumoto SMBD phase integration: OFF / legacy / corrected (blue=low, red=high concentration)",fontsize=11)
      fig.canvas.draw();rgb=np.asarray(fig.canvas.buffer_rgba())[:,:,:3].copy();frames.append(Image.fromarray(rgb,"RGB"))
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=False)
    plt.close(fig)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--stage",required=True);ap.add_argument("--reuse-a-old",required=True);ap.add_argument("--out",required=True);a=ap.parse_args()
    st=Path(a.stage);out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    specs=[("A_low_salt_history_matsumoto_off",25,"off",st/"A_low_salt_history_matsumoto_off"),
      ("A_low_salt_history_matsumoto_legacy",25,"legacy",Path(a.reuse_a_old)),
      ("A_low_salt_history_matsumoto_relative_neck",25,"relative_neck_v1",st/"A_low_salt_history_matsumoto_relative_neck"),
      ("B_high_salt_history_matsumoto_off",100,"off",st/"B_high_salt_history_matsumoto_off"),
      ("B_high_salt_history_matsumoto_legacy",100,"legacy",st/"B_high_salt_history_matsumoto_legacy"),
      ("B_high_salt_history_matsumoto_relative_neck",100,"relative_neck_v1",st/"B_high_salt_history_matsumoto_relative_neck")]
    runs=[load(*s) for s in specs]
    runs[1]["metrics"]["source_run"]="results/gui_created/new_20261211_133540_7c8e24/condition_01 (reuse)"
    assert {r["m"]["seed"] for r in runs}=={100} and {round(r["t"][-1],3) for r in runs}=={120.0}
    assert len({r["m"].get("initial_state_sha256") for r in runs})==1,"initial state mismatch"
    assert len({r["m"].get("effective_input_sha256") for r in runs})==1,"input mismatch"
    assert len({tuple(map(tuple,r["m"]["environment_field"]["boundaries_native"])) for r in runs})==1,"field mismatch"
    export_csv(runs,out/"data.csv");export_gif(runs,out/"result.gif")
    rows=[r["metrics"] for r in runs];m0=runs[0]["m"];a0=runs[0]
    module_sha=hashlib.sha256((ROOT/"module/worm/Matsumoto_2024_SMBD_Phase_Integration/src/step.jl").read_bytes()).hexdigest()
    adapter_sha=hashlib.sha256((ROOT/"module/worm/Project_2026_Odor_Sensory_Adapter/src/ppc_sensory_step.jl").read_bytes()).hexdigest()
    table="| 経験 | Matsumoto | 平均q | q<0.5 | 経験実効値 (mM) | 平均NaCl (mM) | 1秒軌跡方向変化累積 (°) | 経路/直線距離 | 体軸速度 (BL/s) | SMBD電流max (pA) |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n"
    table+="\n".join(f"| {'A 25 mM' if m['experience_NaCl_mM']==25 else 'B 100 mM'} | {m['Matsumoto_mode']} | {m['mean_head_q']:.3f} | {m['fraction_time_q_below_0_5']:.1%} | {m['effective_experienced_mM']:.2f} | {m['head_NaCl_mean_mM']:.2f} | {m['cumulative_absolute_heading_change_deg']:.1f} | {m['COM_path_over_net_displacement']:.2f} | {m['mean_axis_speed_BL_s']:.4f} | {m['SMBD_current_abs_max_pA']:.5g} |" for m in rows)
    report=(f"# Matsumoto SMBD 位相接続修正 — seed 100\n\n## 条件\n\nCook/modWorm GPU neural Tsit5 + CPU body/PPC、seed 100、120秒、dt=10 ms、frozen Vth。共通gentle posterior開始入力（hash {m0['effective_input_sha256']}）、同一初期状態（hash {m0['initial_state_sha256']}）、塩場normal=(-1,0), boundary=-1.33, width=2, scale=.3、q初期値 {a0['q'][0]:.6f}、NaCl初期値 {a0['salt'][0]:.6f} mM。直接操舵/FSM OFF。経験A=25 mM×60秒、B=100 mM×60秒（実効経験値は履歴状態計算の結果を別欄に表示）。A旧方式の既存出力を再利用し、他5条件をGPU実行。\n\n"
      f"## 修正と根拠\n\n旧コードは世界座標の頭部角sin(phi)と瞬間-dC/dtを使うproxyだった。修正版はライブ未平滑化Cook座標から身体相対首角を算出し、原著Methodsのnose-to-80%-body、12区間、A/B/C幾何をCookの24 segment-centre点へ局所resampleして近似。角は符号付きatan2(cross(CB,BA),dot(CB,BA))、背側正・腹側負。Eq.2/3/11とTables 2/3の首応答、0.25秒遅延NaCl差、SMBD立ち上がり後0.385秒中心の因果Gaussian窓を反映。Cook先頭点を鼻先proxyとする近似、およびSMBD状態超過を0.05 pA/stateでSMBDL/Rへ加算する写像は実装仮定であり、生理電流の実測値ではない。SMBV刺激・操舵なし。\n\n出典：Matsumoto et al., PNAS 2024, [本文・Methods・Figs. 3/5/6/7・Eqs. 2/3/11](https://pmc.ncbi.nlm.nih.gov/articles/PMC10835141/), [DOI](https://doi.org/10.1073/pnas.2310735121)。実験事実、モデル式、Cook移植仮定を分離。\n\n"
      f"## 統合結果\n\n{table}\n\nq<0.5は低濃度側の頭部滞在割合。累積方向変化はCOMの1秒中心差分から求めた軌跡接線の角変化、経路/直線距離は周回・蛇行のsummary proxyで、単独では旋回や塩選好を断定しない。NaCl_response_proxyは旧方式ではmM/sの瞬間低下勾配、新方式ではEq.11の無次元遅延応答なので、値の大小を直接比較しない。単一seed・固定場の観測。\n\n"
      f"剛体平行移動・回転で首角不変、鏡映で符号反転（誤差約1e-16 rad）を確認。2秒GPU PPC実行で修正trace保存・solver完走を確認。data.csvは10 ms時系列（SMBDL/R V/Vth/V−Vth/gate、前方筋・首曲率、field感覚取得位置、身体全24点、頭部q/NaCl、軸速度・方向）を保存。GIFは英語タイトル（環境に日本語フォントがないため）、共通縮尺の身体表示と濃度色、10 fps、0.5秒刻みで表示（シミュレーション時刻比5倍速）。Ca応答・原著運動への定量一致や生理的塩選好の実証ではない。\n\n"
      f"Code SHA256: Matsumoto module {module_sha}; PPC adapter {adapter_sha}.\n\n## 各run参照\n\n"+"\n".join(f"- {m['condition']}: {m['source_run']}; condition SHA {m['condition_sha256']}; runner SHA {m['runner_source_sha256']}; timeseries SHA {m['timeseries_sha256']}; wall {m['wall_s']}s" for m in rows)+"\n\n出力はreport.md、data.csv、result.gif。\n")
    (out/"report.md").write_text(report,encoding="utf-8")
    print(json.dumps({"out":str(out),"metrics":rows},ensure_ascii=False,indent=2))
if __name__=="__main__":main()
