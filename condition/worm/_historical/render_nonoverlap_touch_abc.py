"""Render W-B07/W-B08 non-overlap A/B/C body comparison."""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
RUNS={"A":ROOT/"results/W-B07B08/input_nonoverlap_20261203/A_forward_only_seed8202027/timeseries.npz",
      "B":ROOT/"results/W-B07B08/input_nonoverlap_20261203/B_plus_shifted_anterior_seed8202027/timeseries.npz",
      "C":ROOT/"results/W-B07B08/input_nonoverlap_20261203/C_plus_alm_waveform_seed8202027/timeseries.npz"}

def main():
 ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--out',type=Path,default=ROOT/'results/W-B07B08/input_nonoverlap_20261203/paired_A_B_C.gif'); ap.add_argument('--fps',type=int,default=10); args=ap.parse_args()
 import matplotlib.pyplot as plt
 from matplotlib.animation import FuncAnimation,PillowWriter
 runs={k:np.load(v) for k,v in RUNS.items()}; t=runs['A']['time_s']
 if any(not np.array_equal(t,z['time_s']) for z in runs.values()): raise ValueError('time grids differ')
 stride=max(1,round(100/args.fps)); ids=np.arange(0,len(t),stride); ids=np.unique(np.r_[ids,len(t)-1])
 traces={}; speeds={}
 for k,z in runs.items():
  xy=np.stack((z['x_body_native'],z['y_body_native']),axis=-1)
  traces[k]=xy
  axis=xy[:,0]-xy[:,-1]; axis/=np.linalg.norm(axis,axis=1)[:,None]; mid=axis[:-1]+axis[1:]; mid/=np.linalg.norm(mid,axis=1)[:,None]; vel=np.diff(z['center_of_mass_native'],axis=0)/np.diff(t)[:,None]; speeds[k]=np.r_[np.nan,np.sum(vel*mid,axis=1)/20.4]
 xs=[traces[k][ids,:,0] for k in runs]; ys=[traces[k][ids,:,1] for k in runs]
 xmin=min(a.min() for a in xs); xmax=max(a.max() for a in xs); ymin=min(a.min() for a in ys); ymax=max(a.max() for a in ys); span=max(xmax-xmin,ymax-ymin,20.4); pad=span*.07
 fig,axes=plt.subplots(1,3,figsize=(13.5,4.8),dpi=90); fig.patch.set_facecolor('#f8fafc')
 titles={'A':'A • forward-start only','B':'B • + official anterior preset','C':'C • + ALM waveform to ALM/R/AVM'}
 colors={'A':'#178099','B':'#c05b30','C':'#7157a1'}; outlines=[]; lines=[]; heads=[]; arrows=[]; texts=[]
 for ax,k in zip(axes,runs):
  ax.set_facecolor('#f8fafc'); ax.set_title(titles[k],fontsize=11,fontweight='bold'); ax.set_xlim(xmin-pad,xmax+pad); ax.set_ylim(ymin-pad,ymax+pad); ax.set_aspect('equal'); ax.grid(alpha=.12)
  outline,=ax.plot([],[],color='#253341',linewidth=5.4,solid_capstyle='round',alpha=.75); line,=ax.plot([],[],color=colors[k],linewidth=3.3,solid_capstyle='round'); head,=ax.plot([],[],'o',color='#f4bd4f',markeredgecolor='#17212b',markeredgewidth=.8,markersize=7)
  arrow=ax.annotate('',xy=(0,0),xytext=(0,0),arrowprops={'arrowstyle':'-|>','color':'#111827','lw':1.6})
  text=ax.text(.025,.97,'',transform=ax.transAxes,va='top',fontsize=9,color='#17212b',bbox={'facecolor':'white','alpha':.86,'edgecolor':'none','pad':4})
  outlines.append(outline);lines.append(line);heads.append(head);arrows.append(arrow);texts.append(text)
 fig.suptitle('W-B07 / W-B08 • same seed and initial state • 22 s • standard tolerance',fontsize=14,fontweight='bold',y=.98)
 clock=fig.text(.5,.02,'',ha='center',fontsize=10,color='#475569');fig.subplots_adjust(left=.035,right=.99,top=.85,bottom=.12,wspace=.09)
 def update(f):
  frame=ids[f]; sec=float(t[frame]); phase=('before extra stimulus' if sec<8 else ('stimulus active' if sec<17.39 else ('numerical tail <1e-9 pA' if sec<19.54 else 'post-stimulus; added input zero')))
  for j,k in enumerate(runs):
   xy=traces[k][frame]; outlines[j].set_data(xy[:,0],xy[:,1]); lines[j].set_data(xy[:,0],xy[:,1]); heads[j].set_data([xy[0,0]],[xy[0,1]])
   direction=xy[0]-xy[-1]; direction=direction/(np.linalg.norm(direction)+1e-12)*4.0; mid=xy.mean(axis=0); arrows[j].xy=(mid[0]+direction[0],mid[1]+direction[1]); arrows[j].set_position((mid[0],mid[1]))
   vel=speeds[k][frame]; lo=max(0.0,sec-1.0); w=(t>=lo)&(t<=sec)&np.isfinite(speeds[k]); mean1=float(np.mean(speeds[k][w])) if np.any(w) else 0.0
   stim='none' if k=='A' or sec<8 or sec>=19.54 else (('anterior preset' if k=='B' else 'ALM waveform') if sec<17.39 else 'numerical tail <1e-9 pA')
   texts[j].set_text(f'{phase}\nadded input: {stim}\ninstantaneous: {vel:+.3f} L/s\ntrailing 1 s mean: {mean1:+.3f} L/s')
  clock.set_text(f't = {sec:.2f} s  |  added waveform starts at 8.00 s; >1e-9 pA through 17.38 s; exact residual through 19.53 s')
  return (*outlines,*lines,*heads,*arrows,*texts,clock)
 anim=FuncAnimation(fig,update,frames=len(ids),interval=1000/args.fps,blit=False);args.out.parent.mkdir(parents=True,exist_ok=True);anim.save(args.out,writer=PillowWriter(fps=args.fps),dpi=90);plt.close(fig);print(f'saved {args.out} ({len(ids)} frames)')
if __name__=='__main__': main()
