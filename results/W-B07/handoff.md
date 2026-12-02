# W-B07 handoff — anterior-touch backward

## Result

- Implemented `gentle_anterior_touch` in the Cook/PPC launcher by selecting the retained official preset without editing its array. Ran seed 8202026 for its full 13.99 s at standard tolerances. The manifest records baseline/profile, preset SHA-256, solver, dt, tolerances and initial body conditions.
- Nonzero delivered columns map to AVM (max 2998.99 pA), ALML and ALMR (each max 6797.72 pA); activity spans through 11.53 s. Input is stored in `anterior_official_1seed/timeseries.npz`.
- The instantaneous tail-to-head axis projection of the 192-point arithmetic mean position has brief negative samples (2.16 s total). The most negative rolling 1 s mean is −0.01743 L/s at 1.58–2.58 s (about 0.355 native units, 0.0174 body lengths). The matched same-seed no-input arm is −0.46884 L/s in that same interval and reaches −0.54782 L/s in its most negative rolling window. The stimulated arm therefore contains a small backward interval, but the movement is not visually clear at the saved scale and the control also moves backward more strongly; this is not evidence that touch induced backward movement. Integer-second means from 0–13 s are all forward.
- The same-seed no-input output in `../locomotion08_5/no_input_seed8202026/` differs in voltage, muscle force and body angle. This shows a stimulus-associated response, but does not establish stimulus-induced backward movement.

## Status

**Partial only; minimum behavioral confirmation not claimed.** Official input and Cook/PPC run are verified, and a small negative 1 s current-axis interval is measurable. Tailward displacement is not visually clear in the saved coordinates, and the no-input arm reverses more strongly. Do not mark `touch_induced_backward_verified`. No weights or body parameters were tuned.

## Evidence

- `anterior_official_1seed/run_manifest.json`, `timeseries.npz`
- `current_axis_velocity_1s.csv`, `anterior_touch.gif`, `anterior_backward_window.gif`, `anterior_backward_window_start_end.png`
- Existing same-seed no-input control: `../locomotion08_5/no_input_seed8202026/`

Direction is calculated from each frame's tail-to-head vector; velocity is the arithmetic mean of 192 resampled body points, not a mass-weighted COM. The run is a locally composed official-components profile, not a verbatim notebook reproduction or biological validation.
