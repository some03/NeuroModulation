module TanimotoTemporalOdor

export leaky_decrease_step, awb_current

"""Exact step for dX/dt = max(-dq/dt, 0) - X/tau, bounded to [0,1].

q is the dimensionless W-N03 field proxy, not the source study's measured μM.
"""
function leaky_decrease_step(previous_state, previous_q, q, dt_s, tau_s; q_span=1.0)
    all(isfinite, (previous_state, previous_q, q, dt_s, tau_s, q_span)) ||
        error("non-finite temporal odor state")
    0.0 <= previous_state <= 1.0 && 0.0 <= previous_q <= 1.0 && 0.0 <= q <= 1.0 ||
        error("q and AWB state must be in [0,1]")
    dt_s > 0.0 && tau_s > 0.0 && q_span > 0.0 || error("dt, tau, and q_span must be positive")
    decrease_rate = max(previous_q - q, 0.0) / (dt_s * q_span)
    decay = exp(-dt_s / tau_s)
    clamp(previous_state * decay + decrease_rate * tau_s * (1.0 - decay), 0.0, 1.0)
end

"""Map the normalized AWB response proxy to a current proxy in pA/cell."""
function awb_current(state, gain_pA)
    isfinite(state) && isfinite(gain_pA) && 0.0 <= state <= 1.0 && gain_pA >= 0.0 ||
        error("invalid AWB state/current gain")
    gain_pA * state
end

end # module
