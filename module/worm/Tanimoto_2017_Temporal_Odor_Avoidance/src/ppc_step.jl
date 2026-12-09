function tanimoto_ppc_step!(NN_nv, integration_prep, k, q, i_ext_step)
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
    return nothing
end

function tanimoto_ppc_final!(NN_nv, integration_prep, q_final)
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
    return nothing
end
