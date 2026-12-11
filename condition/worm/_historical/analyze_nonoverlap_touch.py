"""Verify non-overlap and compare current-axis response in the A/B/C follow-up."""
from __future__ import annotations
import argparse,csv,json
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
RUNS={"A":"results/W-B07B08/input_nonoverlap_20261203/A_forward_only_seed8202027",
      "B":"results/W-B07B08/input_nonoverlap_20261203/B_plus_shifted_anterior_seed8202027",
      "C":"results/W-B07B08/input_nonoverlap_20261203/C_plus_alm_waveform_seed8202027"}

def axis_speed(z):
 t=z['time_s']; xy=np.stack((z['x_body_native'],z['y_body_native']),axis=-1); ax=xy[:,0]-xy[:,-1]; ax/=np.linalg.norm(ax,axis=1)[:,None]; mid=ax[:-1]+ax[1:]; mid/=np.linalg.norm(mid,axis=1)[:,None]; vel=np.diff(z['center_of_mass_native'],axis=0)/np.diff(t)[:,None]; return t[1:],np.sum(vel*mid,axis=1)/20.4

def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--out',type=Path,default=ROOT/'results/W-B07B08/input_nonoverlap_20261203'); args=ap.parse_args()
 led={a['name']:int(a['index']) for a in json.loads((ROOT/'fundamental/worm/vendor/modWorm/neurons.json').read_text())['neurons']}
 manifests={k:json.loads((ROOT/v/'run_manifest.json').read_text()) for k,v in RUNS.items()}
 data={k:np.load(ROOT/v/'timeseries.npz') for k,v in RUNS.items()}
 inputs={k:d['input_current_pA'] for k,d in data.items()}
 base=inputs['A']; dt=manifests['A']['dt_s']; nonzero=np.flatnonzero(np.any(base!=0,axis=1)); base_last=nonzero[-1]*dt
 rows=[]
 for k in ('B','C'):
  extra=inputs[k]-base
  ix=np.flatnonzero(np.any(extra!=0,axis=1))
  material_ix=np.flatnonzero(np.any(np.abs(extra)>1e-9,axis=1))
  extra_start,extra_last=ix[0]*dt,ix[-1]*dt
  extra_material_last=material_ix[-1]*dt
  overlap=int(np.count_nonzero(np.any(base!=0,axis=1)&np.any(extra!=0,axis=1)))
  material_overlap=int(np.count_nonzero(np.any(np.abs(base)>1e-9,axis=1)&np.any(np.abs(extra)>1e-9,axis=1)))
  cells=np.flatnonzero(np.max(np.abs(extra),axis=0)>0)
  targets=[next(n for n,i in led.items() if i==j) for j in cells]
  rows.append({'metric':'input_timing','condition':k,'start_s':extra_start,'last_nonzero_s':extra_last,'base_last_nonzero_s':base_last,'overlap_samples':overlap,'gap_after_base_s':extra_start-base_last-dt,'targets':'|'.join(targets),'max_abs_pA_by_cell':json.dumps({n:float(np.max(np.abs(extra[:,i]))) for n,i in zip(targets,cells)},ensure_ascii=False),'unit':'pA/cell','note':f"material abs(input)>1e-9 pA through {extra_material_last:.2f}s; exact residual tails retained; material_overlap_samples={material_overlap}; {manifests[k]['protocol_window'].get('assumption','original anterior preset waveform')}"})
  rows.append({'metric':'initial_state_hash','condition':k,'start_s':'','last_nonzero_s':'','base_last_nonzero_s':'','overlap_samples':'','gap_after_base_s':'','targets':'','max_abs_pA_by_cell':'','unit':'','note':f"same_as_A={manifests[k]['initial_state_sha256']==manifests['A']['initial_state_sha256']} hash={manifests[k]['initial_state_sha256']}"})
  for name in targets:
   i=led[name]
   target_active=np.abs(extra[:,i])>1e-9
   rms=float(np.sqrt(np.mean((data[k]['threshold_mV'][target_active,i]-data['A']['threshold_mV'][target_active,i])**2)))
   target_last=float(np.flatnonzero(target_active)[-1]*dt)
   rows.append({'metric':'input_conditioned_threshold_rms_delta_vs_A','condition':k,'start_s':extra_start,'last_nonzero_s':target_last,'base_last_nonzero_s':base_last,'overlap_samples':overlap,'gap_after_base_s':extra_start-base_last-dt,'targets':name,'max_abs_pA_by_cell':'','unit':'mV RMS','note':f'RMS threshold change over target abs(input)>1e-9 pA window; {rms:.9g}'})
 speed={k:axis_speed(z) for k,z in data.items()}
 for lo,hi in [(5.0,8.0),(8.0,12.0),(12.0,17.39),(17.39,19.54),(19.54,22.0)]:
  for k,(t,s) in speed.items():
   m=(t>=lo)&(t<hi); rows.append({'metric':'current_body_axis_velocity','condition':k,'start_s':lo,'last_nonzero_s':hi,'base_last_nonzero_s':'','overlap_samples':'','gap_after_base_s':'','targets':'','max_abs_pA_by_cell':'','unit':'body lengths/s','note':f"mean={s[m].mean():.6f}; min={s[m].min():.6f}; max={s[m].max():.6f}; backward_fraction={(s[m]<0).mean():.4f}"})
 for lo in np.arange(5.,22.,1.):
  hi=min(lo+1,22.)
  for k,(t,s) in speed.items():
   m=(t>=lo)&(t<hi); rows.append({'metric':'one_second_current_axis_velocity','condition':k,'start_s':lo,'last_nonzero_s':hi,'base_last_nonzero_s':'','overlap_samples':'','gap_after_base_s':'','targets':'','max_abs_pA_by_cell':'','unit':'body lengths/s','note':f"mean={s[m].mean():.6f}; min={s[m].min():.6f}; backward_fraction={(s[m]<0).mean():.4f}"})
 for lo,hi in [(19.54,20.0)]:
  for k,(t,s) in speed.items():
   m=(t>=lo)&(t<hi); rows.append({'metric':'post_exact_zero_current_axis_velocity','condition':k,'start_s':lo,'last_nonzero_s':hi,'base_last_nonzero_s':'','overlap_samples':'','gap_after_base_s':'','targets':'','max_abs_pA_by_cell':'','unit':'body lengths/s','note':f"mean={s[m].mean():.6f}; min={s[m].min():.6f}; backward_fraction={(s[m]<0).mean():.4f}; added waveform exactly zero"})
 out=args.out/'paired_analysis.csv'; out.parent.mkdir(parents=True,exist_ok=True)
 with out.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 waveform_path=args.out/'effective_waveforms.csv'
 with waveform_path.open('w',newline='') as f:
  fields=['time_s']+[f'{cond}_{cell}_pA' for cond in ('A','B','C') for cell in ('ALML','ALMR','AVM')]
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader()
  for j,sec in enumerate(data['A']['time_s']):
   row={'time_s':float(sec)}
   for cond in ('A','B','C'):
    delta=inputs[cond][j]-base[j]
    for cell in ('ALML','ALMR','AVM'): row[f'{cond}_{cell}_pA']=float(delta[led[cell]])
   w.writerow(row)
 summary={'runs':RUNS,'duration_s':22,'seed':8202027,'start_input_last_exact_nonzero_s':float(base_last),'start_input_last_material_sample_abs_gt_1e-9_pA_s':float(np.flatnonzero(np.any(np.abs(base)>1e-9,axis=1))[-1]*dt),'stimulus_start_s':8.0,'base_extra_input_overlap_samples':{k:int(np.count_nonzero(np.any(base!=0,axis=1)&np.any(inputs[k]-base!=0,axis=1))) for k in ('B','C')},'initial_state_sha256':{k:manifests[k]['initial_state_sha256'] for k in manifests},'initial_state_hashes_match':len({m['initial_state_sha256'] for m in manifests.values()})==1,'threshold_is_recomputed_from_external_input':True,'threshold_evidence':'vendor PPC path adds zero-order-held external plus injected sensory current before compute_Vth; these A/B/C runs add their waveforms in the input matrix before recomputation','current_axis_velocity_definition':'unit vector from saved tail endpoint to saved head endpoint at adjacent samples; project displacement of arithmetic mean of 192 resampled body points (not mass-weighted COM), divide by body length 20.4; saved x/y are upstream time-smoothed'}
 (args.out/'comparison_manifest.json').write_text(json.dumps(summary,indent=2)+'\n')
 print(json.dumps(summary,indent=2))
if __name__=='__main__': main()
