import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
OUT=Path('output/locomotion08_2'); REF=OUT/'persistence/reference/PLM_2000pA'; CUR=OUT/'persistence/current_dynamic_threshold/PLM_2000pA'
cells=['PLMR','LUAR','PVR','AVBL','VB01','DB01']
names=json.load(open(REF/'cell_order.json'));indices=[names.index(c) for c in cells];t=np.load(REF/'time_s.npy');rv=np.load(REF/'voltage_mV.npy')[:,indices];cvdf=pd.read_csv(CUR/'voltage_mV.csv',usecols=['time_s',*cells]);cv=np.column_stack([cvdf[c].to_numpy() for c in cells]);mask=(t>=40)&(t<=60)
fig,axs=plt.subplots(3,2,figsize=(12,9),sharex=True,constrained_layout=True)
for ax,c in zip(axs.flat,cells):
 for frame,label,color in [(rv,'Reference','#1f77b4'),(cv,'Current threshold candidate','#d62728')]:
  x=frame[:,cells.index(c)];q=x[mask]; centered=q-np.mean(q);ax.plot(t[mask],centered,label=label,color=color,lw=.9)
 ax.set_title(c);ax.set_ylabel('V − mean (mV)');ax.grid(alpha=.2)
axs[0,0].legend(fontsize=8);axs[-1,0].set_xlabel('Time (s)');axs[-1,1].set_xlabel('Time (s)')
fig.suptitle('Terminal 20 s response to constant PLML/R 2000 pA; centered separately per model/cell')
fig.savefig(OUT/'persistence_terminal_neural_traces.png',dpi=170);plt.close(fig)
# Reference frequencies in consecutive 10s windows, detrended and Hann-windowed.
ret=json.load(open(REF/'cell_order.json'));V=np.load(REF/'voltage_mV.npy');times=np.load(REF/'time_s.npy');freq_report={}
for c in ['PLML','PLMR','LUAR','PVR','AVBL','VB01','DB01']:
 i=ret.index(c);items=[]
 for lo,hi in [(10,20),(20,30),(30,40),(40,50),(50,60)]:
  m=(times>=lo)&(times<=hi);tt=times[m];x=V[m,i];x=x-np.polyval(np.polyfit(tt,x,1),tt);w=np.hanning(len(x));z=np.fft.rfft(x*w);f=np.fft.rfftfreq(len(x),.001);sel=(f>=.1)&(f<=10);ids=np.flatnonzero(sel);k=ids[np.argmax(abs(z[sel]))]
  items.append({'window_s':[lo,hi],'peak_hz':float(f[k]),'resolution_hz':.1,'peak_amp_mV':float(2*abs(z[k])/w.sum()),'p2p_mV':float(np.ptp(V[m,i]))})
 freq_report[c]=items
json.dump({'method':'per 10s window linear detrend + Hann periodogram; 0.1Hz bins; dominant component only. Sustained spectral peak under tonic PLM input is an input-conditioned network response, not proof of autonomous CPG.','cells':freq_report},open(OUT/'persistence/reference_frequency_windows.json','w'),indent=2)
