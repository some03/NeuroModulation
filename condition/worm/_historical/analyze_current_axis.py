"""Re-evaluate 08-5 body-point velocity in the instantaneous head-to-tail axis."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np


def run_paths(manifest: dict) -> dict[int, dict[str, Path]]:
    paths: dict[int, dict[str, Path]] = {}
    for run in manifest["runs"]:
        seed = int(run["seed"])
        condition = "touch" if run["condition"] == "gentle_posterior_touch" else run["condition"]
        paths.setdefault(seed, {})[condition] = Path(run["timeseries"]["path"])
    return paths


def current_axis_velocity(z: np.lib.npyio.NpzFile, start_s: float, end_s: float, body_length: float) -> float:
    t = np.asarray(z["time_s"], dtype=float)
    ids = np.flatnonzero((t >= start_s - 1e-10) & (t <= end_s + 1e-10))
    if len(ids) < 2:
        raise ValueError(f"not enough samples from {start_s} to {end_s} s")
    xy = np.stack((z["x_body_native"][ids], z["y_body_native"][ids]), axis=-1)
    head, tail = xy[:, 0, :], xy[:, -1, :]
    forward = head - tail
    norms = np.linalg.norm(forward, axis=1)
    if np.any(norms == 0):
        raise ValueError("head-tail body axis became undefined")
    forward /= norms[:, None]
    mid_axis = forward[:-1] + forward[1:]
    mid_axis /= np.linalg.norm(mid_axis, axis=1)[:, None]
    com = np.asarray(z["center_of_mass_native"][ids], dtype=float)
    dt = np.diff(t[ids])
    velocity = np.diff(com, axis=0) / dt[:, None]
    signed = np.sum(velocity * mid_axis, axis=1) / body_length
    return float(np.sum(signed * dt) / np.sum(dt))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", type=Path, default=Path("results/locomotion08_5/manifest.json"))
    ap.add_argument("--paired-metrics", type=Path, default=Path("results/locomotion08_5/paired_metrics.csv"))
    ap.add_argument("--out", type=Path, default=Path("results/locomotion08_5/current_axis_reanalysis.csv"))
    ap.add_argument("--start-s", type=float, default=40.0)
    ap.add_argument("--end-s", type=float, default=60.0)
    args = ap.parse_args()

    manifest = json.loads(args.manifest.read_text())
    paths = run_paths(manifest)
    fixed: dict[tuple[int, str], float] = {}
    with args.paired_metrics.open(newline="") as f:
        for row in csv.DictReader(f):
            if row["window"] == f"{args.start_s:g}-{args.end_s:g}s":
                fixed[(int(row["seed"]), "no_input")] = float(row["no_input_mean_body_point_forward_velocity_L_s"])
                fixed[(int(row["seed"]), "touch")] = float(row["touch_mean_body_point_forward_velocity_L_s"])

    rows = []
    for seed in sorted(paths):
        if set(paths[seed]) != {"no_input", "touch"}:
            raise ValueError(f"incomplete pair for seed {seed}")
        traces = {cond: np.load(path) for cond, path in paths[seed].items()}
        if not np.array_equal(traces["no_input"]["time_s"], traces["touch"]["time_s"]):
            raise ValueError(f"paired time grids differ for seed {seed}")
        body_length = float(manifest["body_length_native"])
        for condition, z in traces.items():
            rows.append({
                "seed": seed,
                "condition": condition,
                "start_s": args.start_s,
                "end_s": args.end_s,
                "body_length_native": body_length,
                "fixed_initial_axis_mean_body_point_velocity_L_s": fixed[(seed, condition)],
                "current_body_axis_mean_body_point_velocity_L_s": current_axis_velocity(z, args.start_s, args.end_s, body_length),
                "current_axis_definition": "unit vector from tail endpoint (body point -1) to head endpoint (body point 0), averaged across interval endpoints; project mean-body-point displacement per time step; divide by L=20.4",
                "position_proxy": "arithmetic mean of 192 resampled body points; not mass-weighted COM",
                "coordinate_caveat": "x_body_native/y_body_native are postprocessed with Gaussian smoothing along time",
            })
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"saved {args.out} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
