function reversal_nmr1_current!(NN_nv, integration_prep, k, reversal_current)
    for j in eachindex(NN_nv.nmr1_source_indices)
        src, dst = NN_nv.nmr1_source_indices[j], NN_nv.nmr1_target_indices[j]
        drive = clamp(integration_prep.s_solution[k, src], 0.0, 1.0)
        prev = integration_prep.reversal_nmr1_state[k, j]
        tau = drive > prev ? NN_nv.nmr1_tau_on_s : NN_nv.nmr1_tau_off_s
        slow = prev + NN_nv.timescale / tau * (drive - prev)
        integration_prep.reversal_nmr1_state[k+1, j] = slow
        g = NN_nv.network_Chemical[1, dst, src]
        erev = NN_nv.network_Chemical[2, dst, src]
        v = integration_prep.v_solution[k, dst]
        old_inward = g * drive * (erev - v)
        desired_inward = g * ((1 - NN_nv.nmr1_fraction) * drive + NN_nv.nmr1_fraction * slow) * (erev - v)
        correction = desired_inward - old_inward
        reversal_current[dst] += correction
        integration_prep.reversal_nmr1_edge_current_pA[k, j] = correction
    end
    return nothing
end
