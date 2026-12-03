module ChengAWBIntensity

export current

"""Return low/high branch activations and a signed AWB current proxy.

The source experiment reports inward current in AWB at low IAA and outward
current at high IAA. Relative W-N03 q, the crossover, slope, and current scale
are explicit derived assumptions, not fitted source parameters.
"""
function current(q, gain_pA, midpoint, slope_per_q)
    all(isfinite, (q, gain_pA, midpoint, slope_per_q)) || error("non-finite AWB intensity input")
    0.0 <= q <= 1.0 || error("relative q must be in [0,1]")
    gain_pA >= 0.0 && slope_per_q > 0.0 || error("gain must be nonnegative and slope positive")
    0.0 <= midpoint <= 1.0 || error("q midpoint must be in [0,1]")
    low = 1.0 / (1.0 + exp(-clamp((midpoint - q) * slope_per_q, -60.0, 60.0)))
    high = 1.0 / (1.0 + exp(-clamp((q - midpoint) * slope_per_q, -60.0, 60.0)))
    low, high, gain_pA * (low - high)
end

end # module
