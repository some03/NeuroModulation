# ModWorm official neural stimuli adapter

This directory contains shared, condition-independent input construction only. `src/official_stimuli.py` reads an experiment recipe selected by `runner.profile_id`, resolves cell names against the caller-supplied neuron ledger, converts nA events to pA, and returns events plus provenance metadata. For copied preset segments it invokes the caller-provided preset loader.

Experiment-specific targets, amplitudes, times, waveforms, controls, sources, and assumptions live in [`experiments/worm/`](../../../experiments/worm/README.md), not in this module. The adapter does not add a biological mechanism or behavior controller.

The module is registered as an input adapter for Kim et al. (2025) sourced stimulus recipes. An O/H label describes input provenance only; it does not indicate behavioral success or biological validation.
