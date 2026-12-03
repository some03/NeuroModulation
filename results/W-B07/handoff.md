# W-B07 handoff — anterior-touch backward

## Result

- Implemented `gentle_anterior_touch` in the Cook/PPC launcher by selecting the retained official preset without editing its array. Ran seed 8202026 for its full 13.99 s at standard tolerances. The manifest records baseline/profile, preset SHA-256, solver, dt, tolerances and initial body conditions.
- Nonzero delivered columns map to AVM (max 2998.99 pA), ALML and ALMR (each max 6797.72 pA); activity spans through 11.53 s. Input is stored in `anterior_official_1seed/timeseries.npz`.
- The instantaneous tail-to-head axis projection of the 192-point arithmetic mean position has brief negative samples (2.16 s total). The most negative rolling 1 s mean is −0.01743 L/s at 1.58–2.58 s (about 0.355 native units, 0.0174 body lengths). The matched same-seed no-input arm is −0.46884 L/s in that same interval and reaches −0.54782 L/s in its most negative rolling window. The stimulated arm therefore contains a small backward interval, but the movement is not visually clear at the saved scale and the control also moves backward more strongly; this is not evidence that touch induced backward movement. Integer-second means from 0–13 s are all forward.
- The same-seed no-input output in `../locomotion08_5/no_input_seed8202026/` differs in voltage, muscle force and body angle. This shows a stimulus-associated response, but does not establish stimulus-induced backward movement.

## Status

**Follow-up minimum backward response observed with a non-overlapping forward-start control.** The earlier 13.99 s anterior-only comparison remains partial: its control moved backward more strongly. In the later matched A/B/C follow-up, the forward-start control was moving forward before the added stimulus; after shifting the original gentle anterior preset to t=8 s, A remained forward over 8–9 s (+0.151 L/s) while B moved backward (−0.077 L/s). This meets the requested short backward minimum for the shifted-preset condition, not the official experiment's original timing. No weights or body parameters were tuned.

## Evidence

- `anterior_official_1seed/run_manifest.json`, `timeseries.npz`
- `current_axis_velocity_1s.csv`, `anterior_touch.gif`, `anterior_backward_window.gif`, `anterior_backward_window_start_end.png`
- Existing same-seed no-input control: `../locomotion08_5/no_input_seed8202026/`

Direction is calculated from each frame's tail-to-head vector; velocity is the arithmetic mean of 192 resampled body points, not a mass-weighted COM. The run is a locally composed official-components profile, not a verbatim notebook reproduction or biological validation.


## Forward-start paired follow-up

Ran seed 8202027 with the same official gentle posterior-touch start input in both arms. The 13.99 s no-anterior arm had a positive current-axis velocity from 2–13.99 s. The anterior arm added the complete official gentle anterior preset elementwise at t=4 s; its ALML/R peaks were 6797.72 pA each and AVM peak 2998.99 pA. Both inputs overlap from 4.00–6.75 s; the anterior preset's last nonzero sample is at 15.53 s. These are the original preset waveforms, time-shifted, not a verbatim official experimental timing.

At 4–6 s, mean current-axis speed was +0.1282 L/s with anterior input and +0.1352 L/s in control. The 5–7 s part is more suppressed, but remains forward; no 1 s backward interval was found during the active anterior preset (4–15.53 s). Neural and muscle changes were large and saved, but W-B07's backward-motion minimum remains **not achieved**. The later control-only reversal from the first run remains a control behavior and is not attributed to anterior touch.

Paired evidence: `forward_start_control_seed8202027/`, `forward_start_anterior_shift_seed8202027/`, `motion_windows.csv`, `neural_muscle_summary.csv`, and `paired_response.gif`. The 13.99 s control is also kept separately at `forward_start_control_13p99_seed8202027/` for exact-duration comparisons in W-B08/W-B09/W-N03.

## Non-overlapping forward-start follow-up (2026-12-03)

Inspected the actual `input_mat_gentle_post_touch.npy`: final mathematically nonzero sample is 6.75 s (1.67e−13 pA/cell); values fall below 1e−9 pA after 5.39 s, and the array is exactly zero starting at 6.76 s. The existing control's mean current-body-axis speed over 7–8 s is positive (+0.1496 L/s), so t=8 s was selected. In the new matched A run, that window is also forward (+0.1588 L/s). A, B, and C were run at standard tolerances, seed 8202027, 22 s; saved initial-state hashes are identical. A is the start input only. B adds the original gentle anterior preset waveform at 8 s. The added matrix differs from A at zero overlapping samples; there are 1.24 s of exactly zero base-input samples before the added waveform. B targets ALML/R (6797.72 pA peak each) and AVM (2998.99 pA peak), with the original preset's distinct waveforms. Their amplitudes exceed 1e−9 pA through 17.38 s; floating-point tails below that threshold remain nonzero until 19.53 s. The PPC recomputes the input-dependent threshold from summed external current; saved target threshold RMS differences from A during material waveform activity are tabulated in `paired_analysis.csv`.

In the 8–9 s current-axis window, B averaged −0.077 L/s while A averaged +0.151 L/s; backward fractions in instantaneous samples were 0.83 and 0.11 respectively. B also had negative one-second means at 10–12 s. After the exact added waveform reaches zero, 19.54–22 s mean speed is +0.168 L/s in B versus +0.021 in A; no sustained backward motion remains. Velocity projects the per-step displacement of the arithmetic mean of 192 resampled body points onto the midpoint current tail-to-head axis (not a mass-weighted COM); the saved x/y trajectories are time-smoothed. The brief reversals are stimulus-associated in this single pair, but do not establish biological validity or exact source-notebook timing reproduction. Full input arrays, time-window analysis, and A/B/C trajectory GIF are in `../W-B07B08/input_nonoverlap_20261203/`.
