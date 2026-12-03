# W-B07 / W-B08 follow-up — non-overlapping A/B/C comparison

## Input and timing audit

The retained input_mat_gentle_post_touch.npy has shape 1400×279 and dt=0.01 s. Although the array is padded through 13.99 s, its last mathematically nonzero sample is 6.75 s (1.67e−13 pA/cell); values exceed 1e−9 pA only through 5.39 s, and it is exactly zero beginning at 6.76 s. Existing control output moves forward over 7–8 s (current body-axis mean +0.1496 body lengths/s), so the added input was fixed at t=8 s. There are 0 exact-overlap samples; the interval from the last nonzero base sample to the added input is 1.24 s of exactly zero base-input samples.

A/B/C use seed 8202027, standard tolerances, 22 s, and identical initial state SHA-256 97cf40dc3ac3c58a91411d6ec3e651072b86e18bf64d1ce22fded7febfbd64df. Body direction is recalculated from the current saved head-tail axis; saved display coordinates are upstream time-smoothed. The PPC external-current pathway recomputes the input-dependent threshold after adding the external current. Threshold RMS differences for each target during stimulation are listed in paired_analysis.csv.

## Conditions

- **A:** gentle posterior-touch forward-start preset only.
- **B / W-B07:** A plus the original gentle anterior preset waveform, shifted to t=8 s and added samplewise. Targets and peak currents remain the original preset: ALML/R 6797.72 pA/cell; AVM 2998.99 pA/cell. Values above 1e−9 pA last through 17.38 s; exact stored floating-point tails remain nonzero through 19.53 s. This is a timing-shifted condition, not an exact official experiment timing reproduction.
- **C / W-B08:** A plus the original time-varying ALML waveform, shifted to t=8 s and copied to ALML, ALMR and AVM. Each peaks at 6797.72 pA/cell. The ALM-to-AVM/ALMR mapping is a derived assumption retained from the previous target choice; it is not claimed as official mapping reproduction. No peak-to-rectangle substitution was made. Values above 1e−9 pA last through 17.38 s; exact stored tails remain nonzero through 19.53 s.

Per-run manifests and merged input timeseries are in A_forward_only_seed8202027/, B_plus_shifted_anterior_seed8202027/, and C_plus_alm_waveform_seed8202027/.

## Behavior

Current body-axis mean speeds (body lengths/s):

| Window | A | B | C |
|---|---:|---:|---:|
| 5–8 s, before added input | +0.1370 | +0.1370 | +0.1370 |
| 8–9 s | +0.1505 | −0.0770 | −0.0930 |
| 9–10 s | +0.0759 | +0.0582 | +0.0186 |
| 10–11 s | +0.0881 | −0.0683 | −0.0088 |
| 11–12 s | +0.0676 | −0.1162 | +0.0330 |
| 17.39–19.53 s, numerical residual tail below 1e−9 pA | −0.0071 | +0.1081 | +0.2147 |
| 19.54–22 s, added input exactly zero | +0.0212 | +0.1681 | +0.2628 |

B's 8–9 s mean is backward while A remains forward; B also has backward one-second means at 10–12 s. C's 8–9 s mean is backward and below A; it has another brief backward mean at 10–11 s. Both added-stimulus conditions therefore meet the minimum brief backward/avoidance response for these tested conditions. The control does not show the same one-second backward response during the initial stimulus window. After the exact stored waveform reaches zero, both stimulated arms move forward, so persistent backward locomotion was not observed. This is a single-seed derived comparison and not biological or official timing/mapping validation.

## Evidence

- comparison_manifest.json: condition and initial-state identity.
- paired_analysis.csv: actual overlap, target/pA, input-conditioned threshold changes, and current-axis speed by pre/during/post and one-second windows.
- effective_waveforms.csv: saved A/B/C ALML, ALMR and AVM added input values at each timestep.
- paired_A_B_C.gif: 22 s side-by-side centerline, stimulus phase, and instantaneous/trailing-one-second current-axis speed.
- Analysis/render scripts: fundamental/worm/analyze_nonoverlap_touch.py, fundamental/worm/render_nonoverlap_touch_abc.py.

No neural, muscle, or body coefficients were changed and no strength search was performed.
