# 08-5 profile audit

Audit date: 2026-12-02. The selected executable profile is `worm_modworm_cook_1_0_42_ppc_v1`, a locally composed profile from the fixed modWorm checkout, not a verbatim notebook reproduction.

## Sources and exact profile

- Upstream: `https://github.com/shlizee/modWorm`, commit `10912b4e09c72ba3430573f0b93a48c6e86b5614` (vendored at `fundamental/worm/vendor`). The reference notebook is `ipynb_tutorials/1. Getting started/1.4 Custom start (Full model).ipynb`; source/output code is in `network_interactions.py`, `predefined_classes_nv.py`, `network_simulations.py`, `proprioception_simulation.py`, `predefined_classes_mb.py`, `muscle_dynamics.py`, and `body_simulations.py`.
- Published source associated with the checkout: Kim et al., modWorm preprint, arXiv:2504.18073v2. The Cook anatomical source is Cook et al. 2019 supplementary workbook MOESM9, SHA-256 `86d3f24c77752b1f7df4b26cdf9583461fe7e8fc76f86d2d81b3879cdaa0e389`.
- The official Cook reader asks for `hermaphrodite gap jn symmetric`, which does not exist in MOESM9. A scoped adapter maps this to the sole matching sheet `herm gap jn symmetric`. No workbook or vendored reader edits were made.
- Cook raw versus official pre-adjustment arrays are identical. Official Cook adjustments change 2,384 chemical and 1,422 gap directed matrix elements. The adjusted matrices have 3,238 chemical directed nonzero entries (sum 8,772) and 1,914 gap directed entries / 958 undirected edges (sum 3,475). The source comment attributes the arrays to Haspel et al. (2012); their units and calibration are undocumented. See `../locomotion08_4/cook_connectome_diff/summary.json`.

## Configuration compared with the official example

| Subsystem | Classification | What is actually used |
|---|---|---|
| Cook connectome | Official method + compatibility adapter | Cook adjustment arrays; 279-cell matrices; matrix orientation pre rows/post columns; gap-sheet alias above. The adjustment arrays are not treated as calibrated conductances. |
| Neural equations | Official | Official Cook/PPC neural class and interaction functions, all 279 neurons active, official polarity map, Cook-adjusted chemical and electrical matrices. Weights are multiplied by 0.1 nS per adjusted entry. |
| Threshold | Official, input-conditioned algebraic transform | `init_vth_Linear` is computed after installing Cook matrices; each saved time point uses `compute_Vth` with that row's external current. Thus Vth and derived muscle input can differ at t=0 even when the dynamic initial V/gate state is identical. |
| Neural initial state | Official stochastic initialization, explicitly seeded | `network_simulations.init_Initcond` draws voltage and synaptic-gate perturbations from NumPy normals scaled by `1e-4`; each arm starts in a fresh process with the same seed, so its initial dynamic state is a copy by deterministic replay, not a state continued from the other arm. |
| Neural integration | Official solver and notebook tolerances | `CVODE_BDF`, `rtol=5e-6`, `atol=1e-3`; coupling/output interval `dt=0.01 s`. Internal adaptive solver steps are not the same thing as the saved 10 ms grid. |
| Neural-to-muscle | Official | Official muscle map and `fwd_muscle_Inputs`, `fwd_muscle_Calcium`, `fwd_muscle_Activity`, `fwd_muscle_Force`; 96 muscle inputs and 48 calcium/activity/force channels. Replay agrees with applied force to `1.67e-10` maximum absolute error when excluding the unused final saved row, which the upstream PPC loop leaves zero. |
| Body and environment | Official | 24 segments, length sum `L=20.4` native units (twenty 1.0 segments plus four 0.1), sine-wave initial centerline, `x0=y0=0`, zero orientation; fluid viscosity `0.001`; official body equations. |
| Proprioceptive feedback | Official PPC loop | Enabled and coupled at each 10 ms grid step; no external muscle waveform or turn controller is added. |
| Body integration | Official method and notebook tolerances | `Tsit5`, `rtol=2.5e-6`, `atol=1e-3`; neural and body states are coupled in the official PPC loop at 10 ms. |
| Touch input | Official preset, unchanged | `input_mat_gentle_post_touch.npy`, shape 1400×279, SHA-256 `62c1d5200d494d3ccc0cdc8312517cf96694c3f1ec55028e2c9a7f454425d443`. Its array spans 0–13.99 s, but only 676 time rows (1,352 cell-time entries across two cells) are nonzero, from 0 through 6.75 s. It is zero thereafter through 60 s; the pulse is neither extended nor repeated. |
| Output body coordinates | Official postprocessor; diagnostic limitation | `postprocess_xy` calls `gaussian_smoothing`, whose implementation applies `scipy.ndimage.gaussian_filter` along the time axis (degree 5). Therefore exported coordinate samples at the beginning and end depend on neighboring future/past samples. Condition-specific saved t=0 x/y and `head_forward_axis_unit` are not raw initial-state evidence. The paired signed axis is instead computed once from the common unfiltered sine-wave constructor state and used for both arms. |
| Position summary | Local summary convention | `center_of_mass_native` is the arithmetic mean of 192 resampled body-point coordinates, not a mass-weighted COM. Metrics call it the mean-body-point position and label this proxy explicitly. |

No neural/body equation or coefficient was tuned to make the worm move. The compatibility changes documented in `fundamental/worm/vendor/UPSTREAM_PROVENANCE.md` only qualify/import `DP5`; the selected PPC runner uses the official methods and does not require a model-equation patch.
