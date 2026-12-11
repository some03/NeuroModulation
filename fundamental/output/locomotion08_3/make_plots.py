"""Generate separate 08-3 plots for voltage, threshold, gate, currents and coupling."""
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
OUT=Path(__file__).resolve().parent
names=[r['cell_id'] for r in csv.DictReader((OUT.parent/'cook279/neurons_modworm279.csv').open())]
profiles=('R0','R1','R2','R3','S3'); cells=('PLMR','LUAR','PVR','AVBL','VB01','DB01')
loaded={}
for p in profiles:
 for c in ('no_input','PLM_2000pA'):
  z=np.load(OUT/p/c/'neural_timeseries.npz');loaded[p,c]=z
figdir=OUT/'figures';figdir.mkdir(exist_ok=True)

# V - profile-specific Vth, separate from raw voltage and input-minus-control figures.
fig,axs=plt.subplots(3,2,figsize=(12,9),sharex=True)
for ax,cell in zip(axs.ravel(),cells):
 i=names.index(cell)
 for p in profiles:
  z=loaded[p,'PLM_2000pA'];x=z['time_s'];y=z['voltage_mV'][:,i]-z['threshold_mV'][:,i]
  ax.plot(x,y,label=p,lw=.8)
 ax.set_title(cell);ax.set_ylabel('V − Vth (mV)');ax.legend(ncol=5,fontsize=7)
for ax in axs[-1,:]:ax.set_xlabel('time (s)')
fig.tight_layout();fig.savefig(figdir/'threshold_relative_profiles.png',dpi=150);plt.close(fig)

# Gate activity and sigmoid response are plotted separately from voltage.
fig,axs=plt.subplots(3,2,figsize=(12,9),sharex=True)
for ax,cell in zip(axs.ravel(),cells):
 i=names.index(cell)
 for p in profiles:
  z=loaded[p,'PLM_2000pA'];V=z['voltage_mV'][:,i];s=z['synaptic_gate'][:,i];th=z['threshold_mV'][:,i]
  sig=1/(1+np.exp(np.clip(-.125*(V-th),-700,700)))
  ax.plot(z['time_s'],s/(1/6),label=f'{p}: s/smax',lw=.8)
  # Show response saturation for R0 and Cook R2 only to retain legibility.
  if p in ('R0','R2'):ax.plot(z['time_s'],sig,label=f'{p}: sigma',lw=.65,ls='--')
 ax.set_title(cell);ax.set_ylabel('gate activity / smax, sigma');ax.set_ylim(-.05,1.05);ax.legend(ncol=3,fontsize=6)
for ax in axs[-1,:]:ax.set_xlabel('time (s)')
fig.tight_layout();fig.savefig(figdir/'gate_response_profiles.png',dpi=150);plt.close(fig)

# C*dV/dt and component current balance over the terminal 10-15s window.
fig,axs=plt.subplots(2,2,figsize=(13,8),sharex=True)
for ax,cell in zip(axs.ravel(),('PLMR','AVBL','VB01','DB01')):
 i=names.index(cell)
 for p in ('R0','R2','S3'):
  q=np.load(OUT/p/'PLM_2000pA/rhs_diagnostics.npz'); t=loaded[p,'PLM_2000pA']['time_s']; sl=slice(10000,15001)
  ax.plot(t[sl],q['external_current_inward_pA'][sl,i],label=f'{p} ext')
  ax.plot(t[sl],q['chemical_excitatory_current_inward_pA'][sl,i],label=f'{p} chemE',lw=.8)
  ax.plot(t[sl],q['chemical_inhibitory_current_inward_pA'][sl,i],label=f'{p} chemI',lw=.8)
  ax.plot(t[sl],q['gap_current_inward_pA'][sl,i],label=f'{p} gap',lw=.8)
  ax.plot(t[sl],q['leak_current_inward_pA'][sl,i],label=f'{p} leak',lw=.8)
  ax.plot(t[sl],q['total_membrane_inward_pA'][sl,i],label=f'{p} total',lw=1.2,ls='--')
 ax.set_title(cell);ax.set_ylabel('inward-positive current (pA)')
axs[0,0].legend(ncol=3,fontsize=6)
for ax in axs[-1,:]:ax.set_xlabel('time (s)')
fig.tight_layout();fig.savefig(figdir/'current_balance_terminal_10_15s.png',dpi=150);plt.close(fig)

# The local time-constant indicator is distinct from a measured biological time constant.
with (OUT/'conductance_by_cell.csv').open() as f: rows=list(csv.DictReader(f))
fig,axs=plt.subplots(1,2,figsize=(11,4))
for ax,key,title in ((axs[0],'incoming_chemical_g_sum_nS','incoming chemical conductance'),(axs[1],'incoming_gap_g_sum_nS','incoming gap conductance')):
 vals=[[float(r[key]) for r in rows if r['profile_id']==p] for p in profiles]
 ax.boxplot(vals,tick_labels=profiles,showfliers=False);ax.set_title(title);ax.set_ylabel('nS')
fig.tight_layout();fig.savefig(figdir/'conductance_distributions.png',dpi=150);plt.close(fig)

# R0 persistence tail shown separately at the 40-60s scale.
z=np.load(OUT/'persistence_60s/R0/PLM_2000pA/neural_timeseries.npz');fig,axs=plt.subplots(3,2,figsize=(12,8),sharex=True)
for ax,cell in zip(axs.ravel(),cells):
 i=names.index(cell);ax.plot(z['time_s'][40000:60001],z['voltage_mV'][40000:60001,i],lw=.8);ax.set_title(cell);ax.set_ylabel('V (mV)')
for ax in axs[-1,:]:ax.set_xlabel('time (s)')
fig.tight_layout();fig.savefig(figdir/'R0_terminal_40_60s.png',dpi=150);plt.close(fig)
print(f'plots written to {figdir}')
