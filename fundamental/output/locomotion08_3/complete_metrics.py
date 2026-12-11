"""Create current-balance and spectral summaries from saved 08-3 arrays."""
import csv,json
from pathlib import Path
import numpy as np

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
names=[r['cell_id'] for r in csv.DictReader((ROOT/'output/cook279/neurons_modworm279.csv').open())]
rows=[]; freqs=[]; spectrals={}
for p in ('R0','R1','R2','R3','S3'):
  for cond in ('no_input','PLM_2000pA'):
    d=OUT/p/cond
    if not (d/'rhs_diagnostics.npz').exists(): continue
    z=np.load(d/'rhs_diagnostics.npz'); q=np.load(d/'neural_timeseries.npz')
    V=q['voltage_mV']; t=q['time_s']; n=len(t)
    components={k:z[k] for k in ('external_current_inward_pA','leak_current_inward_pA',
      'chemical_excitatory_current_inward_pA','chemical_inhibitory_current_inward_pA',
      'gap_current_inward_pA','total_membrane_inward_pA','rhs_dV_mV_s')}
    spans=[(5,10),(10,15)]
    if n>=60001: spans += [(40,50),(50,60),(40,60)]
    for a,b in spans:
      lo,hi=a*1000,b*1000+1
      for i,name in enumerate(names):
        r={'profile_id':p,'condition':cond,'cell_id':name,'window_s':f'{a}-{b}'}
        means={k:float(x[lo:hi,i].mean()) for k,x in components.items()}
        absmean={k:float(np.mean(np.abs(x[lo:hi,i]))) for k,x in components.items() if k!='rhs_dV_mV_s'}
        r.update({k+'_mean':v for k,v in means.items()});r.update({k+'_mean_abs':v for k,v in absmean.items()})
        balance=sum(means[k] for k in ('external_current_inward_pA','leak_current_inward_pA',
          'chemical_excitatory_current_inward_pA','chemical_inhibitory_current_inward_pA','gap_current_inward_pA'))
        r['mean_balance_residual_pA']=float(means['total_membrane_inward_pA']-balance)
        r['C_dVdt_mean_pA']=.0015*means['rhs_dV_mV_s']
        r['C_dVdt_minus_current_residual_pA']=r['C_dVdt_mean_pA']-means['total_membrane_inward_pA']
        denom=sum(absmean[k] for k in ('external_current_inward_pA','leak_current_inward_pA',
          'chemical_excitatory_current_inward_pA','chemical_inhibitory_current_inward_pA','gap_current_inward_pA'))
        r['cancellation_ratio_abs_net_over_abs_components']=abs(means['total_membrane_inward_pA'])/denom if denom else 0.
        rows.append(r)
    if cond!='PLM_2000pA': continue
    spectrals[p]={}
    for a,b in ([(5,15)] if n<60001 else [(5,15),(40,50),(50,60)]):
      lo,hi=a*1000,b*1000+1; dt=.001; tt=np.arange(lo,hi)*dt
      for cell in ('PLMR','LUAR','PVR','AVBL','VB01','DB01'):
        i=names.index(cell); x=V[lo:hi,i]; trend=np.polyval(np.polyfit(tt,x,1),tt); resid=x-trend
        f=np.fft.rfftfreq(len(x),dt); power=np.abs(np.fft.rfft(np.hanning(len(x))*resid))**2
        k=int(np.argmax(power[1:])+1); valid=bool(np.ptp(x)>.002 and np.sqrt(np.mean(resid**2))>.001)
        rec={'profile_id':p,'condition':cond,'cell_id':cell,'window_s':[a,b],
             'method':'linear detrend + Hann FFT','frequency_resolution_hz':float(f[1]),
             'dominant_frequency_hz':float(f[k]) if valid else None,'valid':valid,
             'p2p_mV':float(np.ptp(x)),'detrended_rms_mV':float(np.sqrt(np.mean(resid**2)))}
        freqs.append(rec);spectrals[p][f'{a}-{b}s']={**spectrals[p].get(f'{a}-{b}s',{}),cell:rec}

with (OUT/'current_balance_by_cell.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
with (OUT/'spectral_metrics.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(freqs[0]));w.writeheader();w.writerows(freqs)
(OUT/'spectral_metrics.json').write_text(json.dumps({'method':'linear detrend; Hann periodogram/FFT; no frequency asserted if voltage p2p <=0.002mV or detrended RMS <=0.001mV','profiles':spectrals},indent=2)+'\n')

# Give every comparison row a model-specific interpretation.
path=OUT/'mechanism_comparisons.csv'; old=list(csv.DictReader(path.open()))
interp={'R0':'Reference control; 273/279 cells exceed the 0.002mV p2p diagnostic floor in 10–15s.',
 'R1':'Current conductance transforms on reference connectivity preserve persistent variation (274/279), but increase voltage amplitudes markedly; this supports a transform effect without validating the extreme voltages.',
 'R2':'Cook raw EM-section weights times 0.1nS do not sustain voltage variation under reference neural equations; coefficient is uncalibrated and Cook gap treatment is part of the table swap.',
 'R3':'Cook data with current transforms do not sustain voltage variation under reference neural equations.',
 'S3':'Matching each Cook type’s total conductance to R0 still does not restore persistence; per-cell relative weights and Cook gap treatment remain different.'}
with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(old[0]));w.writeheader()
  for r in old:r['interpretation']=interp[r['profile_id']];w.writerow(r)

numerical=json.loads((OUT/'numerical_verification.json').read_text())
numerical['feature_interpretation']={}
for r in csv.DictReader((OUT/'numerical_feature_comparison.csv').open()):
  if r['signal'] in ('voltage_mV','synaptic_gate'):
    numerical['feature_interpretation'][r['profile_id']+':'+r['signal']]={
     'median_p2p_relative_difference':float(r['median_p2p_relative_difference']),
     'p95_p2p_relative_difference':float(r['p95_p2p_relative_difference']),
     'cell_count_above_0.002mV_baseline_tight':[int(r['cells_above_voltage_floor_baseline']),int(r['cells_above_voltage_floor_tight'])]}
numerical['spectral_metrics_file']='spectral_metrics.csv'
(OUT/'numerical_verification.json').write_text(json.dumps(numerical,indent=2)+'\n')
print(json.dumps({'current_balance_rows':len(rows),'spectral_rows':len(freqs)},indent=2))
