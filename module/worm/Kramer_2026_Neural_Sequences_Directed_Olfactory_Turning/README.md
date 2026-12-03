# Directed olfactory-turn sequence observer

Paper: Kramer et al. (2026), *Neural sequences underlying directed turning in C. elegans*, Nature Neuroscience 29:1408–1424, [doi:10.1038/s41593-026-02257-5](https://doi.org/10.1038/s41593-026-02257-5).

The report describes gradient-dependent SMB/SAA oscillations during forward movement; SAA/RMD changes during reversals; and RMD/SMD/RIV activity associated with turns. This module implements only an **observer**: it accepts q and already-recorded normalized activities, emits a finite-difference q-change proxy and a read-only phase label. It does not schedule neurons, inject currents, or force a turn.

- Inputs: sampled q and SMB/SAA/RMD/SMD/RIV activity traces.
- State/output: leaky q history, dq proxy, observed sequence phase.
- Units: normalized q/activity; thresholds and history constant are diagnostic assumptions.
- Connection: not attached to Cook/PPC because the matched q/fluorescence population is not present in the existing outputs. No direct control of movement.
- Verification: common 08-6 script with a reproducible synthetic ordered trace, not an animal-data or Cook behavior reproduction.

This observer checks that the described activity order can be inspected. It cannot establish the paper's causal claims or that W-N03 uses these sequences.
