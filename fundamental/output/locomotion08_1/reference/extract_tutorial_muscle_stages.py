import os, json
from pathlib import Path
import numpy as np

repo = Path('/work/a-uchida/research/NeuroModulation/fundamental')
ref = repo / 'output/locomotion08_1/reference'
out = ref / 'tutorial_1_2'
os.chdir(ref / 'modWorm')
from modWorm import Main, predefined_classes_mb

model = np.load(out / 'connectomes_and_muscle_map.npz')
muscle_map = model['muscle_map']
mb = predefined_classes_mb.CelegansWorm_MuscleBody_Julia(muscle_map)
mb.forward_Muscles()
v = np.load(out / 'neural_v_solution.npy')
vth = np.load(out / 'neural_v_threshold.npy')
norm = v - vth
params = vars(mb)
inputs = np.asarray(Main.fwd_muscle_Inputs(params, norm, False))
calcium = np.asarray(Main.fwd_muscle_Calcium(params, inputs, False))
activity = np.asarray(Main.fwd_muscle_Activity(params, calcium))
force = np.asarray(Main.fwd_muscle_Force(params, activity, False))
t = np.arange(len(v), dtype=float) * .01
for name, arr, labels in [
    ('neuron_voltage_mV', v, [str(n) for n in range(v.shape[1])]),
    ('neuron_threshold_mV', vth, [str(n) for n in range(vth.shape[1])]),
    ('muscle_input', inputs, [str(i) for i in range(inputs.shape[1])]),
    ('muscle_calcium', calcium, [str(i) for i in range(calcium.shape[1])]),
    ('muscle_activity', activity, [str(i) for i in range(activity.shape[1])]),
    ('muscle_force_native', force, [str(i) for i in range(force.shape[1])])]:
    np.save(out / (name+'.npy'), arr)
np.save(out/'time_s.npy', t)
meta={'source':'replayed official modWorm forward_Muscles using saved official tutorial 1.2 neural V and Vth outputs','equations':'V-Vth -> muscle_Map multiply -> positive dorsal/ventral L/R sums -> calcium -> (15c)^2/(1+(15c)^2) -> body_ForceScaling * activity','force_scale_native':float(mb.body_ForceScaling),'muscle_map_shape':list(muscle_map.shape),'stages':{'input':list(inputs.shape),'calcium':list(calcium.shape),'activity':list(activity.shape),'force':list(force.shape)},'timescale_s':.01,'neural_inputs_reused':True}
(out/'muscle_reconstruction_manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps(meta,indent=2))
