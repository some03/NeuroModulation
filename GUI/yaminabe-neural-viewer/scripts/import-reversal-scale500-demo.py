#!/usr/bin/env python3
"""Convert the scale-500 reversal CSV into compact viewer demo runs."""

import csv
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "results" / "感覚入力後退機構比較_500倍"
OUTPUT = ROOT / "GUI" / "yaminabe-neural-viewer" / "dist" / "data" / "demo-reversal-candidates-scale500.json"
NEURONS = ("ASHL", "ASHR", "AIBL", "RIML", "AVAL", "AVBL", "RIAL", "RIVL", "VB01", "VD01")


def number(value):
    value = float(value)
    return value if math.isfinite(value) else None


def comparison_rows(report):
    pattern = re.compile(r"^\|\s*(\d+)\s*\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|")
    result = []
    for line in report.read_text(encoding="utf-8").splitlines():
        match = pattern.match(line)
        if not match:
            continue
        index, condition, velocity, retreat, ash_peak, max_abs_v, mean_q = match.groups()
        if condition.strip() == "条件":
            continue
        result.append({"index": int(index), "id": condition.strip(), "label": condition.strip(),
                       "velocity": float(velocity), "retreat": float(retreat.strip().rstrip("%")),
                       "ashPeak": float(ash_peak), "maxAbsV": float(max_abs_v), "meanQ": float(mean_q)})
    if len(result) != 6:
        raise ValueError(f"expected six summary rows, got {len(result)}")
    return result


def main():
    summary = comparison_rows(SOURCE / "report.md")
    runs = [{"id": f"reversal_gain5_scale500_{item['id']}", "label": f"reversal 5/500 / {item['id']}",
             "times": [], "body": [], "bodyQ": [],
             "cellSignals": {cell: {key: [] for key in ("voltage", "response", "vth", "vMinusVth", "gate")} for cell in NEURONS},
             "comparisonSet": "reversal_gain5_scale500_seed8202027",
             "qHead": [], "adaptation": [], "ashlCurrent": [], "ashrCurrent": [], "axisSpeed": [],
             "muscleActivityMean": [], "muscleForceMean": []} for item in summary]
    with (SOURCE / "data.csv").open(newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        col = {name: i for i, name in enumerate(header)}
        for row in reader:
            run = runs[int(row[col["condition_index"]])]
            run["times"].append(float(row[col["time_s"]]))
            run["body"].append([[float(row[col[f"body_node{i}_{axis}_native"]]) for axis in ("x", "y")] for i in range(24)])
            run["bodyQ"].append([number(row[col[f"body_node{i}_q"]]) for i in range(24)])
            for key, field in (("qHead", "q_head"), ("adaptation", "adaptation"), ("ashlCurrent", "ASHL_pA"),
                               ("ashrCurrent", "ASHR_pA"), ("axisSpeed", "axis_speed_BL_s")):
                run[key].append(number(row[col[field]]))
            for key, prefix in (("muscleActivityMean", "muscle_activity_native"), ("muscleForceMean", "muscle_force_native")):
                values = [float(row[col[f"{prefix}:index{i}"]]) for i in range(48)]
                run[key].append(sum(values) / len(values))
            for cell in NEURONS:
                signal = run["cellSignals"][cell]
                signal["voltage"].append(number(row[col[f"V_mV:{cell}"]]))
                signal["vth"].append(number(row[col[f"Vth_mV:{cell}"]]))
                signal["vMinusVth"].append(number(row[col[f"VminusVth_mV:{cell}"]]))
                signal["response"].append(number(row[col[f"VminusVth_mV:{cell}"]]))
                signal["gate"].append(number(row[col[f"gate:{cell}"]]))
    if any(not run["times"] for run in runs):
        raise ValueError("one or more conditions have no samples")
    OUTPUT.write_text(json.dumps({"source": "results/感覚入力後退機構比較_500倍", "sampleIntervalS": 0.01,
                                  "durationS": 22.0, "neuralSignals": list(NEURONS), "comparisons": summary, "runs": runs},
                                 ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Wrote {len(runs)} demo conditions ({sum(len(run['times']) for run in runs):,} samples): {OUTPUT}")


if __name__ == "__main__":
    main()
