#!/usr/bin/env python3
"""Combine compatible viewer recordings into one condition selector."""
import argparse
import json
from pathlib import Path


def quantile(values, fraction):
    values = sorted(v for v in values if isinstance(v, (int, float)))
    if not values:
        return 0.0
    return values[min(len(values) - 1, int((len(values) - 1) * fraction))]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    parser.add_argument("recordings", nargs="+", type=Path)
    args = parser.parse_args()
    recordings = []
    for path in args.recordings:
        recording = json.loads(path.read_text())
        source = recording.get("provenance", {}).get("source", "")
        source_path = Path(source[0] if isinstance(source, list) and source else source)
        source_folder = source_path.parent.name
        tag = {"公式刺激の運動確認": "公式刺激", "仮定刺激の運動確認": "仮定刺激"}.get(
            source_folder, path.stem.removeprefix("result-"))
        recordings.append((tag, recording))

    viewer = Path(__file__).resolve().parents[1]
    paper = json.loads((viewer / "dist/data/cook2019-herm.json").read_text())
    base = recordings[0][1]
    cell_ids = {cell["id"] for cell in base["cells"]}
    response_values, recorded_cells, targets, nuclei = [], set(), set(), {}
    runs = []
    for tag, recording in recordings:
        if {cell["id"] for cell in recording["cells"]} != cell_ids or recording["edges"] != base["edges"]:
            raise ValueError("Recordings use different Cook network structures")
        targets.update(recording["modules"][0]["targets"])
        nuclei.update({item["id"]: item for item in recording["anatomy"]["nuclei"]})
        for run in recording["runs"]:
            run["label"] = f"{tag} / {run['label']}"
            # The simulation's 48 muscle channels do not map one-to-one to the
            # 95 Cook body-wall muscle nodes, so keep the structural muscle layer
            # and omit the incompatible activity array.
            run.pop("muscles", None)
            recorded_cells.update(run["cellSignals"])
            for signals in run["cellSignals"].values():
                response_values.extend(signals.get("response", []))
            runs.append(run)

    base["title"] = "Cook/PPC・記録"
    base.pop("demo", None)
    base["recordedCellCount"] = len(recorded_cells)
    base["networkReference"] = "COOK 2019"
    base["cells"] = paper["cells"]
    base["edges"] = paper["edges"]
    base["muscles"] = paper["muscles"]
    base["neuromuscularEdges"] = paper["neuromuscularEdges"]
    base["muscleGapEdges"] = paper["muscleGapEdges"]
    base["modules"][0]["targets"] = sorted(targets)
    base["responseRange"] = [quantile(response_values, .02), quantile(response_values, .98)]
    base["runs"] = runs
    anatomy = paper["anatomy"]
    anatomy["nuclei"] = [dict(nucleus, **({"bodyFraction": nuclei[nucleus["id"]]["bodyFraction"]} if nucleus["id"] in nuclei else {})) for nucleus in anatomy["nuclei"]]
    base["anatomy"] = anatomy
    base["provenance"]["source"] = [recording["provenance"]["source"] for _, recording in recordings]
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    args.destination.write_text(json.dumps(base, ensure_ascii=False, separators=(",", ":")))
    print(f"{args.destination}: {len(runs)} conditions, {len(recorded_cells)} recorded cells, {args.destination.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
