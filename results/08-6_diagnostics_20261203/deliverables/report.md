# 08-6 diagnostics and module priorities

**Run date:** 2026-12-03
**Baseline:** modWorm Cook/PPC `10912b4e09c72ba3430573f0b93a48c6e86b5614`, standard stored outputs, seed 8202027 where available.
**Handoff:** this folder contains the three deliverables `report.md`, `data.csv`, and `result.gif`.

## Outcome

The existing W-N03 output establishes that the field-to-ASH hook runs, but not that the worm avoids the field. q/current differences are present at ASH; with the current input-dependent threshold, ASH voltage and threshold move together and the difference is almost absent in `V−Vth`. Tiny differences continue through the measured interneuron and motor outputs, muscle, and current-axis motion. The earlier threshold-exclusion run showed larger ASH/interneuron changes but only modest downstream/muscle changes; it is a diagnostic model change and does not establish a better biological model.

M1–M3 are now placed as separate, source-registered components. Their short probes run independently. None is connected to Cook/PPC in this task, and none is claimed to explain or complete W-N03 avoidance.

## V1 · stimulus versus opening transient

I tried a new short no-touch Cook run, but the runner stopped before the solver started: this environment has no `julia` executable on `PATH` (`PyJulia` raised `FileNotFoundError`). The existing 60 s no-input output with seed 8202027 was reused for a descriptive opening comparison with W-N03 touch/G=0.

It is **not a matched initial-state pair**. Although initial neural voltage and `phi` match exactly, initial body x/y differ by 0.151/0.385 native units and muscle activity differs by 1.0 maximum. The first 0–2 s current-axis velocity is −0.228 L/s (no-touch) and −0.140 L/s (touch/G=0); backward fractions are 0.960 and 0.910. Both reverse initially, and this comparison cannot identify touch as the cause. The prior no-input run also has different run provenance and 60 s duration. A matched no-touch/touch pair from a single serialized full initial state remains the next control needed to assign the early reversal.

No field-OFF/G=5 causal contrast was rerun. Existing W-N03 G=0/G=5 files are used for transmission only. Therefore an opening reversal is an observed motion, not evidence of odor-evoked avoidance.

## V2 · where transmission contracts

The analysis reuses the existing W-N03 G=0/G=5 and W-B07 A/B arrays; no W-N03 rerun was needed. It resolves neural names through the current cell ledger and includes ASH, AIB, AVA/AVD/AVE, AVB/PVC, ADAL, SMBVR, the motor-population mean, dorsal/ventral muscle activity and force. Paired time series and stage means are in `data.csv`; body-axis window summaries are imported from `results/W-N03/transmission_diagnostic_20261203/stage_comparison.csv`.

During the high-q window (5–8 s), W-N03 G=5 has mean q=0.843 and mean ASH input 2.969 pA/cell. ASHL `V−Vth` is −0.00057 mV versus +0.00026 mV in G=0; saved gate is approximately 0.09091 in both. ADAL `V−Vth` differs by only about −0.00014 mV. The selected motor SMBVR also differs by only 0.00029 mV in `V−Vth`; its saved gate and the motor-population mean remain close. Dorsal/ventral activity changes by under 0.001 each, and body-axis mean speed is +0.1379 versus +0.1370 L/s. This is continued forward motion in a high-q window, not low-q-directed avoidance.

The implementation computes `Vth = solve(UU, solve(LL, bb − I_ext))`; the activity target uses a sigmoid of `B·(V−Vth)` followed by dynamic gate rise/fall. Thus the W-N03 input can change both V and Vth before the gate. In 5–8 s, AIB `V−Vth` is 0.000194 mV (G=0) versus 0.000150 mV (G=5); AVA is 0.000382 versus 0.000363, AVD 0.000311 versus 0.000279, AVE 0.000102 versus 0.000088, AVB 0.000451 versus 0.000431, and PVC 0.000377 versus 0.000353. The motor-population mean is 0.001370 versus 0.001439 mV with mean gate 0.090911 versus 0.090911. This confirms the first large contraction at the threshold/gate transform and a small downstream difference, rather than a specific downstream circuit being proven absent.

The existing trace contains voltage/threshold/gate and muscle readouts, but **does not contain edge-resolved synaptic current or conductance contributions**; those are marked unavailable rather than reconstructed. The source muscle transform is also nonlinear and saturating, but activity is about 0.5558/0.5276 (dorsal/ventral, G=5) in this window, far from its unit ceiling. The available data do not support muscle saturation as the primary loss point. Dorsal/ventral means are close; small aggregate movement differences cannot resolve brief cancellation in the body solver. Force means are 3334.9/3165.4 native (G=5) versus 3331.1/3162.8 (G=0), also a small relative difference.

Separate W-B07 touch stimulation produces much larger changes in AIB/command and motor stages, muscle activity, and short reversal. That is a direct touch-input route and a scale reference only. It does not calibrate ASH odor gain or demonstrate that an odor signal should cause the same response.

Prior paired W-N03 `Vth include/exclude` outputs supply a useful *diagnostic* contrast: excluding sensory current only from the `Vth` calculation increases ASH and ADAL `V−Vth`, but the resulting motor/muscle/body effect remains modest and forward. Since the dynamic q histories diverged between those closed-loop runs, this does not fully isolate the threshold transform under identical sensory replay. Do not treat exclusion as a physiological correction.

**One next change:** implement an offline replay of the exact saved q/sensory-current time series into matched Cook copies while varying only whether that sensory current contributes to `Vth`. This isolates the threshold-transform question without changing neural, muscle, or body coefficients. Keep it a diagnostic model comparison; do not connect M1/M2/M3 until this input-stage result is clearer.

## V3 · concentration, trend, and adaptation

The Odor front-end component was run separately from body motion with a 0.05 s sampled input: constant q=0.3, ramp-up to 0.9, ramp-down to 0.3, then constant q=0.3. The current profile and the internal adaptation state respond to level and history. On the two constant 0.3 portions, mean proxy current falls from 1.223 pA to 0.613 pA as the adaptation state settles. The up/down segments have opposite finite-difference `dq/dt` proxies (about +0.197 and −0.193 s⁻¹).

The current adapter's state is a low-pass history of q, not an explicit signed `dq/dt` channel. The probe confirms level/history-dependent current but does not show any neural computation of the sign of concentration change, and it is not a spatial/closed-loop navigation result. Input profile, q, finite-difference proxy, state b, and current are all in `data.csv`.

## M1–M3 · placed components and independent runs

| Candidate | Implemented component and short probe | Observed component response | Integration / behavior status |
|---|---|---|---|
| M1 · GLR-1/GLR-5 in AIB for quinine | Fast and slow receptor occupancy channels plus an intracellular-calcium proxy; normalized low (0.25) and high (0.90) 2 s glutamate-drive pulses | High input gives a larger fast response (0.643 vs 0.333) and slow calcium proxy (peak 0.105 vs 0.055). | Component run only; uncalibrated kinetics/scales. Cook connection, quinine reproduction, reversal and odor behavior not run. [Zou et al. (2018)](https://doi.org/10.1038/s41467-018-06819-5) |
| M2 · RIM/tyramine/TYRA-2/ASH state modulation | Release/receptor proxy under identical RIM activity, with food-deprivation proxy 0 vs 1 | Under the explicitly assumed deprivation-suppresses-release mapping, peak candidate ASH gain is 1.272 for fed-like and 1.000 for deprived-like input. | Component run only; model is not a fitted reproduction of Ghosh et al., not connected to Cook, and not evidence for a general odor gain. [Ghosh et al. (2016)](https://doi.org/10.1016/j.neuron.2016.10.030) |
| M3 · olfactory turning sequence | Read-only q-trend and activity-order observer on a synthetic ordered SMB/SAA/RMD/SMD/RIV trace | Emits forward-head-swing, reversal-associated, and turn-associated labels; emits no motor command or current. | Synthetic component run only; existing Cook outputs lack matched population activity suitable to test the published fluorescence sequence. [Kramer et al. (2026)](https://doi.org/10.1038/s41593-026-02257-5) |

The M1 source is quinine-specific; it is a candidate for the sensory-to-AIB path, not established for octanol-like W-N03. M2's source is a food-odor/high-osmolarity decision context. M3's ordered phases are observed in a synthetic trace only; the observer avoids a timer-driven neural FSM. These modules do not contain direct reversal/turn control.

The cited Tanimoto et al. (2017) 2-nonanone simulation is relevant as a **behavioral comparison model** because it maps concentration history to action transitions and departure trajectories, but its simplified locomotion is not the Cook neural→muscle→body model; no local code reproduction was performed. Ghosh et al. (2016) is used as a mechanism reference with its specific competing-stimulus context, not as generic odor avoidance. Dekkers et al. (2021) concerns salt-dependent ASE/ASH plasticity and is not transferred to volatile odor. These distinctions follow the task's source audit; none is evidence that the same mechanism is required in W-N03.

## V4 · priority and status

| Diagnostic | State | Evidence-based interpretation |
|---|---|---|
| V1: opening reversal cause | Existing outputs compared; matched rerun blocked before solver start | Same-seed old no-input is not same full initial body/muscle state. Keep cause unassigned. |
| V2: weak W-N03 transmission | Observed, not a proof of missing circuitry | Current reaches ASH; threshold tracking is the first measured contraction. Motor/gate and muscle differences remain small. Edge current is unrecorded. |
| V3: temporal sensory response | Isolated component confirmed | q history alters current; signed trend is calculated only for analysis, not fed to the neural model. |
| V4: missing-function decision | Capability remains uncertain | No evidence that the Cook baseline is intrinsically unable to orient away. New candidates remain hypotheses/components, not mandatory causes. |

**Minimum completion:** V2 identifies where the measured difference first contracts; V3 distinguishes level/history from signed change; M1–M3 have isolated, assumption-documented implementations and short component evidence. W-N03 behavior remains unachieved, and the matched V1 control plus identical sensory-replay threshold diagnostic remain outstanding. Official examples and biological validation were not reproduced here.

## Evidence and code

- `data.csv`: V3 and M1–M3 probes, existing per-cell W-N03 G=0/G=5 traces, W-B07-derived stage summaries, and the unmatched V1 opening comparison.
- `result.gif`: animated marker over four diagnostic panels; it is a component visualization, not a Cook worm behavior movie.
- `../manifest.json`: run settings and blocked solver attempt.
- Implementations: `Zou_2018_Decoding_Sensory_Input_by_Two_Glutamate_Receptors/`, `Ghosh_2016_Hunger_Dependent_Multisensory_Decisions/`, `Kramer_2026_Neural_Sequences_Directed_Olfactory_Turning/`.
- Runner: `fundamental/worm/run_08_6_diagnostics.py`.
- Reused W-N03 analysis: `results/W-N03/transmission_diagnostic_20261203/` and prior `results/W-N03/odor_component_reuse_20261203/`.
