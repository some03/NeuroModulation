from pathlib import Path
import json,subprocess,sys
root=Path(__file__).resolve().parents[3];cfg=json.loads((root/'experiments/worm/H_ASH/conditions/refactor_smoke_4.json').read_text());cache=Path('/tmp/module_refactor_smoke_4_final');cache.mkdir(exist_ok=True)
for condition in cfg['conditions']:
 out=cache/condition['id'];cmd=[str(root/'fundamental/worm/run.sh'),'--input',cfg['input'],'--duration-s',str(cfg['duration_s']),'--allow-truncated-preset','--seed',str(cfg['seed']),'--solver-backend',cfg['solver'],'--gpu-vth-policy',cfg['gpu_vth_policy'],'--out',str(out)]
 if condition['field']:cmd+=['--field-mode','smooth_boundary','--sensory-adapter','odor_module']
 if condition['m1']:cmd+=['--m1-glr-adapter']
 if condition['reversal_modules']:cmd+=['--reversal-module-set',','.join(condition['reversal_modules'])]
 print('RUN',condition['id'],flush=True);subprocess.run(cmd,cwd=root,check=True)
print('SMOKE_RUNS_COMPLETE',flush=True)
