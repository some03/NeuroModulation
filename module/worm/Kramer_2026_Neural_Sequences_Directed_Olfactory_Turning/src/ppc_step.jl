function m3_ppc_step!(NN_nv, integration_prep, k, i_ext_step)
    saa_d = clamp.(integration_prep.s_solution[k, NN_nv.m3_saa_dorsal_indices], 0.0, 1.0)
    saa_v = clamp.(integration_prep.s_solution[k, NN_nv.m3_saa_ventral_indices], 0.0, 1.0)
    saa_drive = mean(saa_d) - mean(saa_v)
    i_ext_step[NN_nv.m3_smd_dorsal_indices] .+= NN_nv.m3_gain_pA * saa_drive
    i_ext_step[NN_nv.m3_smd_ventral_indices] .-= NN_nv.m3_gain_pA * saa_drive
    return nothing
end

function m3_apply_rhs!(p, s, i_Ext)
    # Source-informed hypothesis adapter: live dorsal/ventral
    # SAA imbalance biases the corresponding SMD motor group.
    saa_d = clamp.(s[p.m3_saa_dorsal_indices], 0.0, 1.0)
    saa_v = clamp.(s[p.m3_saa_ventral_indices], 0.0, 1.0)
    saa_drive = mean(saa_d) - mean(saa_v)
    i_Ext[p.m3_smd_dorsal_indices] .+= p.m3_gain_pA * saa_drive
    i_Ext[p.m3_smd_ventral_indices] .-= p.m3_gain_pA * saa_drive

    return nothing
end
