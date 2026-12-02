# W-N03 handoff — live field-to-body loop

## Implementation

Added an optional `sensory_field` argument to `run_network_julia` and a minimal PPC hook in `proprioception_simulation.py`. At every 0.01 s coupling step the Julia loop reconstructs head position from the current unsmoothed `b_solution` through official `solve_xy_single`, evaluates a native-coordinate smooth field, updates q and the W-N02 adaptation state, and creates ASHL/R current. The same zero-order-held sensory current is added once to the base external current used by `compute_Vth` and the neural RHS. The body equations, neural equations, muscle equations, and PPC schedule are unchanged. If the optional field config is absent, the prior input path runs; with G=0, all five saved core arrays (voltage, body angle, x/y, muscle force) are bit-identical to the no-hook run for the same 13.99 s condition.

The controller-free field was fixed from an existing no-field trajectory before the ON run: normal (−1,0), boundary=1.5 native units, width=2 native units. q is dimensionless logistic field; adapter settings are W-N02's tau=2 s, alpha=0.5, G=5 pA/cell. Same seed 8202027, same gentle posterior start input, duration=13.99 s, standard tolerances. G=0 and G=5 runs are paired. No legacy series controller was enabled.

## Result

**Closed-loop connection achieved; avoidance behavior not achieved.** q was recomputed from the live head position on each coupling step (recorded q range 0–0.9979 with 1400 distinct samples). At G=5, ASH current ranged 0–3.4425 pA/cell; G=0 current was exactly zero. Against G=0, ASHL/ASHR differed by max 3.086/2.335 mV (RMS 2.300/1.740 mV). Aggregate muscle force differed (max 5489.4 native units, RMS 169.3), confirming a path through neural and motor readout. The G=0 arm is bit-identical to the no-hook run of the exact same 13.99 s, same-seed baseline for x/y, voltage, muscle force and phi.

No minimum avoidance response occurred: during 4–7 s, current-axis speed remained forward at +0.1233 L/s (G=5) and +0.1286 L/s (G=0). During 8–10 s, it was +0.1275 versus +0.1132 L/s. The worm continued moving into the high-q region; no low-q steering, backward departure, or reduced exposure was observed. These runs verify connectivity, not biological validity or navigation.

## Evidence

- `field_g0_seed8202027/`, `field_ash_g5_seed8202027/` (full NPZ and manifests)
- Exact OFF equivalence control: `../W-B07/forward_start_control_13p99_seed8202027/`
- `motion_windows.csv`, `neural_muscle_summary.csv`, `paired_response.gif`, `live_q_current.png`
- Source changes: `fundamental/worm/vendor/modWorm/proprioception_simulation.py`, `predefined_classes_nv.py`; runner configuration and output are in `fundamental/worm/run_baseline.py`.

The saved display coordinates are postprocessed; online q used the current 24-segment PPC state before display smoothing.
