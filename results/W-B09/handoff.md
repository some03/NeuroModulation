# W-B09 handoff — derived RIV pulse

## Condition and implementation

Ran the official gentle posterior-touch preset as the common forward-start input (seed 8202027, 13.99 s). Control: `results/W-B07/forward_start_control_13p99_seed8202027/`. The derived pulse was 2700 pA separately to RIVL and RIVR from 4–7 s, once for 3 s. It is samplewise additive with the start input (overlap 4–6.75 s) and is explicitly not an official input mapping reproduction.

## Result

A moving direction change occurred, but it was a reversal, not a lateral body turn. During the pulse (4–7 s), current-axis velocity fell to +0.0198 L/s from +0.1286 L/s in control. After it, 7–10 s, velocity was −0.0719 L/s, while center motion remained 0.0737 L/s along a world bearing of +0.32°; control moved +0.1251 L/s at −145.10°. The RIV arm's mean head-tail axis stayed near +175.9°, with no matching large body-axis rotation. Thus the user-defined minimum of a moving trajectory with direction differing from control is present as a reversal; a lateral locomotion turn is **not confirmed**.

Neural and muscle differences are in `neural_muscle_summary.csv`. Full evidence: `rivlr_2700pA_3s_seed8202027/` (manifest and NPZ), same-duration control, `motion_windows.csv`, `paired_response.gif`. The NPZ stores the actual merged external-current input and representative neural/muscle states.

2026-12-03 follow-up: W-B09 was not rerun. Retain the label **RIV-stimulus backward response observed; lateral turn unconfirmed**. The reversal along the near-unchanged body axis is not described as a turn.
