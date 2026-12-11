# Salt experience integration: GPU comparison

## Conditions and implementation

Cook/modWorm PPC with live smooth-boundary field; seed 8202027, 20 s test, GPU CUDA Tsit5 neural solver, field q→mM mapping C=50+(q−0.5)×150×1 mM, odor/ASH sensory gain 0, fixed Vth policy base. The physical mM mapping and molecular-to-current scales are explicit integration hypotheses, not calibrated biology. Conditioning was 300 s at 25 or 100 mM from common zero context state; control conditions retain current salt response but hold context at zero.

All four modules were enabled: Hiroki context state; Vidal-Saez DAG→PKC-1→UNC-64 reduced state proxy; Hironaka-Sumi ASER→AIYR signed receptor current proxy replacing the existing Cook ASER→AIYR edge; and Matsumoto phase-gated SMBD response proxy to NaCl decreases. Updates occur once per PPC step, outside ODE RHS evaluations. Molecular kinetics, receptor scales, the sin(head-angle) phase proxy, and the added pA gains are assumptions, not fitted values. Direct steering/FSM is off.

## GPU run summaries (10–20 s test window)

| Condition | Initial context | Mean context | Mean ASER release proxy | Mean AIB current pA | Mean body-axis velocity | Net displacement |
|---|---:|---:|---:|---:|---:|---:|
| A_low_salt_history | -0.167 | 0.019 | 0.504 | 0.02317 | -2.759 | 18.69 |
| B_high_salt_history | 0.333 | 0.518 | 0.629 | 0.6477 | -5.407 | 10.28 |
| C_low_salt_control | -0.167 | 0.000 | 0.500 | 1.332e-05 | -4.248 | 11.75 |
| D_high_salt_control | 0.333 | 0.000 | 0.500 | 1.254e-05 | -4.689 | 11.33 |

## Interpretation

This is one-seed GPU evidence under the stated proxies, not biological validation. Experience state and ASER/AIB/AIY/SMBD pathway currents changed. Mean speed differs between history conditions, but the low/high conditions do not show a consistent direction toward their respective trained concentration; the 500x control runs also change direction relative to active-history runs. Thus the modules altered movement, while salt-preference behavior is not established. At 500x, the same field mapping gives ~4556 mM at initial q=0.560, so interpret this only as a signal-scale diagnostic.

## Sources and files

- Hiroki et al. 2022: https://doi.org/10.1038/s41467-022-30279-7
- Vidal-Saez et al. 2024: https://doi.org/10.1016/j.bpj.2024.05.008
- Matsumoto et al. 2024: https://doi.org/10.1073/pnas.2310735121
- Hironaka & Sumi 2025: https://doi.org/10.7554/eLife.104456; code: https://github.com/118-Oganesson/c_elegans_chemotaxis

## Files

- `data.csv`: 10 ms rows with salt concentration, context state, release proxy, AIB current, ASER/AIB V/Vth/gate and body-axis speed.
- `result.gif`: aligned 10 fps body trajectories and concentration/state labels.
- `raw/<condition>/run_manifest.json` and `timeseries.npz`: full per-run configuration and traces.
- `../condition/worm/H_ASER/conditions/`: condition JSONs.
