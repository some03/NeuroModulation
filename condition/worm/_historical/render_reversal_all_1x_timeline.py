"""Repair Japanese labels and mark actual input timing in the 1x CPU result GIF."""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "results/reversal_module_all_1x_cpu_20261205"
FONT = ROOT / "fundamental/worm/assets/ipag.ttf"
FPS = 10


def main() -> None:
    with (OUT / "data.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    t = np.asarray([float(r["time_s"]) for r in rows])
    x = np.asarray([float(r["F_all.head_x"]) for r in rows])
    y = np.asarray([float(r["F_all.head_y"]) for r in rows])
    speed = np.asarray([float(r["F_all.current_axis_speed_BL_s"]) for r in rows])
    q = np.asarray([float(r["F_all.q"]) for r in rows])
    current = np.asarray([float(r["F_all.ASH_sensory_current_mean_pA"]) for r in rows])
    active = np.flatnonzero(current > 1e-12)
    sense_start = float(t[active[0]]) if len(active) else None
    sense_stop = float(t[active[-1]]) if len(active) else None
    peak_i = int(np.argmax(current))

    report = OUT / "report.md"
    text = report.read_text()
    section = (
        "## 刺激・入力の時刻\n\n"
        "- 前進開始入力: 公式gentle posterior touch presetの実効配列を使用。非ゼロ入力は **0–6.75秒**（元presetはそのまま。前進開始用）。\n"
        f"- 環境場→感覚入力: 頭部位置で場を10 msごとに読む処理は **0–22秒**。ただしASH平均電流は全時間に入力され続けるわけではない。>1e-12 pAの区間は **{sense_start:.2f}–{sense_stop:.2f}秒**、ピーク **{current[peak_i]:.3f} pA at {t[peak_i]:.2f}秒**。保存値では0秒 q=0.5601・適応b=0、1.30秒 q=0.0784・b=0.1511・I=0.0142 pA、1.40秒 q=0.0425・b=0.1465となり、I=5×max(q−0.5b,0)の整流で0へ落ちる。\n"
        "- AVR-14・TWK-40様リーク・NMR-1様遅い電流・RIM状態proxy: 設定上 **0–22秒ON**。各機構の状態・作用電流は身体・回路状態に依存する。\n\n"
        "GIFはASH電流が流れていた **0–1.30秒**を表示する。中央にASH電流波形、下段に入力・機構の有効区間と現在時刻を示す。CSVには全22秒を保存する。\n\n"
    )
    marker = "## 作用の切り分け\n"
    if "## 刺激・入力の時刻" in text:
        left, rest = text.split("## 刺激・入力の時刻", 1)
        _, right = rest.split(marker, 1)
        text = left + section + marker + right
    else:
        text = text.replace(marker, section + marker, 1)
    report.write_text(text)

    jp_title = ImageFont.truetype(str(FONT), 30)
    jp = ImageFont.truetype(str(FONT), 20)
    jp_small = ImageFont.truetype(str(FONT), 16)
    latin = ImageFont.truetype(str(FONT), 15)
    W, H = 1200, 875
    plot = (90, 95, 1110, 385)
    px0, py0, px1, py1 = plot
    visible_stop = min(1.30, float(t[-1]))
    shown = t <= visible_stop + 1e-12
    xmin, xmax = float(x[shown].min()), float(x[shown].max())
    ymin, ymax = float(y[shown].min()), float(y[shown].max())
    padx = max((xmax-xmin)*.04, .05); pady = max((ymax-ymin)*.04, .05)
    xmin -= padx; xmax += padx; ymin -= pady; ymax += pady

    def to_xy(xx: np.ndarray, yy: np.ndarray) -> list[tuple[int, int]]:
        sx = px0 + (xx-xmin)/(xmax-xmin)*(px1-px0)
        sy = py1 - (yy-ymin)/(ymax-ymin)*(py1-py0)
        return list(zip(sx.astype(int), sy.astype(int)))

    # Fixed timeline bars: official start input, measured ASH current, and configured module window.
    bar_x0, bar_x1 = 270, 1110
    bar_width = bar_x1 - bar_x0
    def tx(time: float) -> int:
        return round(bar_x0 + np.clip(time/visible_stop, 0, 1)*bar_width)
    wave = (270, 465, 1110, 575)
    wx0, wy0, wx1, wy1 = wave
    ymax_i = max(float(current.max())*1.08, 0.1)
    rows_y = (655, 710, 765)
    visible_indices = np.flatnonzero(t <= visible_stop + 1e-12)
    frame_indices = visible_indices[::max(1, round(1/(FPS*(t[1]-t[0]))))]
    frames: list[Image.Image] = []
    for k in frame_indices:
        im = Image.new("RGB", (W, H), "white")
        d = ImageDraw.Draw(im)
        d.text((40, 18), "ASH入力中の短区間（1倍・候補4機構ON・CPU）", font=jp_title, fill="#111111")
        vtxt = "--" if not np.isfinite(speed[k]) else f"{speed[k]:+.3f} BL/s"
        d.text((45, 60), f"時刻 {t[k]:.2f}秒  |  現在体軸速度 {vtxt}  |  q={q[k]:.4g}  |  ASH電流={current[k]:.3f} pA",
               font=jp_small, fill="#222222")
        # Trajectory plot and current head position.
        for frac in np.linspace(0, 1, 5):
            gx = round(px0 + frac*(px1-px0))
            gy = round(py0 + frac*(py1-py0))
            d.line((gx, py0, gx, py1), fill="#e5e5e5", width=1)
            d.line((px0, gy, px1, gy), fill="#e5e5e5", width=1)
        d.rectangle(plot, outline="#444444", width=2)
        points = to_xy(x[:k+1], y[:k+1])
        if len(points) > 1:
            d.line(points, fill="#1565c0", width=3, joint="curve")
        hx, hy = points[-1]
        d.ellipse((hx-7, hy-7, hx+7, hy+7), fill="#e53935", outline="white", width=2)
        d.text((px0, py1+8), "頭部位置軌跡（同一縮尺）", font=jp_small, fill="#333333")

        # Stimulus timeline, exact current frame marked in red.
        # Full sensory-current waveform; the red line marks the current GIF frame.
        d.text((45, 415), "ASH電流波形（表示区間0–1.30秒）", font=jp, fill="#111111")
        d.rectangle(wave, outline="#444444", width=2)
        for tick in (0, .25, .5, .75, 1, 1.25, 1.3):
            gx = tx(float(tick))
            d.line((gx, wy0, gx, wy1), fill="#e5e5e5", width=1)
        for val in (0.0, 1.0, 2.0):
            gy = round(wy1 - val/ymax_i*(wy1-wy0))
            d.line((wx0, gy, wx1, gy), fill="#ededed", width=1)
            d.text((wx0-35, gy-9), f"{val:g}", font=latin, fill="#444444")
        wave_x = np.asarray([tx(float(value)) for value in t[shown]])
        wave_y = wy1 - current[shown]/ymax_i*(wy1-wy0)
        d.line(list(zip(wave_x.tolist(), wave_y.astype(int).tolist())), fill="#ef6c00", width=3)
        now_x = tx(float(t[k]))
        now_y = round(float(wy1 - current[k]/ymax_i*(wy1-wy0)))
        d.line((now_x, wy0, now_x, wy1), fill="#d32f2f", width=2)
        d.ellipse((now_x-5, now_y-5, now_x+5, now_y+5), fill="#d32f2f")

        # Stimulus timeline, exact current frame marked in red.
        d.text((45, 600), "入力タイムライン（表示区間）", font=jp, fill="#111111")
        labels = ("gentle posterior入力", "場→ASHの実電流", "候補4機構ON")
        intervals = ((0.0, visible_stop, "#1976d2"),
                     (sense_start if sense_start is not None else 0.0,
                      min(sense_stop, visible_stop) if sense_stop is not None else 0.0, "#ef6c00"),
                     (0.0, visible_stop, "#558b2f"))
        for label, yy, (start, stop, color) in zip(labels, rows_y, intervals):
            d.text((45, yy-12), label, font=jp_small, fill="#222222")
            d.rounded_rectangle((bar_x0, yy-7, bar_x1, yy+11), radius=5, fill="#eeeeee")
            if stop > start:
                d.rounded_rectangle((tx(start), yy-7, tx(stop), yy+11), radius=5, fill=color)
            now_x = tx(float(t[k]))
            d.line((now_x, yy-15, now_x, yy+18), fill="#d32f2f", width=3)
        for tick in (0, .25, .5, .75, 1, 1.25, 1.3):
            xx = tx(float(tick))
            d.line((xx, 788, xx, 794), fill="#333333", width=1)
            d.text((xx-12, 796), f"{tick:g}", font=latin, fill="#333333")
        d.text((bar_x1+10, 795), "秒", font=jp_small, fill="#333333")
        d.text((45, 835), f"ASH感覚電流ピーク {current[peak_i]:.3f} pA（{t[peak_i]:.2f}秒）", font=jp_small, fill="#555555")
        frames.append(im)
    frames[0].save(OUT / "result.gif", save_all=True, append_images=frames[1:], duration=100,
                    loop=0, optimize=False, disposal=2)
    print(f"frames={len(frames)} fps={FPS}; shown=0-{visible_stop}s; sensory_current={sense_start}-{sense_stop}s; output=3 files")


if __name__ == "__main__":
    main()
