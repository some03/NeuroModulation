from pathlib import Path
import csv,json,os,hashlib
import numpy as np
from PIL import Image,ImageDraw,ImageFont
root=Path('/work/a-uchida/research/NeuroModulation');cache=Path('/tmp/reversal_gain5_scale100_seed8202028');out=root/'results/感覚入力後退機構比較_100倍_full_pending';out.mkdir(exist_ok=True)
ids=['A_control','B_avr14','C_twk40','D_nmr1','E_rim_state','F_all'];names=['対照：追加機構OFF','AVR-14','TWK-40様リーク','NMR-1様遅い電流','RIM状態依存','4機構すべて'];zs=[np.load(cache/i/'timeseries.npz') for i in ids];ms=[json.loads((cache/i/'run_manifest.json').read_text()) for i in ids];t=zs[0]['time_s'];assert all(np.array_equal(z['time_s'],t) for z in zs);assert len({m['initial_state_sha256'] for m in ms})==1;assert len({m['effective_input_sha256'] for m in ms})==1
ledger=json.loads((root/'fundamental/worm/vendor/modWorm/neurons.json').read_text())['neurons'];cell=[None]*len(ledger)
for n in ledger:cell[n['index']]=n['name']
lookup={n:i for i,n in enumerate(cell)};chem=zs[0]['chemical_parameters'];gap=zs[0]['electrical_conductance_nS'];assert all(np.array_equal(z['chemical_parameters'],chem) and np.array_equal(z['electrical_conductance_nS'],gap) for z in zs);cd,cs=np.nonzero(chem[0]);gd,gs=np.nonzero(gap);keep=gd!=gs;gd,gs=gd[keep],gs[keep]
F=ms[-1]['reversal_module_adapter'];avr=F['avr14']['source_edges'];nmr=F['nmr1']['edges'];m1=ms[0]['m1_glr_adapter']['source_targets'];receptors=ms[0]['receptor_edge_models'];rmap={(x['source'],x['target']):x for x in receptors}
# Each row is one condition and one 10-ms time point. Headers define every cell and directed edge.
headers=['condition_index','time_s','q_head','adaptation','ASHL_pA','ASHR_pA','head_x_native','head_y_native','COM_x_native','COM_y_native','axis_speed_BL_s']
for prefix in ['V_mV','Vth_mV','VminusVth_mV','gate','feedback_mV','external_preset_pA','module_current_pA']:
 headers += [f'{prefix}:{n}' for n in cell]
for label,dest,source in [('chem_native_in_pA',cd,cs),('gap_in_pA',gd,gs)]:headers += [f'{label}:{cell[s]}->{cell[d]}' for d,s in zip(dest,source)]
headers += [f'm1_effective_in_pA:{s}->{d}' for s,d in m1]
for label in ['m1_glr1_state','m1_glr5_state']:headers += [f'{label}:{s}->{d}' for s,d in m1]
for label in ['avr14_state','avr14_correction_in_pA']:headers += [f'{label}:{s}->{d}' for s,d in avr]
for label in ['nmr1_state','nmr1_correction_in_pA']:headers += [f'{label}:{s}->{d}' for s,d in nmr]
headers += ['rim_state']
for key in ['muscle_input_native','calcium_proxy_native','muscle_activity_native','muscle_force_native']:
 headers += [f'{key}:index{j}' for j in range(zs[0][key].shape[1])]
for j in range(zs[0]['x_body_native'].shape[1]):headers += [f'body_node{j}_x_native',f'body_node{j}_y_native',f'body_node{j}_q']
summary=[]; xpos=[];ypos=[]
with (out/'data.csv').open('w',newline='',buffering=1024*1024) as fp:
 fp.write(','.join(headers)+'\n')
 for ci,(id,z,m) in enumerate(zip(ids,zs,ms)):
  n=len(t);v=z['voltage_mV'];vth=z['threshold_mV'];gate=z['synaptic_gate'];feedback=z['feedback_voltage_mV'].copy();feedback[-1,:]=np.nan;ve=v+feedback;x=z['x_body_native'];y=z['y_body_native'];xpos.append(x);ypos.append(y);com=np.column_stack([x.mean(1),y.mean(1)]);axis=-np.column_stack([x[:,1]-x[:,0],y[:,1]-y[:,0]]);axis/=np.maximum(np.linalg.norm(axis,axis=1)[:,None],1e-12);mid=axis[1:]+axis[:-1];mid/=np.maximum(np.linalg.norm(mid,axis=1)[:,None],1e-12);speed=np.r_[np.nan,np.einsum('ij,ij->i',np.diff(com,axis=0),mid)/np.diff(t)/m['body_length_native']]
  direct=chem[0,cd,cs][None,:]*gate[:,cs]*(chem[1,cd,cs][None,:]-ve[:,cd]);gapcur=gap[gd,gs][None,:]*(ve[:,gs]-ve[:,gd]);m1eff=[]
  for j,(src,dst) in enumerate(m1):
   ss,dd=lookup[src],lookup[dst];mod=rmap[(src,dst)];op=mod['glr1_weight']*z['m1_glr1_receptor_state'][:,j]+mod['glr5_weight']*z['m1_glr5_receptor_state'][:,j];m1eff.append(chem[0,dd,ss]*op*(0-ve[:,dd]))
  def padded(key,edges):
   a=z[key];result=np.full((n,len(edges)),np.nan)
   if a.shape[1]:
    meta=m['reversal_module_adapter'];own=meta['avr14']['source_edges'] if key.startswith('reversal_avr14') else meta['nmr1']['edges']; pos={tuple(e):i for i,e in enumerate(edges)}
    for j,e in enumerate(own):result[:,pos[tuple(e)]]=a[:,j]
   if key.endswith('_current_pA'):result[-1,:]=np.nan
   return result
  module_current=z['reversal_external_current_pA'].copy();module_current[-1,:]=np.nan
  fields=[np.full(n,ci),t,z['sensory_q'],z['sensory_adaptation'],z['sensory_current_pA'][:,0],z['sensory_current_pA'][:,1],z['sensory_head_position_native'][:,0],z['sensory_head_position_native'][:,1],com[:,0],com[:,1],speed]
  blocks=[np.column_stack(fields),v,vth,v-vth,gate,feedback,z['input_current_pA'],module_current,direct,gapcur,np.column_stack(m1eff),z['m1_glr1_receptor_state'],z['m1_glr5_receptor_state'],padded('reversal_avr14_state',avr),padded('reversal_avr14_edge_current_pA',avr),padded('reversal_nmr1_state',nmr),padded('reversal_nmr1_edge_current_pA',nmr),z['reversal_rim_state'][:,None]]
  for key in ['muscle_input_native','calcium_proxy_native','muscle_activity_native','muscle_force_native']:blocks.append(z[key])
  bodyq=1/(1+np.exp(np.clip(x/2,-60,60)));body=np.stack([x,y,bodyq],axis=2).reshape(n,-1);blocks.append(body); data=np.concatenate(blocks,axis=1);assert data.shape[1]==len(headers),(id,data.shape,len(headers));np.savetxt(fp,data,fmt='%.10g',delimiter=',');mask=(t>=8)&(t<=22)&np.isfinite(speed);summary.append((id,float(speed[mask].mean()),float(np.mean(speed[mask]<0)),float(z['sensory_current_pA'].max()),float(np.max(np.abs(v))),float(z['sensory_q'][mask].mean())))
# Same 2x3 layout and shared scale as the source GIF; background is the native W-N01 field.
xs=np.concatenate([x.ravel() for x in xpos]);ys=np.concatenate([y.ravel() for y in ypos]);cx=(xs.max()+xs.min())/2;cy=(ys.max()+ys.min())/2;scale=min(400/(np.ptp(xs)+.1),260/(np.ptp(ys)+.1));font=ImageFont.truetype(str(root/'fundamental/worm/assets/ipag.ttf'),22);small=ImageFont.truetype(str(root/'fundamental/worm/assets/ipag.ttf'),17);palette=['#333333','#1f77b4','#ff7f0e','#2ca02c','#d62728','#9467bd'];frames=[];W,H=1470,860
for k in range(0,len(t),10):
 im=Image.new('RGB',(W,H),'white');d=ImageDraw.Draw(im);d.text((25,10),f'感覚係数5 pA・倍率100・frozen Vth　時刻 {t[k]:.2f} 秒',font=font,fill='black')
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
report += ['','速度とqの集計は8–22秒、1 seed。対照と異なる運動を観察しても、生理学的妥当性の証明ではない。','','## CSVの読み方','','各行は条件indexと10 ms時刻。細胞IDは列名、身体node0が頭部・node23が尾部。headのqはライブ未平滑化座標で取得。全身体点のqは同じ場の式から計算。筋はモデル配列のindexで記録（筋名への確実な対応は未記録）。','','全細胞の生V・Vth・V−Vth・ゲート・身体帰還電位・preset入力・4機構電流を記録。化学・gapの各接続は送信元→受信先を列名に記載し、正は受信側への内向き電流pA。実効電位 V+feedback と記録されたゲートから連成時点の電流を再構成した。chem_nativeは置換前のCook辺で、M1置換後はm1_effective列を使用。AVR-14とNMR-1は別のcorrection列を加える。終端サンプルは次の神経ステップがなく、帰還・再構成電流は未記録（nan）。','','M1 GLR-1/5・AVR-14・NMR-1状態と補正、RIM代理状態を対象辺ごとに保存。OFF条件の受容体状態はnan。固定パラメータ・対象・出典は下記manifestに記録。4機構の平均ではなく細胞別合計を保存。','','明示的な発火イベント、分子の放出量・拡散・粒子履歴、刺激源の点位置はこのモデルに存在しない。qは静的解析場で、分子放出や粒子追跡の観測ではない。筋Caはモデルのproxyで実測濃度ではない。','','## 条件別実行設定と出典','','一次資料・仮定: ../../experiments/worm/H_ASH/sources.md。各manifestを以下に保存。','']
for id,m in zip(ids,ms):report += [f'### {id}','','```json',json.dumps(m,ensure_ascii=False,indent=2),'```','']
(out/'report.md').write_text('\n'.join(report));print('DONE',out,'edges',len(cd),len(gd),'columns',len(headers),flush=True)
