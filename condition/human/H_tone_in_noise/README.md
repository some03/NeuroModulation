# H_tone_in_noise

H-condition because these generated tone/noise inputs are derived task stimuli.
The path relative to `condition/human/` is the experiment ID. Each compared
condition is identified by its path below `conditions/`; OFF/ON represents
module selection and is independent of the H_ input-provenance prefix.

A 1 kHz, 100 ms tone is tested in 300 ms mono Gaussian white noise at +10, 0,
−10 and −20 dB target-window SNR. Tone-only, noise-only and no-input controls
are included. Detailed generation, split and reset settings are in
`condition.json` and the paired files in `conditions/`.
