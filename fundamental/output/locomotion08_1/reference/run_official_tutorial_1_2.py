import os, json, hashlib, time
from pathlib import Path
repo = Path('/work/a-uchida/research/NeuroModulation/fundamental')
os.chdir('/work/a-uchida/research/NeuroModulation/fundamental/output/locomotion08_1/reference/modWorm')
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from modWorm import sys_paths, network_params as n_params
from modWorm import network_dynamics as n_dyn, network_interactions as n_inter
from modWorm import network_simulations as n_sim
from modWorm import muscle_body_params as mb_params, muscle_dynamics as m_dyn
from modWorm import body_dynamics as b_dyn, body_simulations as b_sim
from modWorm import animation, utils, Main
from modWorm import predefined_classes_nv, predefined_classes_mb
# DP5 remains implemented in OrdinaryDiffEqLowOrderRK on current SciML releases.
# Import it into Main; the official solver choice and equations stay unchanged.
Main.eval("using OrdinaryDiffEqLowOrderRK")

out = repo / 'output/locomotion08_1/reference/tutorial_1_2'
out.mkdir(parents=True, exist_ok=True)
connectome_file = repo / 'data/NeuronConnect.xls'
muscle_map_file = repo / 'data/NeuronFixedPoints.xls'
assert connectome_file.is_file() and muscle_map_file.is_file()
started = time.time()
conn_gap, conn_syn = utils.construct_connectome_Varshney(str(connectome_file))
muscle_map = utils.construct_muscle_map_Hall(str(muscle_map_file))
celegans_nv = predefined_classes_nv.CelegansWorm_NervousSystem_Julia(conn_gap, conn_syn)
celegans_mb = predefined_classes_mb.CelegansWorm_MuscleBody_Julia(muscle_map)
PLM_neuron_inds = utils.neuron_names_2_inds(['PLML', 'PLMR'])
simulation_time = 15
simulation_steps = int(simulation_time / celegans_nv.timescale)
input_mat = np.zeros((simulation_steps, celegans_nv.network_Size))
input_mat[:, PLM_neuron_inds] = 2000
np.save(out / 'input_mat_2000pA_PLMLR_15s.npy', input_mat)
np.savez_compressed(out / 'connectomes_and_muscle_map.npz', conn_gap=conn_gap, conn_syn=conn_syn, muscle_map=muscle_map)
solution_dict_nv = n_sim.run_network_julia(celegans_nv, input_mat)
solution_dict_mb = b_sim.run_body_julia(celegans_mb, celegans_nv, solution_dict_nv)
for key, value in solution_dict_nv.items():
    if isinstance(value, np.ndarray): np.save(out / f'neural_{key}.npy', value)
for key, value in solution_dict_mb.items():
    if isinstance(value, np.ndarray): np.save(out / f'body_{key}.npy', value)
traj = np.column_stack([solution_dict_mb['x_solution'][:,0], solution_dict_mb['y_solution'][:,0]])
np.savetxt(out / 'body_endpoint_trajectory.csv', traj, delimiter=',', header='x_native,y_native', comments='')
fig, ax = plt.subplots(figsize=(8,5)); ax.plot(traj[:,0],traj[:,1]); ax.set(xlabel='x (native)',ylabel='y (native)',title='modWorm tutorial 1.2: PLML/R 2000 pA for 15 s'); ax.set_aspect('equal',adjustable='datalim'); fig.savefig(out/'trajectory.png',dpi=160);plt.close(fig)
manifest={'execution_status':'completed','tutorial':'1.2 Quick start (Biomechanics)','reference_commit':os.popen('git -C '+str(repo/'output/locomotion08_1/reference/modWorm')+' rev-parse HEAD').read().strip(),'started_unix':started,'completed_unix':time.time(),'duration_s':simulation_time,'dt_s':celegans_nv.timescale,'input_source':'external constant neural stimulus','stimulated_neurons':['PLML','PLMR'],'current_pA':2000,'neuron_count':int(celegans_nv.network_Size),'muscle_map_shape':list(muscle_map.shape),'connectome_gap_shape':list(conn_gap.shape),'connectome_syn_shape':list(conn_syn.shape),'neural_output_keys':list(solution_dict_nv.keys()),'body_output_keys':list(solution_dict_mb.keys()),'body_trajectory_shape':list(solution_dict_mb['x_solution'].shape),'body_solver':'DP5 from OrdinaryDiffEqLowOrderRK','body_rtol':2.5e-6,'body_atol':1e-3,'body_maxiters':1e5,'data_sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [connectome_file,muscle_map_file]},'warning':'This tutorial applies an external touch-like PLM stimulus; movement is not evidence of autonomous neural oscillation.'}
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(manifest,indent=2))
