# W-N02 handoff — field-relative q to ASH input

## Result

- Added Project-derived adapter `fundamental/projects/odor_sensory.py`. It accepts relative q in [0,1], uses the stated provisional values `tau=2 s`, `alpha=0.5`, `G=5 pA/cell`, and emits a finite ASHL/R current series. It also defines a smooth boundary q in native coordinates for future field use. These parameters are uncalibrated proxies, not measured receptor kinetics or an equation attributed to Zahratka et al.
- Connected the ASH current series to the Cook/PPC external-current matrix, which the official solver uses for both neural integration and input-dependent threshold calculation. Added separate q, adaptation and sensory-current arrays to the NPZ.
- Ran same-seed 3 s ON (`G=5`) and OFF (`G=0`) arms at standard tolerances. q is 0→1→0; each cell receives 0–5 pA (finite). Max absolute ASH voltage differences are 4.496 mV for ASHL and 3.402 mV for ASHR; RMS differences are 3.005 and 2.274 mV. Thus a time-series neural difference is present; body avoidance was not evaluated.
- G=0 produces exactly zero added sensory current. The paired arms have identical seed, q schedule, baseline and solver.
- An earlier fixed 5 pA square-pulse pilot is retained at `ash_pulse_on_3s/`; it was superseded by the q-adapted ON/G=0 pair and is not used for the minimum result.

## Status

**Minimum component and Cook-input connection achieved.** The source is an effective octanol-like ASH proxy only; q is dimensionless and body/environment coordinates are native, with no physical concentration calibration. This is a prescribed q trace, not yet a position-sampled closed loop.

## Evidence

- `ash_adapted_on_3s/` and `ash_adapted_gain0_3s/` (manifests and NPZ)
- `q_to_current.csv`, `ash_on_off_summary.csv`, `q_to_ash_current.png`
- `../W-N03/` records the unclosed-loop boundary between this result and W-N03.
