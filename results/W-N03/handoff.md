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

## Existing-output transmission analysis (2026-12-03)

Did not rerun W-N03. Compared the existing same-seed G=0/G=5 outputs through `analyze_w_n03_transmission.py`. The sensory-to-neuron connection is evident: in 5–8 s, mean q is 0.865 (G=0) and 0.843 (G=5), while ASH current is 0 versus 2.969 pA/cell. ASHL/ASHR voltage RMS differences are 2.679/2.027 mV; their synaptic-gate means differ by only −3.47e−6/−2.14e−6. Local q>=0.5 exposure is 1.0 in both conditions in this window.

Representative interneurons were selected by two criteria: direct Cook chemical connectivity from ASHL/R, and the six largest full-run voltage RMS differences among those direct targets that the cell ledger classifies as `inter`. These are ADAL, ADAR, AIZL, AIAR, AVHL, and AVHR. In 5–8 s their G5-vs-G0 voltage RMS differences are 0.383, 0.336, 0.199, 0.168, 0.161, and 0.105 mV. Motor representatives were then restricted to ledger `motor` cells with Cook chemical input from one of those selected interneurons, and ranked by observed full-run voltage RMS difference. The selected cells are SMBVR, VD01, RIML, and SMBDR; their 5–8 s differences are 0.070, 0.042, 0.032, and 0.032 mV. Their mean synaptic-gate changes are below 4.5e−7. Selection and Cook synaptic weights are in `transmission_analysis/selected_neural_cells.csv` and `analysis_manifest.json`.

The change weakens at motor-to-muscle output: during 5–8 s, mean dorsal and ventral activity differences are +0.00063 and +0.00043; dorsal-minus-ventral activity differs by only +0.00020. Current-body-axis mean speed is +0.13699 versus +0.13791 L/s (delta +0.00092), and mean heading differs by 0.06 degrees. During 8–10 s, speed differs by +0.01432 L/s and heading by 1.55 degrees, but q>=0.5 exposure remains 1.0 and the worm does not turn away or retreat. The first layer where the difference becomes very small is motor synaptic gates, followed by muscle asymmetry and movement; neural membrane voltage differences remain detectable upstream. The local q and exported positions are not a physical concentration calibration, and exported x/y are time-smoothed.

Detailed 1-second-window metrics are saved in `transmission_analysis/stage_metrics.csv`; the file compares local q/current, ASH voltage/gate, selected direct interneurons, selected motor cells, dorsal/ventral activity/force, current-axis speed, heading and exposure. `analysis_manifest.json` documents cell-selection rules and coordinate caveats.
