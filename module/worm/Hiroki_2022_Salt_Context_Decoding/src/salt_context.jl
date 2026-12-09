module SaltContext
export update_state, release, receptor_current

"""Phenomenological context state. `c` is NaCl mM; `dt` seconds."""
function update_state(previous::Float64, c::Float64, experienced::Float64, dt::Float64;
                      tau_s::Float64=30.0)
    target = clamp((experienced - c) / 150.0, -1.0, 1.0)
    previous + (dt / tau_s) * (target - previous)
end

"""Relative ASER glutamate release proxy; not an absolute vesicle rate."""
release(state::Float64; basal::Float64=0.5, gain::Float64=0.25) = clamp(basal + gain * state, 0.0, 1.0)

"""Derived GLR-1 excitation minus AVR-14 inhibition proxy (pA)."""
function receptor_current(r::Float64, baseline::Float64; gain_pA::Float64=5.0)
    gain_pA * (r - baseline)
end
end
