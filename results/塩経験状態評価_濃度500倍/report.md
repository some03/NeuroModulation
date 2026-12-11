# Salt experience integration: GPU comparison

## Conditions and implementation

Cook/modWorm PPC with live smooth-boundary field; seed 8202027, 20 s test with 500x concentration contrast, GPU CUDA Tsit5 neural solver, 500x field contrast; shared initial q=0.560 maps to about 4,556 mM with C=50+(q-0.5)*150*500; experience concentrations remain 25/100 mM, odor/ASH sensory gain 0, fixed Vth policy base. The physical mM mapping and molecular-to-current scales are explicit integration hypotheses, not calibrated biology. This is an intentionally nonphysiological concentration-scale diagnostic. Conditioning was 300 s at 25 or 100 mM from common zero context state; control conditions retain current salt response but hold context at zero.

ASER context state evolves once per PPC coupling step, outside ODE RHS evaluations. It adjusts a relative glutamate-release proxy, which is mapped to bilateral AIB current. The contact map uses an excitatory/inhibitory proxy and does not claim an exact native receptor current. No direct steering or reversal FSM is used.

## GPU run summaries (10–20 s test with 500x concentration contrast window)

| Condition | Initial context | Mean context | Mean ASER release proxy | Mean AIB current pA | Mean body-axis velocity | Net displacement |
|---|---:|---:|---:|---:|---:|---:|
| A_low_salt_history | -0.167 | 0.275 | 0.568 | 0.3546 | -7.233 | 10.44 |
| B_high_salt_history | 0.333 | 0.579 | 0.644 | 0.7355 | -7.231 | 8.341 |
| C_low_salt_control | -0.167 | 0.000 | 0.500 | 0.01239 | -7.271 | 9.551 |
| D_high_salt_control | 0.333 | 0.000 | 0.500 | 0.01239 | -7.271 | 9.551 |

## Interpretation

These are first-pass Cook integration observations from one seed. They test transfer and behavior under the stated proxy, not biological calibration. Successful run completion confirms execution only. Acquisition is represented by the specified conditioning update; retention is represented by the carried scalar; behavioral preference requires consistent movement toward the relevant concentration side and is not inferred from speed alone.

## Files

`condition_modules.json` records the 500x interpretation, GPU manifests, and run files. Condition JSONs are under `condition/worm/H_ASER/conditions/concentration500x/`.

- `data.csv`: 10 ms rows with salt concentration, context state, release proxy, AIB current, ASER/AIB V/Vth/gate and body-axis speed.
- `result.gif`: aligned 10 fps body trajectories and concentration/state labels.
- `raw/<condition>/run_manifest.json` and `timeseries.npz`: full per-run configuration and traces.
- `../condition/worm/H_ASER/conditions/`: condition JSONs.
