# CARFAC IHC–auditory nerve synapse component

This component selects the upstream CARFAC NumPy `two_cap_with_syn` path. In
the pinned model this enables `IhcSynParams(do_syn=True)` and transforms IHC
receptor potential through the modeled synapse into NAP. The OFF condition is
the same CARFAC release with `ihc_style="two_cap"`. No independent gain,
Poisson spike process, or second adaptation filter is added.

This is a model-derived synaptic adaptation component. The CARFAC parameter
values are not calibrated to a particular human listener. See `module.json`
for source and assumptions.
