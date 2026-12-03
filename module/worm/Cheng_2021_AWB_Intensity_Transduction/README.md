# Cheng et al. 2021: AWB intensity-dependent current hypothesis

Cheng et al. report opposing AWB current polarities for low (0.01%) and high (1%) isoamyl alcohol, with GPA-3 and ODR-3 associated with the respective branches and TAX-2/TAX-4 required for IAA responses. The paper does **not** establish that W-N03's field material is IAA or provide a calibrated conversion from this project's dimensionless field value to current.

This adapter maps low relative `q` to a positive current proxy and high `q` to a negative current proxy at AWBL/R. The midpoint (`q=0.5`), sigmoid slope (`12` per q), and scale (`5 pA/cell`) are explicit engineering assumptions. It runs at each live PPC coupling step using the current head position and only uses the existing Cook/PPC network and body dynamics downstream. It contains no reversal, turning, gradient-aware controller, or desired-direction signal.

Enable with `--cheng-awb-intensity-adapter`. Do not enable it together with the separate Tanimoto temporal adapter, which represents a different proposed AWB mechanism. This is a source-informed derived hypothesis test, not a full reproduction of the IAA experiments or evidence that the same pathway mediates W-N03 avoidance.

Source: [Cheng et al. 2021](https://doi.org/10.3389/fnmol.2021.748214).
