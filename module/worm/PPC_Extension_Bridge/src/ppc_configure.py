"""Configure optional PPC adapters and their Julia arrays."""
import json
import numpy as np

def prepare_salt_experience(salt, dt):
    schedule = salt.get("experience_schedule")
    if not schedule:
        return None
    tau = float(salt.get("tau_s", 30.0))
    pkc_tau = float(salt.get("pkc_tau_s", 2.0))
    unc_tau = float(salt.get("unc64_tau_s", 2.0))
    width = float(salt.get("pkc_width_mM", 20.0))
    vidal_active = bool(salt.get("vidal_enabled", salt.get("extended_modules", False)))
    state, dag, pkc, unc, previous_mM = 0.0, 0.0, 0.5, 0.5, 50.0
    independent = bool(salt.get("experience_independent", False))
    t, next_sample = 0.0, 0.0
    trace = {key: [] for key in ("time_s", "nacl_mM", "food_present", "context", "dag", "pkc", "unc64", "release")}

    def sample(concentration, food):
        trace["time_s"].append(float(t))
        trace["nacl_mM"].append(float(concentration))
        trace["food_present"].append(bool(food))
        trace["context"].append(float(state))
        trace["dag"].append(float(dag))
        trace["pkc"].append(float(pkc))
        trace["unc64"].append(float(unc))
        trace["release"].append(float(np.clip(0.5 + 0.25 * state + 0.2 * (unc - 0.5), 0.0, 1.0)))

    def advance(duration, concentration, food, transfer=False):
        nonlocal state, dag, pkc, unc, previous_mM, t, next_sample
        steps = int(round(float(duration) / dt))
        for _ in range(steps):
            effective_experience = 50.0 + 150.0 * state
            if not independent and not transfer and food:
                target = float(np.clip((concentration - 50.0) / 150.0, -1.0, 1.0))
                state += dt / tau * (target - state)
            elif transfer and not independent:
                state += dt / tau * (0.0 - state)
            if vidal_active:
                dc = (concentration - previous_mM) / dt
                dag_target = float(np.clip(-dc / float(salt.get("extension_derivative_scale", 5.0)), -1.0, 1.0))
                dag += dt / float(salt.get("dag_tau_s", 0.5)) * (dag_target - dag)
                context_signal = float(np.clip((effective_experience - concentration) / width, -40.0, 40.0))
                pkc_target = 1.0 / (1.0 + np.exp(-np.clip(context_signal + float(salt.get("dag_pkc_gain", 1.0)) * dag, -40.0, 40.0)))
                pkc += dt / pkc_tau * (pkc_target - pkc)
                unc += dt / unc_tau * (pkc - unc)
            previous_mM, t = concentration, t + dt
            if t + 1e-9 >= next_sample:
                sample(concentration, food)
                next_sample += 1.0

    sample(50.0, False)
    for segment in schedule:
        start = float(segment["start_s"])
        if start > t:
            advance(start - t, 50.0, False, transfer=True)
        advance(float(segment["stop_s"]) - start, float(segment["nacl_mM"]), bool(segment["food_present"]))
        if not trace["time_s"] or t > trace["time_s"][-1] + 1e-9:
            sample(float(segment["nacl_mM"]), bool(segment["food_present"]))
    advance(float(salt.get("transfer_wait_s", 0.0)), 50.0, False, transfer=True)
    if not trace["time_s"] or trace["time_s"][-1] < t - 1e-9:
        last = schedule[-1]
        sample(50.0 if float(salt.get("transfer_wait_s", 0.0)) > 0 else float(last["nacl_mM"]),
               False if float(salt.get("transfer_wait_s", 0.0)) > 0 else bool(last["food_present"]))
    checkpoint = {"context": 0.0 if independent else float(state),
                  "dag": 0.0 if independent or not vidal_active else float(dag),
                  "pkc": 0.5 if independent or not vidal_active else float(pkc),
                  "unc64": 0.5 if independent or not vidal_active else float(unc),
                  "effective_experienced_mM": 50.0 if independent else float(50.0 + 150.0 * state),
                  "experience_source": "experience_independent" if independent else "acquired_state"}
    salt["experience_trace"] = trace
    salt["experience_checkpoint"] = checkpoint
    return checkpoint

def configure_ppc_extensions(vars_NN_nv, NN_nv, sensory_field, nsteps, Main):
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
        if sensory_field.get("boundaries_native"):
            boundaries = np.asarray(sensory_field["boundaries_native"], dtype=float)
            if boundaries.ndim != 2 or boundaries.shape[1] != 4 or not np.isfinite(boundaries).all():
                raise ValueError("boundaries_native must be a finite N×4 array")
            vars_NN_nv["env_field_boundaries"] = boundaries
        if sensory_field.get("schedule"):
            schedule = np.asarray(sensory_field["schedule"], dtype=float)
            if schedule.ndim != 2 or schedule.shape[1] != 2 or not np.isfinite(schedule).all():
                raise ValueError("schedule must be a finite N×2 array")
            vars_NN_nv["env_field_schedule"] = schedule
        if sensory_field.get("boundary_schedules"):
            schedules = sensory_field["boundary_schedules"]
            if not sensory_field.get("boundaries_native") or len(schedules) != len(sensory_field["boundaries_native"]):
                raise ValueError("boundary_schedules must match boundaries_native")
            times = np.unique(np.asarray([point[0] for schedule in schedules for point in schedule], dtype=float))
            scales = np.vstack([np.interp(times,
                np.asarray([point[0] for point in schedule], dtype=float),
                np.asarray([point[1] for point in schedule], dtype=float)) for schedule in schedules])
            vars_NN_nv["env_field_schedule_times"] = times
            vars_NN_nv["env_field_schedule_scales"] = scales
        salt = sensory_field.get("salt_context")
        if salt:
            checkpoint = prepare_salt_experience(salt, float(NN_nv.timescale))
            if checkpoint and salt.get("experience_source") == "acquired":
                salt["effective_experienced_mM"] = checkpoint["effective_experienced_mM"]
            vars_NN_nv["salt_context_enabled"] = True
            vars_NN_nv["salt_experienced_mM"] = float(salt.get("effective_experienced_mM", salt["experienced_mM"]))
            vars_NN_nv["salt_baseline_mM"] = float(salt.get("baseline_mM", 50.0))
            vars_NN_nv["salt_initial_test_mM"] = float(salt.get("initial_test_mM", 50.0))
            vars_NN_nv["salt_range_mM"] = float(salt.get("range_mM", 150.0))
            vars_NN_nv["salt_concentration_contrast_scale"] = float(salt.get("concentration_contrast_scale", 1.0))
            vars_NN_nv["salt_tau_s"] = float(salt.get("tau_s", 30.0))
            vars_NN_nv["salt_release_gain"] = float(salt.get("release_gain", 0.25))
            vars_NN_nv["salt_receptor_gain_pA"] = float(salt.get("receptor_gain_pA", 5.0))
            vars_NN_nv["salt_aib_indices"] = np.asarray(salt["aib_indices"], dtype=int) + 1
            vars_NN_nv["salt_exc_inhib_ratio"] = float(salt.get("exc_inhib_ratio", 0.5))
            vars_NN_nv["salt_history_enabled"] = bool(salt.get("history_enabled", True))
            # Conditioning phase is integrated from the shared naive state with
            # the same update rule used online, then this scalar is carried into test.
            state = float(checkpoint["context"]) if checkpoint and salt.get("experience_source") == "acquired" else 0.0
            dt = float(NN_nv.timescale)
            if not (checkpoint and salt.get("experience_source") == "acquired"):
                conditioning_experience = float(salt.get("effective_experienced_mM", salt["experienced_mM"]))
                for _ in range(int(float(salt.get("conditioning_duration_s", 300.0)) / dt)):
                    state = float(np.clip(state + dt / float(salt.get("tau_s", 30.0)) *
                        (np.clip((conditioning_experience - 50.0) / 150.0, -1.0, 1.0) - state), -1.0, 1.0))
            vars_NN_nv["salt_conditioned_state"] = state
            context_initial = state
            vars_NN_nv["salt_context_state"] = np.asarray([context_initial if vars_NN_nv["salt_history_enabled"] else 0.0])
            vars_NN_nv["salt_previous_nacl_mM"] = np.asarray([max(0.0, float(salt.get("initial_test_mM", 50.0)))])
            vars_NN_nv["salt_current_pA"] = np.zeros(NN_nv.network_Size)
            vars_NN_nv["salt_nacl_mM"] = np.zeros(nsteps)
            vars_NN_nv["salt_release"] = np.zeros(nsteps)
            vars_NN_nv["salt_state_trace"] = np.zeros(nsteps)
            vars_NN_nv["salt_aib_current_trace"] = np.zeros(nsteps)
            legacy_all = bool(salt.get("extended_modules", False))
            for module in ("vidal", "hironaka", "matsumoto"):
                vars_NN_nv[f"salt_{module}_enabled"] = bool(salt.get(f"{module}_enabled", legacy_all))
            if any(vars_NN_nv[f"salt_{module}_enabled"] for module in ("vidal", "hironaka", "matsumoto")):
                vars_NN_nv["salt_dag_state"] = np.asarray([checkpoint["dag"] if checkpoint and salt.get("experience_source") == "acquired" else 0.0])
                vars_NN_nv["salt_pkc_state"] = np.asarray([checkpoint["pkc"] if checkpoint and salt.get("experience_source") == "acquired" else 0.5])
                vars_NN_nv["salt_unc64_state"] = np.asarray([checkpoint["unc64"] if checkpoint and salt.get("experience_source") == "acquired" else 0.5])
                if vars_NN_nv["salt_hironaka_enabled"]:
                    vars_NN_nv["salt_aiy_index"] = int(salt["aiy_index"]) + 1
                if vars_NN_nv["salt_matsumoto_enabled"]:
                    vars_NN_nv["salt_smbd_indices"] = np.asarray(salt["smbd_indices"], dtype=int) + 1
                    vars_NN_nv["salt_matsumoto_mode"] = str(salt.get("matsumoto_mode", "relative_neck_v1"))
                    if vars_NN_nv["salt_matsumoto_mode"] not in ("relative_neck_v1", "legacy_world_angle"):
                        raise ValueError("unsupported Matsumoto mode: " + vars_NN_nv["salt_matsumoto_mode"])
                    vars_NN_nv["salt_matsumoto_lag_s"] = float(salt.get("matsumoto_lag_s", 0.25))
                    vars_NN_nv["salt_matsumoto_base_activity"] = np.asarray([0.0])
                    vars_NN_nv["salt_matsumoto_activity"] = np.asarray([0.0])
                    vars_NN_nv["salt_matsumoto_previous_angle"] = np.asarray([0.0])
                    vars_NN_nv["salt_matsumoto_previous_base_derivative"] = np.asarray([-1e-12])
                    vars_NN_nv["salt_matsumoto_last_rise_s"] = np.asarray([-np.inf])
                for key, default in (("extension_derivative_scale", 5.0), ("dag_tau_s", 0.5),
                                     ("dag_pkc_gain", 1.0), ("pkc_tau_s", 2.0), ("pkc_width_mM", 20.0),
                                     ("unc64_tau_s", 2.0), ("unc64_gain", 0.2),
                                     ("aiy_gain_pA", 5.0), ("aiy_reference", 0.5),
                                     ("smbd_gain_pA", 0.05)):
                    vars_NN_nv[f"salt_{key}"] = float(salt.get(key, default))
            component = json.dumps(str(salt["component_path"]))
            Main.eval(f'if !isdefined(Main, :SaltContext); Base.include(Main, {component}); end')
            for key in ("vidal_step_path", "hironaka_step_path", "matsumoto_step_path"):
                source = json.dumps(str(salt[key]))
                Main.eval(f'Base.include(Main, {source})')
        else:
            vars_NN_nv["salt_context_enabled"] = False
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
        edge_count = len(m1_adapter["source_indices"])
        vars_NN_nv["m1_glr1_tau_s"] = np.broadcast_to(np.asarray(m1_adapter.get("glr1_tau_s", 0.15), dtype=float), (edge_count,)).copy()
        vars_NN_nv["m1_glr5_tau_s"] = np.broadcast_to(np.asarray(m1_adapter.get("glr5_tau_s", 1.5), dtype=float), (edge_count,)).copy()
        vars_NN_nv["m1_glr1_weight"] = np.broadcast_to(np.asarray(m1_adapter.get("glr1_weight", 0.7), dtype=float), (edge_count,)).copy()
        vars_NN_nv["m1_glr5_weight"] = np.broadcast_to(np.asarray(m1_adapter.get("glr5_weight", 0.3), dtype=float), (edge_count,)).copy()
        vars_NN_nv["m1_glr1_mode"] = np.broadcast_to(np.asarray(m1_adapter.get("glr1_mode", 0), dtype=int), (edge_count,)).copy()

    reversal_adapter = getattr(NN_nv, "reversal_adapter", None)
    if reversal_adapter is not None:
        vars_NN_nv["reversal_modules"] = tuple(reversal_adapter["modules"])
        vars_NN_nv["avr14_source_indices"] = np.asarray([e[0] for e in reversal_adapter["avr14_edges"]], dtype=int) + 1
        vars_NN_nv["avr14_target_indices"] = np.asarray([e[1] for e in reversal_adapter["avr14_edges"]], dtype=int) + 1
        vars_NN_nv["avr14_tau_s"] = float(reversal_adapter["avr14_tau_s"])
        vars_NN_nv["avr14_ecl_mV"] = float(reversal_adapter["avr14_ecl_mV"])
        vars_NN_nv["nmr1_source_indices"] = np.asarray([e[0] for e in reversal_adapter["nmr1_edges"]], dtype=int) + 1
        vars_NN_nv["nmr1_target_indices"] = np.asarray([e[1] for e in reversal_adapter["nmr1_edges"]], dtype=int) + 1
        vars_NN_nv["nmr1_fraction"] = float(reversal_adapter["nmr1_fraction"])
        vars_NN_nv["nmr1_tau_on_s"] = float(reversal_adapter["nmr1_tau_on_s"])
        vars_NN_nv["nmr1_tau_off_s"] = float(reversal_adapter["nmr1_tau_off_s"])
        vars_NN_nv["twk40_indices"] = np.asarray(reversal_adapter["twk40_indices"], dtype=int) + 1
        vars_NN_nv["twk40_g_nS"] = float(reversal_adapter["twk40_g_nS"])
        vars_NN_nv["twk40_ek_mV"] = float(reversal_adapter["twk40_ek_mV"])
        vars_NN_nv["rim_indices"] = np.asarray(reversal_adapter["rim_indices"], dtype=int) + 1
        vars_NN_nv["rim_state_tau_s"] = float(reversal_adapter["rim_state_tau_s"])
        vars_NN_nv["rim_avb_indices"] = np.asarray(reversal_adapter["rim_avb_indices"], dtype=int) + 1
        vars_NN_nv["rim_avb_gain_pA"] = float(reversal_adapter["rim_avb_gain_pA"])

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


    return temporal_odor, cheng_awb, m1_adapter, reversal_adapter, m3_adapter, florman
