# Verified model foundations

Repository-wide directory, ID, execution and result-reference rules are documented in [`../docs/implementation-rules.md`](../docs/implementation-rules.md); the viewer JSON contract is in [`../GUI/yaminabe-neural-viewer/DATA_FORMAT.md`](../GUI/yaminabe-neural-viewer/DATA_FORMAT.md).

This directory holds model versions with a recorded runnable entry point and an explicit verification boundary. The currently runnable worm profile is **`worm_modworm_cook_1_0_42_ppc_v1`** in [`worm/`](worm/). It uses the official modWorm 1.0.42 Cook/PPC code at commit `10912b4e09c72ba3430573f0b93a48c6e86b5614`, including Cook adjustment arrays, the official neural equations, neural-to-muscle map, body solver and proprioceptive loop.

The Cook path is an **official-components composed profile**. The fixed commit requests a Cook gap sheet title absent from the downloaded workbook; a narrowly scoped adapter maps it to the unique symmetric adult hermaphrodite gap sheet. The adapter, input workbook hash, solver settings and outputs are recorded in run manifests.

Run from the repository root:

```bash
fundamental/worm/run.sh --input no_input --duration-s 1 --out results/worm/smoke
fundamental/worm/run.sh --input gentle_posterior_touch --out results/worm/cook_touch
```

The same command is independent of the working directory when invoked by absolute path. Put Julia 1.13.1 on `PATH`, or set `JULIA_EXECUTABLE`; the launcher points Julia at the checked `fundamental/worm/vendor/julia/` environment. It uses the existing root `.venv/bin/python-jl` unless `PYTHON_JL` is set.

The official gentle posterior-touch example was run through neural, muscle and body dynamics. That demonstrates execution and stage transmission for this composed profile; it does not establish biological validity or the full published-paper result. See [`baseline_status.json`](baseline_status.json) and [`docs/baseline-capabilities.md`](docs/baseline-capabilities.md) for the current boundary, including untreated no-input body motion and precision review.

Legacy Julia implementations and experimental odor/food additions are kept in separate `Project_2026_*` directories. They are not imported by the default worm entry.


The standard-tolerance 08-5 paired control completed three same-seed 60 s pairs (five new runs plus one reused touch result). Initial neural/body states and numerical settings matched. The original paired metrics project movement onto the fixed initial axis; a separate instantaneous head-to-tail-axis reanalysis found body-relative forward movement after touch (0.3309–0.3386 L/s) and body-relative backward movement without input (−0.4153 to −0.4137 L/s) during 40–60 s. This does not establish straight world-frame progress, turning classification, causal persistence, or biological validity. Strict-tolerance 60 s and a short precision comparison were not run for 08-5. See [`results/locomotion08_5/handoff.md`](../results/locomotion08_5/handoff.md), [`current_axis_reanalysis.csv`](../results/locomotion08_5/current_axis_reanalysis.csv), and [`manifest.json`](../results/locomotion08_5/manifest.json).
