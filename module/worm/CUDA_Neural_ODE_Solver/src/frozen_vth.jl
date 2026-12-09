function gpu_frozen_reversal_vth(NN_nv, integration_prep, k, i_ext_threshold)
    # Preserve the official LU-based baseline exactly, then modify
    # the fixed-state conductances and reversal-current RHS.
    matrix = Matrix(NN_nv.LL_vth * NN_nv.UU_vth)
    rhs = copy(NN_nv.bb_vth .- i_ext_threshold)
    seq = round.(NN_nv.neuron_Chemical[1, :] ./ (NN_nv.neuron_Chemical[1, :] .+ 2 .* NN_nv.neuron_Chemical[2, :]); digits=4)
    if "avr14" in NN_nv.reversal_modules
        for j in eachindex(NN_nv.avr14_source_indices)
            src, dst = NN_nv.avr14_source_indices[j], NN_nv.avr14_target_indices[j]
            g = NN_nv.network_Chemical[1, dst, src]
            oldg = src == dst ? 0.0 : g * seq[src]
            newg = g * integration_prep.reversal_avr14_state[k+1, j]
            matrix[dst, dst] -= (newg - oldg)
            rhs[dst] -= (newg * NN_nv.avr14_ecl_mV - g * seq[src] * NN_nv.network_Chemical[2, dst, src])
        end
    end
    if "nmr1" in NN_nv.reversal_modules
        for j in eachindex(NN_nv.nmr1_source_indices)
            src, dst = NN_nv.nmr1_source_indices[j], NN_nv.nmr1_target_indices[j]
            g = NN_nv.network_Chemical[1, dst, src]
            delta = g * NN_nv.nmr1_fraction * (integration_prep.reversal_nmr1_state[k+1, j] - seq[src])
            if src != dst
                matrix[dst, dst] -= delta
            end
            rhs[dst] -= delta * NN_nv.network_Chemical[2, dst, src]
        end
    end
    if "twk40" in NN_nv.reversal_modules
        for dst in NN_nv.twk40_indices
            matrix[dst, dst] -= NN_nv.twk40_g_nS
            rhs[dst] -= NN_nv.twk40_g_nS * NN_nv.twk40_ek_mV
        end
    end
    if "rim_state" in NN_nv.reversal_modules
        rim_current = -NN_nv.rim_avb_gain_pA * integration_prep.reversal_rim_state[k+1]
        rhs[NN_nv.rim_avb_indices] .-= rim_current
    end
    return matrix \ rhs
end
