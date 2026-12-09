#!/usr/bin/env python3
"""Convert the reversal candidate CSV into compact viewer demo runs."""

import argparse
import csv
import json
import math
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SOURCE = ROOT / "results" / "感覚入力後退機構比較_200倍"
OUTPUT = ROOT / "GUI" / "yaminabe-neural-viewer" / "dist" / "data" / "demo-reversal-candidates.json"
NEURONS = ("ASHL", "ASHR", "AIBL", "RIML", "AVAL", "AVBL", "RIAL", "RIVL", "VB01", "VD01")


def number(value):
    value = float(value)
    return value if math.isfinite(value) else None


def comparison_rows(report):
    rows = []
    for line in report.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\|\s*(\d+)\s*\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|", line)
        if not match:
            continue
        index, condition, velocity, retreat, ash_peak, max_abs_v, mean_q = match.groups()
        if condition.strip() == "条件":
            continue
        rows.append({
            "index": int(index), "id": condition.strip(), "label": condition.strip(),
            "velocity": float(velocity), "retreat": float(retreat.strip().rstrip("%")),
            "ashPeak": float(ash_peak), "maxAbsV": float(max_abs_v), "meanQ": float(mean_q),
        })
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path, nargs="?", default=DEFAULT_SOURCE)
    args = parser.parse_args()
    rows = list(csv.DictReader((args.source / "data.csv").open(newline="", encoding="utf-8")))
    summary = comparison_rows(args.source / "report.md")
    if len(summary) != 6:
        raise ValueError(f"expected six summary rows, got {len(summary)}")

    runs = []
    for item in summary:
        condition_rows = [row for row in rows if int(row["condition_index"]) == item["index"]]
        signals = {cell: {key: [] for key in ("voltage", "response", "vth", "vMinusVth", "gate")} for cell in NEURONS}
        signals["ASHL"]["inputs"] = []
        signals["ASHR"]["inputs"] = []
        times, body, body_q = [], [], []
        series = {key: [] for key in ("qHead", "adaptation", "ashlCurrent", "ashrCurrent", "axisSpeed", "muscleActivityMean", "muscleForceMean")}
        for row in condition_rows:
            times.append(float(row["time_s"]))
            body.append([[float(row[f"body_node{i}_x_native"]), float(row[f"body_node{i}_y_native"])] for i in range(24)])
            body_q.append([number(row[f"body_node{i}_q"]) for i in range(24)])
            for key, column in (("qHead", "q_head"), ("adaptation", "adaptation"), ("ashlCurrent", "ASHL_pA"), ("ashrCurrent", "ASHR_pA"), ("axisSpeed", "axis_speed_BL_s")):
                series[key].append(number(row[column]))
            for key, prefix in (("muscleActivityMean", "muscle_activity_native"), ("muscleForceMean", "muscle_force_native")):
                values = [float(row[f"{prefix}:index{i}"]) for i in range(48)]
                series[key].append(sum(values) / len(values))
            for cell in NEURONS:
                signals[cell]["voltage"].append(number(row[f"V_mV:{cell}"]))
                signals[cell]["vth"].append(number(row[f"Vth_mV:{cell}"]))
                signals[cell]["vMinusVth"].append(number(row[f"VminusVth_mV:{cell}"]))
                signals[cell]["response"].append(number(row[f"VminusVth_mV:{cell}"]))
                signals[cell]["gate"].append(number(row[f"gate:{cell}"]))
            signals["ASHL"]["inputs"].append(number(row["ASHL_pA"]))
            signals["ASHR"]["inputs"].append(number(row["ASHR_pA"]))
        runs.append({
            "id": f"reversal_gain5_scale200_{item['id']}",
            "label": f"reversal 5/200 / {item['id']}",
            "times": times, "body": body, "bodyQ": body_q, "cellSignals": signals,
            "comparisonSet": "reversal_gain5_scale200_seed8202028", **series,
        })

    OUTPUT.write_text(json.dumps({
        "source": "results/感覚入力後退機構比較_200倍",
        "sampleIntervalS": 0.01, "durationS": 22.0,
        "neuralSignals": list(NEURONS), "comparisons": summary, "runs": runs,
    }, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Wrote {len(runs)} demo conditions ({sum(len(run['times']) for run in runs):,} samples): {OUTPUT}")


if __name__ == "__main__":
    main()
