# W-B08 handoff — derived timed touch avoidance

## Condition and implementation

Ran the official gentle posterior-touch preset as the common forward-start input (seed 8202027, 13.99 s). The control is `results/W-B07/forward_start_control_13p99_seed8202027/`, identical input/seed/duration. The derived pulse was a flat 2 s at 4–6 s to ALML, ALMR, and AVM. The intensity was the actual ALM peak in the official gentle anterior preset: 6797.7196 pA/cell. AVM received this same scale by explicit user-authorized assumption. The combined matrix is samplewise additive, overlapping the start input from 4–6 s. Manifest labels it a derived experiment, not a complete official-condition reproduction.

## Result

The pulse did not produce avoidance by the minimum rule. During 4–6 s, current-axis speed was +0.1515 L/s with pulse versus +0.1376 L/s in control. During 6–9 s it was +0.2565 versus +0.1399 L/s. Motion continued forward and increased after the pulse. ALML/R/AVM voltage and muscle-force outputs changed strongly, so the stimulus reached the circuit and motor readout; the requested behavioral response was not present.

Evidence: `alm_avm_derived_pulse_seed8202027/` (manifest and full NPZ), same-duration control above, `motion_windows.csv`, `neural_muscle_summary.csv`, `paired_response.gif`. Body direction uses the instantaneous head-tail axis; the position proxy is the arithmetic mean of 192 saved points, not a mass-weighted COM.
