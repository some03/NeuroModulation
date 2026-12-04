"""Generic loader for experiment-owned modWorm current recipes."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

MODULE_ID = "modworm_official_neural_stimuli"


def _recipe_for(profile_id: str) -> tuple[dict, Path]:
    root = Path(__file__).resolve().parents[4]
    matches = []
    for path in sorted((root / "experiments/worm").glob("*/conditions/*.json")):
        try:
            recipe = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        runner = recipe.get("runner") or {}
        if profile_id in [runner.get("profile_id"), *runner.get("aliases", [])]:
            matches.append((recipe, path))
    if len(matches) != 1:
        raise KeyError(f"expected exactly one experiment recipe for profile {profile_id!r}; found {len(matches)}")
    return matches[0]


def build_profile(profile_id, *, dt, duration_s, neuron_indices, preset_loader):
    """Expand an experiment JSON recipe and resolve named cells through the supplied ledger.

    Experiment condition files own input target, amplitude, timing, waveform,
    provenance, and assumptions. This module only expands the generic event
    schema and returns named events for the caller to place into Cook input.
    """
    recipe, source_path = _recipe_for(profile_id)
    definition = recipe.get("input", {})
    events = []
    manifest_events = []
    all_targets = set()
    for spec in definition.get("events", []):
        start_s, stop_s = float(spec["start_s"]), float(spec["stop_s"])
        targets = list(spec["targets"])
        for cell in targets:
            if cell not in neuron_indices:
                raise KeyError(f"cell absent from local registry: {cell}")
            all_targets.add(cell)
        if start_s < 0 or stop_s > float(duration_s) + 1e-9 or stop_s <= start_s:
            raise ValueError(f"duration {duration_s} s cannot contain recipe event {spec.get('name')!r}")
        event = {"profile_event": spec.get("name", "input_event"),
                 "start_s": start_s, "stop_s": stop_s, "targets": targets}
        row = dict(event)
        if spec["type"] == "constant_current":
            amplitudes = {name: float(value) for name, value in spec["currents_nA"].items()}
            if not set(amplitudes).issubset(targets):
                raise ValueError(f"currents target undeclared cell in {spec.get('name')!r}")
            event["currents_pA"] = {name: value * 1000.0 for name, value in amplitudes.items()}
            event["source_amplitude_nA"] = amplitudes
            row.update({"currents_pA": event["currents_pA"],
                        "source_amplitude_nA": amplitudes,
                        "waveform": "constant rectangle"})
        elif spec["type"] == "preset_segment":
            preset_id, source_cell = spec["source_preset_id"], spec["source_cell"]
            if source_cell not in neuron_indices:
                raise KeyError(f"preset source cell absent from local registry: {source_cell}")
            source = np.asarray(preset_loader(preset_id), dtype=float)
            i0, i1 = (round(float(x) / dt) for x in spec["source_segment_s"])
            wave = source[i0:i1, neuron_indices[source_cell]].copy()
            expected = round((stop_s - start_s) / dt)
            if wave.shape != (expected,):
                raise ValueError(f"preset segment length mismatch for {spec.get('name')!r}: {wave.shape} != {(expected,)}")
            event.update({"source_preset": wave, "source_cell": source_cell,
                          "source_preset_id": preset_id,
                          "source_segment_s": spec["source_segment_s"]})
            row.update({"source_preset_id": preset_id, "source_cell": source_cell,
                        "source_segment_s": spec["source_segment_s"],
                        "waveform_sample_count": int(wave.size),
                        "waveform_values_pA": wave.tolist(),
                        "copied_to_targets": targets})
        elif spec["type"] == "preset_matrix_segment":
            preset_id = spec["source_preset_id"]
            source = np.asarray(preset_loader(preset_id), dtype=float)
            i0, i1 = (round(float(x) / dt) for x in spec["source_segment_s"])
            expected = round((stop_s - start_s) / dt)
            by_target = {}
            for cell in targets:
                wave = source[i0:i1, neuron_indices[cell]].copy()
                if wave.shape != (expected,):
                    raise ValueError(f"preset matrix segment length mismatch for {cell}: {wave.shape} != {(expected,)}")
                by_target[cell] = wave
            event.update({"source_preset_by_target": by_target,
                          "source_preset_id": preset_id,
                          "source_segment_s": spec["source_segment_s"]})
            row.update({"source_preset_id": preset_id,
                        "source_segment_s": spec["source_segment_s"],
                        "waveform_sample_count": int(expected),
                        "column_mapping": spec["column_mapping"],
                        "waveform_values_pA_by_target": {cell: wave.tolist() for cell, wave in by_target.items()}})
        else:
            raise ValueError(f"unknown recipe event type {spec['type']!r}")
        events.append(event)
        manifest_events.append(row)

    basis = recipe.get("classification_basis", {})
    root = Path(__file__).resolve().parents[4]
    manifest = {
        "module_id": MODULE_ID,
        "experiment_id": recipe.get("experiment_id"),
        "condition_id": recipe.get("condition_id"),
        "profile_id": profile_id,
        "recipe_file": str(source_path.relative_to(root)),
        "input_classification": recipe.get("classification"),
        "source_url": definition.get("source_url"),
        "official_input_condition": basis.get("official_input_condition", False),
        "complete_source_condition_reproduction": False,
        "reported_or_documented_parts": basis.get("reported_or_documented_parts"),
        "assumptions": basis.get("assumptions", []),
        "dt_s": float(dt),
        "events": manifest_events,
        "resolved_target_indices_zero_based": {name: int(neuron_indices[name]) for name in sorted(all_targets)},
        "current_units": "pA per target cell",
        "baseline_input": "events returned for samplewise combination with the runner's configured base input",
    }
    return {"events": events, "manifest": manifest}
