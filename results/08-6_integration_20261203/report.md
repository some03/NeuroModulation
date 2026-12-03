# 08-6 Cook/PPC integration diagnostics

## 要約

Juliaの起動経路を修正し、既存Julia 1.13.1でsolverから保存までの1秒smoke runを完了した。W-N02は最小達成を維持し再実行していない。M1・M3・Florman由来機構は短時間のON/OFF比較まで接続したが、作用係数は未校正で、生理学的妥当性や忌避完成は示していない。W-N03の環境依存回避は未確認。

**Julia:** `/work/a-uchida/.juliaup/bin/julialauncher`, julia version 1.13.1; project `/work/a-uchida/research/NeuroModulation/fundamental/worm/vendor/julia`. The login shell had no `julia` on PATH. The launcher and Python entry now resolve `JULIA_EXECUTABLE`, then PATH, then `~/.juliaup/bin/julia`, prepend its directory before PyJulia import, and record this configuration in each run manifest. No reinstall was needed. A 1 s Cook/PPC no-input smoke completed through solver and saved timeseries/manifest.

## Matched short experiments

- **Touch/no-touch:** 4 s, seed 8202027, standard tolerances. Initial neural/body hash matches: `True` (`97cf40dc3ac3c58a91411d6ec3e651072b86e18bf64d1ce22fded7febfbd64df`). The touch arm is a 4 s prefix of the gentle posterior preset, so it is explicitly a derived short-prefix condition, not a full official preset run. Forward/backward speed is projected onto the **instantaneous live head-to-tail body axis** using unsmoothed PPC coordinates. Critical limit: touch-arm maximum absolute voltage is 5760.564 mV and force is 6000.000 native units (force cap). This indicates a numerical/model-range pathology; the movement cannot establish a biologically meaningful touch effect. See `data.csv` rows under `V1 matched posterior-touch input`.
- **Threshold include/exclude:** 2 s offline replay of the same saved W-N03 ASH current in both arms. Exact current arrays identical: `True`. The neural RHS receives the current in both cases; only `compute_Vth` inclusion changes. This is a diagnostic model comparison, not a physiological claim. q/current source was an existing W-N03 output.
- **M1 GLR-1/GLR-5:** matched 4 s, same seed/input/init. The adapter resolves actual ASH→AIB chemical edges from the cell ledger and replaces each existing edge once. It uses ASH synaptic gate as release proxy, receptor states with distinct assumed thresholds/kinetics, and the retained Cook edge conductance with 0 mV reversal. Initial attempts exposed sign/post-voltage mistakes against Cook's receiver-side current expression; the final `m1_on_live` rerun contains the corrected `g*(Vpost−Erev)` replacement. The GLR-1/5 states and AIB/downstream voltage, threshold, gate, muscle and speed metrics are in `data.csv`.
- **M3 local action:** matched 4 s, same sensory input/init. A live SAAD-minus-SAAV gate difference drives opposite signed external currents to the bilateral SMDD and SMDV groups at an assumed 5 pA scale. Cook/PPC RHS and threshold path are connected. Realized current max was 0.00272621 pA/cell; 1–3 s mean current-axis speed changed from -0.310468 to -0.310975 body lengths/s. The paper does not specify this direct mapping or gain: this is a source-informed derived hypothesis. No turn/avoidance success is claimed.
- **Florman 2022:** same 4 s touch-prefix input/init with adapter OFF/ON. RIM gate drives tyramine state and an AVB hyperpolarizing-current proxy; RIM/AVA gates drive FLP-18 state and a muscle-force multiplier. The module recurrence matches the integrated states (errors in `data.csv`). The touch-prefix baseline itself reaches 5760.564 mV and the muscle-force cap, so this pair verifies the implemented action path, not a meaningful behavior effect. LGC-55/NPR-5 receptor dynamics, tissue-specific muscle calcium and SER-2→VD are not modeled. This mechanical-escape mechanism remains separate from W-N03 odor avoidance.
- **Ghosh 2016:** the standalone component was advanced using the recorded RIM gates, with deprivation proxy 0/1. The source context (food odor competing with high osmolarity) is not present in these Cook runs, so this is a component projection only; it is not integrated into W-N03 or treated as equivalent to Florman's escape mechanism.

## Scope and remaining limits

All runs used one seed and short standard-tolerance windows. M1/M3/Florman parameters are uncalibrated hypotheses. W-N02 remains at its existing minimum-achieved status and was not rerun. The existing W-N03 dynamic-field connection remains in place; these short integrations do not demonstrate environment-dependent avoidance. W-N03 avoidance, biological validity, full paper reproductions, multi-seed robustness and long-duration persistence remain unverified.

## Evidence

Run-level `timeseries.npz` and `run_manifest.json` files are in `results/08-6_diagnostics_20261203/integration/`. This directory contains the three requested deliverables: this report, `data.csv`, and `result.gif`.

Primary sources: [Zou et al. 2018](https://doi.org/10.1038/s41467-018-06819-5), [Ghosh et al. 2016](https://doi.org/10.1016/j.neuron.2016.10.030), [Florman & Alkema 2022](https://doi.org/10.1371/journal.pgen.1010091), [Kramer et al. 2026](https://doi.org/10.1038/s41593-026-02257-5).
