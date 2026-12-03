"""Reusable field and sensory-adaptation equations from the odor prototype.

No behavior controller or direct reversal/turn current is defined here.
The odor prototype uses mm coordinates and a width parameter describing its
10–90% transition. `native_field` maps Cook/PPC native coordinates onto the
same profile without changing the field used by W-N02/W-N03.
"""
module OdorSensoryComponents

export odor_field, native_field, odor_sense, adaptation_rhs, adaptation_step

sigmoid(x) = x >= 0 ? 1 / (1 + exp(-x)) : (e = exp(x); e / (1 + e))

function odor_field(x, y; mode="boundary", width=0.05,
                    normal=(inv(sqrt(2.0)), inv(sqrt(2.0))), boundary=0.0)
    all(isfinite, (x, y, width, normal[1], normal[2], boundary)) && width > 0 ||
        error("invalid odor field")
    mode == "zero" && return 0.0
    mode == "uniform" && return 0.5
    mode == "boundary" || error("unknown odor field mode")
    abs(hypot(normal...) - 1) < 1e-12 || error("odor normal must be unit length")
    sigmoid((2 * log(9.0) / width) * (normal[1] * x + normal[2] * y - boundary))
end

function native_field(x_native, y_native; width_native=2.0,
                      normal=(-1.0, 0.0), boundary_native=1.5,
                      native_per_mm=24.0)
    all(isfinite, (x_native, y_native, width_native, boundary_native, native_per_mm)) &&
        width_native > 0 && native_per_mm > 0 || error("invalid native field parameters")
    # This conversion makes odor_field's 10–90% width equal to the existing
    # logistic((normal⋅position - boundary)/width_native) Cook/PPC profile.
    width_mm = 2 * log(9.0) * width_native / native_per_mm
    odor_field(x_native / native_per_mm, y_native / native_per_mm;
               width=width_mm, normal=normal,
               boundary=boundary_native / native_per_mm)
end

function odor_sense(q, b, gain=5.0; alpha=0.5)
    all(isfinite, (q, b, gain, alpha)) && 0 <= q <= 1 &&
        0 <= b <= 1 && gain >= 0 && 0 <= alpha <= 1 || error("invalid sensory state")
    gain * max(q - alpha * b, 0.0)
end

function adaptation_rhs(q, b; tau=2.0)
    all(isfinite, (q, b, tau)) && 0 <= q <= 1 && 0 <= b <= 1 && tau > 0 ||
        error("invalid adaptation state")
    (q - b) / tau
end

function adaptation_step(previous_q, previous_b, dt; tau=2.0)
    all(isfinite, (previous_q, previous_b, dt, tau)) &&
        0 <= previous_q <= 1 && 0 <= previous_b <= 1 && dt > 0 && tau > 0 ||
        error("invalid adaptation step")
    previous_b + dt * adaptation_rhs(previous_q, previous_b; tau=tau)
end

end # module
