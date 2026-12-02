# Project odor-avoidance prototype

This is the project-authored 07 odor-boundary model, separated from the official worm baseline. The current source combines an odor field, an ASH sensory proxy, hand-tuned state transitions for reversal/turn preparation/turn drive, side selection and direct currents into selected neurons. These equations and gains have not been matched to a single cited paper, so this is a Project module rather than a paper-reproduction module.

`src/worm_odor.jl` explicitly includes shared substrate from `Project_2026_Legacy_Cook279_Dynamics/scripts/`. Outputs and prior diagnostics are retained under `fundamental/output/odor07/`. Relocation and include changes have not yet been rerun against those outputs; set Julia project to `fundamental/` and run from the repository root only after reviewing the legacy source contract.

| Evidence type | Status |
|---|---|
| Component checks before migration | Present in old task outputs; not transferred as new-baseline verification |
| Source attribution | Project-derived; no unique paper attribution established |
| Fundamental worm integration | `not_run` |
| Relocation regression | `not_run` |
| Behavioral / biological validation | `not_performed` |
