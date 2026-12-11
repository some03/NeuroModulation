# Project food-state prototype

This is the project-authored food/NSM module, separated from the official worm baseline. It implements ingestion and neural-activity proxies, two NSM activity/adaptation states, release and receptor-occupancy proxies, and effective 5-HT/PDF-like currents. The coefficients are design assumptions and are not a calibrated biochemical model or a reproduction of one identified paper.

`src/worm_food.jl` explicitly includes shared substrate from `module/worm/Project_2026_Legacy_Cook279_Dynamics/scripts/`. Prior component evidence and the gated food experiment are retained under `fundamental/output/food08/`. Relocation and include changes have not yet been rerun. No food-dependent behavior is included in the official foundation entry point.

| Evidence type | Status |
|---|---|
| Component checks before migration | Present in old task outputs; not transferred as new-baseline verification |
| Source attribution | Project-derived; not uniquely attributable |
| Fundamental worm integration | `not_run` |
| Relocation regression | `not_run` |
| Behavioral / biological validation | `not_performed` |
