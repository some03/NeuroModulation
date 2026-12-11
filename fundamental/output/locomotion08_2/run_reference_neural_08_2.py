import os, sys, json, hashlib, time
from pathlib import Path
import numpy as np
repo=Path('/work/a-uchida/research/NeuroModulation/fundamental')
checkout=repo/'output/locomotion08_1/reference/modWorm'
outroot=Path(os.environ.get('OUTROOT',str(repo/'output/locomotion08_2/matched_stimulus/reference')))
duration=float(os.environ.get('DURATION_S','15'))
rtol=float(os.environ.get('RTOL','5e-6')); atol=float(os.environ.get('ATOL','1e-3'))
condition_set=os.environ.get('CONDITION_SET','both')
conditions_to_run=[('no_input',0.0),('PLM_2000pA',2000.0)] if condition_set=='both' else [('PLM_2000pA',2000.0)]
os.chdir(checkout)
sys.path.insert(0,str(checkout))
from modWorm import utils, network_params as n_params
from modWorm import network_simulations as n_sim
from modWorm import predefined_classes_nv

# Two conditions use identical reference-native random initialization.
seed=8202026
conn_gap,conn_syn=utils.construct_connectome_Varshney(str(repo/'data/NeuronConnect.xls'))
conditions={}
for label,amp in conditions_to_run:
    np.random.seed(seed)
    nn=predefined_classes_nv.CelegansWorm_NervousSystem_Julia(conn_gap,conn_syn)
    # Refine output/input grid from the tutorial class's 10ms to the required 1ms.
    # Model equations and adaptive solver are unchanged; input is constant on [0,15].
    nn.timescale=0.001
    nn.neuron_names=list(utils.neuron_names)
    plm=utils.neuron_names_2_inds(['PLML','PLMR'])
    nrows=int(round(duration/.001))+1
    inp=np.zeros((nrows,nn.network_Size),dtype=float)
    if amp: inp[:,plm]=amp
    started=time.time()
    sol=n_sim.run_network_julia(nn,inp,rtol=rtol,atol=atol)
    assert sol['v_solution'].shape==(nrows,279),sol['v_solution'].shape
    assert sol['s_solution'].shape==(nrows,279)
    assert sol['v_threshold'].shape==(nrows,279)
    out=outroot/label;out.mkdir(parents=True,exist_ok=False)
    t=np.arange(nrows,dtype=float)*.001
    np.save(out/'time_s.npy',t);np.save(out/'voltage_mV.npy',sol['v_solution']);np.save(out/'synaptic_gate.npy',sol['s_solution']);np.save(out/'threshold_mV.npy',sol['v_threshold']);np.save(out/'external_current_pA.npy',inp)
    names=[str(x) for x in nn.neuron_names]
    (out/'cell_order.json').write_text(json.dumps(names,indent=2)+'\n')
    files=[repo/'data/NeuronConnect.xls',repo/'data/NeuronFixedPoints.xls',checkout/'modWorm/network_params.py',checkout/'modWorm/network_dynamics.py',checkout/'modWorm/network_interactions.py',checkout/'modWorm/network_simulations.py',checkout/'modWorm/predefined_classes_nv.py']
    manifest={'status':'completed','model':'official modWorm nervous system','reference_commit':os.popen(f'git -C "{checkout}" rev-parse HEAD').read().strip(),'condition':label,'stimulated_cells':['PLML','PLMR'],'amplitude_pA':amp,'input_interval_s':[0.0,duration],'input_semantics':'constant through saved endpoint; integration ends at configured duration','neuron_count':279,'timescale_s':0.001,'saved_interval_s':0.001,'saved_end_s':duration,'saved_rows':nrows,'integrator':'official OrdinaryDiffEq CVODE_BDF from run_network_julia','rtol':rtol,'atol':atol,'initialization':'official init_Initcond; NumPy seed reset identically per condition','input_interpolation':'linear on a constant 1ms sample grid','body_feedback_food_modulation':'disabled / absent in neural-only tutorial model','duration_wall_s':time.time()-started,'input_sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},'dp5_note':'not used by neural solver; DP5 compatibility only applies to separate body solver','command':'Python run_reference_neural_08_2.py; official package run_network_julia'}
    (out/'run_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    conditions[label]=manifest
print(json.dumps(conditions,indent=2))
