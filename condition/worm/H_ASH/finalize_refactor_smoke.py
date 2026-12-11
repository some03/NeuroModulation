from pathlib import Path
import csv,json,shutil
import numpy as np
from PIL import Image,ImageDraw,ImageFont
root=Path('/work/a-uchida/research/NeuroModulation');out=root/'results/モジュール分離の短時間確認';base=Path('/tmp/module_refactor_smoke_4_final');prev=Path('/tmp/module_refactor_smoke_4_aftermove');ids=['base','sensory','sensory_m1','sensory_m1_four']; labels=['基本：追加OFF','感覚入力','感覚＋M1','感覚＋M1＋4機構']; zs=[np.load(base/n/'timeseries.npz') for n in ids];ms=[json.loads((base/n/'run_manifest.json').read_text()) for n in ids];old=[np.load(prev/n/'timeseries.npz') for n in ids];t=zs[0]['time_s']; assert all(np.array_equal(z['time_s'],t) for z in zs);assert len({m['initial_state_sha256'] for m in ms})==1;assert len({m['effective_input_sha256'] for m in ms})==1
ledger=json.loads((root/'fundamental/worm/vendor/modWorm/neurons.json').read_text())['neurons'];ix={n['name']:int(n['index']) for n in ledger};rep=['ASHL','AIBL','RIML','AVAL','AVBL'];keys=['voltage_mV','synaptic_gate','threshold_mV','muscle_force_native','x_body_native','y_body_native'];diff={n:{k:float(np.max(np.abs(a[k]-b[k]))) for k in keys} for n,a,b in zip(ids,old,zs)}
def ash_pair(z,k):
 a=z['sensory_current_pA'];return a[k] if a.ndim==2 else [np.nan,np.nan]
headers=['condition','time_s','q','ASHL_pA','ASHR_pA','muscle_force_mean']+[f'{n}.{v}' for n in rep for v in ['V_mV','Vth_mV','gate']]+[f'node{j}_{axis}' for j in range(zs[0]['x_body_native'].shape[1]) for axis in 'xy']
with (out/'data.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(headers)
 for n,z in zip(ids,zs):
  for k,tt in enumerate(t):
   row=[n,tt,z['sensory_q'][k],*ash_pair(z,k),z['muscle_force_native'][k].mean()]
   for c in rep:j=ix[c];row.extend([z['voltage_mV'][k,j],z['threshold_mV'][k,j],z['synaptic_gate'][k,j]])
   for j in range(z['x_body_native'].shape[1]):row.extend([z['x_body_native'][k,j],z['y_body_native'][k,j]])
   w.writerow(row)
xs=np.concatenate([z['x_body_native'].ravel() for z in zs]);ys=np.concatenate([z['y_body_native'].ravel() for z in zs]);cx=(xs.min()+xs.max())/2;cy=(ys.min()+ys.max())/2;sc=min(480/(np.ptp(xs)+.1),210/(np.ptp(ys)+.1));font=ImageFont.truetype(str(root/'fundamental/worm/assets/ipag.ttf'),22);small=ImageFont.truetype(str(root/'fundamental/worm/assets/ipag.ttf'),18);frames=[]
for k in [0,10]:
 im=Image.new('RGB',(1200,700),'white');d=ImageDraw.Draw(im);d.text((20,10),f'移行後の短時間確認　{t[k]:.2f}秒',font=font,fill='black')
 for j,(label,z) in enumerate(zip(labels,zs)):
  ox=300+(j%2)*600;oy=185+(j//2)*300;d.text((ox-250,oy-130),label,font=small,fill='black');d.text((ox-250,oy-105),f'ASH={ash_pair(z,k)[0]:.3f} pA',font=small,fill='black');d.rectangle((ox-250,oy-75,ox+250,oy+150),outline='#999999');x=z['x_body_native'][k];y=z['y_body_native'][k];p=list(zip((ox+(x-cx)*sc).astype(int),(oy+30-(y-cy)*sc).astype(int)));d.line(p,fill='#333333',width=3)
  for (xx,yy),color in [(p[0],'red'),(p[-1],'blue')]:d.ellipse((xx-4,yy-4,xx+4,yy+4),fill=color)
 d.text((20,665),'赤：頭　青：尾。0.1秒の起動確認であり行動評価ではない',font=small,fill='black');frames.append(im)
frames[0].save(out/'result.gif',save_all=True,append_images=frames[1:],duration=100,loop=0)
lines=['# module移行後の4条件・短時間実行','','GPU神経Tsit5、CPU身体/PPC、seed 8202028、0.1秒、dt 0.01秒、gentle posterior開始入力。4条件内の初期状態・開始入力hashは一致。行動の成否は評価しない。','','| 条件 | 実行 | 主な状態の有限性 | 最大絶対電位 mV | 最大筋力（native） |','|---|---|---|---:|---:|']
for n,label,z,m in zip(ids,labels,zs,ms):lines.append(f'| {label} | {m["status"]} | {"有限" if all(np.isfinite(z[k]).all() for k in keys) else "非有限あり"} | {np.abs(z["voltage_mV"]).max():.2f} | {z["muscle_force_native"].max():.2f} |')
lines+=['','## 移行前後の照合','','最終のadapter設定・AWB整理の直前と直後の同じ4条件を比較。電位・ゲート・Vth・筋力・x/y座標の保存全時刻で最大絶対差は以下。これより前の4機構の初回抽出前との比較ではない。','','```json',json.dumps(diff,ensure_ascii=False,indent=2),'```','','Julia MainIncludeの名前衝突警告とpandasのExcelエンジン将来変更警告が出たが、4条件とも完走。最大電位と筋力上限付近の値は既存モデルの解釈上の制約。M3・Florman・Tanimoto・Chengの個別ONはこの4条件では実行していない。','','初期状態hash: `'+ms[0]['initial_state_sha256']+'`。開始入力hash: `'+ms[0]['effective_input_sha256']+'`。条件: `experiments/worm/H_ASH/conditions/refactor_smoke_4.json`。追加OFF条件ではASH入力の記録は未有効のためnanとする。','','## 実行設定','','```json',json.dumps(ms,ensure_ascii=False,indent=2),'```']
(out/'report.md').write_text('\n'.join(lines)+'\n');print('saved',diff)
