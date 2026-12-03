# W-B08 handoff — derived timed touch avoidance

## Earlier overlapping flat-pulse condition (2026-12-02)

Ran the official gentle posterior-touch preset as the common forward-start input (seed 8202027, 13.99 s). The control is `results/W-B07/forward_start_control_13p99_seed8202027/`, identical input/seed/duration. The derived pulse was a flat 2 s at 4–6 s to ALML, ALMR, and AVM. The intensity was the actual ALM peak in the official gentle anterior preset: 6797.7196 pA/cell. AVM received this same scale by explicit user-authorized assumption. The combined matrix is samplewise additive, overlapping the start input from 4–6 s. Manifest labels it a derived experiment, not a complete official-condition reproduction.

## Earlier result

The pulse did not produce avoidance by the minimum rule. During 4–6 s, current-axis speed was +0.1515 L/s with pulse versus +0.1376 L/s in control. During 6–9 s it was +0.2565 versus +0.1399 L/s. Motion continued forward and increased after the pulse. ALML/R/AVM voltage and muscle-force outputs changed strongly, so the stimulus reached the circuit and motor readout; the requested behavioral response was not present.

Evidence: `alm_avm_derived_pulse_seed8202027/` (manifest and full NPZ), same-duration control above, `motion_windows.csv`, `neural_muscle_summary.csv`, `paired_response.gif`. Body direction uses the instantaneous head-tail axis; the position proxy is the arithmetic mean of 192 saved points, not a mass-weighted COM.

## Non-overlapping waveform follow-up (2026-12-03)

The actual posterior-touch input array has a mathematically nonzero last sample at 6.75 s (1.67e−13 pA/cell), then is exactly zero from 6.76 s; values above 1e−9 pA last through 5.39 s. The follow-up matched A/B/C set the added stimulus to t=8 s after confirming forward current-body-axis motion immediately beforehand. Runs use seed 8202027, identical initial-state hashes, standard tolerances, and 22 s. A is the start input only. For W-B08's C condition, the previous ALM/AVM target assumption was retained but the flat peak pulse was replaced by the original time-varying ALML gentle-anterior waveform applied to ALML, ALMR, and AVM. Each target peaks at 6797.72 pA/cell. The AVM and ALMR waveform mapping is explicitly derived and is not an official timed-condition reproduction. Added input has zero exact sample overlap with the start input and follows 1.24 s of exactly zero base samples. Its values above 1e−9 pA last through 17.38 s; floating-point tails below this remain nonzero through 19.53 s. Effective per-cell waveforms are saved in `effective_waveforms.csv`; input-dependent thresholds are recomputed and their measured changes are in `paired_analysis.csv`.

During 8–9 s, C's mean current-axis speed was −0.093 L/s versus +0.151 L/s in A; 83% of C's instantaneous samples were backward, compared with 11% in A. The one-second mean changed sign only in C. This meets the minimum short-backward response for this derived waveform condition. The response begins within the first second after stimulus onset; later 10–12 s windows include another brief reversal/suppression. C is forward after the material waveform ends at 17.38 s, including after exact zero begins at 19.54 s. Over 19.54–22 s, C's mean current-axis speed is +0.263 L/s versus +0.021 L/s in A. Speed projects displacement of the arithmetic mean of 192 resampled body points onto the midpoint current tail-to-head axis, not a mass-weighted COM; saved x/y are time-smoothed. No intensity exploration was done.

Evidence for the follow-up is in `results/W-B07B08/input_nonoverlap_20261203/` (`A_`, `B_`, `C_` run manifests and NPZs, `comparison_manifest.json`, `paired_analysis.csv`, `effective_waveforms.csv`, and `paired_A_B_C.gif`).
