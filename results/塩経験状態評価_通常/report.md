# Salt experience integration: GPU comparison

## Conditions and implementation

Cook/modWorm PPC with live smooth-boundary field; seed 8202027, 20 s test, GPU CUDA Tsit5 neural solver, shared initial field q=0.560 (59.0 mM; mapping midpoint is 50 mM), odor/ASH sensory gain 0, fixed Vth policy base. The physical mM mapping and molecular-to-current scales are explicit integration hypotheses, not calibrated biology. Conditioning was 300 s at 25 or 100 mM from common zero context state; control conditions retain current salt response but hold context at zero.

ASER context state evolves once per PPC coupling step, outside ODE RHS evaluations. It adjusts a relative glutamate-release proxy, which is mapped to bilateral AIB current. The contact map uses an excitatory/inhibitory proxy and does not claim an exact native receptor current. No direct steering or reversal FSM is used.

## GPU run summaries (10–20 s test window)

| Condition | Initial context | Mean context | Mean ASER release proxy | Mean AIB current pA | Mean body-axis velocity | Net displacement |
|---|---:|---:|---:|---:|---:|---:|
| A_low_salt_history | -0.167 | 0.020 | 0.505 | 0.02522 | -7.285 | 14.64 |
| B_high_salt_history | 0.333 | 0.520 | 0.629 | 0.6499 | -7.277 | 13.55 |
| C_low_salt_control | -0.167 | 0.000 | 0.500 | -2.253e-07 | -7.278 | 13.6 |
| D_high_salt_control | 0.333 | 0.000 | 0.500 | -2.253e-07 | -7.278 | 13.6 |

## Interpretation

The run started at q=0.560, corresponding to 59.0 mM under the assumed q-to-mM mapping, rather than exactly 50 mM. These are first-pass Cook integration observations from one seed. They test transfer and behavior under the stated proxy, not biological calibration. Successful run completion confirms execution only. Acquisition is represented by the specified conditioning update; retention is represented by the carried scalar; behavioral preference requires consistent movement toward the relevant concentration side and is not inferred from speed alone.

## Evidence status

Experience state differs by construction after the 300 s conditioning update: confirmed in the implemented proxy. ASER release and AIB current differ between active low/high history: observed in the GPU traces. Current salt-change response remains in the fixed-state controls. Body-axis speed differs by less than 0.01 native units/s between all four means in the evaluation window; no distinct low-versus-high preference behavior is demonstrated. Acquisition, retention, downstream transfer, behavior, and biological validation are separate claims; only proxy acquisition/retention and transfer to AIB current were observed here.

## Files

- `data.csv`: 10 ms rows with salt concentration, context state, release proxy, AIB current, ASER/AIB V/Vth/gate and body-axis speed.
- `result.gif`: aligned 10 fps body trajectories and concentration/state labels.
- `raw/<condition>/run_manifest.json` and `timeseries.npz`: full per-run configuration and traces.
- `../condition/worm/H_ASER/conditions/`: condition JSONs.
