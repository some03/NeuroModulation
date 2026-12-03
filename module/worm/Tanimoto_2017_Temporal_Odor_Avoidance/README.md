# Tanimoto et al. 2017: temporal odor response candidate

The source study measured freely moving *C. elegans* in temporal 2-nonanone profiles. AWB activity rose during odor decreases and was fit by a leaky integral of negative dC/dt. AWB activation suppressed turns, while AWB silencing affected the transition out of the high-turning state. ASH activity responded to odor increases and ASH silencing reduced the increased turning rate.

This adapter implements only the AWB decrease arm. It updates a bounded state from the live, unsmoothed head q at each PPC coupling step, injects a current proxy into the AWBL/R entries, and relies on the existing Cook-adjusted connectome and PPC dynamics to determine downstream effects. It contains no FSM, direct reversal/turn signal, body-direction command, or low-q steering target.

**This is a derived hypothesis test, not a reproduction of the 2-nonanone experiment.** The source's time constant is informed by the reported AWB fitted range (17.7–37.3 s); it is not evidence about W-N03. Relative q normalization and the 5 pA/cell gain are implementation assumptions because the paper reports calcium fluorescence/calcium-state fits, not a pA conversion. The W-N03 field compound identity and AWB mediation are unverified. Disable this module when q is not an aversive-odor proxy.

See `module.json` for assumptions and invalid-use conditions, and `results/08-8_temporal_odor_20261203/` for the matched Cook/PPC comparison.
