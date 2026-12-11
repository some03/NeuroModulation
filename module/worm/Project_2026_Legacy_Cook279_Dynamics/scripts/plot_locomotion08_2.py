import json,csv
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
D=Path('output/locomotion08_2/matched_stimulus');OUT=Path('output/locomotion08_2')
def model_data(model,cond):
 p=D/model/cond
 if model=='reference':return np.load(p/'time_s.npy'),json.loads((p/'cell_order.json').read_text()),np.load(p/'voltage_mV.npy'),np.load(p/'threshold_mV.npy')
 def load(path):
  x=list(csv.reader(open(path)));return np.array([[float(z) for z in row] for row in x[1:]])
 names=next(csv.reader(open(p/'voltage_mV.csv')))[1:];v=load(p/'voltage_mV.csv');t=v[:,0];v=v[:,1:];pars=list(csv.DictReader(open(p/'threshold_mV.csv')));th=np.tile([float(q['V_theta_fixed_mV']) for q in pars],(len(t),1))
 return t,names,v,th
# Voltage change relative to each model's own start; same heatmap range across models within the stimulus panel.
fig,axs=plt.subplots(2,2,figsize=(14,8),constrained_layout=True)
for col,cond in enumerate(('no_input','PLM_2000pA')):
 data=[model_data(m,cond) for m in ('reference','current')]
 lim=float(np.quantile(np.concatenate([np.abs(x[2]-x[2][0]) for x in data]).ravel(),.995));lim=max(lim,0.01)
 for row,(model,(t,names,v,th)) in enumerate(zip(('reference','current'),data)):
  delta=v-v[0]
  im=axs[row,col].imshow(delta.T,origin='lower',aspect='auto',extent=[t[0],t[-1],0,len(names)],cmap='RdBu_r',vmin=-lim,vmax=lim,interpolation='nearest')
  axs[row,col].set(title=f'{model}: ΔV from own initial state ({cond}; shared scale ±{lim:.3g} mV)',xlabel='Time (s)',ylabel='Cell index; map in neuron_mapping.csv')
  if row==0:fig.colorbar(im,ax=axs[row,col],label='ΔV (mV)')
fig.suptitle('Neural-only matched PLM stimulus; internal integration unchanged, output every 1 ms')
fig.savefig(OUT/'matched_stimulus_voltage_heatmaps.png',dpi=170);plt.close(fig)
# V-Vth is presented in model-specific panels because threshold meanings differ.
fig,axs=plt.subplots(2,2,figsize=(14,8),constrained_layout=True)
for col,cond in enumerate(('no_input','PLM_2000pA')):
 for row,model in enumerate(('reference','current')):
  t,n,v,th=model_data(model,cond);d=v-th;lim=float(np.quantile(np.abs(d).ravel(),.995));lim=max(lim,.01)
  im=axs[row,col].imshow(d.T,origin='lower',aspect='auto',extent=[t[0],t[-1],0,len(n)],cmap='RdBu_r',vmin=-lim,vmax=lim,interpolation='nearest')
  axs[row,col].set(title=f'{model}: V−Vth within this model ({cond}; own scale ±{lim:.3g} mV)',xlabel='Time (s)',ylabel='Cell index')
  fig.colorbar(im,ax=axs[row,col],label='V−Vth (mV; model-specific)')
fig.suptitle('Threshold-relative state; color limits are model specific, not a cross-model calibration')
fig.savefig(OUT/'matched_stimulus_threshold_relative_heatmaps.png',dpi=170);plt.close(fig)
# Representative input, interneuron and motor-neuron voltage traces on shared raw voltage scales.
fig,axs=plt.subplots(4,1,figsize=(12,11),sharex=True,constrained_layout=True)
for ax,cell in zip(axs,('PLMR','AVBL','VB01','DB01')):
 for model,color in [('reference','#1f77b4'),('current','#d62728')]:
  t,n,v,th=model_data(model,'PLM_2000pA');ax.plot(t,v[:,n.index(cell)],label=model,color=color,lw=1)
 ax.set_ylabel(f'{cell}\nV (mV)');ax.grid(alpha=.2)
axs[0].legend();axs[-1].set_xlabel('Time (s)');fig.suptitle('Selected raw voltage traces: identical input current, native initialization and model-specific thresholds')
fig.savefig(OUT/'matched_stimulus_selected_traces.png',dpi=170);plt.close(fig)
# Cells over the pre-registered numerical range. This is variability, not a claim of oscillation.
s=json.load(open(D/'stage_summary.json'));groups=[('reference_PLM_2000pA','Reference'),('current_PLM_2000pA','Current fixed V*'),('current_dynamic_threshold_PLM_2000pA','Current input-conditioned threshold'),('current_reference_connection_data_PLM_2000pA','Reference connection data / current conversion'),('current_chemical_voltage_operand_PLM_2000pA','Presynaptic chemical voltage operand')];wins=['0_5s','5_10s','10_15s'];x=np.arange(3);width=.145
fig,ax=plt.subplots(figsize=(10,5),constrained_layout=True)
for k,(key,label) in enumerate(groups):
 vals=[s[key]['windows'][w]['V']['cells_p2p_gt_0_002'] for w in wins];ax.bar(x+(k-2)*width,vals,width,label=label)
ax.set_xticks(x,wins);ax.set_ylabel('Cells with V p2p > 0.002 mV');ax.set_ylim(0,290);ax.legend();ax.grid(axis='y',alpha=.25);ax.set_title('Windowed voltage variability (threshold is solver abs tol ×2; not an oscillation test)')
fig.savefig(OUT/'threshold_group_comparison.png',dpi=170);plt.close(fig)
