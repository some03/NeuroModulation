# Project Odor sensory adapter

This is the active, project-authored relative-field-to-ASH adapter used by W-N02/W-N03. The Python adapter maps a supplied q trace through an adaptation state. The Julia component also evaluates the field from the current Cook/PPC head position. The W-N03 hook injects its output into ASHL/R as external current; the field calculation itself does not command reversal or turning.

The values q, gain 5 pA/cell, tau 2 s and alpha 0.5 are uncalibrated engineering proxies. There is no unique formal paper attribution. Behavior remains unverified: the existing G=0/G=5 runs show small downstream and body differences without confirmed avoidance.

- Python entry: `from module.worm.Project_2026_Odor_Sensory_Adapter.src.odor_sensory import adapt_relative_stimulus`
- Julia source: `src/odor_sensory_components.jl`
- PPC hookup: `fundamental/worm/vendor/modWorm/proprioception_simulation.py`, configured by `fundamental/worm/run_baseline.py`
- Relocation check: Python import/CLI resolves. Julia include/runtime could not be executed because the current environment has no `julia` executable on `PATH`.

The separate `Project_2026_Odor_Avoidance_Prototype/` contains an older project controller and remains a distinct module; its direct reversal/turn currents are not part of this sensory adapter.
