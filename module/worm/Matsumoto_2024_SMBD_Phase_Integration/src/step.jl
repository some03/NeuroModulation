module MatsumotoSMBD
export current
"""NaCl down-step gated by a head-angle phase proxy; gain and phase mapping are assumptions."""
current(dCdt, head_angle; gain_pA=0.05) = gain_pA*max(-dCdt,0.0)*max(sin(head_angle),0.0)
end
