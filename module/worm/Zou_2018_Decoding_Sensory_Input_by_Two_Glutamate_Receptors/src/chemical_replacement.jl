function m1_replace_chemical_current!(p, v, s, current)
    # Replace only recorded ASH->AIB edges with a two-timescale
    # receptor proxy. GLR-1/GLR-5 are modeled as cationic (Erev=0 mV).
    if hasproperty(p, :gpu_solver_enabled) && p.gpu_solver_enabled
        src, dst = p.m1_source_indices, p.m1_target_indices
        g = p.network_Chemical[p.m1_current_linear_indices]
        erev = p.network_Chemical[p.m1_erev_linear_indices]
        receptor_open = p.m1_glr1_weight .* p.m1_glr1_state .+
                        p.m1_glr5_weight .* p.m1_glr5_state
        edge_delta = -(g .* s[src] .* (v[dst] .- erev)) .+
                      g .* receptor_open .* v[dst]
        current .+= p.m1_target_map * edge_delta
        return current
    end
    for j in eachindex(p.m1_source_indices)
        src, dst = p.m1_source_indices[j], p.m1_target_indices[j]
        g = p.network_Chemical[1, dst, src]
        if g != 0
            current[dst] -= g * s[src] * (v[dst] - p.network_Chemical[2, dst, src])
            receptor_open = p.m1_glr1_weight[j] * p.m1_glr1_state[j] + p.m1_glr5_weight[j] * p.m1_glr5_state[j]
            current[dst] += g * receptor_open * v[dst]
        end
    end
    return current
end
