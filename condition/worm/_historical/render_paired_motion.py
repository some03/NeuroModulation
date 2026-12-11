"""Render a compact paired centerline animation from saved 08-5 time series."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-input", type=Path, required=True)
    parser.add_argument("--touch", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("results/locomotion08_5/paired_motion_seed8202026.gif"))
    parser.add_argument("--start-s", type=float, default=0.0)
    parser.add_argument("--end-s", type=float, default=12.0)
    parser.add_argument("--fps", type=int, default=15)
    args = parser.parse_args()

    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    no_input = np.load(args.no_input)
    touch = np.load(args.touch)
    time = no_input["time_s"]
    if not np.array_equal(time, touch["time_s"]):
        raise ValueError("paired runs must have identical saved time grids")
    if args.start_s < 0 or args.end_s <= args.start_s or args.end_s > time[-1]:
        raise ValueError(f"require 0 <= start-s < end-s <= {time[-1]}")

    first = int(np.searchsorted(time, args.start_s, side="left"))
    last = int(np.searchsorted(time, args.end_s, side="right"))
    # The saved coupling/output interval is 0.01 s, hence 100 saved samples/s.
    stride = max(1, int(round(100.0 / args.fps)))
    frame_ids = np.unique(np.r_[np.arange(first, last, stride), last - 1]).astype(int)
    x = [no_input["x_body_native"][frame_ids], touch["x_body_native"][frame_ids]]
    y = [no_input["y_body_native"][frame_ids], touch["y_body_native"][frame_ids]]

    x_min = min(float(np.min(a)) for a in x)
    x_max = max(float(np.max(a)) for a in x)
    y_min = min(float(np.min(a)) for a in y)
    y_max = max(float(np.max(a)) for a in y)
    span = max(x_max - x_min, y_max - y_min, 20.4)
    pad = 0.08 * span
    x_mid, y_mid = (x_min + x_max) / 2, (y_min + y_max) / 2
    half = span / 2 + pad

    fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.3), dpi=100)
    fig.patch.set_facecolor("#f8fafc")
    lines = []
    heads = []
    states = []
    labels = ("No input", "Gentle posterior touch")
    colors = ("#207a83", "#d47735")
    for ax, label, color in zip(axes, labels, colors):
        ax.set_facecolor("#f8fafc")
        ax.set_title(label, fontsize=14, fontweight="semibold", pad=12)
        ax.set_xlim(x_mid - half, x_mid + half)
        ax.set_ylim(y_mid - half, y_mid + half)
        ax.set_aspect("equal", adjustable="box")
        ax.axis("off")
        line, = ax.plot([], [], color=color, linewidth=4.0, solid_capstyle="round", alpha=.92)
        head, = ax.plot([], [], "o", color="#f4bd4f", markeredgecolor="#31404a", markeredgewidth=.8, markersize=7)
        state = ax.text(.03, .94, "", transform=ax.transAxes, va="top", fontsize=10, color="#334155")
        lines.append(line)
        heads.append(head)
        states.append(state)
        # A fixed native-length scale bar, identical in both panels.
        ax.plot([.06, .06 + 10 / (2 * half)], [.08, .08], transform=ax.transAxes,
                color="#334155", linewidth=2, clip_on=False)
        ax.text(.06, .045, "10 native units", transform=ax.transAxes, fontsize=8, color="#475569")

    title = fig.suptitle("Cook/PPC paired response • seed 8202026 • standard tolerance",
                         fontsize=15, fontweight="semibold", y=.98)
    footer = fig.text(.5, .025,
                      f"{args.start_s:g}–{args.end_s:g} simulated seconds • touch pulse ends at 6.75 s • saved centerline; visualization only",
                      ha="center", fontsize=9, color="#64748b")
    clock = fig.text(.5, .90, f"t = {time[frame_ids[0]]:05.2f} s", ha="center", fontsize=11, color="#334155")
    fig.subplots_adjust(left=.025, right=.975, top=.84, bottom=.12, wspace=.04)

    def update(frame: int):
        t = float(time[frame_ids[frame]])
        for i in range(2):
            lines[i].set_data(x[i][frame], y[i][frame])
            heads[i].set_data([x[i][frame, 0]], [y[i][frame, 0]])
            if i == 0:
                states[i].set_text("external current = 0")
            else:
                states[i].set_text("touch input active" if t <= 6.75 else "touch pulse ended")
        clock.set_text(f"t = {t:05.2f} s")
        return (*lines, *heads, *states, clock, title, footer)

    animation = FuncAnimation(fig, update, frames=len(frame_ids), interval=1000 / args.fps, blit=False)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    animation.save(args.out, writer=PillowWriter(fps=args.fps), dpi=100)
    plt.close(fig)
    print(f"saved {args.out} ({len(frame_ids)} frames, {time[frame_ids[-1]]:.2f} simulated s)")


if __name__ == "__main__":
    main()
