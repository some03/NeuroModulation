import csv,json
from pathlib import Path
import numpy as np
ROOT=Path('output/locomotion08_2'); OUT=ROOT/'matched_stimulus';REF=OUT/'reference';CUR=OUT/'current'

def readcsv(path):
 with open(path,newline='') as f: rows=list(csv.reader(f))
 return rows[0],[list(map(float,r)) for r in rows[1:]]
def load_ref(case):
 d=REF/case;t=np.load(d/'time_s.npy');v=np.load(d/'voltage_mV.npy');s=np.load(d/'synaptic_gate.npy');th=np.load(d/'threshold_mV.npy');I=np.load(d/'external_current_pA.npy')
 names=json.loads((d/'cell_order.json').read_text())
 return t,names,v,s,th,I
def load_cur(case):
 d=CUR/case; headers,rows=readcsv(d/'voltage_mV.csv');t=np.array([r[0] for r in rows]);v=np.array(rows)[:,1:]
 _,sr=readcsv(d/'synaptic_activity.csv');s=np.array(sr)[:,1:];_,ir=readcsv(d/'external_current_pA.csv');I=np.array(ir)[:,1:]
 pars=list(csv.DictReader(open(d/'threshold_mV.csv')));th=np.tile(np.array([float(p['V_theta_fixed_mV']) for p in pars]),(len(t),1))
 return t,headers[1:],v,s,th,I

def stage_stats(t,names,v,s,th,I,model,condition):
 vr=v-th
 windows=[('0_5s',0,5),('5_10s',5,10),('10_15s',10,15)]
 rows=[]; aggregate={}
 for w,lo,hi in windows:
  ix=(t>=lo-1e-10)&(t<=hi+1e-10);tw=t[ix];
  data={'V':v[ix], 'V_minus_Vth':vr[ix], 'gate':s[ix], 'external_current_pA':I[ix]}
  cell_metrics=[]
  for j,name in enumerate(names):
   item={'model':model,'condition':condition,'window':w,'cell_id':name}
   for label,a in data.items():
    x=a[:,j]; item[label+'_mean']=float(np.mean(x));item[label+'_std']=float(np.std(x));item[label+'_p2p']=float(np.ptp(x)); item[label+'_terminal_slope_per_s']=float(np.polyfit(tw,x,1)[0]) if len(x)>1 else 0.
   # Prominent frequency only after removing the linear trend and only if signal exceeds solver-based floor.
   x=data['V'][:,j];res=x-np.polyval(np.polyfit(tw,x,1),tw); rms=float(np.sqrt(np.mean(res**2)));dt=float(np.median(np.diff(tw)))
   if len(x)>=8 and rms>1e-3 and np.ptp(x)>2e-3:
    z=np.fft.rfft((res-res.mean())*np.hanning(len(res)));freq=np.fft.rfftfreq(len(res),dt);mask=(freq>=.2)&(freq<=100)
    if mask.any():
     ids=np.flatnonzero(mask);k=ids[np.argmax(np.abs(z[ids]))];item['V_detrended_peak_frequency_hz']=float(freq[k]);item['V_detrended_peak_amplitude_mV']=float(2*abs(z[k])/max(np.hanning(len(res)).sum(),1e-30))
    else:item['V_detrended_peak_frequency_hz']=None;item['V_detrended_peak_amplitude_mV']=None
   else:item['V_detrended_peak_frequency_hz']=None;item['V_detrended_peak_amplitude_mV']=None
   rows.append(item);cell_metrics.append(item)
  ag={}
  for label,a in data.items():
   p2p=np.ptp(a,axis=0);std=np.std(a,axis=0)
   ag[label]={'mean_of_cell_means':float(a.mean()),'cell_mean_range_median':float(np.median(np.mean(a,axis=0))),'cell_std_median':float(np.median(std)),'cell_p2p_median':float(np.median(p2p)),'cell_p2p_p95':float(np.quantile(p2p,.95)),'max_cell_p2p':float(p2p.max()),'max_p2p_cell':names[int(np.argmax(p2p))],'cells_p2p_gt_0_002':int(np.sum(p2p>0.002))}
  slopes=np.array([q['V_terminal_slope_per_s'] for q in cell_metrics]); p2p=np.array([q['V_p2p'] for q in cell_metrics]);
  ag['voltage_cells_with_nontrivial_variation']=int(np.sum(p2p>0.002));ag['terminal_slope_median_mV_s']=float(np.median(slopes));ag['terminal_slope_p95_abs_mV_s']=float(np.quantile(abs(slopes),.95));ag['main_frequency_evaluable_cells']=int(sum(q['V_detrended_peak_frequency_hz'] is not None for q in cell_metrics))
  aggregate[w]=ag
 return rows,aggregate

results={};allrows=[]
for model,loader,base in [('reference',load_ref,REF),('current',load_cur,CUR)]:
 for condition in ('no_input','PLM_2000pA'):
  t,names,v,s,th,I=loader(condition)
  assert (len(t),v.shape,s.shape,th.shape,I.shape)==(15001,(15001,279),(15001,279),(15001,279),(15001,279))
  assert abs(t[0])<1e-12 and abs(t[-1]-15)<1e-10 and np.max(abs(np.diff(t)-.001))<1e-10
  if condition=='PLM_2000pA':
   ii=[names.index(x) for x in ('PLML','PLMR')]
   assert np.all(I[:-1,ii]==2000) and np.all(I[:-1,np.setdiff1d(np.arange(279),ii)]==0)
  else: assert np.max(abs(I))==0
  rows,agg=stage_stats(t,names,v,s,th,I,model,condition);allrows.extend(rows)
  results[f'{model}_{condition}']={'n_cells':len(names),'time_start_s':float(t[0]),'time_end_s':float(t[-1]),'dt_s':.001,'windows':agg,'threshold_semantics':'model-specific; reference dynamically computed from external input; current fixed unforced V_star. V-Vth is summarized within model and is not treated as same calibrated variable across models.'}
  # Save voltage and V-Vth rows with threshold value for reproducibility at full 1ms clock.
  with (base/condition/'selected_traces.csv').open('w',newline='') as f:
   ids=[names.index(x) for x in ('PLML','PLMR','AVBL','AVBR','PVCL','PVCR','VB01','VB02','VB03','VB04','VB05','DB01','DB02','DB03','DB04','DB05','VD01','VD02','VD03','VD04','VD05') if x in names]
   w=csv.writer(f);w.writerow(['time_s']+[f'{names[i]}_V_mV' for i in ids]+[f'{names[i]}_Vth_mV' for i in ids]+[f'{names[i]}_VminusVth_mV' for i in ids]+[f'{names[i]}_gate' for i in ids])
   for k in range(len(t)):w.writerow([t[k],*v[k,ids],*th[k,ids],*(v[k,ids]-th[k,ids]),*s[k,ids]])
 # Cell mapping (baseline current order to reference order) created once.
 if model=='reference':refnames=names
 else:curnames=names

# One-group current diagnostic: same 08A matrices and equations, but threshold is recomputed from instantaneous input.
BD=Path('output/locomotion08_2/mechanism_comparisons/dynamic_threshold')
for condition in ('no_input','PLM_2000pA'):
 d=BD/condition;headers,rows=readcsv(d/'voltage_mV.csv');t=np.array([r[0] for r in rows]);v=np.array(rows)[:,1:]
 _,sr=readcsv(d/'synaptic_activity.csv');s=np.array(sr)[:,1:];_,tr=readcsv(d/'threshold_mV.csv');th=np.array(tr)[:,1:];_,ir=readcsv(d/'external_current_pA.csv');I=np.array(ir)[:,1:];names=headers[1:]
 assert len(t)==15001 and abs(t[-1]-15)<1e-10
 rows2,agg=stage_stats(t,names,v,s,th,I,'current_dynamic_threshold',condition);allrows.extend(rows2)
 results[f'current_dynamic_threshold_{condition}']={'n_cells':len(names),'time_start_s':float(t[0]),'time_end_s':float(t[-1]),'dt_s':.001,'windows':agg,'threshold_semantics':'instantaneous input-conditioned algebraic threshold computed under current Cook matrices; not the official reference Vth.'}

# Second evidence-based candidate: replace both raw connection tables only, retaining current conductance transformations.
CD=Path('output/locomotion08_2/mechanism_comparisons/reference_connection_data')
for condition in ('no_input','PLM_2000pA'):
 d=CD/condition;headers,rows=readcsv(d/'voltage_mV.csv');t=np.array([r[0] for r in rows]);v=np.array(rows)[:,1:]
 _,sr=readcsv(d/'synaptic_activity.csv');s=np.array(sr)[:,1:];_,ir=readcsv(d/'external_current_pA.csv');I=np.array(ir)[:,1:];# Fixed Vstar equals the saved t=0 constructed no-input voltage.
 th=np.tile(v[0],(len(t),1));names=headers[1:]
 rows2,agg=stage_stats(t,names,v,s,th,I,'current_reference_connection_data',condition);allrows.extend(rows2)
 results[f'current_reference_connection_data_{condition}']={'n_cells':len(names),'time_start_s':float(t[0]),'time_end_s':float(t[-1]),'dt_s':.001,'windows':agg,'threshold_semantics':'fixed current Cook no-input V_star held at the identical numeric value used by the parent profile.'}

# Third evidence-based candidate: change only the chemical-current driving voltage operand.
OD=Path('output/locomotion08_2/mechanism_comparisons/chemical_voltage_operand')
for condition in ('no_input','PLM_2000pA'):
 d=OD/condition;headers,rows=readcsv(d/'voltage_mV.csv');t=np.array([r[0] for r in rows]);v=np.array(rows)[:,1:]
 _,sr=readcsv(d/'synaptic_activity.csv');s=np.array(sr)[:,1:];_,ir=readcsv(d/'external_current_pA.csv');I=np.array(ir)[:,1:];pars=list(csv.DictReader(open('output/locomotion08_2/matched_stimulus/current/'+condition+'/threshold_mV.csv')));th=np.tile(np.array([float(p['V_theta_fixed_mV']) for p in pars]),(len(t),1));names=headers[1:]
 assert len(t)==15001 and abs(t[-1]-15)<1e-10 and v.shape==(15001,279)
 rows2,agg=stage_stats(t,names,v,s,th,I,'current_chemical_voltage_operand_presynaptic',condition);allrows.extend(rows2)
 results[f'current_chemical_voltage_operand_{condition}']={'n_cells':len(names),'time_start_s':float(t[0]),'time_end_s':float(t[-1]),'dt_s':.001,'windows':agg,'threshold_semantics':'same fixed current V_star as parent; only chemical-current driving voltage changed from V_post to V_pre.'}

with (OUT/'cell_window_metrics.csv').open('w',newline='') as f:
 fields=list(allrows[0]);w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(allrows)
with (OUT/'stage_summary.json').open('w') as f:json.dump(results,f,indent=2,ensure_ascii=False)
# Mapping by name, retaining both orders and explicit left/right rows.
with (OUT/'neuron_mapping.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['reference_index0','reference_cell_id','current_index0','current_cell_id','status','hemisphere'])
 ri={n:i for i,n in enumerate(refnames)};ci={n:i for i,n in enumerate(curnames)}
 for n in refnames:
  hemi='L' if n.endswith('L') else 'R' if n.endswith('R') else 'unpaired/other'
  w.writerow([ri[n],n,ci.get(n,''),n if n in ci else '', 'shared' if n in ci else 'missing_current',hemi])
 for n in curnames:
  if n not in ri:
   hemi='L' if n.endswith('L') else 'R' if n.endswith('R') else 'unpaired/other';w.writerow(['','',ci[n],n,'missing_reference',hemi])
print(json.dumps(results,indent=2,ensure_ascii=False))
