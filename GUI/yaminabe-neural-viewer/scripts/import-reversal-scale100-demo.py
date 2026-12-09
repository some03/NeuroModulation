#!/usr/bin/env python3
"""Convert the scale-100 reversal candidate CSV into viewer demo runs."""

import argparse
import csv
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SOURCE = ROOT / "results" / "感覚入力後退機構比較_100倍"
OUTPUT = ROOT / "GUI" / "yaminabe-neural-viewer" / "dist" / "data" / "demo-reversal-candidates-scale100.json"
NEURONS = ("ASHL", "ASHR", "AIBL", "RIML", "AVAL", "AVBL", "RIAL", "RIVL", "VB01", "VD01")

def number(value):
    value = float(value)
    return value if math.isfinite(value) else None

def comparison_rows(report):
    rows = []
    pattern = re.compile(r"^\|\s*(\d+)\s*\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|")
    for line in report.read_text(encoding="utf-8").splitlines():
        match = pattern.match(line)
        if not match:
            continue
        index, condition, velocity, retreat, ash_peak, max_abs_v, mean_q = match.groups()
        if condition.strip() == "条件":
            continue
        rows.append({"index": int(index), "id": condition.strip(), "label": condition.strip(),
                     "velocity": float(velocity), "retreat": float(retreat.strip().rstrip("%")),
                     "ashPeak": float(ash_peak), "maxAbsV": float(max_abs_v), "meanQ": float(mean_q)})
    return rows

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path, nargs="?", default=DEFAULT_SOURCE)
    args = parser.parse_args()
    summary = comparison_rows(args.source / "report.md")
    if len(summary) != 6:
        raise ValueError(f"expected six summary rows, got {len(summary)}")
    runs = [{"id": f"reversal_gain5_scale100_{item['id']}", "label": f"reversal 5/100 / {item['id']}",
             "times": [], "body": [], "bodyQ": [],
             "cellSignals": {cell: {key: [] for key in ("voltage", "response", "vth", "vMinusVth", "gate")} for cell in NEURONS},
             "comparisonSet": "reversal_gain5_scale100_seed8202028",
             "qHead": [], "adaptation": [], "ashlCurrent": [], "ashrCurrent": [], "axisSpeed": [],
             "muscleActivityMean": [], "muscleForceMean": []} for item in summary]
    with (args.source / "data.csv").open(newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        col = {name: i for i, name in enumerate(header)}
        required = ["condition_index", "time_s", "q_head", "adaptation", "ASHL_pA", "ASHR_pA", "axis_speed_BL_s"]
        required += [f"body_node{i}_{axis}_native" for i in range(24) for axis in ("x", "y")]
        required += [f"body_node{i}_q" for i in range(24)]
        required += [f"muscle_activity_native:index{i}" for i in range(48)]
        required += [f"muscle_force_native:index{i}" for i in range(48)]
        required += [f"{prefix}:{cell}" for cell in NEURONS for prefix in ("V_mV", "Vth_mV", "VminusVth_mV", "gate")]
        missing = [name for name in required if name not in col]
        if missing:
            raise ValueError(f"missing required CSV columns: {missing[:8]}")
        for row in reader:
            run = runs[int(row[col["condition_index"]])]
            run["times"].append(float(row[col["time_s"]]))
            run["body"].append([[float(row[col[f"body_node{i}_{axis}_native"]]) for axis in ("x", "y")] for i in range(24)])
            run["bodyQ"].append([number(row[col[f"body_node{i}_q"]]) for i in range(24)])
            for key, field in (("qHead", "q_head"), ("adaptation", "adaptation"), ("ashlCurrent", "ASHL_pA"), ("ashrCurrent", "ASHR_pA"),
                               ("axisSpeed", "axis_speed_BL_s")):
                run[key].append(number(row[col[field]]))
            for key, prefix in (("muscleActivityMean", "muscle_activity_native"), ("muscleForceMean", "muscle_force_native")):
                values = [float(row[col[f"{prefix}:index{i}"]]) for i in range(48)]
                run[key].append(sum(values) / len(values))
            for cell in NEURONS:
                sig = run["cellSignals"][cell]
                sig["voltage"].append(number(row[col[f"V_mV:{cell}"]]))
                sig["vth"].append(number(row[col[f"Vth_mV:{cell}"]]))
                sig["vMinusVth"].append(number(row[col[f"VminusVth_mV:{cell}"]]))
                sig["response"].append(number(row[col[f"VminusVth_mV:{cell}"]]))
                sig["gate"].append(number(row[col[f"gate:{cell}"]]))
    if any(not run["times"] for run in runs):
        raise ValueError("one or more conditions have no samples")
    OUTPUT.write_text(json.dumps({"source": "results/感覚入力後退機構比較_100倍", "sampleIntervalS": 0.01,
                                  "durationS": 22.0, "neuralSignals": list(NEURONS), "comparisons": summary, "runs": runs},
                                 ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Wrote {len(runs)} demo conditions ({sum(len(run['times']) for run in runs):,} samples): {OUTPUT}")

if __name__ == "__main__":
    main()
