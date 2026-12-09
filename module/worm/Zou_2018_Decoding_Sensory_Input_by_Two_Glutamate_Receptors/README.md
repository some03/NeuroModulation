# GLR-1 / GLR-5 AIB component (quinine conditions)

Paper: Zou et al. (2018), *Decoding the intensity of sensory input by two glutamate receptors in one C. elegans interneuron*, Nature Communications 9:4311, [doi:10.1038/s41467-018-06819-5](https://doi.org/10.1038/s41467-018-06819-5).

The paper reports distinct roles in AIB under ASH/quinine conditions: GLR-1 is required for reversal initiation; GLR-5 supports a sustained calcium response and longer reversal at high quinine. This component represents those as two separate abstract channels. Its dimensionless release, occupancy and calcium scales are **assumptions**, not measured receptor kinetics or Cook conductances.

- Input: normalized ASH glutamate-release proxy in `[0,1]`.
- State/output: fast GLR-1 occupancy; slow GLR-5 occupancy and intracellular calcium proxy.
- Target: added AIB proxy state only. No Cook/PPC input or behavior controller is connected.
- Verification: run `.venv/bin/python experiments/worm/_historical/run_08_6_diagnostics.py` from the repository root; the common 08-6 runner executes the component and records low/high stimulus responses.

Quinine is the demonstrated stimulus context. Do not generalize this component to octanol/odor avoidance without a separate hypothesis and test. GLR-1/GLR-5 mechanisms do not establish that either receptor is necessary for W-N03.
