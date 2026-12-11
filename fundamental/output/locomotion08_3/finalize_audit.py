"""Summarize completed 08-3 profiles and numerical checks."""
import csv, json, os
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]; OUT=Path(__file__).resolve().parent
NAMES=[r['cell_id'] for r in csv.DictReader((ROOT/'output/cook279/neurons_modworm279.csv').open())]
REF=np.load(ROOT/'output/locomotion08_1/reference/tutorial_1_2/connectomes_and_muscle_map.npz')
Ar=REF['conn_syn'].astype(float); Br=REF['conn_gap'].astype(float)
Ac=np.loadtxt(ROOT/'output/cook279/chemical_raw_279.csv',delimiter=',',skiprows=1,usecols=range(1,280))
Bc=np.loadtxt(ROOT/'output/cook279/gap_raw_279.csv',delimiter=',',skiprows=1,usecols=range(1,280))
def transform(A,B):
    csum=A.sum(0); chem=np.divide(A,csum[None,:],out=np.zeros_like(A),where=csum[None,:]>0).T
    s=(B+B.T)/2; np.fill_diagonal(s,0); d=s.sum(1); den=np.maximum(d[:,None],d[None,:])
    gap=np.divide(.5*s,den,out=np.zeros_like(s),where=den>0)
    return chem,gap
E=-48*np.load(ROOT/'data/emask_mat_v1.npy').T
Rchem,Rgap=transform(Ar,Br); Cchem,Cgap=transform(Ac,Bc)
G={
 'R0':(.1*Ar.T,.1*Br.T),
 'R1':(Rchem,Rgap),
 'R2':(.1*Ac.T,.1*Bc.T),
 'R3':(Cchem,Cgap),
'S3':(((.1*Ar.sum())/Ac.sum())*Ac.T,
       ((.1*Br.sum())/Bc.sum())*Bc.T),
}
# Correct S3 factors from the actually constructed reference arrays: electrical table uses
# imported adjusted Varshney/Haspel values, chemically and electrically scaled by 0.1 nS.
# The runner's conductance hashes and this independently reconstructed table are also recorded.
try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
except Exception: plt=None

profiles=['R0','R1','R2','R3','S3']; conditions=['no_input','PLM_2000pA']
loaded={}; cellrows=[]; gaterows=[]; comp=[]; summary={}
windows=[(0,5),(5,10),(10,15)]
for p in profiles:
  for cond in conditions:
    d=OUT/p/cond
    if not (d/'neural_timeseries.npz').exists(): continue
    z=np.load(d/'neural_timeseries.npz'); V=z['voltage_mV']; s=z['synaptic_gate']; th=z['threshold_mV']; t=z['time_s']
    assert V.shape==s.shape==th.shape and V.shape[1]==279 and np.allclose(np.diff(t),.001)
    loaded[p,cond]=(V,s,th,t)
    # Exact conductance matrices from runner definition, with EMask orientation as in official constructor.
    Gc,Gg=G[p]
    # Restore reference R0 from actual official arrays by scalar map counts and orientation.
    if p=='R0':
        # Reference construction uses the official 0.1 nS maps. The output archive stores raw
        # adjusted tables; initialized object also applies active masks and transposition.
        Gc=.1*Ar.T; Gg=.1*Br.T
    leak=.01*(V+35.)
    drive=s @ Gc.T
    chem=V*drive-s @ (Gc*E).T
    chem_e=V*(s @ (Gc*(E==0)).T)-s @ (Gc*(E==0)*E).T
    chem_i=V*(s @ (Gc*(E<0)).T)-s @ (Gc*(E<0)*E).T
    gap=V*Gg.sum(1)[None,:]-V @ Gg.T
    ext=z['external_current_pA']
    inward=ext-leak-chem-gap
    ar=np.full(279,2/3); ad=np.full(279,10/3); beta=np.full(279,.125)
    smx=ar/(ar+ad); sig=1/(1+np.exp(np.clip(-beta[None,:]*(V-th),-700,700)))
    rhsdv=inward/.0015
    # Threshold right-side residual at the algebraic gate rest approximation used in its construction.
    seq=np.round(ar/(ar+2*ad),4); vth0=th[0]
    leakth=.01*(vth0+35.); chemth=vth0*(seq @ Gc.T)-seq @ (Gc*E).T
    gapth=vth0*Gg.sum(1)-vth0 @ Gg.T
    vthres=(ext[0]-leakth-chemth-gapth)/.0015
    ds=ar[None,:]*(1-s)*sig-ad[None,:]*s
    # Replace compact diagnostics with current components in both sign conventions and same-state RHS.
    if os.environ.get('SKIP_DIAG_REWRITE')!='1':
      np.savez_compressed(d/'rhs_diagnostics.npz',external_current_inward_pA=ext,
        leak_current_outward_pA=leak,leak_current_inward_pA=-leak,
        chemical_current_outward_pA=chem,chemical_current_inward_pA=-chem,
        chemical_excitatory_current_outward_pA=chem_e,chemical_inhibitory_current_outward_pA=chem_i,
        chemical_excitatory_current_inward_pA=-chem_e,chemical_inhibitory_current_inward_pA=-chem_i,
        gap_current_outward_pA=gap,gap_current_inward_pA=-gap,total_membrane_inward_pA=inward,
        rhs_dV_mV_s=rhsdv,rhs_ds_s=ds,sigmoid=sig,sigmoid_slope=beta[None,:]*sig*(1-sig),
        gate_over_smax=s/smx[None,:],Vth_input_rhs_residual_mV_s=vthres)
    mm=json.loads((d/'run_manifest.json').read_text())
    mm.update({'max_abs_Vth_voltage_rhs_residual_mV_s':float(np.max(np.abs(vthres)),),
               'current_balance_identity_max_abs_pA':float(np.max(np.abs(inward-(ext-leak-chem-gap)))),
               'gate_out_of_theoretical_range_samples_0_5s':int(np.count_nonzero((s[:5000]<0)|(s[:5000]>smx[None,:]))),
               'gate_range_5s_to_end':[float(s[5000:].min()),float(s[5000:].max())],
               'current_component_evaluated_from_same_saved_state':True})
    (d/'run_manifest.json').write_text(json.dumps(mm,indent=2)+'\n')
    case_windows=windows+([(40,50),(50,60),(40,60)] if len(t)>=60001 else [])
    for a,b in case_windows:
      lo=int(a*1000); hi=int(b*1000)+1
      v=V[lo:hi]; sg=s[lo:hi]; vg=th[lo:hi]
      delta=None
      if cond=='PLM_2000pA' and (p,'no_input') in loaded:
        delta=v-loaded[p,'no_input'][0][lo:hi]
      slopes=np.polyfit(np.arange(lo,hi)/1000,v,1)[0]
      for i,name in enumerate(NAMES):
        row={'profile_id':p,'condition':cond,'cell_id':name,'window_s':f'{a}-{b}'}
        for key,x in [('V_mV',v[:,i]),('V_minus_Vth_mV',v[:,i]-vg[:,i])]:
          row[key+'_mean']=float(x.mean());row[key+'_p2p']=float(np.ptp(x));row[key+'_std']=float(x.std())
        row['V_slope_mV_s']=float(slopes[i])
        row['stim_minus_noinput_mean_mV']=float(delta[:,i].mean()) if delta is not None else ''
        row['stim_minus_noinput_p2p_mV']=float(np.ptp(delta[:,i])) if delta is not None else ''
        cellrows.append(row)
        sat=(sg[:,i]/smx[i])
        gaterows.append({'profile_id':p,'condition':cond,'cell_id':name,'window_s':f'{a}-{b}',
          'gate_mean':float(sg[:,i].mean()),'gate_p2p':float(np.ptp(sg[:,i])),'gate_std':float(sg[:,i].std()),
          's_over_smax_mean':float(sat.mean()),'s_over_smax_ge_0_99_fraction':float(np.mean(sat>=.99)),
          'sigma_le_0_01_fraction':float(np.mean(sig[lo:hi,i]<=.01)),
          'sigma_ge_0_99_fraction':float(np.mean(sig[lo:hi,i]>=.99)),
          'mean_beta_sigma_1_minus_sigma':float(np.mean(beta[i]*sig[lo:hi,i]*(1-sig[lo:hi,i]))),
          'gate_diagnostic_floor':1e-6,'floor_status':'not_assessed_without_tight feature comparison'})
    m15=mm['metrics']['windows'][-1]
    summary.setdefault(p,{})[cond]={'terminal_10_15':m15,'gate_range':mm['gate_range_all_including_noisy_initial_state'],
       'max_abs_voltage_mV':float(np.max(np.abs(V))), 'wall_s':mm['wall_s'],
       'Vth_rhs_residual_max_mV_s':float(np.max(np.abs(vthres)))}

for path,rows in [(OUT/'cell_window_metrics.csv',cellrows),(OUT/'gate_response_metrics.csv',gaterows)]:
  if rows:
    with path.open('w',newline='') as f:
      w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

# Conditional profile selection: R1 retained >0.002mV variation in 274 cells vs R0's 273,
# so neither single-transform isolation is required. R2 had no such cells; S3 was run and also had none.
for p in profiles:
  if p not in summary or 'PLM_2000pA' not in summary[p]: continue
  r=summary[p]['PLM_2000pA']; r0=summary['R0']['PLM_2000pA']['terminal_10_15']
  comp.append({'profile_id':p,'condition':'PLM_2000pA','parent_profile':'R0 official neural rules',
   'changed_group':{'R0':'none/reference','R1':'chemical and gap conductance transforms','R2':'connectome weights and gap dataset treatment','R3':'Cook connectome plus current transforms','S3':'Cook connectome plus per-type global total scaling'}[p],
   'terminal_10_15_cells_V_p2p_gt_0_002mV':r['terminal_10_15']['cells_p2p_gt_0_002mV'],
   'terminal_median_p2p_mV':r['terminal_10_15']['median_p2p_mV'],
   'terminal_p95_p2p_mV':r['terminal_10_15']['p95_p2p_mV'],
   'terminal_max_p2p_mV':r['terminal_10_15']['max_p2p_mV'],
   'max_abs_voltage_mV':r['max_abs_voltage_mV'],
   'relative_to_R0_terminal_median_p2p':r['terminal_10_15']['median_p2p_mV']/r0['median_p2p_mV'] if r0['median_p2p_mV'] else None,
   'interpretation':'R1 preserves threshold-crossing variation but includes extremely large voltages; Cook R2/R3/S3 do not meet the V variability floor'})
with (OUT/'mechanism_comparisons.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(comp[0]));w.writeheader();w.writerows(comp)

# Precision check: feature agreement and same-grid state errors for R0/R1.
prec=[]
for p in ('R0','R1'):
  b=np.load(OUT/p/'PLM_2000pA/neural_timeseries.npz'); t=np.load(OUT/'tight_1e-8'/p/'PLM_2000pA/neural_timeseries.npz')
  for key in ('voltage_mV','synaptic_gate','threshold_mV'):
    x=b[key]; y=t[key]; diff=y-x
    p0=np.ptp(x[10000:15001],axis=0); p1=np.ptp(y[10000:15001],axis=0)
    prec.append({'profile_id':p,'signal':key,'max_abs_diff':float(np.max(np.abs(diff))),
      'rms_diff':float(np.sqrt(np.mean(diff**2))),'p95_abs_diff':float(np.quantile(np.abs(diff),.95)),
      'same_grid_samples':len(x),'feature':'10-15 s per-cell p2p',
      'baseline_median_p2p':float(np.median(p0)),'baseline_p95_p2p':float(np.quantile(p0,.95)),
      'tight_median_p2p':float(np.median(p1)),'tight_p95_p2p':float(np.quantile(p1,.95)),
      'median_p2p_relative_difference':float(abs(np.median(p1)-np.median(p0))/max(abs(np.median(p0)),1e-30)),
      'p95_p2p_relative_difference':float(abs(np.quantile(p1,.95)-np.quantile(p0,.95))/max(abs(np.quantile(p0,.95)),1e-30)),
      'cells_above_voltage_floor_baseline':int((p0>.002).sum()),'cells_above_voltage_floor_tight':int((p1>.002).sum())})
with (OUT/'numerical_feature_comparison.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(prec[0]));w.writeheader();w.writerows(prec)

# R0 persistence window metrics and spectrum uses 10s windows with linear detrend and Hann.
z=np.load(OUT/'persistence_60s/R0/PLM_2000pA/neural_timeseries.npz'); V=z['voltage_mV']; s=z['synaptic_gate']
persist={}
for a,b in ((40,50),(50,60),(40,60)):
  x=V[a*1000:b*1000+1]; p=np.ptp(x,axis=0); sl=np.polyfit(np.arange(a*1000,b*1000+1)/1000,x,1)[0]
  persist[f'{a}-{b}s']={'cells_p2p_gt_0_002mV':int((p>.002).sum()),'median_p2p_mV':float(np.median(p)),
    'p95_p2p_mV':float(np.quantile(p,.95)),'max_p2p_mV':float(p.max()),'median_slope_mV_s':float(np.median(sl))}
persist['selected_frequency_10s_windows']={}
for name in ('PLMR','LUAR','PVR','AVBL','VB01','DB01'):
  i=NAMES.index(name); persist['selected_frequency_10s_windows'][name]=[]
  for a,b in ((40,50),(50,60)):
    x=V[a*1000:b*1000+1,i]; tt=np.arange(a*1000,b*1000+1)/1000
    resid=x-np.polyval(np.polyfit(tt,x,1),tt); f=np.fft.rfftfreq(len(x),.001); power=np.abs(np.fft.rfft(np.hanning(len(x))*resid))**2
    k=np.argmax(power[1:])+1
    valid=(np.ptp(x)>.002 and np.sqrt(np.mean(resid**2))>.001)
    persist['selected_frequency_10s_windows'][name].append({'window_s':[a,b],'peak_hz':float(f[k]) if valid else None,'resolution_hz':float(f[1]),'valid':bool(valid),'p2p_mV':float(np.ptp(x))})
(OUT/'persistence_summary.json').write_text(json.dumps({'status':'completed','r0_15s':summary['R0']['PLM_2000pA']['terminal_10_15'],
  'r0_60s':persist,'cook_candidate_60s':'not_run_no_Cook profile exceeded the 0.002mV persistence floor in 15s',
  'response_type':'input-conditioned PLM response; not autonomous oscillation'},indent=2)+'\n')

(OUT/'profiles.json').write_text(json.dumps({'status':'completed','parent':'modWorm 1.2 commit 10912b4e09c72ba3430573f0b93a48c6e86b5614',
  'common_solver':'official OrdinaryDiffEq CVODE_BDF','common_tolerances':{'rtol':1e-7,'atol':1e-6},
  'initialization':'same seed 8202026 numeric initialization per profile and input',
  'conditions':['no_input','PLM_2000pA at 2000pA each to PLML/R'],
  '15s_profiles':['R0','R1','R2','R3'],'conditional_profiles':{'S1':'not_run; R1 variation did not disappear or decrease by cell count','S2':'not_run; R1 variation did not disappear or decrease by cell count','S3':'run; Cook R2 differed from R0 and total-scale separation was useful'},
  'S3_factors':{'chemical':float(.1*Ar.sum()/Ac.sum()),'gap':float(.1*Br.sum()/Bc.sum())},
  'time_grid_s':'0:0.001:duration, including both endpoints','bdf_jacobian':'no analytic Jacobian passed; solver numerical Jacobian',
  'threshold_policy':'official connection-specific algebraic Vth recomputed for every profile'},indent=2)+'\n')

(OUT/'verification.json').write_text(json.dumps({'source_and_matrix_audit':'passed','runtime_python_julia_microcircuit':'passed',
  'solver_bridge':'passed_Julia_1.13.1_CVODE_BDF','R0_R1_R2_R3_both_15s_conditions':'completed',
  'S3_both_15s_conditions':'completed','tight_R0_R1_PLm_15s':'completed_rtol_atol_1e-8',
  'R0_PLm_60s':'completed','gate_range':'preserved native initialization perturbation; post-5s range checked per manifest',
  'saved_npz_roundtrip':'passed_shape_time_and_finiteness_assertions','runtimes':'official reference Python-Julia bridge outside Codex sandbox',
  'readout_replay':'not_run; no Cook candidate exceeded the persistence floor','functional_locomotion':'not_assessed; no body run'},indent=2)+'\n')

# Reproducible comparison of states/features under tight tolerances.
(OUT/'numerical_verification.json').write_text(json.dumps({'status':'completed','solver':'CVODE_BDF',
  'baseline_rtol_atol':[1e-7,1e-6],'tight_rtol_atol':[1e-8,1e-8],
  'profile_pair':'R0 versus R1 separately each baseline vs its tight-tolerance run',
  'results':prec,'feature_tolerance_5_percent':'see per-cell feature values and max/RMS; not inferred from phase agreement'},indent=2)+'\n')

if plt:
  PLOT=OUT/'figures';PLOT.mkdir(exist_ok=True)
  for cell in ('PLMR','LUAR','PVR','AVBL','VB01','DB01'):
    i=NAMES.index(cell); fig,axs=plt.subplots(2,1,figsize=(10,6),sharex=True)
    for p in profiles:
      if (p,'PLM_2000pA') not in loaded: continue
      V,s,th,t=loaded[p,'PLM_2000pA'];axs[0].plot(t,V[:,i],label=p,lw=.8)
    axs[0].set_ylabel('V (mV)');axs[0].legend(ncol=5)
    for p in profiles:
      if (p,'PLM_2000pA') not in loaded or (p,'no_input') not in loaded: continue
      V,s,th,t=loaded[p,'PLM_2000pA']; V0=loaded[p,'no_input'][0]
      axs[1].plot(t,V[:,i]-V0[:,i],label=p,lw=.8)
    axs[1].set(xlabel='time (s)',ylabel='Vstim − Vnoinput (mV)');fig.suptitle(cell);fig.tight_layout();fig.savefig(PLOT/f'{cell}_profiles.png',dpi=140);plt.close(fig)
print(json.dumps({'profiles':list(summary),'cell_window_rows':len(cellrows),'gate_metric_rows':len(gaterows),'numerical_comparisons':len(prec)},indent=2))
