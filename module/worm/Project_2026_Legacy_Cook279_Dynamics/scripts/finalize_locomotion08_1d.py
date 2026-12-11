import csv,json
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
ROOT=Path('output/locomotion08_1'); D=ROOT/'08_1D'; REF=ROOT/'reference/tutorial_1_2'
r=json.loads((D/'stage_comparison.json').read_text()); m=json.loads((D/'mechanism_time_variation.json').read_text())
def read(p):
 with open(p,newline='') as f: rows=list(csv.reader(f))
 return rows[0],np.array([[float(x) for x in z] for z in rows[1:]])
# Replay diagnostics, from same reference V(t) passed through current Cook/SI5 readout; diagnostic only.
_,act0=read(D/'current_readout_on_reference_voltage/channel_activity_48.csv'); _,drive0=read(D/'current_readout_on_reference_voltage/channel_drive_48.csv'); _,force0=read(D/'current_readout_on_reference_voltage/rectified_drive.csv')
act=act0[:,1:]; drive=drive0[:,1:]; force=force0[:,1:]; audit=json.loads((D/'current_readout_on_reference_voltage/audit.json').read_text())
win=(np.load(REF/'time_s.npy')>=9.99)
# current muscle force is rectified drive passed through instantaneous saturation; reconstruct diagnostic metrics from activity
summary={'time_window_s':[9.99,14.99],'input_voltage_source':'official reference 279-neuron voltage history, reordered by neuron name','current_readout':'Cook SI5 selected-279 NMJ, Vstar baseline, rectified channel sum, instantaneous saturation','saturation_fraction':audit['saturation_fraction'],'max_activity':float(act[win].max()),'mean_channel_p2p':float(np.ptp(act[win],axis=0).mean()),'max_channel_p2p':float(np.ptp(act[win],axis=0).max()),'interpretation':'This isolates the current readout mapping under a common voltage history. It is a diagnostic replay, not a matched biological replication: the reference V includes PLM 2000pA drive, while current Vstar normalization and assumed Cook NMJ masks remain current-specific.'}
(D/'current_readout_replay_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
# Mechanism attribution and loss localization
attrib={'scope':'official modWorm tutorial 1.2 and current 08A descriptive comparison; stimuli and maps differ','reference_sequence':[
 {'stage':'external input','role':'constant 2000 pA to PLML/R. It initiates the response; input itself is not time-varying.'},
 {'stage':'neural network','role':'279-cell voltage and synaptic dynamics under supplied connectivity; V(t)-Vth(t) varies and distributes the touch response.'},
 {'stage':'muscle readout','role':'NeuronFixedPoints map V-Vth to 96 muscle inputs; calcium is rectified; activity is calculated with the tutorial muscle relation; force=6000×activity. Time-varying neural drive becomes time-varying muscle force here.'},
 {'stage':'body and feedback','role':'body integrates force with DP5. Tutorial 1.2 does not feed body state back into neural activity; it is an open-loop neural-to-body chain.'}],
 'current_sequence':[{'stage':'external input','role':'constant AVBL/R and PVCL/R at 5 pA each; different intervention from PLM 2000 pA.'},{'stage':'neural network','role':'terminal voltage becomes constant in feedback-off (max channel p2p=0 over 15–20s); restricted feedback-on recovers only 0.00302mV maximum channel p2p.'},{'stage':'muscle readout','role':'instantaneous Cook SI5 assumed NMJ signed-Vstar readout with rectification/saturation; no calcium or muscle membrane state.'},{'stage':'body and feedback','role':'force-to-body chain moves only ~0.00034 native COM path over terminal 5s; restricted body return changes activity minimally.'}],
 'localization':'Under current AVB/PVC stimulus, the first observed loss of sustained variation is at the neural state (constant input, settled network); no evidence here that body feedback is the original cause. Readout replay shows a second structural divergence (28.46% saturation under reference voltage), so it is a plausible additional contributor, not the first disappearance in current trajectory.',
 'single_mechanism_comparison':{'group':'muscle readout only','method':'replay identical official reference voltage rows into current Cook/SI5 NMJ readout; no neural or body state changed','finding':summary,'decision':'No biological mechanism repair applied. The diagnostic exposes a readout divergence but does not establish which readout is correct under matched calibration.'},
 'dependency_compatibility_separate':{'DP5':'OrdinaryDiffEqLowOrderRK 2.2.6; qualified call sites use OrdinaryDiffEqLowOrderRK.DP5(); solver, equations, input, tolerance and saving unchanged. See reference/dp5_compatibility.md and patch.'}}
(D/'mechanism_attribution.json').write_text(json.dumps(attrib,ensure_ascii=False,indent=2)+'\n')
# complete concise comparison table
rows=[
['項目','公式 modWorm 1.2 参照','現行 fundamental 08A','評価・制約'],
['入力','PLML/R 各2000 pA一定、15秒','AVBL/R・PVCL/R 各5 pA一定、20秒','異なる刺激。応答差を同条件効果として扱わない'],
['神経網','Varshney系279細胞、動的V/Vth・シナプス','Cook選択279細胞、現行膜/シナプス式','細胞集合・接続表・パラメータが異なる'],
['神経の終末変動','V−Vth 最大チャネルp2p 132.53（参照末尾5秒）','OFF 0、ON最大0.00302 mV（現行末尾5秒）','現行条件ではネットワーク段で持続変動が消失'],
['筋読出し','NeuronFixedPoints→入力→Ca²⁺→活動→力','Cook SI5 NMJ仮定写像→即時活動/飽和、Ca²⁺状態なし','同一参照V履歴の診断再生で現行チャネル活動飽和率28.46%。校正差を含むので原因確定ではない'],
['筋力','F=6000×activity、時変','F=6000×activity proxy','尺度係数同じでも上流の意味・駆動が異なる'],
['身体','20節×1 + 4節×0.1、曲がった初期状態','24節×1、直線静止初期状態','全長20.4 vs 24 native、形状/尺度異なる'],
['参照身体帰還','tutorial 1.2では無し（開ループ）','制限付きB型細胞帰還、ON/OFF比較','参照feedbackを現行と比較できない'],
['身体挙動','末尾5秒COM経路5.999 native、体軸平均速度−1.161 native/s','現行OFF 0.000336、ON 0.000343 native/末尾5秒','符号は節01→24向きに定義、前進/後退とはラベルしない'],
['曲率','末尾5秒 head/mid/tail 周波数0.599/1.597/0.599 Hz、p2p 0.655/0.512/8.225','現行Kは最大p2p約0.0013（末尾5秒）','参照tail値は短い末尾節h=0.1で曲率換算が増幅される'],
['機構修正','適用なし','適用なし','読出し差を観測したが校正根拠不足。08-1範囲で一機構群の診断比較のみ実施'],
['DP5依存互換','OrdinaryDiffEqLowOrderRK 2.2.6 の DP5を明示参照','モデル機構とは別記録','解法置換なし、モデル式/入力/tolerance/save条件を維持']]
with (D/'differences.csv').open('w',newline='') as f: csv.writer(f).writerows(rows)
# Plot trajectory and reference curvature / muscle waves, with last 5s marked
rt=np.load(REF/'time_s.npy'); phi=np.load(REF/'body_raw_phi_solution.npy'); K=np.diff(phi,axis=1)/np.array([1.]*19+[.55]+[.1]*3)[None,:]
x=np.load(REF/'body_raw_x_solution.npy'); y=np.load(REF/'body_raw_y_solution.npy'); h=np.array([1.]*20+[.1]*4); w=h/h.sum(); comx=x@w; comy=y@w
fig,ax=plt.subplots(3,1,figsize=(11,10),constrained_layout=True)
im=ax[0].pcolormesh(rt,np.arange(K.shape[1]),K.T,shading='auto',cmap='RdBu_r',vmin=-2,vmax=2); ax[0].axvspan(9.99,14.99,color='gold',alpha=.12);ax[0].set(title='Official reference body curvature K (native; terminal 5 s shaded)',ylabel='Curvature segment');fig.colorbar(im,ax=ax[0],label='K')
_,rf=read(REF/'muscle_force_native.csv') if (REF/'muscle_force_native.csv').exists() else (None,np.load(REF/'muscle_force_native.npy'))
# plot D-V muscle force average by segment from 48 channels
force48=np.load(REF/'muscle_force_native.npy'); mf=force48.reshape(len(rt),24,2).mean(axis=2)
im=ax[1].pcolormesh(rt,np.arange(24),mf.T,shading='auto',cmap='viridis');ax[1].axvspan(9.99,14.99,color='gold',alpha=.12);ax[1].set(title='Official reference muscle force by body segment',ylabel='Segment');fig.colorbar(im,ax=ax[1],label='Force (native)')
ax[2].plot(comx,comy,lw=1.2);ax[2].scatter(comx[0],comy[0],label='start',s=20);ax[2].scatter(comx[-1],comy[-1],label='end',s=20);ax[2].set(title='Reference center-of-mass path (native)',xlabel='x',ylabel='y',aspect='equal');ax[2].legend()
fig.savefig(D/'reference_dynamics.png',dpi=160);plt.close(fig)
# update prior comparison row and verification
with (ROOT/'repair_comparisons.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['mechanism_group','change_applied','reason','neural_variation','muscle_variation','body_K','COM','baseline_08A_status']);w.writerow(['muscle_readout_diagnostic_only',False,'Reference voltage replay through current readout: saturation=28.46%; mapping/calibration difference observed, no justified biological repair','reference V history held fixed','current activity p2p mean='+str(summary['mean_channel_p2p'])+'; max='+str(summary['max_channel_p2p']),'not changed','not changed','failed; no baseline claim'])
ver=json.loads((ROOT/'verification.json').read_text());ver.update({'08_1D_status':'completed','reference_execution_status':'completed','reference_comparison_status':'descriptive_different_stimuli','last_5_seconds_evaluated':True,'mechanism_comparison_group':'muscle_readout_diagnostic_only','mechanism_repair_applied':False,'dp5_model_change':False,'reference_body_feedback_present':False});(ROOT/'verification.json').write_text(json.dumps(ver,ensure_ascii=False,indent=2)+'\n')
# Hand-off update
p=ROOT/'handoff.md'; text=p.read_text(); text += '''\n\n## 08-1D 参照差分（完了）\n\n- 公式1.2参照出力を最後の保存時刻14.99秒まで評価。末尾5秒（9.99–14.99秒）のCOM経路長は5.999 native、節01→24の符号付き軸速度平均は−1.161 native/s。軸の符号だけから生物学的な前進/後退とは呼ばない。\n- 参照曲率head/mid/tailの末尾5秒スペクトルピークは0.599/1.597/0.599 Hz、ピーク振幅は0.206/0.0566/3.905、p2pは0.655/0.512/8.225。tailは末尾4節が長さ0.1なので曲率値の解釈に注意。中間K波の推定位相はtail→head（R²=0.612）。筋D−V力の位相推定は別方向（head→tail、R²=0.637）であり、写像/周波数帯の違いを含むため進行波の確定とはしない。\n- 参照ではPLML/R一定外部入力そのものは時間変化せず、神経V−VthからNeuronFixedPoints筋入力、Ca²⁺、活性、力へ変動が受け渡される。tutorial 1.2は身体帰還なし。現行5pA AVB/PVC条件は終末5秒で神経電位p2pがOFF=0、ON最大0.00302mV。ここで時間変化が最初に失われ、身体帰還だけが原因とは言えない。\n- 条件を揃えずに比較する制約と全項目表は `08_1D/differences.csv`、段階帰属は `08_1D/mechanism_attribution.json`。一機構群だけの診断として、参照V履歴を固定して現行Cook/SI5筋読出しへ再生したところ活動飽和率28.46%。校正差が残るため修復は加えていない。DP5互換は依存環境対応であり、モデル機構修正ではない。\n- 図 `08_1D/reference_dynamics.png`。数値 `08_1D/stage_comparison.json` と `08_1D/mechanism_time_variation.json`。\n''';p.write_text(text)
print(json.dumps(summary,indent=2))
