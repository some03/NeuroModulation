# Project-derived worm modules

`odor_sensory.py` is an effective, uncalibrated sensory adapter for an octanol-like relative stimulus. It uses ASHL/R as a proxy and maps dimensionless `q ∈ [0, 1]` through a simple adaptation state to external current. The provisional values (`tau=2 s`, `alpha=0.5`, `G=5 pA/cell`) are carried over as engineering placeholders from the earlier odor prototype; they are not receptor measurements and are not asserted as equations from Zahratka et al. (2015).

The adapter is intentionally separate from the official modWorm baseline. The current Cook launcher can consume its current sequence through the official input matrix. It cannot yet sample the instantaneous body state to update the field online; see [`results/W-N03/handoff.md`](../../results/W-N03/handoff.md).
