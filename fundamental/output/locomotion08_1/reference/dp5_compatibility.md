# modWorm DP5 compatibility and tutorial 1.2 run

## Result

The official 1.2 biomechanics tutorial completed at commit `10912b4e09c72ba3430573f0b93a48c6e86b5614`. It stimulated PLML and PLMR with 2000 pA for 15 s, generated 279-neuron voltage/synapse/threshold histories, and ran the official body integrator to a 1500 × 192 trajectory. The saved body endpoint path is 91.992 native units and net displacement is 11.910 native units; all coordinates are finite. This demo uses an externally specified neural pulse, so it is not evidence of autonomous oscillation.

## DP5 resolution

`DP5` is not exported from installed `OrdinaryDiffEq` (`7.8.1`). The same Dormand–Prince DP5 implementation is available in `OrdinaryDiffEqLowOrderRK 2.2.6`. The actual Julia code is evaluated in `Main` from `modWorm/body_simulations.py`. Its non-stiff body branch called `solve(..., DP5(), ...)` at line 347; the ensemble branch also calls it at line 318.

The compatibility patch imports `OrdinaryDiffEqLowOrderRK` in modWorm's Julia setup and qualifies both actual call sites as `OrdinaryDiffEqLowOrderRK.DP5()`. The concrete algorithm type was constructed and the official body integration completed after this patch. It preserves DP5 and does not change equations.

Exact diff: [`dp5_compatibility.patch`](dp5_compatibility.patch), SHA-256 `5720db662253b19bdf9d4220efc6a113af34a4914e3cd7c2f94916d2355c537b`. Dependency versions and run metadata are in [`dp5_compatibility.json`](dp5_compatibility.json) and [`tutorial_1_2/manifest.json`](tutorial_1_2/manifest.json).

## Preserved settings

- Official stimulus: PLML/R, 2000 pA, 15 s.
- Body solver: DP5; `rtol=2.5e-6`; `atol=1e-3`; `maxiters=1e5`.
- Body is saved at network `timescale=0.01 s`, matching `saveat=NN_mb.timescale`.
- Connectome and muscle map are read from the supplied `.xls` files; their SHA-256 hashes are in the tutorial manifest.
