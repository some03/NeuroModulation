"""
modWorm: Modular simulation of neural connectomics, dynamics and biomechanics of Caenorhabditis elegans
Copyright (c) 2024-2025 University of Washington. Developed in UW NeuroAI Lab by Jimin Kim.
"""

__author__ = 'Jimin Kim: jk55@u.washington.edu'

import numpy as np
import json

from scipy import integrate, interpolate
from collections import namedtuple

from modWorm import network_interactions as n_inter
from modWorm import body_simulations as b_sim
from modWorm import utils

from modWorm import Main

#####################################################################################################################################################
# MASTER FUNCTIONS ##################################################################################################################################
#####################################################################################################################################################

def run_network(NN_nv, NN_mb, input_mat, extv_mat = False, stiffness_mb = False, interp_method = 'linear', 
                rtol_nv = 5e-6, atol_nv = 1e-3, rtol_mb = 2.5e-6, atol_mb = 1e-3):

    integration_prep = prep_integration(NN_nv, NN_mb, input_mat, extv_mat, interp_method)
    r_nv, r_mb = configure_ode_solver(NN_nv, NN_mb, stiffness_mb, rtol_nv, atol_nv, rtol_mb, atol_mb)
    solution = integrate_ode(NN_nv, NN_mb, r_nv, r_mb, integration_prep)

    return solution

#####################################################################################################################################################
# PREPARATION FUNCTIONS #############################################################################################################################
#####################################################################################################################################################

def prep_integration(NN_nv, NN_mb, input_mat, extv_mat, interp_method):

    # Time array for the solution
    nsteps = len(input_mat)
    tf = (nsteps - 1) * NN_nv.timescale
    timepoints = np.linspace(0, tf, nsteps)

    # Solution placeholders for nervous system states
    v_solution = np.zeros((nsteps, NN_nv.network_Size))
    s_solution = np.zeros((nsteps, NN_nv.network_Size))
    vthmat = np.zeros((nsteps, NN_nv.network_Size))

    # Solution placeholders for muscles and body states
    muscle_force = np.zeros((nsteps, NN_mb.body_SegCount * 2))
    b_solution = np.zeros((nsteps, 2+NN_mb.body_SegCount))

    # Interpolate input and external voltage matrix
    NN_nv.interp_i_Ext = interpolate.interp1d(timepoints, input_mat, axis=0, kind = interp_method, fill_value = "extrapolate")

    if type(extv_mat) != bool:

        NN_nv.interp_v_Ext = interpolate.interp1d(timepoints, extv_mat, axis=0, kind = interp_method, fill_value = "extrapolate")

    NN_nv.id, NN_mb.id = 0, 0

    integration_prep = {"nsteps": nsteps,
                        "input_mat": input_mat,
                        "v_solution": v_solution,
                        "s_solution": s_solution,
                        "vthmat": vthmat,
                        "muscle_force": muscle_force,
                        "b_solution": b_solution,
                        "timescale": NN_nv.timescale}

    integration_prep = namedtuple('integration_prep', integration_prep.keys())(*integration_prep.values())

    return integration_prep

def configure_ode_solver(NN_nv, NN_mb, stiffness_mb, rtol_nv, atol_nv, rtol_mb, atol_mb):

    if 'forward_network_Jacobian' in dir(NN_nv):

        r_nv = integrate.ode(NN_nv.forward_Network, NN_nv.forward_network_Jacobian).set_integrator('vode', rtol = rtol_nv, atol = atol_nv, method = 'bdf')

    else:

        r_nv = integrate.ode(NN_nv.forward_Network).set_integrator('vode', rtol = rtol_nv, atol = atol_nv, method = 'bdf')

    if stiffness_mb == False:

        r_mb = integrate.ode(NN_mb.forward_Body).set_integrator('dopri5', rtol = rtol_mb, atol = atol_mb)

    else:

        r_mb = integrate.ode(NN_mb.forward_Body).set_integrator('Radau', rtol = rtol_mb, atol = atol_mb)

    r_nv.set_initial_value(NN_nv.initcond, 0)
    r_mb.set_initial_value(NN_mb.initcond, 0)

    return r_nv, r_mb

def integrate_ode(NN_nv, NN_mb, r_nv, r_mb, integration_prep):

    integration_prep.v_solution[0, :] = NN_nv.initcond[:NN_nv.network_Size]
    integration_prep.s_solution[0, :] = NN_nv.initcond[NN_nv.network_Size:NN_nv.network_Size*2]
    integration_prep.b_solution[0, :] = NN_mb.initcond[:2+NN_mb.body_SegCount]

    k = 0

    while r_nv.successful() and r_mb.successful() and k < integration_prep.nsteps - 1:

        # update vth
        integration_prep.vthmat[k, :] = NN_nv.compute_Vth(integration_prep.input_mat[k])

        # update muscle forces
        muscle_force_k = NN_mb.forward_Muscles(integration_prep.v_solution[k, :], integration_prep.vthmat[k, :])
        integration_prep.muscle_force[k, :] = muscle_force_k
        NN_mb.fR, NN_mb.fL = muscle_force_k[:NN_mb.body_SegCount-1], muscle_force_k[NN_mb.body_SegCount:-1]

        # compute proprioceptive fdb input
        NN_nv.input_FDB = NN_nv.proprioceptive_FDB(NN_mb, integration_prep.v_solution, integration_prep.s_solution, integration_prep.vthmat,
                                                   integration_prep.muscle_force, integration_prep.b_solution, k)

        # integrate nv and mb
        r_nv.integrate(r_nv.t + NN_nv.timescale)
        r_mb.integrate(r_mb.t + NN_nv.timescale)

        # update v, s, and body locs
        integration_prep.v_solution[k+1, :] = r_nv.y[:NN_nv.network_Size]
        integration_prep.s_solution[k+1, :] = r_nv.y[NN_nv.network_Size:NN_nv.network_Size*2]
        integration_prep.b_solution[k+1, :] = r_mb.y[:2+NN_mb.body_SegCount]

        k += 1

    x0, y0 = integration_prep.b_solution[:, 0], integration_prep.b_solution[:, 1]
    phi = integration_prep.b_solution[:, 2:26]

    x, y = b_sim.solve_xy(NN_mb, x0, y0, phi)
    x_post, y_post = b_sim.postprocess_xy(NN_mb, x, y)

    return {"v_solution" : integration_prep.v_solution,
            "s_solution": integration_prep.s_solution,
            "v_threshold" : integration_prep.vthmat,
            "muscle_force" : integration_prep.muscle_force,
            "x_solution" : x_post,
            "y_solution" : y_post,
            "phi": phi,
            "NN_nv_id": NN_nv.id,
            "NN_mb_id": NN_mb.id}

#####################################################################################################################################################
# MASTER FUNCTIONS (Julia) ##########################################################################################################################
#####################################################################################################################################################

def run_network_julia_ensemble(NN_nv_ens, NN_mb_ens, input_mat_ens, extv_mat_ens = False, stiffness_mb = False, maxiters_mb = 1e6, verbose_period = False, 
                               rtol_nv = 5e-6, atol_nv = 1e-3, rtol_mb = 2.5e-6, atol_mb = 1e-3):

    NN_nv_ens[0].forward_Network()
    NN_nv_ens[0].compute_Vth()
    NN_nv_ens[0].proprioceptive_FDB()
    NN_mb_ens[0].forward_Muscles()
    NN_mb_ens[0].forward_Body()

    vars_NN_nv_ens, vars_NN_mb_ens = [], []

    for ens_k in range(len(NN_nv_ens)):

        NN_nv, NN_mb = NN_nv_ens[ens_k], NN_mb_ens[ens_k]
        input_mat = utils.array_or_list(input_mat_ens, ens_k)

        nsteps = len(input_mat)
        tf = (nsteps - 1) * NN_nv.timescale
        timepoints = np.linspace(0, tf, nsteps)
    
        vars_NN_nv = vars(NN_nv)
        vars_NN_nv["nsteps"] = nsteps
        vars_NN_nv["tf"] = tf
        vars_NN_nv["timepoints"] = timepoints
        vars_NN_nv["input_mat"] = input_mat
        vars_NN_nv["input_FDB"] = np.zeros(NN_nv.network_Size)
        vars_NN_nv["id"] = ens_k

        if type(extv_mat_ens) != bool:

            extv_mat = utils.array_or_list(extv_mat_ens, ens_k)
            assert len(extv_mat) == len(input_mat)

            vars_NN_nv["extv_mat"] = extv_mat

        vars_NN_mb = vars(NN_mb)
        vars_NN_mb["timescale"] = NN_nv.timescale
        vars_NN_mb["fR"] = np.zeros(NN_mb.body_SegCount-1)
        vars_NN_mb["fL"] = np.zeros(NN_mb.body_SegCount-1)
        vars_NN_mb["stiffness"] = stiffness_mb
        vars_NN_mb["maxiters"] = maxiters_mb
        vars_NN_mb["id"] = ens_k

        vars_NN_nv_ens.append(vars_NN_nv)
        vars_NN_mb_ens.append(vars_NN_mb)

    ppc_solution_dict_ens = Main.run_network_ppc_ensemble(vars_NN_nv_ens, vars_NN_mb_ens, verbose_period, rtol_nv, atol_nv, rtol_mb, atol_mb)
    ppc_solution_dict_ens = utils.sort_process_ensemble_sols(ppc_solution_dict_ens, NN_mb_ens)

    return ppc_solution_dict_ens

def run_network_julia(NN_nv, NN_mb, input_mat, extv_mat = False, stiffness_mb = False, maxiters_mb = 1e6, verbose_period = False, 
                      rtol_nv = 5e-6, atol_nv = 1e-3, rtol_mb = 2.5e-6, atol_mb = 1e-3,
                      sensory_field = None, solver_backend = "cpu", gpu_vth_policy = "base"):

    NN_nv.forward_Network()
    NN_nv.compute_Vth()
    NN_nv.proprioceptive_FDB()
    NN_mb.forward_Muscles()
    NN_mb.forward_Body()

    nsteps = len(input_mat)
    tf = (nsteps - 1) * NN_nv.timescale
    timepoints = np.linspace(0, tf, nsteps)
    
    vars_NN_nv = vars(NN_nv)
    vars_NN_nv["nsteps"] = nsteps
    vars_NN_nv["tf"] = tf
    vars_NN_nv["timepoints"] = timepoints
    vars_NN_nv["input_mat"] = input_mat
    vars_NN_nv["input_FDB"] = np.zeros(NN_nv.network_Size)
    vars_NN_nv["id"] = 0
    if solver_backend not in ("cpu", "gpu"):
        raise ValueError(f"unknown solver backend: {solver_backend}")
    vars_NN_nv["solver_backend"] = solver_backend
    if gpu_vth_policy not in ("base", "frozen"):
        raise ValueError("invalid GPU Vth policy")
    vars_NN_nv["gpu_vth_policy"] = gpu_vth_policy

    from module.worm.PPC_Extension_Bridge.src.ppc_configure import configure_ppc_extensions
    (temporal_odor, cheng_awb, m1_adapter, reversal_adapter, m3_adapter, florman) = configure_ppc_extensions(
        vars_NN_nv, NN_nv, sensory_field, nsteps, Main)

    if type(extv_mat) != bool:

        vars_NN_nv["extv_mat"] = extv_mat

    vars_NN_mb = vars(NN_mb)
    vars_NN_mb["timescale"] = NN_nv.timescale
    vars_NN_mb["fR"] = np.zeros(NN_mb.body_SegCount-1)
    vars_NN_mb["fL"] = np.zeros(NN_mb.body_SegCount-1)
    vars_NN_mb["stiffness"] = stiffness_mb
    vars_NN_mb["maxiters"] = maxiters_mb
    vars_NN_mb["id"] = 0

    # Load CUDA before entering the Julia PPC function so that the solver does
    # not define CUDA dynamically inside a compiled Julia call (world-age error).
    if vars_NN_nv.get("solver_backend") == "gpu":
        Main.eval("using CUDA")
        if reversal_adapter is not None and gpu_vth_policy == "frozen":
            from pathlib import Path
            root = Path(__file__).resolve().parents[4]
            component = json.dumps(str(root / "module" / "worm" / "CUDA_Neural_ODE_Solver" / "src" / "frozen_vth.jl"))
            Main.eval(f'Base.include(Main, {component})')

    if reversal_adapter is not None:
        from pathlib import Path
        root = Path(__file__).resolve().parents[4]
        for folder in ('AVR14_AIB_RIM_Disinhibition', 'NMR1_AVA_Slow_Current_Hypothesis', 'AVA_TWK40_Leak_Hypothesis', 'RIM_State_Dependent_Locomotion_Hypothesis'):
            component = json.dumps(str(root / "module" / "worm" / folder / "src" / "ppc_current.jl"))
            Main.eval(f'Base.include(Main, {component})')

    from pathlib import Path
    root = Path(__file__).resolve().parents[4]
    ppc_components = ["module/worm/Project_2026_Odor_Sensory_Adapter/src/ppc_sensory_step.jl"]
    if temporal_odor is not None:
        ppc_components.append("module/worm/Tanimoto_2017_Temporal_Odor_Avoidance/src/ppc_step.jl")
    if cheng_awb is not None:
        ppc_components.append("module/worm/Cheng_2021_AWB_Intensity_Transduction/src/ppc_step.jl")
    if m1_adapter is not None:
        ppc_components.append("module/worm/Zou_2018_Decoding_Sensory_Input_by_Two_Glutamate_Receptors/src/ppc_step.jl")
        ppc_components.append("module/worm/Zou_2018_Decoding_Sensory_Input_by_Two_Glutamate_Receptors/src/chemical_replacement.jl")
    if m3_adapter is not None:
        ppc_components.append("module/worm/Kramer_2026_Neural_Sequences_Directed_Olfactory_Turning/src/ppc_step.jl")
    if florman is not None:
        ppc_components.append("module/worm/Florman_2022_Escape_Cotransmission/src/ppc_step.jl")
    for component in ppc_components:
        source = json.dumps(str(root / component))
        Main.eval(f'Base.include(Main, {source})')

    ppc_solution_dict = Main.run_network_ppc(vars_NN_nv, vars_NN_mb, verbose_period, rtol_nv, atol_nv, rtol_mb, atol_mb)

    x, y = b_sim.solve_xy(NN_mb, ppc_solution_dict["x0"], ppc_solution_dict["y0"], ppc_solution_dict["phi"])
    x_post, y_post = b_sim.postprocess_xy(NN_mb, x, y)

    ppc_solution_dict["x_solution_raw"] = x
    ppc_solution_dict["y_solution_raw"] = y
    ppc_solution_dict["x_solution"] = x_post
    ppc_solution_dict["y_solution"] = y_post

    return ppc_solution_dict

Main.eval("""

    function run_network_ppc_ensemble(NN_nv_ens, NN_mb_ens, verbose_period, rtol_nv, atol_nv, rtol_mb, atol_mb)

        GC.gc()

        NN_nv_ens, NN_mb_ens = construct_NN_ppc_ensemble(NN_nv_ens, NN_mb_ens)

        integration_prep_ens = prep_network_integration_ppc_ensemble(NN_nv_ens, NN_mb_ens)
        integrator_nv_ens, integrator_mb_ens = configure_ode_solver_ppc_ensemble(NN_nv_ens, NN_mb_ens, integration_prep_ens, rtol_nv, atol_nv, rtol_mb, atol_mb)

        ppc_solution_dict_ens = []

        Threads.@threads for ens_k = 1:size(NN_nv_ens)[1]

            ppc_solution_dict = integrate_ode_ppc(NN_nv_ens[ens_k], NN_mb_ens[ens_k], integration_prep_ens[ens_k], integrator_nv_ens[ens_k], integrator_mb_ens[ens_k], verbose_period)

            push!(ppc_solution_dict_ens, ppc_solution_dict)

            end
        
        return ppc_solution_dict_ens

    end

    function run_network_ppc(NN_nv, NN_mb, verbose_period, rtol_nv, atol_nv, rtol_mb, atol_mb)

        GC.gc()

        NN_nv, NN_mb = construct_NN_ppc(NN_nv, NN_mb)

        integration_prep = prep_network_integration_ppc(NN_nv, NN_mb)
        integrator_nv, integrator_mb = configure_ode_solver_ppc(NN_nv, NN_mb, integration_prep, rtol_nv, atol_nv, rtol_mb, atol_mb)

        ppc_solution_dict = integrate_ode_ppc(NN_nv, NN_mb, integration_prep, integrator_nv, integrator_mb, verbose_period)
        
        return ppc_solution_dict

    end

    """)

#####################################################################################################################################################
# PREPARATION FUNCTIONS (Julia) #####################################################################################################################
#####################################################################################################################################################

Main.eval("""

    function construct_NN_ppc_ensemble(NN_nv_ens, NN_mb_ens)

        NN_nv_nt_ens, NN_mb_nt_ens = [], []

        for ens_k = 1:size(NN_nv_ens)[1]

            NN_nv, NN_mb = construct_NN_ppc(NN_nv_ens[ens_k], NN_mb_ens[ens_k])

            push!(NN_nv_nt_ens, NN_nv)
            push!(NN_mb_nt_ens, NN_mb)

        end

        return NN_nv_nt_ens, NN_mb_nt_ens

    end

    function construct_NN_ppc(NN_nv, NN_mb)

        NN_nv["interp_i_Ext"] = LinearInterpolation(NN_nv["timepoints"], [NN_nv["input_mat"][i,:] for i in 1:size(NN_nv["input_mat"], 1)], extrapolation_bc = Line())

        if haskey(NN_nv, "extv_mat") == true

            NN_nv["interp_v_Ext"] = LinearInterpolation(NN_nv["timepoints"], [NN_nv["extv_mat"][i,:] for i in 1:size(NN_nv["extv_mat"], 1)], extrapolation_bc = Line())

        end

        NN_nv = (; (Symbol(k) => v for (k,v) in NN_nv)...)
        NN_mb = (; (Symbol(k) => v for (k,v) in NN_mb)...)

        return NN_nv, NN_mb

    end

#----------------------------------------------------------------------------------------------------------------------------------------------------

    function prep_network_integration_ppc_ensemble(NN_nv_ens, NN_mb_ens)

        integration_prep_ens = []

        for ens_k = 1:size(NN_nv_ens)[1]

            integration_prep = prep_network_integration_ppc(NN_nv_ens[ens_k], NN_mb_ens[ens_k])

            push!(integration_prep_ens, integration_prep)

        end

        return integration_prep_ens

    end

    function prep_network_integration_ppc(NN_nv, NN_mb)

        v_solution = zeros(NN_nv.nsteps, NN_nv.network_Size)
        s_solution = zeros(NN_nv.nsteps, NN_nv.network_Size)
        vthmat = zeros(NN_nv.nsteps, NN_nv.network_Size)

        muscle_force = zeros(NN_nv.nsteps, NN_mb.body_SegCount * 2)
        b_solution = zeros(NN_nv.nsteps, 2+NN_mb.body_SegCount)

        return (input_mat = NN_nv.input_mat,
                nsteps = NN_nv.nsteps,
                tf = NN_nv.tf,
                v_solution = v_solution,
                s_solution = s_solution,
                vthmat = vthmat,
                feedback_voltage_mV = zeros(NN_nv.nsteps, NN_nv.network_Size),
                muscle_force = muscle_force,
                b_solution = b_solution,
                environment_q = zeros(NN_nv.nsteps),
                environment_adaptation = zeros(NN_nv.nsteps),
                environment_ash_current = zeros(NN_nv.nsteps, 2),
                salt_nacl_mM = zeros(NN_nv.nsteps),
                salt_context_state = zeros(NN_nv.nsteps),
                salt_aser_release = zeros(NN_nv.nsteps),
                salt_aib_current_pA = zeros(NN_nv.nsteps),
                salt_dag_state = zeros(NN_nv.nsteps),
                salt_pkc_state = zeros(NN_nv.nsteps),
                salt_unc64_state = zeros(NN_nv.nsteps),
                salt_aiy_current_pA = zeros(NN_nv.nsteps),
                salt_smbd_current_pA = zeros(NN_nv.nsteps),
                salt_matsumoto_neck_angle_rad = fill(NaN, NN_nv.nsteps),
                salt_matsumoto_neck_velocity_rad_s = fill(NaN, NN_nv.nsteps),
                salt_matsumoto_phase_gate = fill(NaN, NN_nv.nsteps),
                salt_matsumoto_nacl_response = fill(NaN, NN_nv.nsteps),
                salt_matsumoto_activity = fill(NaN, NN_nv.nsteps),
                salt_matsumoto_base_activity = fill(NaN, NN_nv.nsteps),
                salt_matsumoto_activity_excess = fill(NaN, NN_nv.nsteps),
                environment_head_position_native = fill(NaN, NN_nv.nsteps, 2),
                sensory_path_cell_chemical_current_pA = zeros(NN_nv.nsteps, hasproperty(NN_nv, :env_pathway_cell_indices) ? length(NN_nv.env_pathway_cell_indices) : 0),
                sensory_path_cell_gap_current_pA = zeros(NN_nv.nsteps, hasproperty(NN_nv, :env_pathway_cell_indices) ? length(NN_nv.env_pathway_cell_indices) : 0),
                sensory_path_edge_current_pA = zeros(NN_nv.nsteps, hasproperty(NN_nv, :env_pathway_edge_indices) ? size(NN_nv.env_pathway_edge_indices, 1) : 0),
                tanimoto_awb_integrator_state = hasproperty(NN_nv, :tanimoto_temporal_odor_enabled) ? zeros(NN_nv.nsteps, length(NN_nv.tanimoto_awb_indices)) : zeros(NN_nv.nsteps, 0),
                tanimoto_awb_current_pA = hasproperty(NN_nv, :tanimoto_temporal_odor_enabled) ? zeros(NN_nv.nsteps, length(NN_nv.tanimoto_awb_indices)) : zeros(NN_nv.nsteps, 0),
                tanimoto_q_derivative_per_s = hasproperty(NN_nv, :tanimoto_temporal_odor_enabled) ? zeros(NN_nv.nsteps) : zeros(NN_nv.nsteps),
                cheng_awb_low_branch = zeros(NN_nv.nsteps, hasproperty(NN_nv, :cheng_awb_indices) ? length(NN_nv.cheng_awb_indices) : 0),
                cheng_awb_high_branch = zeros(NN_nv.nsteps, hasproperty(NN_nv, :cheng_awb_indices) ? length(NN_nv.cheng_awb_indices) : 0),
                cheng_awb_current_pA = zeros(NN_nv.nsteps, hasproperty(NN_nv, :cheng_awb_indices) ? length(NN_nv.cheng_awb_indices) : 0),
                m1_glr1 = hasproperty(NN_nv, :m1_glr_enabled) ? zeros(NN_nv.nsteps, length(NN_nv.m1_source_indices)) : zeros(NN_nv.nsteps, 0),
                m1_glr5 = hasproperty(NN_nv, :m1_glr_enabled) ? zeros(NN_nv.nsteps, length(NN_nv.m1_source_indices)) : zeros(NN_nv.nsteps, 0),
                m1_original_edge_current_pA = hasproperty(NN_nv, :m1_glr_enabled) ? zeros(NN_nv.nsteps, length(NN_nv.m1_source_indices)) : zeros(NN_nv.nsteps, 0),
                m1_replaced_edge_current_pA = hasproperty(NN_nv, :m1_glr_enabled) ? zeros(NN_nv.nsteps, length(NN_nv.m1_source_indices)) : zeros(NN_nv.nsteps, 0),
                florman_tyramine = zeros(NN_nv.nsteps),
                florman_flp18 = zeros(NN_nv.nsteps),
                florman_avb_current_pA = zeros(NN_nv.nsteps),
                reversal_avr14_state = zeros(NN_nv.nsteps, hasproperty(NN_nv, :avr14_source_indices) ? length(NN_nv.avr14_source_indices) : 0),
                reversal_nmr1_state = zeros(NN_nv.nsteps, hasproperty(NN_nv, :nmr1_source_indices) ? length(NN_nv.nmr1_source_indices) : 0),
                reversal_rim_state = zeros(NN_nv.nsteps),
                reversal_external_current_pA = zeros(NN_nv.nsteps, NN_nv.network_Size),
                reversal_avr14_edge_current_pA = zeros(NN_nv.nsteps, hasproperty(NN_nv, :avr14_source_indices) ? length(NN_nv.avr14_source_indices) : 0),
                reversal_nmr1_edge_current_pA = zeros(NN_nv.nsteps, hasproperty(NN_nv, :nmr1_source_indices) ? length(NN_nv.nmr1_source_indices) : 0))

    end

#----------------------------------------------------------------------------------------------------------------------------------------------------

    function configure_ode_solver_ppc_ensemble(NN_nv_ens, NN_mb_ens, integration_prep_ens, rtol_nv, atol_nv, rtol_mb, atol_mb)

        integrator_nv_ens, integrator_mb_ens = [], []

        for ens_k = 1:size(NN_nv_ens)[1]

            integrator_nv, integrator_mb = configure_ode_solver_ppc(NN_nv_ens[ens_k], NN_mb_ens[ens_k], integration_prep_ens[ens_k], rtol_nv, atol_nv, rtol_mb, atol_mb)

            push!(integrator_nv_ens, integrator_nv)
            push!(integrator_mb_ens, integrator_mb)

        end

        return integrator_nv_ens, integrator_mb_ens

    end

    function configure_ode_solver_ppc(NN_nv, NN_mb, integration_prep, rtol_nv, atol_nv, rtol_mb, atol_mb)  

        if hasproperty(NN_nv, :solver_backend) && NN_nv.solver_backend == "gpu"
            if !isdefined(Main, :CUDA)
                Core.eval(Main, :(using CUDA))
            end
            CUDA.functional() || error("CUDA solver requested, but CUDA.functional() is false on this node")
            # Keep interpolation objects, strings, and other host-only metadata
            # out of the device parameter. CUDA kernels only need these numeric
            # arrays for the base Cook membrane/gate equations.
            gpu_nv = (
                network_Size = NN_nv.network_Size,
                input_FDB = CUDA.CuArray(Array(NN_nv.input_FDB)),
                neuron_Linear = CUDA.CuArray(Array(NN_nv.neuron_Linear)),
                neuron_Chemical = CUDA.CuArray(Array(NN_nv.neuron_Chemical)),
                neuron_C = CUDA.CuArray(Array(NN_nv.neuron_C)),
                network_Electrical = CUDA.CuArray(Array(NN_nv.network_Electrical)),
                network_Chemical = CUDA.CuArray(Array(NN_nv.network_Chemical)),
                gpu_solver_enabled = true,
                gpu_external_current = CUDA.CuArray(zeros(NN_nv.network_Size)),
                gpu_internal_current = CUDA.CuArray(zeros(NN_nv.network_Size)),
                gpu_threshold = CUDA.CuArray(zeros(NN_nv.network_Size)))
            if hasproperty(NN_nv, :m1_glr_enabled) && NN_nv.m1_glr_enabled
                src, dst = Int.(Array(NN_nv.m1_source_indices)), Int.(Array(NN_nv.m1_target_indices))
                edge_count = length(src)
                target_map = zeros(Float64, NN_nv.network_Size, edge_count)
                for j in eachindex(src)
                    target_map[dst[j], j] = 1.0
                end
                n = NN_nv.network_Size
                channel_count = size(NN_nv.network_Chemical, 1)
                channel_count == 2 || error("expected Cook chemical tensor channels [conductance, reversal], got $channel_count")
                current_indices = 1 .+ channel_count .* (dst .- 1) .+ channel_count*n .* (src .- 1)
                reversal_indices = 2 .+ channel_count .* (dst .- 1) .+ channel_count*n .* (src .- 1)
                host_chemical = Array(NN_nv.network_Chemical)
                expected_g = [NN_nv.network_Chemical[1, dst[j], src[j]] for j in eachindex(src)]
                expected_erev = [NN_nv.network_Chemical[2, dst[j], src[j]] for j in eachindex(src)]
                all(isapprox.(host_chemical[current_indices], expected_g; atol=0.0, rtol=1e-12)) ||
                    error("CUDA receptor conductance indices do not match Cook ASH edge order")
                all(isapprox.(host_chemical[reversal_indices], expected_erev; atol=0.0, rtol=1e-12)) ||
                    error("CUDA receptor reversal indices do not match Cook ASH edge order")
                gpu_nv = merge(gpu_nv, (
                    m1_glr_enabled = true,
                    m1_source_indices = CUDA.CuArray(src),
                    m1_target_indices = CUDA.CuArray(dst),
                    m1_current_linear_indices = CUDA.CuArray(current_indices),
                    m1_erev_linear_indices = CUDA.CuArray(reversal_indices),
                    m1_target_map = CUDA.CuArray(target_map),
                    m1_glr1_weight = CUDA.CuArray(Array(NN_nv.m1_glr1_weight)),
                    m1_glr5_weight = CUDA.CuArray(Array(NN_nv.m1_glr5_weight)),
                    m1_glr1_state = CUDA.CuArray(zeros(edge_count)),
                    m1_glr5_state = CUDA.CuArray(zeros(edge_count))))
            end
            r_nv = ODEProblem(forward_Network!, CUDA.CuArray(Array(NN_nv.initcond)),
                              (0, integration_prep.tf), gpu_nv)
            integrator_nv = init(r_nv, Tsit5(), reltol = rtol_nv, abstol = atol_nv,
                                 save_everystep = false, dtmax = NN_nv.timescale)
        else
            NN_nv = merge(NN_nv, (gpu_solver_enabled = false,))
            r_nv = ODEProblem(forward_Network!, NN_nv.initcond, (0, integration_prep.tf), NN_nv)
            integrator_nv = init(r_nv, CVODE_BDF(), reltol = rtol_nv, abstol = atol_nv, save_everystep = false)
        end
        r_mb = ODEProblem(forward_Body!, NN_mb.initcond, (0, integration_prep.tf), NN_mb)

        if NN_mb.stiffness == true

            integrator_mb = init(r_mb, TRBDF2(autodiff=false), reltol = rtol_mb, abstol = atol_mb, save_everystep = false, maxiters = NN_mb.maxiters)

        else

            integrator_mb = init(r_mb, Tsit5(), reltol = rtol_mb, abstol = atol_mb, save_everystep = false, maxiters = NN_mb.maxiters)

        end

        return integrator_nv, integrator_mb

    end

#----------------------------------------------------------------------------------------------------------------------------------------------------

    function integrate_ode_ppc(NN_nv, NN_mb, integration_prep, integrator_nv, integrator_mb, verbose_period)

        integration_prep.v_solution[1, :] = NN_nv.initcond[1:NN_nv.network_Size]
        integration_prep.s_solution[1, :] = NN_nv.initcond[NN_nv.network_Size+1:NN_nv.network_Size*2]
        integration_prep.b_solution[1, :] = NN_mb.initcond[1:2+NN_mb.body_SegCount]

        milestone = Int(round(integration_prep.nsteps * verbose_period))

        k = 1

        while k < integration_prep.nsteps

            i_ext_step = copy(integration_prep.input_mat[k, :])
            reversal_current = zeros(NN_nv.network_Size)
            if hasproperty(NN_nv, :reversal_modules)
                if "avr14" in NN_nv.reversal_modules
                    reversal_avr14_current!(NN_nv, integration_prep, k, reversal_current)
                end
                if "nmr1" in NN_nv.reversal_modules
                    reversal_nmr1_current!(NN_nv, integration_prep, k, reversal_current)
                end
                if "twk40" in NN_nv.reversal_modules
                    reversal_twk40_current!(NN_nv, integration_prep, k, reversal_current)
                end
                if "rim_state" in NN_nv.reversal_modules
                    reversal_rim_state_current!(NN_nv, integration_prep, k, reversal_current)
                end
                integration_prep.reversal_external_current_pA[k, :] .= reversal_current
                if NN_nv.solver_backend != "gpu"
                    i_ext_step .+= reversal_current
                end
            end
            if hasproperty(NN_nv, :tanimoto_temporal_odor_enabled) && NN_nv.tanimoto_temporal_odor_enabled
                fill!(NN_nv.tanimoto_awb_external_current, 0.0)
            end
            if hasproperty(NN_nv, :florman_enabled) && NN_nv.florman_enabled
                florman_ppc_step!(NN_nv, integration_prep, k, i_ext_step)
            end
            if hasproperty(NN_nv, :m3_saa_smd_enabled) && NN_nv.m3_saa_smd_enabled
                m3_ppc_step!(NN_nv, integration_prep, k, i_ext_step)
            end
            if hasproperty(NN_nv, :m1_glr_enabled) && NN_nv.m1_glr_enabled
                m1_ppc_step!(NN_nv, integration_prep, k)
            end
            i_ext_step, i_ext_threshold = odor_ppc_sensory_step!(NN_nv, NN_mb, integration_prep, k, i_ext_step)

            if NN_nv.solver_backend == "gpu" && NN_nv.gpu_vth_policy == "frozen" && hasproperty(NN_nv, :reversal_modules)
                integration_prep.vthmat[k, :] = gpu_frozen_reversal_vth(NN_nv, integration_prep, k, i_ext_threshold)
            else
                integration_prep.vthmat[k, :] = compute_Vth(NN_nv, i_ext_threshold)
            end

            muscle_force_k = forward_Muscles(NN_mb, integration_prep.v_solution[k, :], integration_prep.vthmat[k, :])
            if hasproperty(NN_nv, :florman_enabled) && NN_nv.florman_enabled
                florman_apply_muscle_force!(NN_nv, integration_prep, k, muscle_force_k)
            end
            integration_prep.muscle_force[k, :] = muscle_force_k
            NN_mb.fR[:], NN_mb.fL[:] = muscle_force_k[1:NN_mb.body_SegCount-1], muscle_force_k[NN_mb.body_SegCount+1:end-1]

            NN_nv.input_FDB[:] .= proprioceptive_FDB(NN_nv, NN_mb, integration_prep.v_solution, integration_prep.s_solution, integration_prep.vthmat, 
                                                 integration_prep.muscle_force, integration_prep.b_solution, k)
            integration_prep.feedback_voltage_mV[k, :] .= NN_nv.input_FDB

            if hasproperty(NN_nv, :env_pathway_cell_indices) && !isempty(NN_nv.env_pathway_cell_indices)
                v_step = integration_prep.v_solution[k, :]
                s_step = integration_prep.s_solution[k, :]
                chem_in = -fwd_i_Chemical(NN_nv, v_step, s_step)
                gap_in = -fwd_i_Electrical(NN_nv, v_step)
                integration_prep.sensory_path_cell_chemical_current_pA[k, :] .= chem_in[NN_nv.env_pathway_cell_indices]
                integration_prep.sensory_path_cell_gap_current_pA[k, :] .= gap_in[NN_nv.env_pathway_cell_indices]
                for edge_i in axes(NN_nv.env_pathway_edge_indices, 1)
                    src, dst = NN_nv.env_pathway_edge_indices[edge_i, 1], NN_nv.env_pathway_edge_indices[edge_i, 2]
                    g = NN_nv.network_Chemical[1, dst, src]
                    erev = NN_nv.network_Chemical[2, dst, src]
                    integration_prep.sensory_path_edge_current_pA[k, edge_i] = g * s_step[src] * (erev - v_step[dst])
                end
            end

            if hasproperty(integrator_nv.p, :gpu_solver_enabled) && integrator_nv.p.gpu_solver_enabled
                # The 10 ms PPC controller composes every external drive on
                # the host. Upload that final vector once per coupling step;
                # neural state integration itself stays resident on CUDA.
                copyto!(integrator_nv.p.gpu_external_current, i_ext_step)
                copyto!(integrator_nv.p.gpu_internal_current, reversal_current)
                copyto!(integrator_nv.p.gpu_threshold, integration_prep.vthmat[k, :])
                copyto!(integrator_nv.p.input_FDB, NN_nv.input_FDB)
                if hasproperty(NN_nv, :m1_glr_enabled) && NN_nv.m1_glr_enabled
                    copyto!(integrator_nv.p.m1_glr1_state, NN_nv.m1_glr1_state)
                    copyto!(integrator_nv.p.m1_glr5_state, NN_nv.m1_glr5_state)
                end
            end

            step!(integrator_nv, NN_nv.timescale, true)
            step!(integrator_mb, NN_mb.timescale, true)

            u_nv_host = integrator_nv.p.gpu_solver_enabled ? Array(integrator_nv.u) : integrator_nv.u
            integration_prep.v_solution[k+1, :] = u_nv_host[1:NN_nv.network_Size]
            integration_prep.s_solution[k+1, :] = u_nv_host[NN_nv.network_Size+1:NN_nv.network_Size*2]
            integration_prep.b_solution[k+1, :] = integrator_mb.u[1:2+NN_mb.body_SegCount]

            if verbose_period != 0

                print_progress(NN_nv.id, k, milestone, integration_prep.nsteps, verbose_period)

            end

            k += 1

        end

        odor_ppc_finalize!(NN_nv, NN_mb, integration_prep)

        x0, y0 = integration_prep.b_solution[:, 1], integration_prep.b_solution[:, 2]
        phi = integration_prep.b_solution[:, 3:end]

        return Dict([("v_solution", integration_prep.v_solution)
                     ("s_solution", integration_prep.s_solution)
                     ("v_threshold", integration_prep.vthmat)
                     ("feedback_voltage_mV", integration_prep.feedback_voltage_mV)
                     ("muscle_force", integration_prep.muscle_force)
                     ("environment_q", integration_prep.environment_q)
                     ("environment_adaptation", integration_prep.environment_adaptation)
                     ("environment_ash_current", integration_prep.environment_ash_current)
                     ("salt_nacl_mM", integration_prep.salt_nacl_mM)
                     ("salt_context_state", integration_prep.salt_context_state)
                     ("salt_aser_release", integration_prep.salt_aser_release)
                     ("salt_aib_current_pA", integration_prep.salt_aib_current_pA)
                     ("salt_dag_state", integration_prep.salt_dag_state)
                     ("salt_pkc_state", integration_prep.salt_pkc_state)
                     ("salt_unc64_state", integration_prep.salt_unc64_state)
                     ("salt_aiy_current_pA", integration_prep.salt_aiy_current_pA)
                     ("salt_smbd_current_pA", integration_prep.salt_smbd_current_pA)
                     ("salt_matsumoto_neck_angle_rad", integration_prep.salt_matsumoto_neck_angle_rad)
                     ("salt_matsumoto_neck_velocity_rad_s", integration_prep.salt_matsumoto_neck_velocity_rad_s)
                     ("salt_matsumoto_phase_gate", integration_prep.salt_matsumoto_phase_gate)
                     ("salt_matsumoto_nacl_response", integration_prep.salt_matsumoto_nacl_response)
                     ("salt_matsumoto_activity", integration_prep.salt_matsumoto_activity)
                     ("salt_matsumoto_base_activity", integration_prep.salt_matsumoto_base_activity)
                     ("salt_matsumoto_activity_excess", integration_prep.salt_matsumoto_activity_excess)
                     ("environment_head_position_native", integration_prep.environment_head_position_native)
                     ("sensory_path_cell_chemical_current_pA", integration_prep.sensory_path_cell_chemical_current_pA)
                     ("sensory_path_cell_gap_current_pA", integration_prep.sensory_path_cell_gap_current_pA)
                     ("sensory_path_edge_current_pA", integration_prep.sensory_path_edge_current_pA)
                     ("tanimoto_awb_integrator_state", integration_prep.tanimoto_awb_integrator_state)
                     ("tanimoto_awb_current_pA", integration_prep.tanimoto_awb_current_pA)
                     ("tanimoto_q_derivative_per_s", integration_prep.tanimoto_q_derivative_per_s)
                     ("cheng_awb_low_branch", integration_prep.cheng_awb_low_branch)
                     ("cheng_awb_high_branch", integration_prep.cheng_awb_high_branch)
                     ("cheng_awb_current_pA", integration_prep.cheng_awb_current_pA)
                     ("m1_glr1", integration_prep.m1_glr1)
                     ("m1_glr5", integration_prep.m1_glr5)
                     ("m1_original_edge_current_pA", integration_prep.m1_original_edge_current_pA)
                     ("m1_replaced_edge_current_pA", integration_prep.m1_replaced_edge_current_pA)
                     ("florman_tyramine", integration_prep.florman_tyramine)
                     ("florman_flp18", integration_prep.florman_flp18)
                     ("florman_avb_current_pA", integration_prep.florman_avb_current_pA)
                     ("reversal_avr14_state", integration_prep.reversal_avr14_state)
                     ("reversal_nmr1_state", integration_prep.reversal_nmr1_state)
                     ("reversal_rim_state", integration_prep.reversal_rim_state)
                     ("reversal_external_current_pA", integration_prep.reversal_external_current_pA)
                     ("reversal_avr14_edge_current_pA", integration_prep.reversal_avr14_edge_current_pA)
                     ("reversal_nmr1_edge_current_pA", integration_prep.reversal_nmr1_edge_current_pA)
                     ("solver_metadata", integrator_nv.p.gpu_solver_enabled ?
                         Dict("backend" => "CUDA.jl GPU neural Tsit5 + CPU body Tsit5",
                              "device" => string(CUDA.device()),
                              "cuda_jl_version" => string(pkgversion(CUDA))) :
                         Dict("backend" => "CPU CVODE_BDF neural + CPU body Tsit5"))
                     ("x0", x0)
                     ("y0", y0)
                     ("phi", phi)
                     ("NN_nv_id", NN_nv.id)
                     ("NN_mb_id", NN_mb.id)])

    end

    """)
