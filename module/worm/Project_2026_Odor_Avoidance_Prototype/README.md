# Project odor-avoidance prototype

This is the project-authored 07 odor-boundary model, separated from the official worm baseline. The current source combines an odor field, an ASH sensory proxy, hand-tuned state transitions for reversal/turn preparation/turn drive, side selection and direct currents into selected neurons. These equations and gains have not been matched to a single cited paper, so this is a Project module rather than a paper-reproduction module.

`src/worm_odor.jl` explicitly includes shared substrate from `module/worm/Project_2026_Legacy_Cook279_Dynamics/scripts/` and the shared sensory component from `module/worm/Project_2026_Odor_Sensory_Adapter/src/odor_sensory_components.jl`. Outputs and prior diagnostics remain under `fundamental/output/odor07/`. The Python sensory-adapter import path was verified after relocation; Julia include/runtime verification remains unavailable because no `julia` executable is on `PATH`. The project still uses the `fundamental/` Julia environment and repository-root-relative legacy assets.

| Evidence type | Status |
|---|---|
| Component checks before migration | Present in old task outputs; not transferred as new-baseline verification |
| Source attribution | Project-derived; no unique paper attribution established |
| Fundamental worm integration | `not_run` |
| Relocation regression | Python adapter import verified; Julia runtime `not_run` |
| Behavioral / biological validation | `not_performed` |
