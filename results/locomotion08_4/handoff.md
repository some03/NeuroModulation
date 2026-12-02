# 08-4 execution handoff

Date: 2026-12-02 (Asia/Tokyo)
Branch: `feature/fundamental`
Execution location: outside the Codex-added sandbox, using the existing project `.venv` and installed Julia runtime.

## Decision and result

The fixed modWorm checkout at `10912b4e09c72ba3430573f0b93a48c6e86b5614` is now vendored under `fundamental/worm/vendor`. The Cook 1.4 full-model custom-start components can be composed and run with the uniquely matching gap-sheet adapter. This is a locally verified composed profile, not a verbatim notebook reproduction. The baseline remains **not accepted as robust locomotion**.

The official gentle posterior touch is the original 14 s input, followed by zeros through 60 s. On the standard notebook tolerances, head forward-axis velocity is `+0.1024 L/s` during 5–10 s, but `-0.1619 L/s` during 40–50 s and `-0.0182 L/s` during 50–60 s (`-0.0901 L/s` over 40–60 s). Body curvature remains variable, but this does not establish sustained forward locomotion. The no-input 14 s control also moves substantially, so movement cannot be attributed to touch alone. Full window values are in `official_cook_baseline/verification.json`.

The 60 s strict-tolerance comparison did not complete: CVODE repeatedly reported error-test failure at minimum step (including around 10.93 s and 11.54 s). No strict result is accepted. The standard run manifest's legacy `muscle_force_replay_max_abs_difference` includes the unused final saved force row, which upstream leaves at zero; the corrected independent replay check excludes that row and is asserted by the new baseline launcher (maximum error about `1.7e-10`).

## Verified components

- Cook raw versus official pre-adjustment arrays match; the official Cook adjustment changes 2,384 chemical and 1,422 gap directed elements. Adjusted chemical: 3,238 nonzero, sum 8,772; adjusted gap: 1,914 directed nonzero / 958 undirected edges, sum 3,475. Adjustment units/calibration remain unknown.
- R1 has measurable 40–60 s voltage variation under the audited reference-wiring setup, consistent between standard and tighter tolerances by summary features; see `R1_persistence/summary.json`. Large excursions mean this is a diagnostic, not validated physiology.
- New launcher works from the repository root and an unrelated external CWD; outputs resolve from the project root. Official muscle force replay and neural-to-muscle/body pipeline are locally checked.
- Post-relocation odor tests: 31 component assertions and 21,354 saved-output assertions pass. Food tests: 43 component and 105 saved-output assertions pass. The AlKilany paper module imports, CLI help works, and zero modulation is identity. These checks do not reproduce the papers' biological results.

## Decisions, assumptions, and open work

- Adopt the Cook composed profile as the current **candidate runtime baseline**, while keeping locomotion unaccepted. Keep odor/food and neuromodulation as separately named modules/projects.
- Treat the gap-sheet rename as a scoped adapter only; the source workbook was not edited. Treat Cook adjustment provenance as attributed by source comments to Haspel et al. (2012), with units and calibration unknown.
- The 14 s touch preset is zero-padded, never repeated or extended. FFT peaks, especially posterior/high-frequency peaks, are descriptive only and do not demonstrate a traveling wave.
- Human auditory/AIM work is inventoried as not implemented in this task; the AlKilany module is not a human hearing baseline. Learning and robust autonomous exploration remain unverified.
- The original modified `fundamental/README.md` worktree content was overwritten during the authorized README consolidation and was not captured in the initial source-candidate archive. The committed historical `HEAD` version can be recovered, but the prior uncommitted README edits cannot be reconstructed from the available snapshot. This is recorded for review.

## Next

1. Diagnose the strict-tolerance CVODE failure and independently assess whether the large voltage/force/curvature ranges reflect solver pathology or model parameterization.
2. Establish a repeated-seed and no-input matched 60 s control before claiming a touch-specific persistent behavior.
3. Validate locomotion against a biological or published quantitative target; do not promote the candidate to a validated baseline yet.
4. Build the human auditory/AIM baseline and its paper-specific extensions separately.
