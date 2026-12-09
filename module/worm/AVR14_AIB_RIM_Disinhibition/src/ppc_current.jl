function reversal_avr14_current!(NN_nv, integration_prep, k, reversal_current)
    for j in eachindex(NN_nv.avr14_source_indices)
        src, dst = NN_nv.avr14_source_indices[j], NN_nv.avr14_target_indices[j]
        drive = clamp(integration_prep.s_solution[k, src], 0.0, 1.0)
        prev = integration_prep.reversal_avr14_state[k, j]
        open = prev + NN_nv.timescale / NN_nv.avr14_tau_s * (drive - prev)
        integration_prep.reversal_avr14_state[k+1, j] = open
        g = NN_nv.network_Chemical[1, dst, src]
        erev = NN_nv.network_Chemical[2, dst, src]
        v = integration_prep.v_solution[k, dst]
        old_inward = g * drive * (erev - v)
        desired_inward = g * open * (NN_nv.avr14_ecl_mV - v)
        correction = desired_inward - old_inward
        reversal_current[dst] += correction
        integration_prep.reversal_avr14_edge_current_pA[k, j] = correction
    end
    return nothing
end
