# Human auditory foundation

## Vision status (deferred)

ISETBio-related work is outside the current auditory task and is retained
without modification. No ISETBio implementation or result is claimed here.

## Adopted baseline

H01 adopts the official Google CARFAC NumPy implementation at commit
`80765d9732ba2752bdc1774bd4fe996523a47ad0`. The local reference checkout is
kept outside the repository at `/tmp/h01/carfac`; reproduce it with:

```sh
git clone https://github.com/google/carfac.git /tmp/h01/carfac
git -C /tmp/h01/carfac checkout 80765d9732ba2752bdc1774bd4fe996523a47ad0
```

The H01 runner and conditions are under `condition/human/H_tone_in_noise/`.
The selected path uses CARFAC's default outer/middle ear handling, CAR/OHC
cochlear filters, IHC `two_cap`, and built-in AGC. Output BM is basilar
membrane motion and NAP is the model's neural activity pattern; NAP is not
reported as observed spikes or firing rate. Sampling is 48 kHz and input
amplitude is in CARFAC model units, not Pa or dB SPL.

## Confirmed capability table

| Layer | Input → output | Official/source scope | Local status and limits |
|---|---|---|---|
| Input waveform | mono floating waveform → CARFAC | CARFAC `run_segment` accepts time×ear samples | H01 stimulus generation and hashes saved per run |
| Cochlear filter/OHC | input → channel BM | CARFAC nonlinear resonator cascade and OHC control | Local official whole-model test passes; H01 records BM summary traces |
| IHC | BM → receptor/IHC signal | selected `two_cap` model | Included in baseline and synapse condition |
| Built-in AGC | channel activity → four-stage state/gain control | already present in CARFAC baseline | State trajectories saved; no extra AGC mechanism added |
| IHC–AN synapse | receptor potential → NAP | optional upstream `IhcSynParams`, enabled by `two_cap_with_syn` | H01 OFF/ON comparison is an adapter to this official option; not human calibrated |
| Readout | NAP windows → channel feature → fixed linear score | project analysis observer | Computational yes/no observer; not a human decision circuit |
| Task output | score and frozen threshold → present/absent | project-defined tone-in-noise task | Local matched evaluation, not a behavioral replication |

## Result links

See `../../results/human/H01_tone_in_noise/report.md` and its manifest,
conditions, run-level scores, response traces and summary tables. Vision and
ISETBio are outside this auditory-only task and remain untouched.

## Other prior inventory

The separate AlKilany & Goodman 2025 SNN is a generic neuromodulated SNN,
not an AIM or human-hearing model. Paper reproduction and integration were
not part of H01.

The earlier inventory also noted that AIM has no local implementation; the
AlKilany & Goodman 2025 package, when present, is a generic neuromodulated SNN,
not an auditory-hearing baseline. These claims are not changed by H01.
