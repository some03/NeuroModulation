# Matsumoto et al. 2024 — phase-dependent salt/neck integration

Primary source: [Matsumoto et al., PNAS 2024](https://doi.org/10.1073/pnas.2310735121), especially Methods, Figs. 3/5/6/7, Eqs. 2/3/11 and Tables 2/3.

## Source facts represented

- Methods defines the neck angle from three points A/B/C on the centreline, after taking the nose-tip-to-80%-body region and dividing it into 12 segments. It is the anticlockwise angle from CB to BA; dorsal is positive and ventral negative.
- Eq. 2 models SMB activity from neck bending plus a NaCl response timed relative to the rising phase of SMBD activity. Eq. 11 detects NaCl change across a 0.25 s interval. Table values used here are `w_neck=.26`, `gamma_neck=6.6721`, `theta_SMB=-.8882`, `w_NaCl=.35`, `delta_SMB=.2`, `alpha_SMB=.385 s`, `tau_SMB=.49`, `c_SMB=.04`, `tau_salt=.25 s`, `gamma_salt=800`, `theta_salt=-8`.
- Experiments support phase-dependent SMBD activity and show optogenetic SMBD activation suppressing ventral head bending in the tested phase. The model equations and parameters are model-derived, not all direct measurements.

## Cook/PPC approximation and assumptions

- Cook supplies 24 live, unsmoothed body segment-centre coordinates, not the paper's nose-tip centreline. The first centre is used as the nose proxy; only the head-to-80%-length region is resampled into 12 intervals. A/B/C are approximated at the midpoints of segment pairs 1/2, 5/6, 8/9. The angle is signed by `atan2(cross(CB,BA), dot(CB,BA))`.
- A causal baseline neck-driven SMBD state tracks its rising onset. The Eq. 11 concentration response and Eq. 2 Gaussian phase kernel update a second SMBD state. This proxy is not the paper's fitted neural network or a calcium trace.
- The excess state is mapped to equal additive current on SMBDL/R using the existing assumed `smbd_gain_pA=0.05 pA/state-unit`. This is a Cook connection assumption; it is not a source-reported current. No SMBV input or direct steering is added.
- `legacy_world_angle` remains available as an explicit comparison mode in the PPC bridge. `relative_neck_v1` is the corrected mode.

## Traces

The PPC integration records relative neck angle/velocity, phase gate, lagged-salt response, baseline/total activity, excess activity, and assumed SMBD current each coupling step. The final saved state has no following neural step, so its current is missing (`NaN`).
