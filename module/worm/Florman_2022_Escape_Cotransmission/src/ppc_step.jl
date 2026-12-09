function florman_ppc_step!(NN_nv, integration_prep, k, i_ext_step)
    rim_drive = clamp(mean(integration_prep.s_solution[k, NN_nv.florman_rim_indices]), 0.0, 1.0)
    ava_drive = clamp(mean(integration_prep.s_solution[k, NN_nv.florman_ava_indices]), 0.0, 1.0)
    integration_prep.florman_tyramine[k+1] = integration_prep.florman_tyramine[k] + NN_nv.timescale / NN_nv.florman_tyramine_tau_s * (rim_drive - integration_prep.florman_tyramine[k])
    peptide_drive = max(rim_drive, ava_drive)
    integration_prep.florman_flp18[k+1] = integration_prep.florman_flp18[k] + NN_nv.timescale / NN_nv.florman_flp18_tau_s * (peptide_drive - integration_prep.florman_flp18[k])
    avb_current = -NN_nv.florman_avb_current_gain_pA * integration_prep.florman_tyramine[k]
    integration_prep.florman_avb_current_pA[k] = avb_current
    for cell_index in NN_nv.florman_avb_indices
        NN_nv.florman_external_current[cell_index] = avb_current
        i_ext_step[cell_index] += avb_current
    end
    return nothing
end

function florman_apply_muscle_force!(NN_nv, integration_prep, k, muscle_force_k)
    muscle_force_k .*= 1.0 + NN_nv.florman_muscle_force_gain * integration_prep.florman_flp18[k]
    return nothing
end
