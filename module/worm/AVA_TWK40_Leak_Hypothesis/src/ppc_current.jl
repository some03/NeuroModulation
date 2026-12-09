function reversal_twk40_current!(NN_nv, integration_prep, k, reversal_current)
    for dst in NN_nv.twk40_indices
        reversal_current[dst] += NN_nv.twk40_g_nS * (NN_nv.twk40_ek_mV - integration_prep.v_solution[k, dst])
    end
    return nothing
end
