from pathlib import Path
import csv,json,os,hashlib
import numpy as np
from PIL import Image,ImageDraw,ImageFont
root=Path('/work/a-uchida/research/NeuroModulation');cache=Path('/tmp/reversal_gain5_scale100_seed8202028');out=root/'results/感覚入力後退機構比較_100倍';out.mkdir(exist_ok=True)
ids=['A_control','B_avr14','C_twk40','D_nmr1','E_rim_state','F_all'];names=['対照：追加機構OFF','AVR-14','TWK-40様リーク','NMR-1様遅い電流','RIM状態依存','4機構すべて'];zs=[np.load(cache/i/'timeseries.npz') for i in ids];ms=[json.loads((cache/i/'run_manifest.json').read_text()) for i in ids];t=zs[0]['time_s'];assert all(np.array_equal(z['time_s'],t) for z in zs);assert len({m['initial_state_sha256'] for m in ms})==1;assert len({m['effective_input_sha256'] for m in ms})==1
ledger=json.loads((root/'fundamental/worm/vendor/modWorm/neurons.json').read_text())['neurons']; lookup={n['name']:int(n['index']) for n in ledger}
representative=['ASHL','ASHR','AIBL','RIML','AVAL','AVBL','RIAL','RIVL','VB01','VD01']
headers=['condition_index','time_s','q_head','adaptation','ASHL_pA','ASHR_pA','head_x_native','head_y_native','COM_x_native','COM_y_native','axis_speed_BL_s','muscle_activity_mean','muscle_force_mean']
for label in ['V_mV','Vth_mV','VminusVth_mV','gate']:
 headers += [f'{label}:{name}' for name in representative]
for j in range(zs[0]['x_body_native'].shape[1]):headers += [f'body_node{j}_x_native',f'body_node{j}_y_native',f'body_node{j}_q']
summary=[];xpos=[];ypos=[]
with (out/'data.csv').open('w',newline='',buffering=1024*1024) as fp:
 fp.write(','.join(headers)+'\n')
 for ci,(id,z,m) in enumerate(zip(ids,zs,ms)):
  n=len(t);v=z['voltage_mV'];vth=z['threshold_mV'];gate=z['synaptic_gate'];x=z['x_body_native'];y=z['y_body_native'];xpos.append(x);ypos.append(y);com=np.column_stack([x.mean(1),y.mean(1)]);axis=-np.column_stack([x[:,1]-x[:,0],y[:,1]-y[:,0]]);axis/=np.maximum(np.linalg.norm(axis,axis=1)[:,None],1e-12);mid=axis[1:]+axis[:-1];mid/=np.maximum(np.linalg.norm(mid,axis=1)[:,None],1e-12);speed=np.r_[np.nan,np.einsum('ij,ij->i',np.diff(com,axis=0),mid)/np.diff(t)/m['body_length_native']]
  fields=[np.full(n,ci),t,z['sensory_q'],z['sensory_adaptation'],z['sensory_current_pA'][:,0],z['sensory_current_pA'][:,1],z['sensory_head_position_native'][:,0],z['sensory_head_position_native'][:,1],com[:,0],com[:,1],speed,z['muscle_activity_native'].mean(1),z['muscle_force_native'].mean(1)]
  ix=[lookup[name] for name in representative];bodyq=1/(1+np.exp(np.clip(x/2,-60,60)));body=np.stack([x,y,bodyq],axis=2).reshape(n,-1);data=np.concatenate([np.column_stack(fields),v[:,ix],vth[:,ix],(v-vth)[:,ix],gate[:,ix],body],axis=1);assert data.shape[1]==len(headers);np.savetxt(fp,data,fmt='%.10g',delimiter=',');mask=(t>=8)&(t<=22)&np.isfinite(speed);summary.append((id,float(speed[mask].mean()),float(np.mean(speed[mask]<0)),float(z['sensory_current_pA'].max()),float(np.max(np.abs(v))),float(z['sensory_q'][mask].mean())))
# Same 2x3 layout and shared scale as the source GIF; background is the native W-N01 field.
xs=np.concatenate([x.ravel() for x in xpos]);ys=np.concatenate([y.ravel() for y in ypos]);cx=(xs.max()+xs.min())/2;cy=(ys.max()+ys.min())/2;scale=min(400/(np.ptp(xs)+.1),260/(np.ptp(ys)+.1));font=ImageFont.truetype(str(root/'fundamental/worm/assets/ipag.ttf'),22);small=ImageFont.truetype(str(root/'fundamental/worm/assets/ipag.ttf'),17);palette=['#333333','#1f77b4','#ff7f0e','#2ca02c','#d62728','#9467bd'];frames=[];W,H=1470,860
for k in range(0,len(t),10):
 im=Image.new('RGB',(W,H),'white');d=ImageDraw.Draw(im);d.text((25,10),f'seed 8202028・5 pA × 100・frozen Vth　時刻 {t[k]:.2f} 秒',font=font,fill='black')
 for j,(name,z) in enumerate(zip(names,zs)):
  offx=20+(j%3)*483;offy=65+(j//3)*375;left=offx+20;top=offy+55;right=offx+460;bottom=offy+315
  for px in range(left,right):
   xx=cx+(px-(left+right)/2)/scale;qq=1/(1+np.exp(np.clip(xx/2,-60,60)));d.line((px,top,px,bottom),fill=(235,int(245-115*qq),int(255-180*qq)))
  d.rectangle((left,top,right,bottom),outline='#888888');
  for frac in (0,.5,1):
   tx=int(left+frac*(right-left)); ty=int(top+frac*(bottom-top)); d.line((tx,bottom,tx,bottom+4),fill='#777777'); d.text((tx-13,bottom+5),f'{cx+(tx-(left+right)/2)/scale:.1f}',font=small,fill='#444444')
  d.text((left,offy+4),name,font=small,fill='black');d.text((left,offy+29),f'q={z["sensory_q"][k]:.3f}  ASH={z["sensory_current_pA"][k].mean():.2f} pA',font=small,fill='black')
  x,y=xpos[j],ypos[j];ox=(left+right)/2;oy=(top+bottom)/2
  def xy(a,b):return list(zip((ox+(a-cx)*scale).astype(int),(oy-(b-cy)*scale).astype(int)))
  track=xy(x[:k+1,0],y[:k+1,0]);body=xy(x[k],y[k]);
  if len(track)>1:d.line(track,fill='#777777',width=2)
  d.line(body,fill=palette[j],width=3)
  for (px,py),col in [(body[0],'red'),(body[-1],'blue')]:d.ellipse((px-4,py-4,px+4,py+4),fill=col)
 d.text((40,825),'濃度：青白=低、赤=高　身体：赤=頭、青=尾　全22秒・10 fps',font=small,fill='black');frames.append(im)
frames[0].save(out/'result.gif',save_all=True,append_images=frames[1:],duration=100,loop=0)
report=['# 感覚係数5 pA・倍率100：6条件のGPU比較','','seed 8202028、22秒、dt=10 ms、濃度幅2、境界0、q=1/(1+exp(x/2))、ASH係数5 pA、倍率100、適応tau=2秒・alpha=0.5、M1 ON、公式gentle posterior開始入力、GPU Tsit5、身体/PPC CPU、frozen Vth。4機構の電流は10 ms区間で固定した差分。未校正の仮定を含む。','','| index | 条件 | 平均体軸速度 BL/s | 後退割合 | ASHピーク pA | 最大絶対V mV | 平均q |','|---:|---|---:|---:|---:|---:|---:|']
for k,(id,v,back,peak,mx,q) in enumerate(summary):report.append(f'| {k} | {id} | {v:.4f} | {back:.3%} | {peak:.3f} | {mx:.2f} | {q:.4f} |')
report += ['','速度とqの集計は8–22秒、1 seed。全神経・全接続の展開は省略。CSVには頭部q・ASH電流・現在体軸速度・筋活動と力の平均・代表10細胞のV/Vth/ゲート・全身体点とそのqを保存。node0が頭、node23が尾。明示的な発火イベント・分子粒子の放出や拡散は現行モデルにはない。','', '初期状態と開始入力は6条件内で一致。100倍は診断であり、生理学的校正ではない。','', '出典: ../../experiments/worm/H_ASH/sources.md。実行設定を以下に記録。','']
for id,m in zip(ids,ms):report += [f'### {id}','','```json',json.dumps(m,ensure_ascii=False,indent=2),'```','']
(out/'report.md').write_text('\n'.join(report));print('DONE',out,'columns',len(headers),flush=True)
