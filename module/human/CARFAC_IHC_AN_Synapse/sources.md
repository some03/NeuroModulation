# Sources and mapping

- Google CARFAC official repository and pinned NumPy implementation: https://github.com/google/carfac/tree/80765d9732ba2752bdc1774bd4fe996523a47ad0/python/src/carfac/np
  - `carfac.py`: `IhcSynParams`, `design_carfac`, `syn_step`, `run_segment`; `two_cap_with_syn` activates upstream `IhcSynParams(do_syn=True)`.
- Zhang, X. & Carney, L.H. (2005), “Analysis of models for the synapse between the inner hair cell and the auditory nerve,” JASA 118:1540–1553. https://www.urmc.rochester.edu/MediaLibraries/URMCMedia/labs/carney-lab/documents/articles/ZhangCarney-JASA-2005.pdf
  - Source describes rapid and short-term onset adaptation and slower steady-state response at IHC–AN synapses. This supports the biological process category, not a claim that CARFAC's exact implementation/parameters reproduce this paper's formulation.
- Model scope: CARFAC is a computational cochlear model, not an end-to-end human psychophysical model. Here NAP is retained with CARFAC's native definition.
