#!/usr/bin/env python3
"""H01 tone-in-noise, using the pinned official CARFAC NumPy implementation."""
from __future__ import annotations
import argparse, hashlib, json, os, sys, time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
CARFAC_SRC = Path(os.environ.get("CARFAC_SRC", "/tmp/h01/carfac/python/src"))
sys.path.insert(0, str(CARFAC_SRC))
from carfac.np import carfac

FS, DUR, AMP, FREQ = 48000, .3, .1, 1000.
N = round(FS * DUR)
TARGET = (round(.100*FS), round(.200*FS))
BASE = (round(.050*FS), round(.100*FS))
SPLITS = {"template": range(10000,10032), "threshold": range(20000,20032), "evaluation": range(30000,30064)}
SNR_DB = (10, 0, -10, -20)

def sha(a): return hashlib.sha256(np.ascontiguousarray(a).view(np.uint8)).hexdigest()
def mask_rng(seed): return np.random.default_rng(seed).standard_normal(N)
def ramped_tone():
    t = np.arange(N)/FS
    env = np.zeros(N)
    a,b=TARGET; r=round(.005*FS)
    env[a:a+r] = .5*(1-np.cos(np.pi*np.arange(r)/r))
    env[a+r:b-r] = 1
    env[b-r:b] = .5*(1+np.cos(np.pi*np.arange(r)/r))
    return AMP*env*np.sin(2*np.pi*FREQ*t)
def noise(seed, snr):
    z=mask_rng(seed); a,b=TARGET
    rms=np.sqrt(np.mean(z[a:b]**2))
    target_rms=np.sqrt(np.mean(ramped_tone()[a:b]**2))
    desired=target_rms/(10**(snr/20))
    return z*(desired/rms)
def make_input(seed, snr, present):
    tone=ramped_tone(); n=noise(seed,snr)
    x=n+(tone if present else 0)
    return x, n, tone

def simulate(x, syn):
    style='two_cap_with_syn' if syn else 'two_cap'
    cfp=carfac.carfac_init(carfac.design_carfac(fs=FS,ihc_style=style))
    nap,cfp,bm,ohc,agc=carfac.run_segment(cfp,x)
    # Keep full time traces as 1 kHz block means; do not relabel NAP as spikes.
    def block_mean(a):
        a=a[:,:,0]
        return a[:(len(a)//48)*48].reshape(-1,48,a.shape[1]).mean(axis=1).astype(np.float32)
    agc_final=np.stack([np.asarray(s.agc_memory) for s in cfp.ears[0].agc_state]).astype(np.float32)
    return block_mean(bm),block_mean(nap),block_mean(ohc),block_mean(agc),agc_final,cfp.pole_freqs.copy()

def feat(nap_1khz):
    # 1 ms bins; target-minus-pre-target mean NAP by channel.
    a,b=TARGET[0]//48,TARGET[1]//48
    c,d=BASE[0]//48,BASE[1]//48
    return nap_1khz[a:b].mean(axis=0)-nap_1khz[c:d].mean(axis=0)

def auc(y,s):
    y=np.asarray(y,bool); s=np.asarray(s,float)
    pos=s[y]; neg=s[~y]
    return float((sum(np.sum(p>neg)+.5*np.sum(p==neg) for p in pos))/(len(pos)*len(neg)))
def eval_rows(rows, template, threshold):
    out=[]
    for r in rows:
        score=float(r['feature']@template)
        out.append({k:r[k] for k in ('split','snr_db','pair','present','seed','input_sha256','condition_id','condition_path','module_id','module_path') } | {'score':score,'threshold':threshold,'predicted_present':score>=threshold,'correct':(score>=threshold)==r['present']})
    return out

def run(out, pilot=False):
    out.mkdir(parents=True,exist_ok=True); tone=ramped_tone()
    # Independent seed partitions; same background realization within each pair.
    pairs={k:list(v) for k,v in SPLITS.items()}
    if pilot: pairs={k:list(v)[:2] for k,v in pairs.items()}
    snr_noise=sorted(set(SNR_DB))
    summaries=[]; score_rows=[]; trace_examples=[]; hashrows=[]
    t0=time.time()
    for syn in (False,True):
      mode='on' if syn else 'off'
      mode_rows=[]; example_written=False
      for split,seeds in pairs.items():
       for seed in seeds:
        levels=[0] if split in ('template','threshold') else list(SNR_DB)
        for snr in levels:
         for present in (False,True):
          x,n,_=make_input(seed,snr,present)
          bm,nap,ohc,agc,agc_final,cfs=simulate(x,syn)
          f=feat(nap)
          condition_id=('H_tone_in_noise/conditions/carfac_synapse_on' if syn else 'H_tone_in_noise/conditions/carfac_synapse_off')
          condition_path=('../../../condition/human/H_tone_in_noise/conditions/carfac_synapse_on.json' if syn else '../../../condition/human/H_tone_in_noise/conditions/carfac_synapse_off.json')
          row={'split':split,'snr_db':int(snr),'pair':int(seed),'present':present,'seed':int(seed),'input_sha256':sha(x),'condition_id':condition_id,'condition_path':condition_path,'module_id':('CARFAC_IHC_AN_Synapse' if syn else ''),'module_path':('../../../module/human/CARFAC_IHC_AN_Synapse/' if syn else ''),'feature':f}
          mode_rows.append(row); hashrows.append({k:row[k] for k in ('split','snr_db','pair','present','seed','input_sha256','condition_id','condition_path','module_id','module_path')}|{'module_state':mode})
          if not example_written and split=='evaluation' and snr==0:
           trace_examples.append({'module_state':mode,'seed':seed,'snr_db':snr,'tone_present':present,'input':x.astype(np.float32),'noise':n.astype(np.float32),'tone':tone.astype(np.float32),'bm_1khz':bm,'nap_1khz':nap,'ohc_1khz':ohc,'agc_feedback_1khz':agc,'agc_final':agc_final,'channel_cf_hz':cfs.astype(np.float32)})
           example_written=True
          if not len(mode_rows)%20: print(f'{mode} {split} {len(mode_rows)} trials elapsed={time.time()-t0:.1f}s',flush=True)
      # Observer is fit only on 0 dB template partition, then frozen.
      tr=[r for r in mode_rows if r['split']=='template']
      mean1=np.mean([r['feature'] for r in tr if r['present']],axis=0)
      mean0=np.mean([r['feature'] for r in tr if not r['present']],axis=0)
      direction=mean1-mean0; norm=np.linalg.norm(direction)
      if norm: direction=direction/norm
      ca=[r for r in mode_rows if r['split']=='threshold']
      cs=[(r['feature']@direction,r['present']) for r in ca]
      vals=sorted(set(s for s,y in cs)); candidates=[vals[0]-1e-12]+[(a+b)/2 for a,b in zip(vals,vals[1:])]+[vals[-1]+1e-12]
      # Max BA, tie-break toward the median threshold (fixed deterministic rule).
      best=[]
      for th in candidates:
       hit=np.mean([s>=th for s,y in cs if y]); fa=np.mean([s>=th for s,y in cs if not y]); best.append((.5*(hit+1-fa),th))
      maxba=max(x[0] for x in best); th=sorted(x[1] for x in best if abs(x[0]-maxba)<1e-12)[len([x for x in best if abs(x[0]-maxba)<1e-12])//2]
      # Matched evaluation samples at each SNR; observer and threshold do not change.
      ev=[r for r in mode_rows if r['split']=='evaluation']
      scores=eval_rows(ev,direction,float(th)); score_rows += [s|{'module_state':mode} for s in scores]
      for snr in SNR_DB:
       ss=[s for s in scores if s['snr_db']==snr]
       pos=[s for s in ss if s['present']]; neg=[s for s in ss if not s['present']]
       hit=np.mean([x['predicted_present'] for x in pos]); fa=np.mean([x['predicted_present'] for x in neg])
       summaries.append({'module_state':mode,'snr_db':snr,'n_pairs':len(pos),'hit_rate':float(hit),'miss_rate':float(1-hit),'false_alarm_rate':float(fa),'balanced_accuracy':float(.5*(hit+1-fa)),'roc_auc':auc([x['present'] for x in ss],[x['score'] for x in ss])})
      np.savez_compressed(out/f'observer_{mode}.npz',template_direction=direction.astype(np.float32),threshold=np.array(th),template_present_mean=mean1,template_absent_mean=mean0)
    # deterministic controls for silence/tone-only/noise-only at representative condition, per mode.
    controls=[]
    for syn in (False,True):
      mode='on' if syn else 'off'
      for name,x in [('no_input',np.zeros(N)),('tone_only',tone)]+[(f'noise_only_{snr}dB',noise(9090,snr)) for snr in SNR_DB]:
       bm,nap,ohc,agc,agc_final,cfs=simulate(x,syn)
       controls.append({'module_state':mode,'condition':name,'input_sha256':sha(x),'feature':feat(nap).tolist(),'bm_peak_by_channel':bm.max(axis=0).tolist(),'nap_mean_by_channel':nap.mean(axis=0).tolist(),'ohc_mean_by_channel':ohc.mean(axis=0).tolist(),'agc_final':agc_final.tolist(),'cf_hz':cfs.tolist()})
    np.savez_compressed(out/'representative_responses_1khz.npz',**{f'{i}_{k}':v for i,r in enumerate(trace_examples) for k,v in r.items()})
    np.savez_compressed(out/'observer_scores.npz',**{'scores':np.array([r['score'] for r in score_rows]),'labels':np.array([r['present'] for r in score_rows]),'snr_db':np.array([r['snr_db'] for r in score_rows]),'module_state':np.array([r['module_state'] for r in score_rows])})
    import csv
    def write_csv(path,rows):
      if rows:
       with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    write_csv(out/'trial_scores.csv',score_rows); write_csv(out/'run_inputs.csv',hashrows)
    (out/'condition_controls.json').write_text(json.dumps(controls,indent=2))
    (out/'summary.json').write_text(json.dumps(summaries,indent=2))
    # Manifest carries implementation, runtime, exact partitions and derived data hashes.
    import platform, subprocess
    commit=subprocess.check_output(['git','-C',str(CARFAC_SRC.parents[1]),'rev-parse','HEAD'],text=True).strip()
    manifest={'experiment_id':'H01_tone_in_noise','condition_group_id':'H_tone_in_noise','condition_path':'../../../condition/human/H_tone_in_noise/condition.json','conditions':{'off':{'id':'H_tone_in_noise/conditions/carfac_synapse_off','path':'../../../condition/human/H_tone_in_noise/conditions/carfac_synapse_off.json','module_ids':[]},'on':{'id':'H_tone_in_noise/conditions/carfac_synapse_on','path':'../../../condition/human/H_tone_in_noise/conditions/carfac_synapse_on.json','module_ids':['CARFAC_IHC_AN_Synapse']}},'stimulation_registry':'../../../stimulation/human.json','stimulation_refs':[{'id':'pure_tone_1khz_100ms','path':'../../../stimulation/human/pure_tone_1khz_100ms/condition.json'},{'id':'white_noise_300ms','path':'../../../stimulation/human/white_noise_300ms/condition.json'}],'module_catalog':[{'id':'CARFAC_IHC_AN_Synapse','path':'../../../module/human/CARFAC_IHC_AN_Synapse/'}],'carfac_commit':commit,'python':platform.python_version(),'numpy':np.__version__,'runtime':'CARFAC NumPy discrete recursive update; FS=48000 Hz','input_units':'CARFAC model units, not Pa/dB SPL','n_channels':int(len(cfs)),'channel_cf_hz':cfs.tolist(),'ihc_style_off':'two_cap','ihc_style_on':'two_cap_with_syn (upstream IhcSynParams do_syn=True)','other_parameters':'CARFAC source defaults; no retuning','tone':{'frequency_hz':FREQ,'amplitude_peak':AMP,'interval_s':[.1,.2],'raised_cosine_ramp_s':.005},'noise':'zero-mean Gaussian, finite segment RMS normalized to requested target-window SNR; same background within each pair; mixture not normalized','snr_db':SNR_DB,'state_reset':'new carfac_init per trial','feature':'per channel: 100-200 ms mean NAP minus 50-100 ms mean NAP; NAP quantity only, not firing rate/spikes','observer':'0dB template set means difference, L2 normalized; threshold maximizes balanced accuracy once on independent 0dB threshold partition; ties select median threshold','seed_partitions':{k:list(v)[:2] if pilot else list(v) for k,v in SPLITS.items()},'pilot':pilot,'created_unix_s':time.time(),'elapsed_s':time.time()-t0,'files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir() if p.is_file()}}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    return summaries

if __name__=='__main__':
 p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,default=ROOT/'results/human/H01_tone_in_noise'); p.add_argument('--pilot',action='store_true'); a=p.parse_args(); print(json.dumps(run(a.out,a.pilot),indent=2))
