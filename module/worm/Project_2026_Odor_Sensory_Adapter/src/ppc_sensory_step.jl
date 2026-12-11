function odor_boundary_schedule_scale(NN_nv, boundary_index, t)
    hasproperty(NN_nv, :env_field_schedule_times) || return 1.0
    times = NN_nv.env_field_schedule_times
    scales = NN_nv.env_field_schedule_scales
    t <= times[1] && return scales[boundary_index, 1]
    for i in 2:length(times)
        if t <= times[i]
            fraction = (t - times[i-1]) / max(times[i] - times[i-1], 1e-12)
            return scales[boundary_index, i-1] + fraction * (scales[boundary_index, i] - scales[boundary_index, i-1])
        end
    end
    scales[boundary_index, end]
end

function odor_field_q(NN_nv, x, y, t=0.0)
    if hasproperty(NN_nv, :env_field_boundaries)
        q = 0.0
        for (i, boundary) in enumerate(eachrow(NN_nv.env_field_boundaries))
            nx, ny, offset, width = boundary
            signed = (nx * x + ny * y - offset) / width
            spatial_q = 1.0 / (1.0 + exp(-clamp(signed, -60.0, 60.0)))
            boundary_q = clamp(0.5 + odor_boundary_schedule_scale(NN_nv, i, t) * (spatial_q - 0.5), 0.0, 1.0)
            q = max(q, boundary_q)
        end
        return q
    end
    qz = (NN_nv.env_normal_x * x + NN_nv.env_normal_y * y - NN_nv.env_boundary_native) / NN_nv.env_width_native
    1.0 / (1.0 + exp(-clamp(qz, -60.0, 60.0)))
end

function odor_field_schedule_scale(NN_nv, t)
    hasproperty(NN_nv, :env_field_schedule) || return 1.0
    schedule = NN_nv.env_field_schedule
    t <= schedule[1, 1] && return schedule[1, 2]
    for i in 2:size(schedule, 1)
        if t <= schedule[i, 1]
            left_t, left_scale = schedule[i-1, 1], schedule[i-1, 2]
            right_t, right_scale = schedule[i, 1], schedule[i, 2]
            fraction = (t - left_t) / max(right_t - left_t, 1e-12)
            return left_scale + fraction * (right_scale - left_scale)
        end
    end
    schedule[end, 2]
end

odor_scheduled_q(NN_nv, q, t) = clamp(0.5 + odor_field_schedule_scale(NN_nv, t) * (q - 0.5), 0.0, 1.0)

function odor_ppc_sensory_step!(NN_nv, NN_mb, integration_prep, k, i_ext_step)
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
                q = hasproperty(NN_nv, :env_field_boundaries) ? odor_field_q(NN_nv, body_x[1], body_y[1], (k - 1) * NN_nv.timescale) : OdorSensoryComponents.native_field(body_x[1], body_y[1];
                    width_native=NN_nv.env_width_native,
                    normal=(NN_nv.env_normal_x, NN_nv.env_normal_y),
                    boundary_native=NN_nv.env_boundary_native)
                q = odor_scheduled_q(NN_nv, q, (k - 1) * NN_nv.timescale)
                previous_q = k == 1 ? 0.0 : integration_prep.environment_q[k-1]
                previous_b = k == 1 ? 0.0 : integration_prep.environment_adaptation[k-1]
                b = OdorSensoryComponents.adaptation_step(previous_q, previous_b,
                    NN_nv.timescale; tau=NN_nv.env_tau_s)
                current = OdorSensoryComponents.odor_sense(q, b,
                    NN_nv.env_gain_pA; alpha=NN_nv.env_alpha)
            else
                q = odor_field_q(NN_nv, body_x[1], body_y[1], (k - 1) * NN_nv.timescale)
                q = odor_scheduled_q(NN_nv, q, (k - 1) * NN_nv.timescale)
                b = k == 1 ? 0.0 : integration_prep.environment_adaptation[k-1] + NN_nv.timescale * (integration_prep.environment_q[k-1] - integration_prep.environment_adaptation[k-1]) / NN_nv.env_tau_s
                current = NN_nv.env_gain_pA * max(q - NN_nv.env_alpha * b, 0.0)
            end
            current_l, current_r = current, current
        end
        current_l *= NN_nv.env_sensory_current_scale
        current_r *= NN_nv.env_sensory_current_scale
        if hasproperty(NN_nv, :salt_context_enabled) && NN_nv.salt_context_enabled
            q_to_mM = max(0.0, NN_nv.salt_baseline_mM + (q - 0.5) * NN_nv.salt_range_mM * NN_nv.salt_concentration_contrast_scale)
            delta_c = q_to_mM - NN_nv.salt_previous_nacl_mM[1]
            state = NN_nv.salt_context_state[1]
            if NN_nv.salt_history_enabled
                # A single deterministic update per PPC coupling step, never per ODE RHS call.
                state += NN_nv.timescale / NN_nv.salt_tau_s *
                    (clamp((NN_nv.salt_experienced_mM - q_to_mM) / NN_nv.salt_range_mM, -1.0, 1.0) - state)
            else
                state = 0.0
            end
            rel = SaltContext.release(state)
            dc = delta_c / NN_nv.timescale
            integration_prep.salt_nacl_mM[k] = q_to_mM
            integration_prep.salt_context_state[k] = state
            if hasproperty(NN_nv, :salt_vidal_enabled) && NN_nv.salt_vidal_enabled
                # Vidal-Saez multiscale proxy: DAG transient -> PKC-1 -> UNC-64 release state.
                dag_target = clamp(-dc / NN_nv.salt_extension_derivative_scale, -1.0, 1.0)
                dag = NN_nv.salt_dag_state[1] + NN_nv.timescale / NN_nv.salt_dag_tau_s * (dag_target - NN_nv.salt_dag_state[1])
                context_signal = clamp((NN_nv.salt_experienced_mM - q_to_mM) / NN_nv.salt_pkc_width_mM, -40.0, 40.0)
                pkc_target = 1.0 / (1.0 + exp(-clamp(context_signal + NN_nv.salt_dag_pkc_gain * dag, -40.0, 40.0)))
                pkc = NN_nv.salt_pkc_state[1] + NN_nv.timescale / NN_nv.salt_pkc_tau_s * (pkc_target - NN_nv.salt_pkc_state[1])
                unc = NN_nv.salt_unc64_state[1] + NN_nv.timescale / NN_nv.salt_unc64_tau_s * (pkc - NN_nv.salt_unc64_state[1])
                rel = clamp(rel + NN_nv.salt_unc64_gain * (unc - 0.5), 0.0, 1.0)
                integration_prep.salt_dag_state[k] = dag
                integration_prep.salt_pkc_state[k] = pkc
                integration_prep.salt_unc64_state[k] = unc
                # Carry molecular state forward; integration_prep is only the recorded trace.
                NN_nv.salt_dag_state[1] = dag
                NN_nv.salt_pkc_state[1] = pkc
                NN_nv.salt_unc64_state[1] = unc
            end
            if hasproperty(NN_nv, :salt_hironaka_enabled) && NN_nv.salt_hironaka_enabled
                # Hironaka-Sumi: replace the existing ASER->AIYR edge with a signed receptor-decoding proxy.
                i_aiy = NN_nv.salt_aiy_gain_pA * (rel - NN_nv.salt_aiy_reference)
                i_ext_step[NN_nv.salt_aiy_index] += i_aiy
                integration_prep.salt_aiy_current_pA[k] = i_aiy
            end
            if hasproperty(NN_nv, :salt_matsumoto_enabled) && NN_nv.salt_matsumoto_enabled
                if NN_nv.salt_matsumoto_mode == "legacy_world_angle"
                    # Retained only to reproduce the pre-revision proxy exactly.
                    bend_world = integration_prep.b_solution[k, 3]
                    phase = max(sin(bend_world), 0.0)
                    i_smbd = NN_nv.salt_smbd_gain_pA * max(-dc, 0.0) * phase
                    integration_prep.salt_matsumoto_neck_angle_rad[k] = bend_world
                    integration_prep.salt_matsumoto_phase_gate[k] = phase
                    integration_prep.salt_matsumoto_nacl_response[k] = max(-dc, 0.0)
                    integration_prep.salt_matsumoto_activity[k] = NaN
                    integration_prep.salt_matsumoto_base_activity[k] = NaN
                    integration_prep.salt_matsumoto_activity_excess[k] = NaN
                    integration_prep.salt_matsumoto_neck_velocity_rad_s[k] = NaN
                    integration_prep.salt_smbd_current_pA[k] = i_smbd
                else
                    body = integration_prep.b_solution[k, :]
                    body_x, body_y = solve_xy_single(NN_mb, body[1], body[2], body[3:end])
                    lag_steps = round(Int, NN_nv.salt_matsumoto_lag_s / NN_nv.timescale)
                    lag_index = k - lag_steps
                    lagged_c = lag_index >= 1 ? integration_prep.salt_nacl_mM[lag_index] : NN_nv.salt_initial_test_mM
                    t_s = (k - 1) * NN_nv.timescale
                    mstate = MatsumotoSMBD.update(body_x, body_y, q_to_mM, lagged_c,
                        t_s, NN_nv.timescale, NN_nv.salt_matsumoto_previous_angle[1],
                        NN_nv.salt_matsumoto_previous_base_derivative[1],
                        NN_nv.salt_matsumoto_base_activity[1], NN_nv.salt_matsumoto_activity[1],
                        NN_nv.salt_matsumoto_last_rise_s[1]; gain_pA=NN_nv.salt_smbd_gain_pA)
                    NN_nv.salt_matsumoto_previous_angle[1] = mstate.angle
                    NN_nv.salt_matsumoto_previous_base_derivative[1] = mstate.base_derivative
                    NN_nv.salt_matsumoto_base_activity[1] = mstate.base_activity
                    NN_nv.salt_matsumoto_activity[1] = mstate.activity
                    NN_nv.salt_matsumoto_last_rise_s[1] = mstate.last_rise_s
                    integration_prep.salt_matsumoto_neck_angle_rad[k] = mstate.angle
                    integration_prep.salt_matsumoto_neck_velocity_rad_s[k] = mstate.velocity
                    integration_prep.salt_matsumoto_phase_gate[k] = mstate.phase
                    integration_prep.salt_matsumoto_nacl_response[k] = mstate.nacl_response
                    integration_prep.salt_matsumoto_activity[k] = mstate.activity
                    integration_prep.salt_matsumoto_base_activity[k] = mstate.base_activity
                    integration_prep.salt_matsumoto_activity_excess[k] = mstate.excess
                    i_smbd = mstate.current_pA
                    i_ext_step[NN_nv.salt_smbd_indices[1]] += i_smbd
                    i_ext_step[NN_nv.salt_smbd_indices[2]] += i_smbd
                    integration_prep.salt_smbd_current_pA[k] = i_smbd
                end
            end
            # The context and molecular proxies set ASER release before its AIB decoding.
            iaib = SaltContext.receptor_current(rel + 0.25 * clamp(-delta_c / NN_nv.salt_range_mM, -1.0, 1.0), 0.5;
                gain_pA=NN_nv.salt_receptor_gain_pA)
            fill!(NN_nv.salt_current_pA, 0.0)
            NN_nv.salt_current_pA[NN_nv.salt_aib_indices[1]] = iaib * NN_nv.salt_exc_inhib_ratio
            NN_nv.salt_current_pA[NN_nv.salt_aib_indices[2]] = iaib * NN_nv.salt_exc_inhib_ratio
            integration_prep.salt_aser_release[k] = rel
            integration_prep.salt_aib_current_pA[k] = iaib
            i_ext_step += NN_nv.salt_current_pA
            NN_nv.salt_context_state[1] = state
            NN_nv.salt_previous_nacl_mM[1] = q_to_mM
            NN_nv.salt_nacl_mM[k] = q_to_mM
            NN_nv.salt_release[k] = rel
            NN_nv.salt_state_trace[k] = state
            NN_nv.salt_aib_current_trace[k] = iaib
        end
        fill!(NN_nv.env_sensory_current, 0.0)
        NN_nv.env_sensory_current[NN_nv.env_sensory_indices[1]] = current_l
        NN_nv.env_sensory_current[NN_nv.env_sensory_indices[2]] = current_r
        if hasproperty(NN_nv, :tanimoto_temporal_odor_enabled) && NN_nv.tanimoto_temporal_odor_enabled
            tanimoto_ppc_step!(NN_nv, integration_prep, k, q, i_ext_step)
        end
        if hasproperty(NN_nv, :cheng_awb_intensity_enabled) && NN_nv.cheng_awb_intensity_enabled
            cheng_ppc_step!(NN_nv, integration_prep, k, q, i_ext_step)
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


    return i_ext_step, i_ext_threshold
end

function odor_ppc_finalize!(NN_nv, NN_mb, integration_prep)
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
            q_final = hasproperty(NN_nv, :env_field_boundaries) ? odor_field_q(NN_nv, x_head, y_head, (length(integration_prep.environment_q) - 1) * NN_nv.timescale) : OdorSensoryComponents.native_field(x_head, y_head;
                width_native=NN_nv.env_width_native,
                normal=(NN_nv.env_normal_x, NN_nv.env_normal_y),
                boundary_native=NN_nv.env_boundary_native)
            q_final = odor_scheduled_q(NN_nv, q_final, (length(integration_prep.environment_q) - 1) * NN_nv.timescale)
            b_final = OdorSensoryComponents.adaptation_step(integration_prep.environment_q[end-1],
                integration_prep.environment_adaptation[end-1], NN_nv.timescale; tau=NN_nv.env_tau_s)
        else
            q_final = odor_field_q(NN_nv, x_head, y_head, (length(integration_prep.environment_q) - 1) * NN_nv.timescale)
            q_final = odor_scheduled_q(NN_nv, q_final, (length(integration_prep.environment_q) - 1) * NN_nv.timescale)
            b_final = integration_prep.environment_adaptation[end-1] + NN_nv.timescale *
                (integration_prep.environment_q[end-1] - integration_prep.environment_adaptation[end-1]) / NN_nv.env_tau_s
        end
        if hasproperty(NN_nv, :tanimoto_temporal_odor_enabled) && NN_nv.tanimoto_temporal_odor_enabled
            tanimoto_ppc_final!(NN_nv, integration_prep, q_final)
        end
        if hasproperty(NN_nv, :cheng_awb_intensity_enabled) && NN_nv.cheng_awb_intensity_enabled
            cheng_ppc_final!(NN_nv, integration_prep, q_final)
        end
        integration_prep.environment_q[end] = q_final
        integration_prep.environment_adaptation[end] = b_final
        # The final sample has no following neural/body step: keep the live
        # field/adaptation state, but mark the unapplied sensory current missing.
        integration_prep.environment_ash_current[end, :] .= NaN

        if hasproperty(NN_nv, :salt_context_enabled) && NN_nv.salt_context_enabled
            q_to_mM = max(0.0, NN_nv.salt_baseline_mM +
                (q_final - 0.5) * NN_nv.salt_range_mM * NN_nv.salt_concentration_contrast_scale)
            delta_c = q_to_mM - NN_nv.salt_previous_nacl_mM[1]
            state = NN_nv.salt_context_state[1]
            if NN_nv.salt_history_enabled
                state += NN_nv.timescale / NN_nv.salt_tau_s *
                    (clamp((NN_nv.salt_experienced_mM - q_to_mM) / NN_nv.salt_range_mM, -1.0, 1.0) - state)
            else
                state = 0.0
            end
            rel = SaltContext.release(state)
            integration_prep.salt_nacl_mM[end] = q_to_mM
            integration_prep.salt_context_state[end] = state

            if hasproperty(NN_nv, :salt_vidal_enabled) && NN_nv.salt_vidal_enabled
                dc = delta_c / NN_nv.timescale
                dag_target = clamp(-dc / NN_nv.salt_extension_derivative_scale, -1.0, 1.0)
                dag = NN_nv.salt_dag_state[1] + NN_nv.timescale / NN_nv.salt_dag_tau_s *
                    (dag_target - NN_nv.salt_dag_state[1])
                context_signal = clamp((NN_nv.salt_experienced_mM - q_to_mM) /
                    NN_nv.salt_pkc_width_mM, -40.0, 40.0)
                pkc_target = 1.0 / (1.0 + exp(-clamp(context_signal +
                    NN_nv.salt_dag_pkc_gain * dag, -40.0, 40.0)))
                pkc = NN_nv.salt_pkc_state[1] + NN_nv.timescale / NN_nv.salt_pkc_tau_s *
                    (pkc_target - NN_nv.salt_pkc_state[1])
                unc = NN_nv.salt_unc64_state[1] + NN_nv.timescale / NN_nv.salt_unc64_tau_s *
                    (pkc - NN_nv.salt_unc64_state[1])
                rel = clamp(rel + NN_nv.salt_unc64_gain * (unc - 0.5), 0.0, 1.0)
                integration_prep.salt_dag_state[end] = dag
                integration_prep.salt_pkc_state[end] = pkc
                integration_prep.salt_unc64_state[end] = unc
                NN_nv.salt_dag_state[1] = dag
                NN_nv.salt_pkc_state[1] = pkc
                NN_nv.salt_unc64_state[1] = unc
            end

            integration_prep.salt_aser_release[end] = rel
            NN_nv.salt_context_state[1] = state
            NN_nv.salt_previous_nacl_mM[1] = q_to_mM
            NN_nv.salt_release[end] = rel
            NN_nv.salt_state_trace[end] = state

            # These are currents for a next update, and there is no such step.
            integration_prep.salt_aib_current_pA[end] = NaN
            integration_prep.salt_aiy_current_pA[end] = NaN
            integration_prep.salt_smbd_current_pA[end] = NaN
            if hasproperty(NN_nv, :salt_matsumoto_enabled) && NN_nv.salt_matsumoto_enabled && NN_nv.salt_matsumoto_mode == "relative_neck_v1"
                body = integration_prep.b_solution[end, :]
                body_x, body_y = solve_xy_single(NN_mb, body[1], body[2], body[3:end])
                integration_prep.salt_matsumoto_neck_angle_rad[end] = MatsumotoSMBD.relative_neck_angle(body_x, body_y)
                integration_prep.salt_matsumoto_neck_velocity_rad_s[end] = NaN
                integration_prep.salt_matsumoto_phase_gate[end] = isfinite(NN_nv.salt_matsumoto_last_rise_s[1]) ? exp(-0.2 * ((NN_nv.tf-NN_nv.salt_matsumoto_last_rise_s[1])-0.385)^2) : 0.0
                integration_prep.salt_matsumoto_nacl_response[end] = NaN
                integration_prep.salt_matsumoto_activity[end] = NN_nv.salt_matsumoto_activity[1]
                integration_prep.salt_matsumoto_base_activity[end] = NN_nv.salt_matsumoto_base_activity[1]
                integration_prep.salt_matsumoto_activity_excess[end] = max(NN_nv.salt_matsumoto_activity[1]-NN_nv.salt_matsumoto_base_activity[1], 0.0)
            end
        end
    end

    return nothing
end
