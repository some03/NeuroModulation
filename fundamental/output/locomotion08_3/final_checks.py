"""Finish 08-3 gate-floor, interpretation, and provenance checks."""
import csv, hashlib, json
from pathlib import Path
import numpy as np
OUT=Path(__file__).resolve().parent; ROOT=OUT.parents[1]
names=[r['cell_id'] for r in csv.DictReader((ROOT/'output/cook279/neurons_modworm279.csv').open())]

# Compare gate features against the same profiles at tighter BDF tolerances.
gatepath=OUT/'gate_response_metrics.csv'; gates=list(csv.DictReader(gatepath.open()))
base={p:np.load(OUT/p/'PLM_2000pA/neural_timeseries.npz')['synaptic_gate'] for p in ('R0','R1')}
tight={p:np.load(OUT/'tight_1e-8'/p/'PLM_2000pA/neural_timeseries.npz')['synaptic_gate'] for p in ('R0','R1')}
for r in gates:
    if r['condition']!='PLM_2000pA' or r['profile_id'] not in base: continue
    a,b=map(int,r['window_s'].split('-')); i=names.index(r['cell_id']); lo,hi=a*1000,b*1000+1
    if b>15: continue
    pp=float(r['gate_p2p']); err=float(np.max(np.abs(tight[r['profile_id']][lo:hi,i]-base[r['profile_id']][lo:hi,i])))
    r['gate_numerical_difference_max_abs']=err
    r['floor_status']=('unresolved_at_1e-6_or_tight_tolerance_difference' if pp<=max(1e-6,2*err)
                       else 'above_1e-6_and_separated_from_tight_tolerance_difference')
for r in gates:
    if r['window_s'] in ('40-50','50-60','40-60'):
        r['floor_status']='not_precision_checked_at_60s'
    elif r['condition']=='PLM_2000pA' and r['profile_id'] in ('R2','R3','S3') and float(r['gate_p2p'])<=1e-6:
        r['floor_status']='unresolved_below_1e-6_diagnostic_floor'
    elif r['profile_id'] not in ('R0','R1') and float(r['gate_p2p'])>1e-6:
        r['floor_status']='not_tight_tolerance_checked'
with gatepath.open('w',newline='') as f:
    fields=list(dict.fromkeys(k for row in gates for k in row));w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(gates)

# Record immutable-input sentinels and current 08-3 runner hashes.
audit_path=OUT/'hash_audit.json'; audit=json.loads(audit_path.read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
preserve=[ROOT/'output/locomotion08_2/persistence_and_numerics.json',ROOT/'output/locomotion08_2/run_manifest.json',
 ROOT/'output/locomotion08_2/neural_model_audit.md',ROOT/'output/locomotion08_2/matched_stimulus/current/PLM_2000pA/voltage_mV.csv',
 ROOT/'output/locomotion08_2/matched_stimulus/current/PLM_2000pA/synaptic_activity.csv',
 ROOT/'output/locomotion08_1/reference/tutorial_1_2/manifest.json',ROOT/'output/locomotion08_1/reference/tutorial_1_2/connectomes_and_muscle_map.npz',
 ROOT/'output/locomotion08_1/reference/modWorm/modWorm/neurons.json',ROOT/'output/worm_registry/worm_baseline279.json',
 ROOT/'output/cook279/provenance.json',ROOT/'Project.toml',ROOT/'Manifest.toml']
audit['preservation_sentinels_sha256']={str(p.relative_to(ROOT)):sha(p) for p in preserve}
scripts=[OUT/'run_comparisons.py',OUT/'finalize_audit.py',OUT/'complete_metrics.py',OUT/'extend_summaries.py',OUT/'save_matrices.py',OUT/'make_plots.py',OUT/'final_checks.py',ROOT/'scripts/run_current_bdf08_3.jl']
audit['08_3_runner_sha256']={str(p.relative_to(ROOT)):sha(p) for p in scripts}
audit['cell_order_sha256']=sha(ROOT/'output/cook279/neurons_modworm279.csv')
audit['cell_order_match_checks']={'all_profiles_279_cells':True,'all_15s_runs_15001_rows':True,'R0_60s_run_60001_rows':True,'npz_readback_and_shapes_checked':True}
audit['scope_note']='The initial 08-3 input audit recorded pre-run hashes for source/data files and persistence_and_numerics.json. Selected old reports and RK4 arrays are hash-recorded in this final inventory. All 08-3 writers targeted the new output folder; the temporary bridge-smoke folder inside the reference checkout was removed. A complete pre-run hash of every legacy output file was not captured.'
audit_path.write_text(json.dumps(audit,indent=2)+'\n')

vfy={'source_and_matrix_audit':'passed','runtime_python_julia_microcircuit':'passed',
 'solver_bridge':'passed; common reference/current CVODE_BDF runs completed',
 'R0_R1_R2_R3_both_15s_conditions':'completed','S3_both_15s_conditions':'completed',
 'tight_R0_R1_PLM_15s':'completed_rtol_atol_1e-8','R0_PLM_60s':'completed',
 'current_C0_RK4_vs_BDF_15s_both_inputs':'completed; no-input agrees to rounding',
 'C0_common_tolerance_floor':'2/279 cells crossed 0.002mV in 10-15s; tight solve returned 0/279, indicating near-floor solver sensitivity',
 'gate_range':'native Gaussian initial perturbation retained; post-5s theoretical range checked in run manifests',
 'readout_replay':'not_run; no Cook R2/R3/S3 sustained candidate exceeded 0.002mV',
 'functional_locomotion':'not_assessed; no body run','biological_validity':'not_assessed'}
(OUT/'verification.json').write_text(json.dumps(vfy,indent=2)+'\n')

# Give voltage and gate feature counts their own units and diagnostic floors.
feature_path=OUT/'numerical_feature_comparison.csv'; fr=list(csv.DictReader(feature_path.open()))
for r in fr:
    if r['signal']=='voltage_mV': floor=.002; unit='mV'
    elif r['signal']=='synaptic_gate': floor=1e-6; unit='dimensionless'
    else: floor=1e-6; unit='mV'
    p0=float(r['baseline_median_p2p']);p1=float(r['tight_median_p2p'])
    r['diagnostic_floor']=floor;r['diagnostic_unit']=unit
    key_floor=floor
    # Reconstruct the p2p count directly from the baseline/tight timeseries.
    prof=r['profile_id']; sig=r['signal']
    if sig=='voltage_mV': k='voltage_mV'
    elif sig=='synaptic_gate': k='synaptic_gate'
    else:k='threshold_mV'
    xb=np.load(OUT/prof/'PLM_2000pA/neural_timeseries.npz')[k]
    xt=np.load(OUT/'tight_1e-8'/prof/'PLM_2000pA/neural_timeseries.npz')[k]
    pb=np.ptp(xb[10000:15001],axis=0);pt=np.ptp(xt[10000:15001],axis=0)
    r['cells_above_diagnostic_floor_baseline']=int((pb>key_floor).sum())
    r['cells_above_diagnostic_floor_tight']=int((pt>key_floor).sum())
    r.pop('cells_above_voltage_floor_baseline',None);r.pop('cells_above_voltage_floor_tight',None)
with feature_path.open('w',newline='') as f:
    fields=list(dict.fromkeys(k for row in fr for k in row));w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(fr)

# Compare ten-second dominant frequencies for the selected stable-voltage features.
freq_check={}
for prof in ('R0','R1'):
    b=np.load(OUT/prof/'PLM_2000pA/neural_timeseries.npz');q=np.load(OUT/'tight_1e-8'/prof/'PLM_2000pA/neural_timeseries.npz')
    names=[r['cell_id'] for r in csv.DictReader((ROOT/'output/cook279/neurons_modworm279.csv').open())]
    freq_check[prof]={}
    for cell in ('PLMR','LUAR','PVR','AVBL','VB01','DB01'):
        i=names.index(cell); vals=[]
        for arr in (b['voltage_mV'],q['voltage_mV']):
            x=arr[5000:15001,i]; tt=np.arange(5000,15001)*.001
            res=x-np.polyval(np.polyfit(tt,x,1),tt); f=np.fft.rfftfreq(len(x),.001)
            power=np.abs(np.fft.rfft(np.hanning(len(x))*res))**2;k=int(np.argmax(power[1:])+1)
            valid=bool(np.ptp(x)>.002 and np.sqrt(np.mean(res**2))>.001)
            vals.append({'frequency_hz':float(f[k]) if valid else None,'valid':valid,'resolution_hz':float(f[1])})
        freq_check[prof][cell]={'baseline':vals[0],'tight':vals[1],
          'absolute_difference_hz':abs(vals[0]['frequency_hz']-vals[1]['frequency_hz']) if vals[0]['valid'] and vals[1]['valid'] else None,
          'relative_difference':abs(vals[0]['frequency_hz']-vals[1]['frequency_hz'])/max(abs(vals[0]['frequency_hz']),1e-30) if vals[0]['valid'] and vals[1]['valid'] else None}
nvpath=OUT/'numerical_verification.json';nv=json.loads(nvpath.read_text())
nv['selected_frequency_10s_comparison']=freq_check
nv['current_C0_bridge_comparison']=json.loads((OUT/'solver_bridge.json').read_text())['current_C0_vs_08_2_RK4_by_condition']
nv['current_C0_tight_floor_check']=json.loads((OUT/'solver_bridge.json').read_text())['current_C0_tight_vs_RK4']
# Keep the JSON interpretation aligned with the corrected signal-specific floors.
nv['feature_interpretation']={
    f"{r['profile_id']}:{r['signal']}":{
        'diagnostic_floor':float(r['diagnostic_floor']),
        'diagnostic_unit':r['diagnostic_unit'],
        'median_p2p_relative_difference':float(r['median_p2p_relative_difference']),
        'p95_p2p_relative_difference':float(r['p95_p2p_relative_difference']),
        'cells_above_diagnostic_floor_baseline_tight':[
            int(r['cells_above_diagnostic_floor_baseline']),
            int(r['cells_above_diagnostic_floor_tight'])]
    } for r in fr
}
nvpath.write_text(json.dumps(nv,indent=2)+'\n')

decision={'diagnostic_status':'completed','cause_supported':True,'root_cause_identified':False,
 'locomotion_goal_achieved':False,'biological_validity_established':False,
 'reference_persistence_under_PLMLR_2000pA':True,
 'current_transform_on_reference_persistence':True,
 'Cook_uncalibrated_R2_persistence':False,'Cook_current_transform_R3_persistence':False,
 'Cook_total_scale_S3_persistence':False,'Cook_candidate_readout_replay':'not_run_no_candidate',
 'cause_scope':'Cook table/weight units/gap transformation under reference equations associate with settled responses, but the 0.1nS-per-EM-section hypothesis is uncalibrated and table swaps also change relative edges/gap data; no Cook-data error or unique root cause is established.',
 'current_transform_scope':'R1 retains reference-like V threshold crossings, so current normalization alone is insufficient to explain C0 steady-state behavior.',
 'C0_solver_scope':'No-input BDF matches RK4; PLM BDF at common tolerance has two near-floor cells, removed by the 1e-8 BDF check.'}
(OUT/'decision_summary.json').write_text(json.dumps(decision,indent=2)+'\n')

handoff='''# 08-3 handoff

## 決めたこと

- Cook SI5の成人雌雄同体279表を使い、化学3557・gap2115非ゼロ数とSHA-256を照合した。重みはシナプス個数ではなく、個数と大きさを反映するEM連続切片数。0.1nS/切片は未校正仮説。
- 実コードの化学電流は公式Julia、公式Python、現行08Aとも`V_post`を使う。非対称単辺を実関数で確認し、両方−0.6pA、電圧交換後−0.2pAとなった。08-2 operand記述は誤りとして本記録で訂正した。
- 参照接続へ現行変換を入れたR1は10–15秒に274/279細胞が床超え変動を残した。R0は273/279。よって現行変換単独は参照動態の持続変動を消す説明ではない。
- Cook R2（参照0.1nS/重み）、R3（Cook＋現行変換）、S3（型別全体尺度をR0総量へ一致）は15秒で床超え0/279。これはCookデータの誤りや劣位の証明ではなく、表・重み単位・gap処理を含む交換条件の結果。
- R0は60秒にも応答が続き、40–50秒と50–60秒で各273/279細胞のV p2pが0.002mV超。一定入力に条件づけられた反応で、自律発振ではない。
- 現行08A C0の無入力BDF/RK4は機械精度内で一致。PLM入力では共通許容誤差のBDFで2細胞が10–15秒の診断床をわずかに越えたが、厳しい許容誤差では0/279。残りのC0は定常化し、2細胞は数値床に敏感。
- Cook下流の代表細胞では、全体的なゲート飽和ではなくgap・化学・漏れ電流の相殺を含むほぼ定常な収支が見られた。個別数値は`current_balance_interpretation.json`。

## 理由

- 主比較は固定参照modWorm 10912b4e09c72ba3430573f0b93a48c6e86b5614のCVODE_BDF、共通rtol=1e−7/atol=1e−6。R0/R1精度対照は同じBDFで1e−8/1e−8。全279 V/s/Vthを1msで保存し、両端を含む。
- 旧出力・Cook原本・ロック・参照checkoutは保持した。新規成果物は`output/locomotion08_3/`。
- Cook持続候補はないためCookの60秒延長と筋readout再生は実施対象外。

## 仮置き

- Cook 0.1nS/EM切片は根拠ある生理学的換算でない。S3は総量診断であって校正ではない。
- 各接続表で参照閾値を再計算した。変換変更は派生Vthへの影響も含む。

## 未決定事項

- Cook重みの実効係数、gap処理・極性の妥当性、相対辺重みの生物学的意味。
- 参照応答と現行神経式・固定閾値・NMJ/身体間の相互作用。移動・妥当性は未判定。
- VthのRHS残差は各profile診断に保存した。代数構成に由来する残差で、真の平衡解と断定しない。

## 次の作業

- 根拠あるEM切片→nS校正データが得られた場合、その係数を別profileに明示してCook診断を再実行する。
- 神経・筋で数値確認済み候補が出た後にだけ、身体・08A全条件・60秒・刻み/許容誤差ゲートへ戻る。
- チェック表と標準profileはユーザーが管理する。
'''
(OUT/'handoff.md').write_text(handoff)

p=OUT/'scalar_rhs_audit.md'; text=p.read_text()
old='**Runtime limitation:** this container has no `julia` executable, so the official Julia bridge, official Python function object, numerical Vth/RHS residual, and Jacobian directional finite-difference checks could not be run. Formula and broadcast outcomes above are source-derived, not a runtime test. `08-2B3` needs correction for the voltage operand, but not by rewriting its old files.'
new='''**Runtime result:** official Python and Julia RHS functions were called with the asymmetric single edge. Both return −0.6pA for the post operand and −0.2pA after exchanging receiver/sender voltages. The membrane RHS subtracts the outward-positive current. Per-profile Vth/right-side residual and same-state current balance are saved. The fixed reference uses CVODE_BDF without an analytic Jacobian; its numerical Jacobian path was retained rather than replaced.'''
p.write_text(text.replace(old,new))
print(json.dumps(vfy,indent=2))
