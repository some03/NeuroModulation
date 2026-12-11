# Project-derived worm modules

The active W-N02/W-N03 sensory adapter has moved to [`module/worm/Project_2026_Odor_Sensory_Adapter/`](../../module/worm/Project_2026_Odor_Sensory_Adapter/). It is an effective, uncalibrated ASHL/R proxy that maps dimensionless `q ∈ [0, 1]` through an adaptation state to external current. The provisional values (`tau=2 s`, `alpha=0.5`, `G=5 pA/cell`) are engineering placeholders, not receptor measurements or equations attributed to Zahratka et al. (2015).

The adapter is intentionally separate from the official modWorm baseline. The Cook/PPC runner accepts a field configuration and updates q from the live unsmoothed body state at each coupling step; see [`results/W-N03/handoff.md`](../../results/W-N03/handoff.md). The extra current stays separate from the fixed external input matrix and shares the official threshold and neural RHS path.
