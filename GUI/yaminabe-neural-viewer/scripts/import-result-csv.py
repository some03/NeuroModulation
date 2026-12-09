#!/usr/bin/env python3
"""Convert the two Cook/PPC result CSV layouts to the viewer's compact replay JSON."""
import argparse
import csv
import json
import math
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
VIEWER = Path(__file__).resolve().parents[1]


def number(row, key):
    value = row.get(key, "")
    return round(float(value), 4) if value not in (None, "") else None


def body_fraction(point, centerline):
    """Return normalized distance from the illustrated head along its centerline."""
    lengths = [math.dist(a[:2], b[:2]) for a, b in zip(centerline, centerline[1:])]
    total = sum(lengths)
    best = (float("inf"), 0.0)
    traversed = 0.0
    px, py = point[:2]
    for (ax, ay, *_), (bx, by, *_) , length in zip(centerline, centerline[1:], lengths):
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / max(dx * dx + dy * dy, 1e-12)))
        distance = math.hypot(px - ax - t * dx, py - ay - t * dy)
        fraction = (traversed + t * length) / total
        if distance < best[0]:
            best = (distance, fraction)
        traversed += length
    return round(best[1], 5)


def quantile(values, fraction):
    values = sorted(v for v in values if v is not None and math.isfinite(v))
    if not values:
        return 0.0
    return values[min(len(values) - 1, int((len(values) - 1) * fraction))]


def convert(source, destination, dataset_title):
    paper = json.loads((VIEWER / "dist/data/cook2019-herm.json").read_text())
    neuron_rows = json.loads((ROOT / "fundamental/worm/vendor/modWorm/neurons.json").read_text())["neurons"]
    cells_by_id = {cell["id"]: cell for cell in paper["cells"]}
    model_cells = [cells_by_id[row["name"]] for row in neuron_rows]
    cell_ids = {cell["id"] for cell in model_cells}
    body_nuclei = paper["anatomy"]["nuclei"]

    with source.open(newline="") as stream:
        reader = csv.DictReader(stream)
        rows_by_condition = {}
        meta = {}
        for row in reader:
            condition = row["condition"]
            if row["record_type"] == "timeseries_10ms":
                rows_by_condition.setdefault(condition, []).append(row)
            elif row["record_type"] == "run_manifest":
                meta[condition] = json.loads(row["json_value"])

    runs = []
    response_values = []
    recorded_neurons = set()
    all_input_ids = set()
    for condition, rows in rows_by_condition.items():
        if not rows:
            continue
        label = rows[0]["item"] or condition
        times = [round(number(row, "time_s"), 2) for row in rows]
        signal_ids = set()
        for row in rows:
            signal_ids.update(k[:-5] for k, v in row.items() if k.endswith("_V_mV") and v and k[:-5] in cell_ids)
            signal_ids.update(k[6:-3] for k, v in row.items() if k.startswith("input_") and k.endswith("_pA") and v and k[6:-3] in cell_ids)
        recorded_neurons.update(signal_ids)
        all_input_ids.update(k[6:-3] for row in rows for k, v in row.items() if k.startswith("input_") and k.endswith("_pA") and v and k[6:-3] in cell_ids)

        signals = {}
        for cell_id in sorted(signal_ids):
            voltage = [number(row, f"{cell_id}_V_mV") for row in rows]
            input_key = f"input_{cell_id}_pA"
            inputs = [number(row, input_key) for row in rows] if input_key in rows[0] else None
            response_key = f"{cell_id}_VminusVth_mV"
            response = [number(row, response_key) for row in rows] if response_key in rows[0] else None
            response_values.extend(response or [])
            signals[cell_id] = {"voltage": voltage}
            if inputs is not None:
                signals[cell_id]["inputs"] = inputs
            if response is not None:
                signals[cell_id]["response"] = response

        muscles = [[number(row, f"muscle_activity_{i:03d}") for i in range(48)] for row in rows]
        body = []
        for row in rows:
            # The CSV defines raw point 0 as the head; the viewer's body contract is tail to head.
            points = [[number(row, f"x_raw_{i:03d}"), number(row, f"y_raw_{i:03d}")] for i in range(24)]
            body.append(list(reversed(points)))
        manifest = meta.get(condition, {})
        run_status = manifest.get("status", {}).get("status", "completed")
        runs.append({
            "id": condition,
            "label": label,
            "times": times,
            "cellSignals": signals,
            "muscles": muscles,
            "body": body,
            "controller": {"state": "unused"},
            "evaluation": "観測記録" if run_status == "completed" else run_status,
            "comparisonKey": ("avoidance" if condition.startswith("avoidance_") else
                              "riv" if condition.startswith("riv_") else
                              "ask-awc-aib" if condition.startswith("ask_awc_aib_") else
                              "figure3" if condition.startswith("figure3_") else
                              "gentle-anterior" if condition == "gentle_anterior_touch" else
                              "gentle-posterior" if condition == "gentle_posterior_touch" else
                              "harsh-anterior" if condition == "harsh_anterior_touch" else
                              "harsh-posterior" if condition == "harsh_posterior_touch" else condition),
            "initialHash": manifest.get("status", {}).get("initial_state_sha256"),
            "seed": 8202027,
            "config": manifest.get("settings", {}).get("neural_muscle_body_environment", {}),
        })

    # Existing Fig. 1 anatomy omits right homologues; retain only recorded cells with
    # an explicit illustrated nucleus instead of inventing body positions.
    nuclei = [dict(nucleus, bodyFraction=body_fraction(nucleus["position"], paper["anatomy"]["centerline"]))
              for nucleus in body_nuclei if nucleus["id"] in recorded_neurons]
    anatomy = dict(paper["anatomy"], nuclei=nuclei)
    targets = sorted(all_input_ids)
    data = {
        "format": "yaminabe-replay/1",
        "title": dataset_title,
        "recordedCellCount": len(recorded_neurons),
        "networkReference": "COOK 2019",
        "layoutKind": "schematic",
        "cells": model_cells,
        "edges": [edge for edge in paper["edges"] if edge["source"] in cell_ids and edge["target"] in cell_ids],
        "muscles": [{"id": f"muscle-{i + 1:02d}"} for i in range(48)],
        "modules": [{"id": "external-input", "label": "外部刺激", "targets": targets,
                     "quantity": "入力電流", "unit": "pA", "provenance": paper["provenance"]["citation"]}],
        "units": {"voltage": "mV", "inputs": "pA", "muscles": "a.u.", "body": "model units"},
        "voltageRange": [-70, -20],
        "responseRange": [quantile(response_values, .02), quantile(response_values, .98)],
        "responseLabel": "V−Vth",
        "runs": runs,
        "anatomy": anatomy,
        "provenance": {"citation": paper["provenance"]["citation"], "source": str(source.relative_to(ROOT)),
                       "note": "神経電位はCSVに保存された記録細胞のみ。右側相同細胞のFig.1位置は原図にないため追加していない。身体点0は頭で、GUI規約に合わせ反転している。"},
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(f"{destination}: {len(runs)} runs, {len(recorded_neurons)} recorded cells, {len(nuclei)} illustrated nuclei, {destination.stat().st_size / 1e6:.1f} MB")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--title", required=True)
    args = parser.parse_args()
    convert(args.source.resolve(), args.destination.resolve(), args.title)


if __name__ == "__main__":
    main()
