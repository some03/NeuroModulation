"""Compare saved official modWorm tutorial and current 08A baseline without rerunning either model."""
import csv, json, math
from pathlib import Path
import numpy as np

ROOT=Path('output/locomotion08_1')
REF=ROOT/'reference/tutorial_1_2'
OFF=ROOT/'reproduction/drive5_feedback_off'
ON=ROOT/'reproduction/drive5_feedback_on'
OUT=ROOT/'08_1D'
OUT.mkdir(parents=True,exist_ok=True)


def readcsv(path):
    with path.open(newline='') as f:
        rows=list(csv.reader(f))
    return rows[0],[list(map(float,r)) for r in rows[1:]]

def spec(t,x,lo,hi,fmin=.1,fmax=5):
    mask=(t>=lo-1e-10)&(t<=hi+1e-10); tt=t[mask]; xx=x[mask]
    if len(tt)<5:return {'frequency_hz':None,'amplitude_peak':0.,'peak_to_peak':float(np.ptp(xx)) if len(xx) else 0.}
    dt=float(np.median(np.diff(tt))); y=xx-xx.mean(); w=np.hanning(len(y)); z=np.fft.rfft(y*w); f=np.fft.rfftfreq(len(y),dt); ids=np.where((f>=fmin)&(f<=fmax))[0]
    if not len(ids):return {'frequency_hz':None,'amplitude_peak':0.,'peak_to_peak':float(np.ptp(xx))}
    k=ids[np.argmax(np.abs(z[ids]))]; amp=2*abs(z[k])/max(w.sum(),1e-30)
    return {'frequency_hz':float(f[k]),'amplitude_peak':float(amp),'peak_to_peak':float(np.ptp(xx))}

def trace_metrics(t,A,lo,hi):
    q=A[(t>=lo-1e-10)&(t<=hi+1e-10)]
    return {'mean':float(q.mean()),'std':float(q.std()),'p2p':float(q.max(axis=0).max()-q.min(axis=0).min()),'max_channel_p2p':float((q.max(axis=0)-q.min(axis=0)).max()),'max_abs':float(np.max(np.abs(q)))}

def body_metrics(label,t,phi,x,y,h,K):
    weights=h/h.sum(); comx=x@weights;comy=y@weights
    vcomx=np.gradient(comx,t);vcomy=np.gradient(comy,t)
    # Signed axial speed follows the segment-01 to segment-24 centerline direction.
    ax=x[:,-1]-x[:,0];ay=y[:,-1]-y[:,0];norm=np.hypot(ax,ay); valid=norm>.2*h.sum()
    vax=np.where(valid,(vcomx*ax+vcomy*ay)/norm,np.nan)
    wins={}
    for lo,hi in ((0.,5.),(5.,10.),(10.,float(t[-1]))) if t[-1]<15 else ((0.,5.),(5.,10.),(10.,15.),(15.,float(t[-1]))):
        if hi>t[-1]+1e-8:continue
        m=(t>=lo)&(t<=hi);dt=np.diff(t[m]); path=float(np.hypot(np.diff(comx[m]),np.diff(comy[m])).sum());net=float(np.hypot(comx[m][-1]-comx[m][0],comy[m][-1]-comy[m][0]))
        wins[f'{lo:g}-{hi:g}s']={'com_path_native':path,'com_net_native':net,'axial_speed_mean_native_s':float(np.nanmean(vax[m])),'axial_speed_median_native_s':float(np.nanmedian(vax[m])),'axis_valid_fraction':float(valid[m].mean())}
    kreg={'head_mean':K[:,0:3].mean(axis=1),'mid_mean':K[:,10:13].mean(axis=1),'tail_mean':K[:,20:23].mean(axis=1)}
    curv={}
    for name,z in kreg.items():
        usewindows=[(0.,t[-1]),(max(0.,t[-1]-5),t[-1])]
        curv[name]={f'{lo:g}-{hi:g}s':spec(t,z,lo,hi) for lo,hi in usewindows if hi-lo>=1}
    # A traveling bend is inferred from phase change along the 23 actual K channels at dominant body K frequency.
    phase={}
    for lo,hi in ((0.,min(15.,t[-1])),(max(0.,t[-1]-5),t[-1])):
        if hi-lo<2:continue
        reg=spec(t,kreg['mid_mean'],lo,hi)
        f=reg['frequency_hz']
        if f is None:continue
        m=(t>=lo)&(t<=hi); tt=t[m]; aa=[]
        for j in range(K.shape[1]):
            q=K[m,j]-K[m,j].mean(); c=np.sum(q*np.exp(-2j*np.pi*f*(tt-lo)));aa.append(c)
        phases=np.unwrap(np.angle(aa)); slope=np.polyfit(np.arange(len(phases)),phases,1)[0]
        phase[f'{lo:g}-{hi:g}s']={'frequency_hz':f,'phase_change_head_to_tail_rad':float(phases[-1]-phases[0]),'phase_slope_rad_per_bend':float(slope),'phase_progression_direction':'head_to_tail' if slope<0 else 'tail_to_head' if slope>0 else 'none','mean_phase_fit_r2':float(np.corrcoef(np.arange(len(phases)),phases)[0,1]**2)}
    return {'com':np.c_[comx,comy],'vax':vax,'comx':comx,'comy':comy,'windows':wins,'curvature':curv,'phase':phase,'mean_K_max_p2p':float(np.max(np.ptp(K,axis=0))),'K_peak_abs':float(np.max(np.abs(K)))}

# Reference arrays saved by official modWorm tutorial 1.2.
rt=np.load(REF/'time_s.npy'); rv=np.load(REF/'neural_v_solution.npy'); rvth=np.load(REF/'neural_v_threshold.npy'); rforce=np.load(REF/'muscle_force_native.npy'); ract=np.load(REF/'muscle_activity.npy'); rcal=np.load(REF/'muscle_calcium.npy'); rin=np.load(REF/'muscle_input.npy')
rphi=np.load(REF/'body_raw_phi_solution.npy'); rx=np.load(REF/'body_raw_x_solution.npy'); ry=np.load(REF/'body_raw_y_solution.npy')
h=np.array([1.]*20+[.1]*4); rK=np.diff(rphi,axis=1)/((h[:-1]+h[1:])/2)[None,:]
rbody=body_metrics('reference',rt,rphi,rx,ry,h,rK)
# current reproduction CSVs

def load_current(d):
    _,vrows=readcsv(d/'voltage_mV.csv'); _,srows=readcsv(d/'synaptic_activity.csv');_,frows=readcsv(d/'muscle_force_native.csv');_,state=readcsv(d/'body_state.csv');_,kr=readcsv(d/'body_curvature.csv')
    v=np.asarray(vrows)[:,1:]; ss=np.asarray(srows)[:,1:]; force=np.asarray(frows)[:,1:]; state=np.asarray(state); t=state[:,0];phi=state[:,3:27];x=state[:,1,None];y=state[:,2,None]
    # Rebuild current segment centers from the actual saved state and uniform h=1.
    xx=np.zeros((len(t),24)); yy=np.zeros_like(xx); xx[:,0]=x[:,0];yy[:,0]=y[:,0]
    for i in range(1,24): xx[:,i]=xx[:,i-1]+.5*(np.cos(phi[:,i-1])+np.cos(phi[:,i])); yy[:,i]=yy[:,i-1]+.5*(np.sin(phi[:,i-1])+np.sin(phi[:,i]))
    K=np.diff(phi,axis=1)
    activity=force/6000.
    return t,v,ss,force,activity,phi,xx,yy,K

cur={}
for name,d in [('feedback_off',OFF),('feedback_on',ON)]:
    t,v,s,f,a,phi,x,y,K=load_current(d);cur[name]={'t':t,'v':v,'s':s,'force':f,'activity':a,'body':body_metrics(name,t,phi,x,y,np.ones(24),K)}

# Resolve cell labels and stage-wise temporal variation from actual rows.
repro_manifest=json.loads((ROOT/'reproduction_summary.json').read_text()); cellnames=readcsv(OFF/'voltage_mV.csv')[0][1:]
plm_ix=[cellnames.index(n) for n in ('PLML','PLMR')]; avb_ix=[cellnames.index(n) for n in ('AVBL','AVBR','PVCL','PVCR')]
refneur={'PLML_voltage':trace_metrics(rt,rv[:,plm_ix],0,15),'PLMLR_voltage_minus_threshold':trace_metrics(rt,(rv-rvth)[:,plm_ix],0,15),'all_voltage':trace_metrics(rt,rv,0,15),'all_normalized_voltage':trace_metrics(rt,rv-rvth,0,15)}
stages={'reference_external_input_2000pA_PLMLR':{'time_s':[0.,15.],'range_pA':2000.,'input_varies_over_time':False},'reference_neural_voltage':trace_metrics(rt,rv,0,15),'reference_V_minus_Vth':trace_metrics(rt,rv-rvth,0,15),'reference_muscle_map_input_96':trace_metrics(rt,rin,0,15),'reference_rectified_calcium_48':trace_metrics(rt,rcal,0,15),'reference_muscle_activity_48':trace_metrics(rt,ract,0,15),'reference_force_48_native':trace_metrics(rt,rforce,0,15)}
for name,z in cur.items():
 stages[f'current_{name}_AVB_PVC_external_5pA']= {'input_range_pA':5.,'driven_cells':['AVBL','AVBR','PVCL','PVCR'],'input_varies_over_time':False}
 stages[f'current_{name}_neural_voltage']=trace_metrics(z['t'],z['v'],0,20)
 stages[f'current_{name}_synaptic_gate']=trace_metrics(z['t'],z['s'],0,20)
 stages[f'current_{name}_muscle_activity_from_force']=trace_metrics(z['t'],z['activity'],0,20)
 stages[f'current_{name}_force']=trace_metrics(z['t'],z['force'],0,20)
report={'comparison_scope':'08-1D descriptive stage and trajectory comparison; stimuli and model mappings differ, so not a matched-condition effect estimate','reference':{'tutorial':'official modWorm 1.2','commit':'10912b4e09c72ba3430573f0b93a48c6e86b5614','stimulus':'PLML/R 2000pA constant, 15s','timescale_s':.01,'actual_saved_end_s':float(rt[-1]),'body_length_native':20.4,'body':{k:v for k,v in rbody.items() if k not in ('com','vax','comx','comy')}},'current_model':{},'timevarying_stage_metrics':stages,'reference_neuron_stage_metrics':refneur,'warnings':['reference uses Varshney/WormAtlas and calcium/activity readout; current uses Cook selected-cell NMJ and activation proxy','PLML/R 2000pA and AVBL/R+PVCL/R 5pA are distinct interventions','reference tutorial exposes no proprioceptive loop; sensory feedback is not driving the tutorial 1.2 output']}
for name,z in cur.items(): report['current_model'][name]={'stimulus':'AVBL/R+PVCL/R 5pA each, 20s','body_length_native':24.,'body':{k:v for k,v in z['body'].items() if k not in ('com','vax','comx','comy')}}
# traces at matched absolute 0,5,10,15 s for same-clock direct visual inspection (not matched stimulus).
with (OUT/'key_traces.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['time_s','reference_head_K','reference_mid_K','reference_tail_K','reference_mean_force','reference_mean_activity','off_AVBL_mV','off_PVCL_mV','off_mean_force','on_AVBL_mV','on_PVCL_mV','on_mean_force'])
 for t0 in np.arange(0,14.9801,.02):
  ir=int(round(t0/.01));io=int(round(t0/.02));
  vals=[t0,float(rK[ir,:3].mean()),float(rK[ir,10:13].mean()),float(rK[ir,20:23].mean()),float(rforce[ir].mean()),float(ract[ir].mean())]
  for nm in ('feedback_off','feedback_on'):
   q=cur[nm]; vals += [float(q['v'][io,cellnames.index('AVBL')]),float(q['v'][io,cellnames.index('PVCL')]),float(q['force'][io].mean())]
  w.writerow(vals)
# Output per-stage and channel summaries for auditability.
(OUT/'stage_comparison.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'reference_windows':report['reference']['body']['windows'],'reference_curvature':report['reference']['body']['curvature'],'reference_phase':report['reference']['body']['phase'],'current':report['current_model']},ensure_ascii=False,indent=2))
