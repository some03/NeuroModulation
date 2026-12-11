"""Add Cook/reference conductance, terminal-window, and current-cause summaries."""
import csv,json
from pathlib import Path
import numpy as np

OUT=Path(__file__).resolve().parent; ROOT=OUT.parents[1]
names=[r['cell_id'] for r in csv.DictReader((ROOT/'output/cook279/neurons_modworm279.csv').open())]
def loadmat(p):
 with p.open(newline='') as f:r=list(csv.reader(f))
 assert [x[0] for x in r[1:]]==names
 return np.asarray([[float(x) for x in row[1:]] for row in r[1:]])
Ar= np.load(ROOT/'output/locomotion08_1/reference/tutorial_1_2/connectomes_and_muscle_map.npz')['conn_syn'].astype(float)
Br= np.load(ROOT/'output/locomotion08_1/reference/tutorial_1_2/connectomes_and_muscle_map.npz')['conn_gap'].astype(float)
Ac=loadmat(ROOT/'output/cook279/chemical_raw_279.csv'); Bc=loadmat(ROOT/'output/cook279/gap_raw_279.csv')
def transform(A,B):
 inc=A.sum(0); c=np.divide(A,inc[None,:],out=np.zeros_like(A),where=inc[None,:]>0).T
 s=(B+B.T)/2;np.fill_diagonal(s,0);d=s.sum(1); den=np.maximum(d[:,None],d[None,:])
 g=np.divide(.5*s,den,out=np.zeros_like(s),where=den>0)
 return c,g
rc,rg=transform(Ar,Br);cc,cg=transform(Ac,Bc)
gs={
 'R0':(.1*Ar.T,.1*Br.T), 'R1':(rc,rg), 'R2':(.1*Ac.T,.1*Bc.T),
 'R3':(cc,cg), 'S3':((.1*Ar.sum()/Ac.sum())*Ac.T,(.1*Br.sum()/Bc.sum())*Bc.T)}
conduct=[]
for p,(G,H) in gs.items():
 for i,name in enumerate(names):
  chem=float(G[i,:].sum()); gchem_smax=chem/6; gap=float(H[i,:].sum()); leak=.01
  conduct.append({'profile_id':p,'cell_id':name,'incoming_chemical_g_sum_nS':chem,
   'incoming_chemical_g_times_smax_nS':gchem_smax,'incoming_gap_g_sum_nS':gap,
   'gap_to_leak_ratio':gap/leak,'g_leak_nS':leak,'C_over_g_leak_gap_and_chem_at_smax_s':.0015/(leak+gap+gchem_smax),
   'smax':1/6,'gap_degree_definition':'row sum of profile conductance matrix; R2 is directional raw table',
   'time_indicator_scope':'local diagonal voltage coefficient; valid for V_post chemical operand'})
with (OUT/'conductance_by_cell.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(conduct[0]));w.writeheader();w.writerows(conduct)

# Add 40-50, 50-60 and 40-60s cell and gate windows for the R0 extension.
path=OUT/'cell_window_metrics.csv'; old=list(csv.DictReader(path.open()))
z=np.load(OUT/'persistence_60s/R0/PLM_2000pA/neural_timeseries.npz'); V=z['voltage_mV'];S=z['synaptic_gate'];Th=z['threshold_mV'];
base=[]
for a,b in ((40,50),(50,60),(40,60)):
 lo,hi=a*1000,b*1000+1; vv=V[lo:hi]; ss=S[lo:hi]; tt=Th[lo:hi]; slopes=np.polyfit(np.arange(lo,hi)/1000,vv,1)[0]
 for i,name in enumerate(names):
  row={'profile_id':'R0','condition':'PLM_2000pA','cell_id':name,'window_s':f'{a}-{b}'}
  for key,x in [('V_mV',vv[:,i]),('V_minus_Vth_mV',vv[:,i]-tt[:,i])]:
   row[key+'_mean']=float(x.mean());row[key+'_p2p']=float(np.ptp(x));row[key+'_std']=float(x.std())
  row['V_slope_mV_s']=float(slopes[i]);row['stim_minus_noinput_mean_mV']='';row['stim_minus_noinput_p2p_mV']=''
  base.append(row)
with path.open('w',newline='') as f:
 fields=list(old[0]);w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(old+base)

gp=OUT/'gate_response_metrics.csv'; oldg=list(csv.DictReader(gp.open()));diag=np.load(OUT/'persistence_60s/R0/PLM_2000pA/rhs_diagnostics.npz')
sig=diag['sigmoid'];slope=diag['sigmoid_slope'];smax=1/6;more=[]
for a,b in ((40,50),(50,60),(40,60)):
 lo,hi=a*1000,b*1000+1
 for i,name in enumerate(names):
  q=S[lo:hi,i]; sn=q/smax
  more.append({'profile_id':'R0','condition':'PLM_2000pA','cell_id':name,'window_s':f'{a}-{b}',
   'gate_mean':float(q.mean()),'gate_p2p':float(np.ptp(q)),'gate_std':float(q.std()),
   's_over_smax_mean':float(sn.mean()),'s_over_smax_ge_0_99_fraction':float(np.mean(sn>=.99)),
   'sigma_le_0_01_fraction':float(np.mean(sig[lo:hi,i]<=.01)),
   'sigma_ge_0_99_fraction':float(np.mean(sig[lo:hi,i]>=.99)),
   'mean_beta_sigma_1_minus_sigma':float(slope[lo:hi,i].mean()),
   'gate_diagnostic_floor':1e-6,'floor_status':'not_precision_checked_at_60s'})
with gp.open('w',newline='') as f:
 fields=list(oldg[0]);w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(oldg+more)

# Extend all-cell current balance from the 60s diagnostic archive.
cp=OUT/'current_balance_by_cell.csv'; oldc=list(csv.DictReader(cp.open()));curr=np.load(OUT/'persistence_60s/R0/PLM_2000pA/rhs_diagnostics.npz')
component_names=('external_current_inward_pA','leak_current_inward_pA','chemical_excitatory_current_inward_pA',
 'chemical_inhibitory_current_inward_pA','gap_current_inward_pA','total_membrane_inward_pA','rhs_dV_mV_s')
comps={k:curr[k] for k in component_names}; morec=[]
for a,b in ((40,50),(50,60),(40,60)):
 lo,hi=a*1000,b*1000+1
 for i,name in enumerate(names):
  r={'profile_id':'R0','condition':'PLM_2000pA','cell_id':name,'window_s':f'{a}-{b}'}
  means={k:float(x[lo:hi,i].mean()) for k,x in comps.items()}
  absmean={k:float(np.mean(np.abs(x[lo:hi,i]))) for k,x in comps.items() if k!='rhs_dV_mV_s'}
  r.update({k+'_mean':v for k,v in means.items()});r.update({k+'_mean_abs':v for k,v in absmean.items()})
  balance=sum(means[k] for k in ('external_current_inward_pA','leak_current_inward_pA','chemical_excitatory_current_inward_pA','chemical_inhibitory_current_inward_pA','gap_current_inward_pA'))
  r['mean_balance_residual_pA']=means['total_membrane_inward_pA']-balance
  r['C_dVdt_mean_pA']=.0015*means['rhs_dV_mV_s']
  r['C_dVdt_minus_current_residual_pA']=r['C_dVdt_mean_pA']-means['total_membrane_inward_pA']
  denom=sum(absmean[k] for k in ('external_current_inward_pA','leak_current_inward_pA','chemical_excitatory_current_inward_pA','chemical_inhibitory_current_inward_pA','gap_current_inward_pA'))
  r['cancellation_ratio_abs_net_over_abs_components']=abs(means['total_membrane_inward_pA'])/denom if denom else 0.
  morec.append(r)
with cp.open('w',newline='') as f:
 fields=list(oldc[0]);w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(oldc+morec)

# Extend selected 10s spectra for the 60s terminal windows.
sp=OUT/'spectral_metrics.csv'; olds=list(csv.DictReader(sp.open())); spectral_json=json.loads((OUT/'spectral_metrics.json').read_text())
newfreq=[]
for a,b in ((40,50),(50,60)):
 lo,hi=a*1000,b*1000+1; tt=np.arange(lo,hi)*.001
 for cell in ('PLMR','LUAR','PVR','AVBL','VB01','DB01'):
  i=names.index(cell);x=V[lo:hi,i];res=x-np.polyval(np.polyfit(tt,x,1),tt);f=np.fft.rfftfreq(len(x),.001);powr=np.abs(np.fft.rfft(np.hanning(len(x))*res))**2;k=np.argmax(powr[1:])+1
  valid=bool(np.ptp(x)>.002 and np.sqrt(np.mean(res**2))>.001)
  r={'profile_id':'R0','condition':'PLM_2000pA','cell_id':cell,'window_s':f'{a}-{b}',
   'method':'linear detrend + Hann FFT','frequency_resolution_hz':float(f[1]),'dominant_frequency_hz':float(f[k]) if valid else '',
   'valid':str(valid).lower(),'p2p_mV':float(np.ptp(x)),'detrended_rms_mV':float(np.sqrt(np.mean(res**2)))}
  newfreq.append(r);spectral_json.setdefault('profiles',{}).setdefault('R0',{}).setdefault(f'{a}-{b}s',{})[cell]=r
with sp.open('w',newline='') as f:
 fields=list(olds[0]);w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(olds+newfreq)
(OUT/'spectral_metrics.json').write_text(json.dumps(spectral_json,indent=2)+'\n')

# Estimate downstream current balance and gate response for Cook R2.
bal=list(csv.DictReader((OUT/'current_balance_by_cell.csv').open())); gates=list(csv.DictReader(gp.open()))
downstream=('AVBL','PVCL','VB01','DB01','LUAR','PVR'); findings={}
for cell in downstream:
 br=next(x for x in bal if x['profile_id']=='R2' and x['condition']=='PLM_2000pA' and x['cell_id']==cell and x['window_s']=='10-15')
 gr=next(x for x in gates if x['profile_id']=='R2' and x['condition']=='PLM_2000pA' and x['cell_id']==cell and x['window_s']=='10-15')
 findings[cell]={'current_balance_mean_pA':{k:float(br[k+'_mean']) for k in ('external_current_inward_pA','leak_current_inward_pA','chemical_excitatory_current_inward_pA','chemical_inhibitory_current_inward_pA','gap_current_inward_pA','total_membrane_inward_pA')},
  'component_mean_absolute_pA':{k:float(br[k+'_mean_abs']) for k in ('external_current_inward_pA','leak_current_inward_pA','chemical_excitatory_current_inward_pA','chemical_inhibitory_current_inward_pA','gap_current_inward_pA')},
  'cancellation_ratio':float(br['cancellation_ratio_abs_net_over_abs_components']),
  's_over_smax_mean':float(gr['s_over_smax_mean']),'sigma_low_fraction':float(gr['sigma_le_0_01_fraction']),
  'sigma_high_fraction':float(gr['sigma_ge_0_99_fraction']),'saturation_fraction':float(gr['s_over_smax_ge_0_99_fraction'])}
(OUT/'current_balance_interpretation.json').write_text(json.dumps({'window_s':[10,15],'profile':'R2 Cook raw 0.1nS/count; uncalibrated','downstream_cells':findings,
 'interpretation':'These cells show large opposing gap, chemical and leak currents with near-zero net mean while gates remain away from global saturation. The 15s steady response is therefore a balanced fixed operating point under this input in these equations; this does not establish physiological conductances or data error.'},indent=2)+'\n')
print(json.dumps({'conductance_rows':len(conduct),'r0_extended_cell_rows':len(base),'r0_extended_current_rows':len(morec)},indent=2))
