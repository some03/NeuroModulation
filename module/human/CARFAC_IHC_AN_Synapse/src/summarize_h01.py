#!/usr/bin/env python3
"""Paired bootstrap and stage-effect summary for H01."""
import csv,json
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[4]; OUT=ROOT/'results/human/H01_tone_in_noise'
rows=list(csv.DictReader((OUT/'trial_scores.csv').open()))
for r in rows:
 r['snr_db']=int(r['snr_db']);r['pair']=int(r['pair']);r['present']=r['present']=='True';r['predicted_present']=r['predicted_present']=='True';r['score']=float(r['score'])
def ba(rs):
 hit=np.mean([r['predicted_present'] for r in rs if r['present']]);fa=np.mean([r['predicted_present'] for r in rs if not r['present']]);return .5*(hit+1-fa)
rng=np.random.default_rng(20261210); summary=json.loads((OUT/'summary.json').read_text()); ci=[]
for state in ('off','on'):
 for snr in (10,0,-10,-20):
  rr=[r for r in rows if r['module_state']==state and r['snr_db']==snr]; groups={p:[r for r in rr if r['pair']==p] for p in sorted(set(r['pair'] for r in rr))};ids=list(groups);boot=np.empty(10000)
  for i in range(len(boot)):
   samp=rng.choice(ids,len(ids),replace=True);boot[i]=ba([x for p in samp for x in groups[p]])
  s=next(x for x in summary if x['module_state']==state and x['snr_db']==snr)
  ci.append({'module_state':state,'snr_db':snr,'n_pairs':len(ids),'hit_rate':s['hit_rate'],'miss_rate':s['miss_rate'],'false_alarm_rate':s['false_alarm_rate'],'balanced_accuracy':s['balanced_accuracy'],'ba_ci95_low':float(np.quantile(boot,.025)),'ba_ci95_high':float(np.quantile(boot,.975)),'roc_auc':s['roc_auc']})
with (OUT/'metrics_with_ci.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(ci[0]));w.writeheader();w.writerows(ci)
deltas=[]
for snr in (10,0,-10,-20):
 by={state:{p:[r for r in rows if r['module_state']==state and r['snr_db']==snr and r['pair']==p] for p in sorted(set(r['pair'] for r in rows if r['module_state']==state and r['snr_db']==snr))} for state in ('off','on')};ids=sorted(set(by['off'])&set(by['on']));bs=[]
 for _ in range(10000):
  samp=rng.choice(ids,len(ids),replace=True);bs.append(ba([x for p in samp for x in by['on'][p]])-ba([x for p in samp for x in by['off'][p]]))
 point=ba([x for p in ids for x in by['on'][p]])-ba([x for p in ids for x in by['off'][p]])
 deltas.append({'snr_db':snr,'n_matched_pairs':len(ids),'ba_delta_on_minus_off':point,'paired_bootstrap_ci95_low':float(np.quantile(bs,.025)),'paired_bootstrap_ci95_high':float(np.quantile(bs,.975))})
with (OUT/'paired_module_effect.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(deltas[0]));w.writeheader();w.writerows(deltas)
hashes=list(csv.DictReader((OUT/'run_inputs.csv').open()));lookup={(r['split'],r['snr_db'],r['pair'],r['present'],r['seed'],r['module_state']):r['input_sha256'] for r in hashes};match=[]
for r in hashes:
 if r['module_state']=='off':
  k=(r['split'],r['snr_db'],r['pair'],r['present'],r['seed'],'on')
  if k in lookup:match.append(r['input_sha256']==lookup[k])
(OUT/'input_pair_audit.json').write_text(json.dumps({'matched_off_on_input_records':len(match),'all_hashes_identical':all(match),'unique_pairwise_input_hash_match_count':sum(match)},indent=2))
z=np.load(OUT/'paired_stage_traces.npz');eff=[]
for snr in (0,-10):
 for present in (0,1):
  for q in ('bm','nap','ohc','agc_feedback','agc_final'):
   a=z[f'on_{snr}_{present}_{q}'].astype(float);b=z[f'off_{snr}_{present}_{q}'].astype(float)
   eff.append({'snr_db':snr,'tone_present':bool(present),'quantity':q,'off_mean':float(np.mean(b)),'on_mean':float(np.mean(a)),'mean_abs_delta':float(np.mean(np.abs(a-b))),'max_abs_delta':float(np.max(np.abs(a-b))),'relative_l2_delta':float(np.linalg.norm(a-b)/(np.linalg.norm(b)+1e-30))})
with (OUT/'paired_stage_effect.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(eff[0]));w.writeheader();w.writerows(eff)
fig,ax=plt.subplots(figsize=(7,4.3))
for state,color,label in [('off','#315b7d','Synapse OFF'),('on','#cc6b36','Synapse ON')]:
 q=sorted([x for x in ci if x['module_state']==state],key=lambda x:x['snr_db']);x=[v['snr_db'] for v in q];y=[v['balanced_accuracy'] for v in q];lo=[v-v0['ba_ci95_low'] for v,v0 in zip(y,q)];hi=[v0['ba_ci95_high']-v for v,v0 in zip(y,q)];ax.errorbar(x,y,yerr=[lo,hi],marker='o',capsize=3,label=label,color=color)
ax.axhline(.5,ls='--',color='gray',lw=1);ax.set(xlabel='Target-window SNR (dB)',ylabel='Balanced accuracy',ylim=(.35,1.04),xticks=[-20,-10,0,10],title='H01 fixed 0 dB observer; held-out noise seeds');ax.grid(alpha=.2);ax.legend();fig.tight_layout();fig.savefig(OUT/'detection_by_snr.png',dpi=160);plt.close(fig)
print(json.dumps({'metrics':ci,'paired_deltas':deltas,'input_hash_audit':json.loads((OUT/'input_pair_audit.json').read_text())},indent=2))
