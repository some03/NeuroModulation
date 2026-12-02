# modWorm vendored source

- Repository: https://github.com/shlizee/modWorm
- Upstream commit: `10912b4e09c72ba3430573f0b93a48c6e86b5614`
- Upstream version string: 1.0.42
- License notice: `LICENSE.txt`
- Source checkout retained unchanged at `fundamental/output/locomotion08_1/reference/modWorm/`.
- The vendored package is the package source plus its model data, presets and muscle maps; videos, notebooks and Git metadata are not included here.

## Compatibility differences in this checkout

The retained source checkout had two pre-existing, uncommitted compatibility edits:

1. `modWorm/__init__.py` imports `OrdinaryDiffEqLowOrderRK` in addition to the upstream solver modules.
2. `modWorm/body_simulations.py` qualifies the body solver as `OrdinaryDiffEqLowOrderRK.DP5()` in two paths.

The official Python/Julia imports and the full Cook tutorial PPC path were run with these edits. They are retained here as a narrow compatibility patch. No neuron, connection, muscle, feedback or body equations were changed in those edits. The upstream data adjustment files are unchanged. SHA-256 of the copied source files and model arrays is recorded in `baseline_status.json` and each run manifest.

## Explicit Julia environment

`julia/Project.toml` and `julia/Manifest.toml` snapshot the active Julia 1.13.1 environment that ran the official functions, including DifferentialEquations, OrdinaryDiffEq, OrdinaryDiffEqLowOrderRK, Sundials, PyCall, Interpolations, LogExpFunctions and StatsBase. The project is separate from the legacy `fundamental/Project.toml` and does not rewrite its environment.
