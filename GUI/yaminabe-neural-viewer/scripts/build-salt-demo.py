#!/usr/bin/env python3
"""Export completed all-module salt runs into a compact Cook-network replay demo."""
import csv
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
VIEWER = ROOT / 'GUI/yaminabe-neural-viewer'
REGISTRY = json.loads((ROOT / 'fundamental/worm/vendor/modWorm/neurons.json').read_text())['neurons']
ids = [n['name'] for n in REGISTRY]
module_ids = ['Hiroki_2022_Salt_Context_Decoding','Vidal_Saez_2024_Multiscale_Salt','Hironaka_Sumi_2025_ASER_AIY','Matsumoto_2024_SMBD_Phase_Integration','Project_2026_Odor_Sensory_Adapter']

def json_safe(value):
    if isinstance(value, dict):
        return {key: json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if isinstance(value, np.ndarray):
        return json_safe(value.tolist())
    if isinstance(value, (np.floating, float)):
        number = float(value)
        return number if np.isfinite(number) else None
    if isinstance(value, np.integer):
        return int(value)
    return value

conditions = [
    ('A_low_salt_history',25,True,'A 25 mM / 記憶'),
    ('B_high_salt_history',100,True,'B 100 mM / 記憶'),
    ('C_low_salt_control',25,False,'C 25 mM / 対照'),
    ('D_high_salt_control',100,False,'D 100 mM / 対照'),
]
runs=[]; summaries=[]
for scale in (1,500):
    result_folder='塩経験多階層統合比較_通常' if scale==1 else '塩経験多階層統合比較_濃度500倍'
    result_summary=json.loads((ROOT/f'results/{result_folder}/summary.json').read_text())
    result_summary={item['condition']:item for item in result_summary}
    for name,experience,history,condition_label in conditions:
        folder=ROOT/f'results/{result_folder}/raw/{name}'
        m=json.loads((folder/'run_manifest.json').read_text())
        if m.get('status')!='completed' or not m.get('salt_context',{}).get('extended_modules_enabled'):
            raise RuntimeError(f'not a completed all-module run: {folder}')
        if m.get('solver_backend_requested')!='gpu' or m.get('seed')!=8202027 or m.get('duration_s')!=20:
            raise RuntimeError(f'comparison settings differ: {folder}')
        a=np.load(folder/'timeseries.npz')
        n=len(a['time_s']); step=5; ix=np.arange(0,n,step,dtype=int)
        if ix[-1]!=n-1: ix=np.append(ix,n-1)
        t=a['time_s'][ix]
        voltage=a['voltage_mV'][ix]
        response=voltage-a['threshold_mV'][ix]
        cellSignals={}
        for j,cell_id in enumerate(ids):
            cellSignals[cell_id]={'voltage':np.round(voltage[:,j],3).tolist(),'response':np.round(response[:,j],3).tolist()}
        body=np.stack((a['x_body_native'][ix],a['y_body_native'][ix]),axis=-1)
        salt={
          'nacl_mM':np.round(a['salt_nacl_mM'][ix],3).tolist(),
          'context':np.round(a['salt_context_state'][ix],5).tolist(),
          'dag':np.round(a['salt_dag_state'][ix],5).tolist(),
          'pkc':np.round(a['salt_pkc_state'][ix],5).tolist(),
          'unc64':np.round(a['salt_unc64_state'][ix],5).tolist(),
          'release':np.round(a['salt_aser_release'][ix],5).tolist(),
          'aibCurrent_pA':np.round(a['salt_aib_current_pA'][ix],5).tolist(),
          'aiyCurrent_pA':np.round(a['salt_aiy_current_pA'][ix],5).tolist(),
          'smbdCurrent_pA':np.round(a['salt_smbd_current_pA'][ix],5).tolist(),
        }
        run_id=f'salt_all_modules_{scale}x_{name[0]}'
        label=f'{condition_label} · {scale}×'
        condition_id=f'H_ASER/conditions/all_modules/{name}_all_modules_{scale}x'
        runs.append({
          'id':run_id,'label':label,'times':np.round(t,3).tolist(),'body':np.round(body,4).tolist(),
          'cellSignals':cellSignals,'saltContext':salt,'comparisonSet':'salt_all_modules',
          'chooser':{'moduleIds':module_ids,'conditionId':condition_id,
                     'stimulationId':f'nacl_context_experience_{scale}x'},
          'seed':m['seed'],'config':{'scale':scale,'experience_mM':experience,'history':history,'modules':module_ids,'solver':'gpu'},
          'initialHash':m.get('initial_state_sha256'),'comparisonKey':'salt_all_modules','controller':{'state':'unused'},
        })
        after=a['time_s']>=5
        mean=lambda x:float(np.mean(np.asarray(x)[after]))
        maxabs=lambda x:float(np.max(np.abs(np.asarray(x)[after])))
        behavioral=result_summary[name]
        summaries.append({'id':run_id,'label':label,'scale':scale,'experience':experience,'history':history,
          'contextMean':mean(a['salt_context_state']),'releaseMean':mean(a['salt_aser_release']),
          'aibAbsMax':maxabs(a['salt_aib_current_pA']),'aiyAbsMax':maxabs(a['salt_aiy_current_pA']),
          'smbdAbsMax':maxabs(a['salt_smbd_current_pA']),
          'axisSpeed10to20':behavioral['mean_axis_speed_10_20'],'netDisplacement':behavioral['net_displacement']})

payload={'comparisonSet':'salt_all_modules','runs':runs,'comparisons':summaries,
 'provenance':{'result':'results/塩経験多階層統合比較_通常/ and results/塩経験多階層統合比較_濃度500倍/','sampling':'50 ms display samples derived from 10 ms saved series',
 'scope':'Cook 2019 network plus four source-informed reduced proxies; both scales are completed GPU runs.'}}
result_dir=ROOT/'results/塩経験多階層機構の入力倍率比較'
result_dir.mkdir(parents=True,exist_ok=True)
(result_dir/'summary.json').write_text(json.dumps(json_safe(summaries),ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
with (result_dir/'summary.csv').open('w',newline='',encoding='utf-8-sig') as f:
    writer=csv.DictWriter(f,fieldnames=list(summaries[0])); writer.writeheader(); writer.writerows(summaries)
with (result_dir/'summary_1x.csv').open('w',newline='',encoding='utf-8-sig') as f:
    writer=csv.DictWriter(f,fieldnames=list(summaries[0])); writer.writeheader(); writer.writerows([x for x in summaries if x['scale']==1])
report='''# 全モジュールON・塩濃度コントラスト比較

## 実行条件

1倍と500倍、それぞれA〜Dの4条件をCook/PPC GPU経路で完了。seed `8202027`、20秒、10 ms刻み、共通の初期条件・場形状・Vth設定。4モジュールすべてONで、履歴あり/なしと経験濃度25/100 mMを比較しています。

濃度換算は `C = 50 + (q - 0.5) × 150 × scale mM`。500倍は生理濃度ではなく、コントラスト倍率の診断です。初期 `q=0.560` は約4556 mMになります。

## 追加機構

履歴モジュールは経験値から状態proxyを更新し、ASER相対放出proxyを介してAIB電流に作用します。追加3機構は、DAG→PKC-1→UNC-64状態proxyによるASER放出調整、ASER放出proxyからAIYへの符号付き電流（CookのASER→AIYR辺を置換）、NaCl低下×頭部屈曲位相proxyによるSMBD電流です。状態速度と電流スケールは統合仮定で、論文の量へフィットした値ではありません。

## 結果とGUI

`summary.csv` / `summary.json` は8条件の5秒以降の状態平均・電流絶対最大値を記録します。`summary_1x.csv` は従来の1倍4条件の抽出です。GUIでは8条件をネットワーク活動・身体姿勢とともに再生し、NaCl、各分子状態、ASER放出proxy、AIB/AIY/SMBD電流を同じ時間軸で表示します。GUI表示は元の10 ms結果を50 ms間隔に間引いています。

すべて単一seedのモデルproxy結果であり、生物学的な濃度選好の検証ではありません。
'''
(result_dir/'report.md').write_text(report,encoding='utf-8')
out=VIEWER/'dist/data/demo-salt-context-all-modules.json'
out.write_text(json.dumps(json_safe(payload),ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n',encoding='utf-8')
print(f'wrote {len(runs)} runs, {len(ids)} neuron traces each to {out} ({out.stat().st_size/1e6:.1f} MB)')
