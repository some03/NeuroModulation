"""Render W-N03 live field concentration proxy over paired body trajectories."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--g0", type=Path, default=Path("results/W-N03/field_g0_seed8202027/timeseries.npz"))
    parser.add_argument("--g5", type=Path, default=Path("results/W-N03/field_ash_g5_seed8202027/timeseries.npz"))
    parser.add_argument("--manifest", type=Path, default=Path("results/W-N03/field_ash_g5_seed8202027/run_manifest.json"))
    parser.add_argument("--out", type=Path, default=Path("results/W-N03/concentration_comparison.gif"))
    parser.add_argument("--start-s", type=float, default=0.0)
    parser.add_argument("--end-s", type=float, default=13.99)
    parser.add_argument("--fps", type=int, default=12)
    parser.add_argument("--label-a", type=str, default="")
    parser.add_argument("--label-b", type=str, default="")
    parser.add_argument("--heading", type=str, default="W-N03 live environmental field • same seed, same initial state")
    parser.add_argument("--note", type=str, default="")
    args = parser.parse_args()

    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    g0, g5 = np.load(args.g0), np.load(args.g5)
    time = g0["time_s"]
    if not np.array_equal(time, g5["time_s"]):
        raise ValueError("paired runs must have identical time grids")
    if not (0 <= args.start_s < args.end_s <= time[-1]):
        raise ValueError("invalid animation interval")
    field = json.loads(args.manifest.read_text())["environment_field"]
    nx, ny = field["normal_x"], field["normal_y"]
    boundary, width = field["boundary_native"], field["width_native"]

    first = int(np.searchsorted(time, args.start_s, side="left"))
    last = int(np.searchsorted(time, args.end_s, side="right"))
    stride = max(1, int(round(100 / args.fps)))
    frames = np.unique(np.r_[np.arange(first, last, stride), last - 1]).astype(int)
    runs = (g0, g5)
    xs = [run["x_body_native"][frames] for run in runs]
    ys = [run["y_body_native"][frames] for run in runs]
    qvals = [run["sensory_q"][frames] for run in runs]
    currents = [run["sensory_current_pA"][frames].max(axis=1) for run in runs]

    x_min = min(float(np.min(x)) for x in xs)
    x_max = max(float(np.max(x)) for x in xs)
    y_min = min(float(np.min(y)) for y in ys)
    y_max = max(float(np.max(y)) for y in ys)
    span = max(x_max - x_min, y_max - y_min, 20.4)
    pad = span * 0.13
    x0, x1 = (x_min + x_max) / 2 - span / 2 - pad, (x_min + x_max) / 2 + span / 2 + pad
    y0, y1 = (y_min + y_max) / 2 - span / 2 - pad, (y_min + y_max) / 2 + span / 2 + pad
    gx, gy = np.meshgrid(np.linspace(x0, x1, 120), np.linspace(y0, y1, 120))
    z = np.clip((nx * gx + ny * gy - boundary) / width, -60, 60)
    background = 1 / (1 + np.exp(-z))

    fig, axes = plt.subplots(1, 2, figsize=(13, 6.5), dpi=95)
    fig.subplots_adjust(left=.065, right=.91, top=.87, bottom=.17, wspace=.22)
    titles = (args.label_a or "G = 0 pA/cell • sensory input off",
              args.label_b or f"G = {field['gain_pA']:g} pA/cell • sensory input on")
    lines, heads, labels = [], [], []
    for ax, title in zip(axes, titles):
        im = ax.imshow(background, extent=(x0, x1, y0, y1), origin="lower", cmap="viridis", vmin=0, vmax=1, alpha=.82, aspect="equal")
        ax.contour(gx, gy, background, levels=[.5], colors="white", linewidths=1, alpha=.8)
        ax.set_title(title, fontsize=12, fontweight="semibold")
        ax.set_xlabel("x (Cook/PPC native units)", labelpad=8)
        ax.set_ylabel("y (Cook/PPC native units)", labelpad=8)
        line, = ax.plot([], [], color="#f7f7f2", linewidth=3.2, solid_capstyle="round")
        head, = ax.plot([], [], "o", markersize=10, markeredgecolor="#16202a", markeredgewidth=1.2)
        label = ax.text(.02, .98, "", transform=ax.transAxes, va="top", color="white", fontsize=10,
                        bbox={"facecolor": "#15202b", "alpha": .8, "pad": 5, "edgecolor": "none"})
        lines.append(line)
        heads.append(head)
        labels.append(label)
    cb = fig.colorbar(im, ax=axes, shrink=.82, pad=.025)
    cb.set_label("Local q (normalized concentration proxy; 0–1)")
    title = fig.suptitle(args.heading, fontsize=15, fontweight="semibold", y=.97)
    clock = fig.text(.5, .035, "", ha="center", fontsize=10, color="#475569")

    def update(k: int):
        for i in range(2):
            x, y = xs[i][k], ys[i][k]
            lines[i].set_data(x, y)
            local_q = float(qvals[i][k])
            heads[i].set_data([x[0]], [y[0]])
            heads[i].set_color(plt.get_cmap("viridis")(local_q))
            labels[i].set_text(f"Head local q = {local_q:.3f}\nASH sensory current = {currents[i][k]:.3f} pA/cell")
        note = f"; {args.note}" if args.note else ""
        clock.set_text(f"t = {time[frames[k]]:.2f} s   |   Background: instantaneous q field; white contour: q = 0.5; body coordinates are time-smoothed{note}")
        return (*lines, *heads, *labels, clock, title)

    animation = FuncAnimation(fig, update, frames=len(frames), interval=1000 / args.fps, blit=False)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    animation.save(args.out, writer=PillowWriter(fps=args.fps), dpi=95)
    plt.close(fig)
    print(f"saved {args.out} ({len(frames)} frames)")


if __name__ == "__main__":
    main()
