# RIM → tyramine/TYRA-2 → ASH component

Paper: Ghosh et al. (2016), *Neural architecture of hunger-dependent multisensory decision making in C. elegans*, Neuron, [doi:10.1016/j.neuron.2016.10.030](https://doi.org/10.1016/j.neuron.2016.10.030).

The paper's experimental/model scope is food odor competing with a high-osmolarity threat, including RIM tyramine feedback onto ASH through TYRA-2. The component keeps RIM activity, tyramine-like release, receptor occupancy and ASH gain as separate variables. The hunger mapping, kinetics, and gain are uncalibrated assumptions; this is not a reproduction of the paper's full behavioral model.

- Input: normalized RIM activity and externally specified food-deprivation state.
- State: release proxy and TYRA-2 occupancy proxy.
- Output/target: dimensionless ASH-sensitivity multiplier candidate.
- Connection: standalone only; it is not wired to the W-N03 octanol-like field or Cook neural equations.
- Verification: common 08-6 short component run; compare fed-like and deprived-like settings at identical RIM input.

The article does not make this pathway a general-purpose odor-avoidance gain. Food state is an experimental condition here, not a learned or inferred state.
