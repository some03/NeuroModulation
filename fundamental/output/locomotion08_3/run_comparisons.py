"""Run the 08-3 connectome x conductance comparison on official CVODE_BDF."""
import csv, hashlib, json, os, sys, time
from pathlib import Path
from types import SimpleNamespace
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
REF=ROOT/'output/locomotion08_1/reference/modWorm'
os.chdir(REF)
sys.path.insert(0,str(REF))
from modWorm import utils, network_params as n_params, network_interactions as n_inter
from modWorm import network_simulations as n_sim, predefined_classes_nv
from julia import Main

BASE=ROOT/'output/locomotion08_3'
COOK=ROOT/'output/cook279'
RUN_TAG=os.environ.get('RUN_TAG','')
RUNROOT=BASE/RUN_TAG if RUN_TAG else BASE
DURATION=float(os.environ.get('DURATION_S','15'))
RTOL=float(os.environ.get('RTOL','1e-7')); ATOL=float(os.environ.get('ATOL','1e-6'))
assert DURATION>=15 and abs(DURATION*1000-round(DURATION*1000))<1e-8
NAMES=[r['cell_id'] for r in csv.DictReader((ROOT/'output/cook279/neurons_modworm279.csv').open())]

def loadmat(path):
    with path.open(newline='') as f:
        rows=list(csv.reader(f))
    assert [r[0] for r in rows[1:]]==NAMES
    return np.asarray([[float(x) for x in r[1:]] for r in rows[1:]])

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def run_microcircuit():
    V=np.array([-30.,-10.,5.]); s=np.array([.1,.2,.3]); G=np.zeros((3,3)); E3=np.zeros((3,3)); G[0,1]=.1
    py=SimpleNamespace(network_Size=3,network_Chemical=np.stack((G,E3)),network_Electrical=np.zeros((3,3)))
    py_chem=np.asarray(n_inter.fwd_i_Chemical(py,V,s),dtype=float)
    v=V.copy();v[[0,1]]=v[[1,0]];s_swap=np.asarray(s)
    py_swapped=np.asarray(n_inter.fwd_i_Chemical(py,v,s_swap),dtype=float)
    Main.eval('''
    function codex_audit_chem(G,E,v,s)
        p=(network_Size=length(v), network_Chemical=cat(reshape(G,1,size(G)...),reshape(E,1,size(E)...);dims=1))
        fwd_i_Chemical(p,v,s)
    end
    function codex_audit_gap(G,v)
        p=(network_Size=length(v),network_Electrical=G)
        fwd_i_Electrical(p,v)
    end
    ''')
    jl_chem=np.asarray(Main.codex_audit_chem(G,E3,V,s),dtype=float)
    jl_swap=np.asarray(Main.codex_audit_chem(G,E3,v,s),dtype=float)
    Gg=np.zeros((3,3));Gg[0,1]=Gg[1,0]=.1
    py.network_Electrical=Gg
    py_gap=np.asarray(n_inter.fwd_i_Electrical(py,V),dtype=float)
    jl_gap=np.asarray(Main.codex_audit_gap(Gg,V),dtype=float)
    out={'status':'passed_runtime_python_and_julia','edge':'pre j=1 -> post i=0 only',
         'V_mV':V.tolist(),'s':s.tolist(),'g_nS':.1,'E_mV':0.,
         'official_python_i_chem_pA':py_chem.tolist(),'official_julia_i_chem_pA':jl_chem.tolist(),
         'voltage_swapped_python_i_chem_pA':py_swapped.tolist(),'voltage_swapped_julia_i_chem_pA':jl_swap.tolist(),
         'expected_post_i0_pA':-.6,'expected_pre_counterfactual_i0_pA':-.2,
         'official_python_matches_post_voltage':bool(abs(py_chem[0]+.6)<1e-12),
         'official_julia_matches_post_voltage':bool(abs(jl_chem[0]+.6)<1e-12),
         'outward_positive_membrane_rhs_contribution_i0_pA':float(-jl_chem[0]),
         'official_python_gap_i_outward_pA':py_gap.tolist(),'official_julia_gap_i_outward_pA':jl_gap.tolist(),
         'gap_current_sum_pA':float(jl_gap.sum()),'self_chemical_test':'diagonal is not suppressed by chemical current function',
         'self_gap_test':'diagonal term cancels because V_i-V_i=0'}
    (BASE/'rhs_microcircuit_results.json').write_text(json.dumps(out,indent=2)+'\n')
    if not (out['official_python_matches_post_voltage'] and out['official_julia_matches_post_voltage'] and np.allclose(py_gap,jl_gap)):
        raise RuntimeError('runtime microcircuit equation/broadcast check failed')

run_microcircuit()

def current_transform(A,B):
    # Inputs pre-row/post-column. Return matrices in post-row/pre-column convention.
    incoming=A.sum(axis=0)
    chem=np.divide(A,incoming[None,:],out=np.zeros_like(A),where=incoming[None,:]>0).T
    sym=(B+B.T)/2
    np.fill_diagonal(sym,0)
    degree=sym.sum(axis=1)
    den=np.maximum(degree[:,None],degree[None,:])
    gap=np.divide(.5*sym,den,out=np.zeros_like(sym),where=den>0)
    return chem,gap

def metrics(v,s):
    wins=[]
    intervals=[(0,5),(5,10),(10,15)]
    if DURATION>=60: intervals += [(40,50),(50,60)]
    for a,b in intervals:
        q=v[int(a*1000):int(b*1000)+1]
        p=np.ptp(q,axis=0)
        wins.append({'window_s':[a,b],'cells_p2p_gt_0_002mV':int((p>.002).sum()),
                     'median_p2p_mV':float(np.median(p)),'p95_p2p_mV':float(np.quantile(p,.95)),
                     'max_p2p_mV':float(p.max()),'max_cell':NAMES[int(p.argmax())]})
    start=min(int((DURATION-5)*1000),10000); end=start+5000
    q=v[start:end+1]; t=np.arange(start,end+1)/1000
    slopes=np.polyfit(t,q,1)[0]
    cells={}
    for name in ('PLML','PLMR','AVBL','AVBR','PVCL','PVCR','VB01','DB01','LUAR','PVR'):
        i=NAMES.index(name); x=q[:,i]; xdt=x-np.polyval(np.polyfit(t,x,1),t)
        f=np.fft.rfftfreq(len(xdt),.001); power=np.abs(np.fft.rfft(np.hanning(len(xdt))*xdt))**2
        k=np.argmax(power[1:])+1
        cells[name]={'p2p_mV':float(np.ptp(x)),'mean_mV':float(np.mean(x)),
                     'slope_mV_s':float(slopes[i]),'detrended_peak_hz':float(f[k]),
                     'frequency_resolution_hz':float(f[1]-f[0]),
                     'p2p_gate':float(np.ptp(s[start:end+1,i]))}
    out={'windows':wins,'terminal_5s':cells,
            'gate_p2p_gt_1e-6_cells_terminal5s':int((np.ptp(s[start:end+1],axis=0)>1e-6).sum()),
            'gate_range':[float(s.min()),float(s.max())]}
    if DURATION>=60:
        w=v[40000:60001]; p20=np.ptp(w,axis=0)
        out['last20s']={'cells_p2p_gt_0_002mV':int((p20>.002).sum()),
                        'median_p2p_mV':float(np.median(p20)),
                        'p95_p2p_mV':float(np.quantile(p20,.95)),
                        'max_p2p_mV':float(p20.max()),
                        'median_slope_mV_s':float(np.median(np.polyfit(np.arange(40000,60001)/1000,w,1)[0]))}
    return out

# Reference source matrices and Cook source matrices, both kept in source orientation.
conn_gap,conn_syn=utils.construct_connectome_Varshney(str(ROOT/'data/NeuronConnect.xls'))
refconn=np.load(ROOT/'output/locomotion08_1/reference/tutorial_1_2/connectomes_and_muscle_map.npz')
Ar=refconn['conn_syn'].astype(float); Br=refconn['conn_gap'].astype(float)
Ac=loadmat(COOK/'chemical_raw_279.csv'); Bc=loadmat(COOK/'gap_raw_279.csv')

# Build the official reference object once to capture its exact polarity map and R0 transforms.
np.random.seed(8202026)
prototype=predefined_classes_nv.CelegansWorm_NervousSystem_Julia(conn_gap,conn_syn)
refG=prototype.network_Chemical[0].copy(); E=prototype.network_Chemical[1].copy()
refH=prototype.network_Electrical.copy()
Rchem,Rgap=current_transform(Ar,Br)
Cchem,Cgap=current_transform(Ac,Bc)
CookRefChem=.1*Ac.T
CookRefGap=.1*Bc.T
S3chem=(refG.sum()/Ac.sum())*Ac.T
S3gap=(refH.sum()/Bc.sum())*Bc.T

profiles={
 'R0':(refG,refH,'Varshney/Haspel; official reference transforms'),
 'R1':(Rchem,Rgap,'Varshney/Haspel; current incoming chemical normalization and symmetric max-weight-degree gap transform'),
 'R2':(CookRefChem,CookRefGap,'Cook279; 0.1 nS per raw weight, uncalibrated EM-section hypothesis'),
 'R3':(Cchem,Cgap,'Cook279; current incoming chemical normalization and symmetric max-weight-degree gap transform'),
}
profiles['S1']=(Rchem,refH,'R0 with chemical transform only changed to current normalization')
profiles['S2']=(refG,Rgap,'R0 with gap transform only changed to current normalization')
profiles['S3']=(S3chem,S3gap,'Cook279; one global per-type factor matching R0 total conductance')

profile_filter=set(os.environ.get('PROFILE_IDS','R0,R1,R2,R3').split(','))
condition_filter=set(os.environ.get('CONDITIONS','no_input,PLM_2000pA').split(','))

allresults={}; allfiles=[]
for pid,(Gc,Gg,description) in profiles.items():
    # Initially run only the four fixed profiles. Conditionals are selected after their metrics.
    if pid not in profile_filter or pid in ('S1','S2'): continue
    allresults[pid]={}
    for label,amp in (('no_input',0.),('PLM_2000pA',2000.)):
        if label not in condition_filter: continue
        case=RUNROOT/pid/label
        if (case/'run_manifest.json').exists():
            old=json.loads((case/'run_manifest.json').read_text())
            if old.get('status')=='completed':
                allresults[pid][label]=old
                print(json.dumps({'profile':pid,'condition':label,'status':'reused_completed_local_output'}),flush=True)
                continue
        np.random.seed(8202026)
        nn=predefined_classes_nv.CelegansWorm_NervousSystem_Julia(conn_gap,conn_syn)
        nn.network_Chemical=np.stack((Gc,E))
        nn.network_Electrical=Gg.copy()
        n_inter.init_vth_Linear(nn)
        nn.timescale=.001
        n=279; nt=round(DURATION*1000)+1
        plm=utils.neuron_names_2_inds(['PLML','PLMR'])
        inp=np.zeros((nt,n)); inp[:,plm]=amp
        started=time.time()
        sol=n_sim.run_network_julia(nn,inp,rtol=RTOL,atol=ATOL)
        assert sol['v_solution'].shape==sol['s_solution'].shape==sol['v_threshold'].shape==(nt,n)
        V=np.asarray(sol['v_solution']); S=np.asarray(sol['s_solution']); Vth=np.asarray(sol['v_threshold'])
        assert np.isfinite(V).all() and np.isfinite(S).all() and np.isfinite(Vth).all()
        ar=np.asarray(nn.neuron_Chemical[0]); ad=np.asarray(nn.neuron_Chemical[1]); beta=np.asarray(nn.neuron_Chemical[2])
        smx=ar/(ar+ad)
        # modWorm's prescribed 1e-4 Gaussian initializer intentionally perturbs s
        # around zero, so early transient values can lie outside its invariant
        # physical interval. Do not clip; separately validate the post-transient state.
        if not (S[1:].min()>=-1e-8 and np.all(S[1:]<=smx[None,:]+1e-8)):
            if S[5000:].min() < -1e-8 or np.any(S[5000:]>smx[None,:]+1e-8):
                raise RuntimeError(f"post-5s gate range violation profile={pid} condition={label}: range=({S[5000:].min()},{S[5000:].max()}) smax={smx.max()}")
        case.mkdir(parents=True,exist_ok=False)
        time_s=np.arange(nt,dtype=float)*.001
        np.savez_compressed(case/'neural_timeseries.npz',time_s=time_s,voltage_mV=V,
                            synaptic_gate=S,threshold_mV=Vth,external_current_pA=inp)
        npz=np.load(case/'neural_timeseries.npz'); assert npz['voltage_mV'].shape==(nt,n)
        # Same-state current accounting; current sign is inward positive in these saved components.
        leak=.01*(V+35.)
        drive=S @ Gc.T
        chem=V*drive-S @ (Gc*E).T
        ge0=Gc*(E==0)
        gi=Gc*(E<0)
        chem_e=V*(S @ ge0.T)-S @ (ge0*E).T
        chem_i=V*(S @ gi.T)-S @ (gi*E).T
        gap=V*Gg.sum(axis=1)[None,:]-V @ Gg.T
        inward=inp-leak-chem-gap
        C=np.asarray(nn.neuron_C)
        dv=inward/C[None,:]
        # Gate RHS evaluated from saved same-state quantities.
        sig=1/(1+np.exp(np.clip(-beta[None,:]*(V-Vth),-700,700)))
        ds=ar[None,:]*(1-S)*sig-ad[None,:]*S
        smx=ar/(ar+ad)
        s_eq=ar/(ar+2*ad)
        vth0=Vth[0]
        leak_th=.01*(vth0+35.)
        chem_th=vth0*(s_eq @ Gc.T)-s_eq @ (Gc*E).T
        gap_th=vth0*Gg.sum(axis=1)-vth0 @ Gg.T
        vth_rhs_residual=(inp[0]-leak_th-chem_th-gap_th)/C
        np.savez_compressed(case/'rhs_diagnostics.npz',leak_current_outward_pA=leak,
                            chemical_current_outward_pA=chem,gap_current_outward_pA=gap,
                            leak_current_inward_pA=-leak,chemical_current_inward_pA=-chem,
                            gap_current_inward_pA=-gap,
                            chemical_excitatory_current_outward_pA=chem_e,
                            chemical_inhibitory_current_outward_pA=chem_i,
                            chemical_excitatory_current_inward_pA=-chem_e,
                            chemical_inhibitory_current_inward_pA=-chem_i,
                            external_current_inward_pA=inp,total_membrane_inward_pA=inward,
                            rhs_dV_mV_s=dv,rhs_ds_s=ds,sigmoid=sig,sigmoid_slope=beta[None,:]*sig*(1-sig),
                            gate_over_smax=S/smx[None,:],Vth_input_rhs_residual_mV_s=vth_rhs_residual)
        met=metrics(V,S)
        metadata={'profile_id':pid,'description':description,'parent':'fixed official modWorm neural model',
                  'condition':label,'amplitude_pA':amp,'stimulated_cells':['PLML','PLMR'],
                  'duration_s':DURATION,'saved_dt_s':.001,'solver':'official OrdinaryDiffEq CVODE_BDF',
                  'rtol':RTOL,'atol':ATOL,'initialization':'same numeric reference init; NumPy seed 8202026 reset per run',
                  'n_saved':nt,'cell_count':n,'wall_s':time.time()-started,
                  'status':'completed','conductance_sha256':hashlib.sha256(np.ascontiguousarray(np.stack((Gc,Gg,E))).tobytes()).hexdigest(),
                  'matrix_orientation':'post_rows_pre_columns','chemical_voltage_operand':'V_post','threshold_recomputed_for_profile':True,
                  'input_interpolation':'linear at 1ms constant grid','saved_time_includes_both_endpoints':True,
                  'gate_range_all_including_noisy_initial_state':[float(S.min()),float(S.max())],
                  'gate_range_after_initial_sample':[float(S[1:].min()),float(S[1:].max())],
                  'theoretical_gate_interval_smax_min_max':[float(smx.min()),float(smx.max())],
                  'gate_range_5s_to_end':[float(S[5000:].min()),float(S[5000:].max())],
                  'gate_out_of_theoretical_range_samples_0_5s':int(np.count_nonzero((S[:5000]<0)|(S[:5000]>smx[None,:]))),
                  'gate_range_5s_to_end':[float(S[5000:].min()),float(S[5000:].max())],
                  'max_abs_Vth_voltage_rhs_residual_mV_s':float(np.max(np.abs(vth_rhs_residual))),
                  'initial_gate_noise_preserved_without_clipping':True,'metrics':met}
        (case/'run_manifest.json').write_text(json.dumps(metadata,indent=2)+'\n')
        allresults[pid][label]=metadata
        allfiles += [case/'neural_timeseries.npz',case/'rhs_diagnostics.npz',case/'run_manifest.json']
        print(json.dumps({'profile':pid,'condition':label,'wall_s':metadata['wall_s'],'metrics':met['windows'][-1]}),flush=True)
    (RUNROOT/'mechanism_comparisons_partial.json').write_text(json.dumps(allresults,indent=2)+'\n')

print(json.dumps({'status':'requested_profiles_completed','files':[str(p.relative_to(ROOT)) for p in allfiles]},indent=2))
