function m1_ppc_step!(NN_nv, integration_prep, k)
    for j in eachindex(NN_nv.m1_source_indices)
        src, dst = NN_nv.m1_source_indices[j], NN_nv.m1_target_indices[j]
        drive = clamp(integration_prep.s_solution[k, src], 0.0, 1.0)
        glr1_target = NN_nv.m1_glr1_mode[j] == 1 ? drive : drive / (0.25 + drive)
        glr5_target = drive^2 / (0.65^2 + drive^2)
        integration_prep.m1_glr1[k+1, j] = integration_prep.m1_glr1[k, j] + NN_nv.timescale / NN_nv.m1_glr1_tau_s[j] * (glr1_target - integration_prep.m1_glr1[k, j])
        integration_prep.m1_glr5[k+1, j] = integration_prep.m1_glr5[k, j] + NN_nv.timescale / NN_nv.m1_glr5_tau_s[j] * (glr5_target - integration_prep.m1_glr5[k, j])
        g = NN_nv.network_Chemical[1, dst, src]
        erev = NN_nv.network_Chemical[2, dst, src]
        receptor_open = NN_nv.m1_glr1_weight[j] * integration_prep.m1_glr1[k, j] + NN_nv.m1_glr5_weight[j] * integration_prep.m1_glr5[k, j]
        integration_prep.m1_original_edge_current_pA[k, j] = g * integration_prep.s_solution[k, src] * (integration_prep.v_solution[k, dst] - erev)
        integration_prep.m1_replaced_edge_current_pA[k, j] = g * receptor_open * integration_prep.v_solution[k, dst]
    end
    NN_nv.m1_glr1_state .= integration_prep.m1_glr1[k, :]
    NN_nv.m1_glr5_state .= integration_prep.m1_glr5[k, :]
    return nothing
end
