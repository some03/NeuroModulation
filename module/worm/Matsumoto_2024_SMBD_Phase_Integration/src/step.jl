module MatsumotoSMBD

export relative_neck_angle, update

# Source-informed reduction of Matsumoto et al. (2024), Eqs. 2/3/11 and Table 2/3.
# Cook provides 24 unsmoothed segment-centre points, head-to-tail. The paper uses
# nose tip to 80% body length divided into 12 segments; Cook's first centre is
# used as the nose proxy and that local 80% is resampled (not all 24 points).
# A/B/C are the midpoints of paper segment pairs 1/2, 5/6 and 8/9.
function point_at_fraction(x, y, cumulative, fraction)
    target = clamp(fraction, 0.0, 1.0) * cumulative[end]
    i = clamp(searchsortedlast(cumulative, target), 1, length(cumulative)-1)
    span = cumulative[i+1] - cumulative[i]
    a = span <= eps(Float64) ? 0.0 : (target - cumulative[i]) / span
    return (x[i] + a * (x[i+1] - x[i]), y[i] + a * (y[i+1] - y[i]))
end

function relative_neck_angle(x, y)
    length(x) == length(y) && length(x) >= 4 || throw(ArgumentError("body coordinates must be equal-length vectors with >=4 points"))
    cumulative = zeros(Float64, length(x))
    for i in 2:length(x)
        cumulative[i] = cumulative[i-1] + hypot(x[i]-x[i-1], y[i]-y[i-1])
    end
    cumulative[end] > 0 || throw(ArgumentError("body centreline has zero length"))
    # Only nose-to-80%-body region; resampling local to this region preserves the paper's neck domain.
    local_length = 0.8 * cumulative[end]
    xs, ys, arc = Float64[x[1]], Float64[y[1]], Float64[0.0]
    for i in 2:length(x)
        if cumulative[i] < local_length
            push!(xs, Float64(x[i])); push!(ys, Float64(y[i])); push!(arc, cumulative[i])
        else
            f = (local_length-cumulative[i-1]) / max(cumulative[i]-cumulative[i-1], eps(Float64))
            push!(xs, Float64(x[i-1] + f*(x[i]-x[i-1])))
            push!(ys, Float64(y[i-1] + f*(y[i]-y[i-1])))
            push!(arc, local_length)
            break
        end
    end
    # Twelve equal subsegments; reported link-pair locations are represented by their midpoint.
    A = point_at_fraction(xs, ys, arc, 1.5/12)
    B = point_at_fraction(xs, ys, arc, 5.5/12)
    C = point_at_fraction(xs, ys, arc, 8.5/12)
    cb = (B[1]-C[1], B[2]-C[2])
    ba = (A[1]-B[1], A[2]-B[2])
    # Anticlockwise rotation CB -> BA; positive dorsal, negative ventral per paper convention.
    return atan(cb[1]*ba[2] - cb[2]*ba[1], cb[1]*ba[1] + cb[2]*ba[2])
end

sigmoid(x, theta) = 1.0 / (1.0 + exp(-clamp(x + theta, -60.0, 60.0)))

"""Advance source-informed SMBD state once per PPC coupling step.

`lagged_salt_mM` is the concentration 0.25 s earlier (Eq. 11). `last_rise_s`
tracks causal onset of the baseline neck-driven SMBD activity; the salt term is
weighted by the Gaussian timing kernel in Eq. 2. Returned electrical pA mapping
is an explicitly assumed Cook adapter, not a measured biological current.
"""
function update(x, y, salt_mM, lagged_salt_mM, t_s, dt_s,
                previous_angle, previous_base_derivative, base_activity,
                total_activity, last_rise_s; gain_pA=0.05)
    angle = relative_neck_angle(x, y)
    velocity = (angle - previous_angle) / dt_s
    neck_drive = sigmoid(-6.6721 * angle, -0.8882)
    base_derivative = 0.26 * neck_drive - 0.49 * base_activity + 0.04
    rise_time = (base_derivative > 0 && previous_base_derivative <= 0) ? t_s : last_rise_s
    phase = isfinite(rise_time) ? exp(-0.2 * ((t_s-rise_time)-0.385)^2) : 0.0
    nacl_response = sigmoid(-800.0 * (salt_mM-lagged_salt_mM), -8.0)
    sensory_drive = 0.35 * nacl_response * phase
    total_derivative = 0.26 * neck_drive + sensory_drive - 0.49 * total_activity + 0.04
    next_base = base_activity + dt_s * base_derivative
    next_total = total_activity + dt_s * total_derivative
    excess = max(next_total-next_base, 0.0)
    current = max(gain_pA, 0.0) * excess
    return (angle=angle, velocity=velocity, phase=phase, nacl_response=nacl_response,
            sensory_drive=sensory_drive, base_derivative=base_derivative,
            base_activity=next_base, activity=next_total, excess=excess,
            last_rise_s=rise_time, current_pA=current)
end

end
