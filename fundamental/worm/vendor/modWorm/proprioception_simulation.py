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
                      sensory_field = None, solver_backend = "cpu"):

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

    if sensory_field is not None:
        if not sensory_field.get("enabled", False):
            raise ValueError("sensory_field must be omitted or enabled")
        vars_NN_nv["env_sensory_enabled"] = True
        vars_NN_nv["env_sensory_current"] = np.zeros(NN_nv.network_Size)
        vars_NN_nv["env_sensory_indices"] = np.asarray(sensory_field["indices"], dtype=int) + 1
        vars_NN_nv["env_threshold_includes_sensory"] = bool(
            sensory_field.get("include_sensory_in_threshold", True))
        vars_NN_nv["env_sensory_current_scale"] = float(sensory_field.get("current_scale", 1.0))
        vars_NN_nv["env_pathway_cell_indices"] = np.asarray(
            sensory_field.get("pathway_cell_indices", []), dtype=int) + 1
        vars_NN_nv["env_pathway_edge_indices"] = np.asarray(
            sensory_field.get("pathway_edge_indices", []), dtype=int).reshape((-1, 2)) + 1
        vars_NN_nv["env_sensory_replay"] = "replay_current_pA" in sensory_field
        if vars_NN_nv["env_sensory_replay"]:
            for key in ("replay_current_pA", "replay_q", "replay_adaptation"):
                arr = np.asarray(sensory_field[key], dtype=float)
                if arr.shape[0] != nsteps:
                    raise ValueError(f"{key} length does not match PPC steps")
                vars_NN_nv[f"env_{key}"] = arr
        adapter_path = sensory_field.get("adapter_module_path")
        if adapter_path:
            source = json.dumps(str(adapter_path))
            Main.eval(f'if !isdefined(Main, :OdorSensoryComponents); Base.include(Main, {source}); end')
            vars_NN_nv["env_use_odor_sensory_components"] = True
        else:
            vars_NN_nv["env_use_odor_sensory_components"] = False
        for key in ("gain_pA", "tau_s", "alpha", "normal_x", "normal_y",
                    "boundary_native", "width_native"):
            vars_NN_nv[f"env_{key}"] = float(sensory_field[key])
    temporal_odor = getattr(NN_nv, "tanimoto_temporal_odor_adapter", None)
    if temporal_odor is not None:
        vars_NN_nv["tanimoto_temporal_odor_enabled"] = bool(temporal_odor["enabled"])
        vars_NN_nv["tanimoto_awb_indices"] = np.asarray(temporal_odor["awb_indices"], dtype=int) + 1
        vars_NN_nv["tanimoto_awb_tau_s"] = float(temporal_odor["tau_s"])
        vars_NN_nv["tanimoto_awb_gain_pA"] = float(temporal_odor["gain_pA"])
        vars_NN_nv["tanimoto_q_span"] = float(temporal_odor["q_span"])
        vars_NN_nv["tanimoto_awb_current_scale"] = float(temporal_odor.get("current_scale", 1.0))
        vars_NN_nv["tanimoto_awb_external_current"] = np.zeros(NN_nv.network_Size)
        component_path = json.dumps(str(temporal_odor["component_path"]))
        Main.eval(f'if !isdefined(Main, :TanimotoTemporalOdor); Base.include(Main, {component_path}); end')

    cheng_awb = getattr(NN_nv, "cheng_awb_intensity_adapter", None)
    if cheng_awb is not None:
        vars_NN_nv["cheng_awb_intensity_enabled"] = bool(cheng_awb["enabled"])
        vars_NN_nv["cheng_awb_indices"] = np.asarray(cheng_awb["awb_indices"], dtype=int) + 1
        vars_NN_nv["cheng_awb_gain_pA"] = float(cheng_awb["gain_pA"])
        vars_NN_nv["cheng_awb_q_midpoint"] = float(cheng_awb["q_midpoint"])
        vars_NN_nv["cheng_awb_slope_per_q"] = float(cheng_awb["slope_per_q"])
        vars_NN_nv["cheng_awb_external_current"] = np.zeros(NN_nv.network_Size)
        component_path = json.dumps(str(cheng_awb["component_path"]))
        Main.eval(f'if !isdefined(Main, :ChengAWBIntensity); Base.include(Main, {component_path}); end')

    m1_adapter = getattr(NN_nv, "m1_adapter", None)
    if m1_adapter is not None:
        vars_NN_nv["m1_glr_enabled"] = bool(m1_adapter["enabled"])
        vars_NN_nv["m1_source_indices"] = np.asarray(m1_adapter["source_indices"], dtype=int) + 1
        vars_NN_nv["m1_target_indices"] = np.asarray(m1_adapter["target_indices"], dtype=int) + 1
        vars_NN_nv["m1_glr1_state"] = np.zeros(len(m1_adapter["source_indices"]))
        vars_NN_nv["m1_glr5_state"] = np.zeros(len(m1_adapter["source_indices"]))
        vars_NN_nv["m1_glr1_tau_s"] = float(m1_adapter.get("glr1_tau_s", 0.15))
        vars_NN_nv["m1_glr5_tau_s"] = float(m1_adapter.get("glr5_tau_s", 1.5))
        vars_NN_nv["m1_glr1_weight"] = float(m1_adapter.get("glr1_weight", 0.7))
        vars_NN_nv["m1_glr5_weight"] = float(m1_adapter.get("glr5_weight", 0.3))
        vars_NN_nv["m1_glr1_mode"] = str(m1_adapter.get("glr1_mode", "thresholded"))

    m3_adapter = getattr(NN_nv, "m3_adapter", None)
    if m3_adapter is not None:
        vars_NN_nv["m3_saa_smd_enabled"] = bool(m3_adapter["enabled"])
        for key in ("saa_dorsal_indices", "saa_ventral_indices", "smd_dorsal_indices", "smd_ventral_indices"):
            vars_NN_nv[f"m3_{key}"] = np.asarray(m3_adapter[key], dtype=int) + 1
        vars_NN_nv["m3_gain_pA"] = float(m3_adapter["gain_pA"])

    florman = getattr(NN_nv, "florman_adapter", None)
    if florman is not None:
        vars_NN_nv["florman_enabled"] = bool(florman["enabled"])
        vars_NN_nv["florman_external_current"] = np.zeros(NN_nv.network_Size)
        for key in ("rim_indices", "ava_indices", "avb_indices"):
            vars_NN_nv[f"florman_{key}"] = np.asarray(florman[key], dtype=int) + 1
        for key in ("tyramine_tau_s", "flp18_tau_s", "avb_current_gain_pA", "muscle_force_gain"):
            vars_NN_nv[f"florman_{key}"] = float(florman[key])

    if type(extv_mat) != bool:

        vars_NN_nv["extv_mat"] = extv_mat

    vars_NN_mb = vars(NN_mb)
    vars_NN_mb["timescale"] = NN_nv.timescale
    vars_NN_mb["fR"] = np.zeros(NN_mb.body_SegCount-1)
    vars_NN_mb["fL"] = np.zeros(NN_mb.body_SegCount-1)
    vars_NN_mb["stiffness"] = stiffness_mb
    vars_NN_mb["maxiters"] = maxiters_mb
    vars_NN_mb["id"] = 0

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
                muscle_force = muscle_force,
                b_solution = b_solution,
                environment_q = zeros(NN_nv.nsteps),
                environment_adaptation = zeros(NN_nv.nsteps),
                environment_ash_current = zeros(NN_nv.nsteps, 2),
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
                florman_avb_current_pA = zeros(NN_nv.nsteps))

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
                gpu_threshold = CUDA.CuArray(zeros(NN_nv.network_Size)))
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
            if hasproperty(NN_nv, :tanimoto_temporal_odor_enabled) && NN_nv.tanimoto_temporal_odor_enabled
                fill!(NN_nv.tanimoto_awb_external_current, 0.0)
            end
            if hasproperty(NN_nv, :florman_enabled) && NN_nv.florman_enabled
                rim_drive = clamp(mean(integration_prep.s_solution[k, NN_nv.florman_rim_indices]), 0.0, 1.0)
                ava_drive = clamp(mean(integration_prep.s_solution[k, NN_nv.florman_ava_indices]), 0.0, 1.0)
                integration_prep.florman_tyramine[k+1] = integration_prep.florman_tyramine[k] + NN_nv.timescale / NN_nv.florman_tyramine_tau_s * (rim_drive - integration_prep.florman_tyramine[k])
                peptide_drive = max(rim_drive, ava_drive)
                integration_prep.florman_flp18[k+1] = integration_prep.florman_flp18[k] + NN_nv.timescale / NN_nv.florman_flp18_tau_s * (peptide_drive - integration_prep.florman_flp18[k])
                avb_current = -NN_nv.florman_avb_current_gain_pA * integration_prep.florman_tyramine[k]
                integration_prep.florman_avb_current_pA[k] = avb_current
                for cell_index in NN_nv.florman_avb_indices
                    NN_nv.florman_external_current[cell_index] = avb_current
                    i_ext_step[cell_index] += avb_current
                end
            end
            if hasproperty(NN_nv, :m3_saa_smd_enabled) && NN_nv.m3_saa_smd_enabled
                saa_d = clamp.(integration_prep.s_solution[k, NN_nv.m3_saa_dorsal_indices], 0.0, 1.0)
                saa_v = clamp.(integration_prep.s_solution[k, NN_nv.m3_saa_ventral_indices], 0.0, 1.0)
                saa_drive = mean(saa_d) - mean(saa_v)
                i_ext_step[NN_nv.m3_smd_dorsal_indices] .+= NN_nv.m3_gain_pA * saa_drive
                i_ext_step[NN_nv.m3_smd_ventral_indices] .-= NN_nv.m3_gain_pA * saa_drive
            end
            if hasproperty(NN_nv, :m1_glr_enabled) && NN_nv.m1_glr_enabled
                for j in eachindex(NN_nv.m1_source_indices)
                    src, dst = NN_nv.m1_source_indices[j], NN_nv.m1_target_indices[j]
                    drive = clamp(integration_prep.s_solution[k, src], 0.0, 1.0)
                    glr1_target = NN_nv.m1_glr1_mode == "linear_gate" ? drive : drive / (0.25 + drive)
                    glr5_target = drive^2 / (0.65^2 + drive^2)
                    integration_prep.m1_glr1[k+1, j] = integration_prep.m1_glr1[k, j] + NN_nv.timescale / NN_nv.m1_glr1_tau_s * (glr1_target - integration_prep.m1_glr1[k, j])
                    integration_prep.m1_glr5[k+1, j] = integration_prep.m1_glr5[k, j] + NN_nv.timescale / NN_nv.m1_glr5_tau_s * (glr5_target - integration_prep.m1_glr5[k, j])
                    g = NN_nv.network_Chemical[1, dst, src]
                    erev = NN_nv.network_Chemical[2, dst, src]
                    receptor_open = NN_nv.m1_glr1_weight * integration_prep.m1_glr1[k, j] + NN_nv.m1_glr5_weight * integration_prep.m1_glr5[k, j]
                    integration_prep.m1_original_edge_current_pA[k, j] = g * integration_prep.s_solution[k, src] * (integration_prep.v_solution[k, dst] - erev)
                    integration_prep.m1_replaced_edge_current_pA[k, j] = g * receptor_open * integration_prep.v_solution[k, dst]
                end
                NN_nv.m1_glr1_state .= integration_prep.m1_glr1[k, :]
                NN_nv.m1_glr5_state .= integration_prep.m1_glr5[k, :]
            end
            if hasproperty(NN_nv, :env_sensory_enabled) && NN_nv.env_sensory_enabled
                if NN_nv.env_sensory_replay
                    q = NN_nv.env_replay_q[k]
                    b = NN_nv.env_replay_adaptation[k]
                    current_l, current_r = NN_nv.env_replay_current_pA[k, 1], NN_nv.env_replay_current_pA[k, 2]
                else
                    # Sample the live, unsmoothed PPC body state at this coupling step.
                    body = integration_prep.b_solution[k, :]
                    body_x, body_y = solve_xy_single(NN_mb, body[1], body[2], body[3:end])
                    integration_prep.environment_head_position_native[k, 1] = body_x[1]
                    integration_prep.environment_head_position_native[k, 2] = body_y[1]
                    if NN_nv.env_use_odor_sensory_components
                        q = OdorSensoryComponents.native_field(body_x[1], body_y[1];
                            width_native=NN_nv.env_width_native,
                            normal=(NN_nv.env_normal_x, NN_nv.env_normal_y),
                            boundary_native=NN_nv.env_boundary_native)
                        previous_q = k == 1 ? 0.0 : integration_prep.environment_q[k-1]
                        previous_b = k == 1 ? 0.0 : integration_prep.environment_adaptation[k-1]
                        b = OdorSensoryComponents.adaptation_step(previous_q, previous_b,
                            NN_nv.timescale; tau=NN_nv.env_tau_s)
                        current = OdorSensoryComponents.odor_sense(q, b,
                            NN_nv.env_gain_pA; alpha=NN_nv.env_alpha)
                    else
                        qz = (NN_nv.env_normal_x * body_x[1] + NN_nv.env_normal_y * body_y[1] - NN_nv.env_boundary_native) / NN_nv.env_width_native
                        q = 1.0 / (1.0 + exp(-clamp(qz, -60.0, 60.0)))
                        b = k == 1 ? 0.0 : integration_prep.environment_adaptation[k-1] + NN_nv.timescale * (integration_prep.environment_q[k-1] - integration_prep.environment_adaptation[k-1]) / NN_nv.env_tau_s
                        current = NN_nv.env_gain_pA * max(q - NN_nv.env_alpha * b, 0.0)
                    end
                    current_l, current_r = current, current
                end
                current_l *= NN_nv.env_sensory_current_scale
                current_r *= NN_nv.env_sensory_current_scale
                fill!(NN_nv.env_sensory_current, 0.0)
                NN_nv.env_sensory_current[NN_nv.env_sensory_indices[1]] = current_l
                NN_nv.env_sensory_current[NN_nv.env_sensory_indices[2]] = current_r
                if hasproperty(NN_nv, :tanimoto_temporal_odor_enabled) && NN_nv.tanimoto_temporal_odor_enabled
                    # Source-informed AWB sensory-history hypothesis: integrate
                    # negative d(q)/dt with leak, then inject only at AWBL/R.
                    # The q-to-current mapping is explicit and uncalibrated.
                    previous_q = k == 1 ? q : integration_prep.environment_q[k-1]
                    previous_state = k == 1 ? 0.0 : integration_prep.tanimoto_awb_integrator_state[k-1, 1]
                    awb_state = TanimotoTemporalOdor.leaky_decrease_step(previous_state,
                        previous_q, q, NN_nv.timescale, NN_nv.tanimoto_awb_tau_s;
                        q_span=NN_nv.tanimoto_q_span)
                    awb_current = TanimotoTemporalOdor.awb_current(awb_state, NN_nv.tanimoto_awb_gain_pA) * NN_nv.tanimoto_awb_current_scale
                    integration_prep.tanimoto_q_derivative_per_s[k] = (q - previous_q) / NN_nv.timescale
                    for j in eachindex(NN_nv.tanimoto_awb_indices)
                        integration_prep.tanimoto_awb_integrator_state[k, j] = awb_state
                        integration_prep.tanimoto_awb_current_pA[k, j] = awb_current
                        i_ext_step[NN_nv.tanimoto_awb_indices[j]] += awb_current
                        NN_nv.tanimoto_awb_external_current[NN_nv.tanimoto_awb_indices[j]] = awb_current
                    end
                end
                if hasproperty(NN_nv, :cheng_awb_intensity_enabled) && NN_nv.cheng_awb_intensity_enabled
                    # Cheng et al. reported opposite AWB currents at low vs
                    # high IAA. Mapping W-N03 q and pA gain are hypotheses.
                    low_branch, high_branch, awb_current = ChengAWBIntensity.current(q,
                        NN_nv.cheng_awb_gain_pA, NN_nv.cheng_awb_q_midpoint,
                        NN_nv.cheng_awb_slope_per_q)
                    for j in eachindex(NN_nv.cheng_awb_indices)
                        integration_prep.cheng_awb_low_branch[k, j] = low_branch
                        integration_prep.cheng_awb_high_branch[k, j] = high_branch
                        integration_prep.cheng_awb_current_pA[k, j] = awb_current
                        i_ext_step[NN_nv.cheng_awb_indices[j]] += awb_current
                        NN_nv.cheng_awb_external_current[NN_nv.cheng_awb_indices[j]] = awb_current
                    end
                end
                integration_prep.environment_ash_current[k, 1] = current_l
                integration_prep.environment_ash_current[k, 2] = current_r
                integration_prep.environment_q[k] = q
                integration_prep.environment_adaptation[k] = b
                i_ext_base = i_ext_step
                i_ext_step = i_ext_step + NN_nv.env_sensory_current
                i_ext_threshold = NN_nv.env_threshold_includes_sensory ? i_ext_step : i_ext_base
            else
                i_ext_threshold = i_ext_step
            end

            integration_prep.vthmat[k, :] = compute_Vth(NN_nv, i_ext_threshold)

            muscle_force_k = forward_Muscles(NN_mb, integration_prep.v_solution[k, :], integration_prep.vthmat[k, :])
            if hasproperty(NN_nv, :florman_enabled) && NN_nv.florman_enabled
                muscle_force_k .*= 1.0 + NN_nv.florman_muscle_force_gain * integration_prep.florman_flp18[k]
            end
            integration_prep.muscle_force[k, :] = muscle_force_k
            NN_mb.fR[:], NN_mb.fL[:] = muscle_force_k[1:NN_mb.body_SegCount-1], muscle_force_k[NN_mb.body_SegCount+1:end-1]

            NN_nv.input_FDB[:] .= proprioceptive_FDB(NN_nv, NN_mb, integration_prep.v_solution, integration_prep.s_solution, integration_prep.vthmat, 
                                                 integration_prep.muscle_force, integration_prep.b_solution, k)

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

        # Record the final live field sample at t=tf for plotting/exposure
        # summaries. No neural/body step follows, so this sample is not applied
        # to the neural RHS.
        if hasproperty(NN_nv, :env_sensory_enabled) && NN_nv.env_sensory_enabled && !NN_nv.env_sensory_replay
            body = integration_prep.b_solution[end, :]
            body_x, body_y = solve_xy_single(NN_mb, body[1], body[2], body[3:end])
            x_head, y_head = body_x[1], body_y[1]
            integration_prep.environment_head_position_native[end, 1] = x_head
            integration_prep.environment_head_position_native[end, 2] = y_head
            if NN_nv.env_use_odor_sensory_components
                q_final = OdorSensoryComponents.native_field(x_head, y_head;
                    width_native=NN_nv.env_width_native,
                    normal=(NN_nv.env_normal_x, NN_nv.env_normal_y),
                    boundary_native=NN_nv.env_boundary_native)
                b_final = OdorSensoryComponents.adaptation_step(integration_prep.environment_q[end-1],
                    integration_prep.environment_adaptation[end-1], NN_nv.timescale; tau=NN_nv.env_tau_s)
                current_final = OdorSensoryComponents.odor_sense(q_final, b_final,
                    NN_nv.env_gain_pA; alpha=NN_nv.env_alpha)
            else
                qz_final = (NN_nv.env_normal_x*x_head + NN_nv.env_normal_y*y_head - NN_nv.env_boundary_native) / NN_nv.env_width_native
                q_final = 1.0 / (1.0 + exp(-clamp(qz_final, -60.0, 60.0)))
                b_final = integration_prep.environment_adaptation[end-1] + NN_nv.timescale *
                    (integration_prep.environment_q[end-1] - integration_prep.environment_adaptation[end-1]) / NN_nv.env_tau_s
                current_final = NN_nv.env_gain_pA * max(q_final - NN_nv.env_alpha*b_final, 0.0)
            end
            if hasproperty(NN_nv, :tanimoto_temporal_odor_enabled) && NN_nv.tanimoto_temporal_odor_enabled
                previous_q = integration_prep.environment_q[end-1]
                previous_state = integration_prep.tanimoto_awb_integrator_state[end-1, 1]
                awb_state_final = TanimotoTemporalOdor.leaky_decrease_step(previous_state,
                    previous_q, q_final, NN_nv.timescale, NN_nv.tanimoto_awb_tau_s;
                    q_span=NN_nv.tanimoto_q_span)
                awb_current_final = TanimotoTemporalOdor.awb_current(awb_state_final,
                    NN_nv.tanimoto_awb_gain_pA) * NN_nv.tanimoto_awb_current_scale
                integration_prep.tanimoto_q_derivative_per_s[end] = (q_final - previous_q) / NN_nv.timescale
                for j in eachindex(NN_nv.tanimoto_awb_indices)
                    integration_prep.tanimoto_awb_integrator_state[end, j] = awb_state_final
                    integration_prep.tanimoto_awb_current_pA[end, j] = awb_current_final
                end
            end
            if hasproperty(NN_nv, :cheng_awb_intensity_enabled) && NN_nv.cheng_awb_intensity_enabled
                low_branch, high_branch, awb_current = ChengAWBIntensity.current(q_final,
                    NN_nv.cheng_awb_gain_pA, NN_nv.cheng_awb_q_midpoint,
                    NN_nv.cheng_awb_slope_per_q)
                for j in eachindex(NN_nv.cheng_awb_indices)
                    integration_prep.cheng_awb_low_branch[end, j] = low_branch
                    integration_prep.cheng_awb_high_branch[end, j] = high_branch
                    integration_prep.cheng_awb_current_pA[end, j] = awb_current
                end
            end
            integration_prep.environment_q[end] = q_final
            integration_prep.environment_adaptation[end] = b_final
            integration_prep.environment_ash_current[end, :] .= current_final
        end

        x0, y0 = integration_prep.b_solution[:, 1], integration_prep.b_solution[:, 2]
        phi = integration_prep.b_solution[:, 3:end]

        return Dict([("v_solution", integration_prep.v_solution)
                     ("s_solution", integration_prep.s_solution)
                     ("v_threshold", integration_prep.vthmat)
                     ("muscle_force", integration_prep.muscle_force)
                     ("environment_q", integration_prep.environment_q)
                     ("environment_adaptation", integration_prep.environment_adaptation)
                     ("environment_ash_current", integration_prep.environment_ash_current)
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
