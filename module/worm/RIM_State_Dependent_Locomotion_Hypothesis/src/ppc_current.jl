function reversal_rim_state_current!(NN_nv, integration_prep, k, reversal_current)
    rim_drive = clamp(mean(integration_prep.s_solution[k, NN_nv.rim_indices]), 0.0, 1.0)
    prev = integration_prep.reversal_rim_state[k]
    state = prev + NN_nv.timescale / NN_nv.rim_state_tau_s * (rim_drive - prev)
    integration_prep.reversal_rim_state[k+1] = state
    current = -NN_nv.rim_avb_gain_pA * state
    reversal_current[NN_nv.rim_avb_indices] .+= current
    return nothing
end
