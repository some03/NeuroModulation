function cheng_ppc_step!(NN_nv, integration_prep, k, q, i_ext_step)
    # Cheng et al. reported opposite AWB currents at low vs
    # high IAA. Mapping W-N03 q and pA gain are hypotheses.
    low_branch, high_branch, awb_current = ChengAWBIntensity.current(q,
        NN_nv.cheng_awb_gain_pA, NN_nv.cheng_awb_q_midpoint,
        NN_nv.cheng_awb_slope_per_q)
    for j in eachindex(NN_nv.cheng_awb_indices)
        integration_prep.cheng_awb_low_branch[k, j] = low_branch
        integration_prep.cheng_awb_high_branch[k, j] = high_branch
        integration_prep.cheng_awb_current_pA[k, j] = awb_current
        i_ext_step[NN_nv.cheng_awb_indices[j]] += awb_current
        NN_nv.cheng_awb_external_current[NN_nv.cheng_awb_indices[j]] = awb_current
    end
    return nothing
end

function cheng_ppc_final!(NN_nv, integration_prep, q_final)
    low_branch, high_branch, awb_current = ChengAWBIntensity.current(q_final,
        NN_nv.cheng_awb_gain_pA, NN_nv.cheng_awb_q_midpoint,
        NN_nv.cheng_awb_slope_per_q)
    for j in eachindex(NN_nv.cheng_awb_indices)
        integration_prep.cheng_awb_low_branch[end, j] = low_branch
        integration_prep.cheng_awb_high_branch[end, j] = high_branch
        integration_prep.cheng_awb_current_pA[end, j] = awb_current
    end
    return nothing
end
