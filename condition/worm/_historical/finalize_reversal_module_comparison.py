"""Build compact report and GIF from the completed comparison CSV."""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(os.environ.get("REVERSAL_RESULT_DIR", ROOT / "results/後退候補機構比較_旧GPU条件"))
CONDITION = Path(os.environ.get("REVERSAL_CONDITION_FILE", ROOT / "experiments/worm/H_ASH/conditions/reversal_module_candidates.json"))
IDS = ("A_control", "B_avr14", "C_twk40", "D_nmr1", "E_rim_state", "F_all")
TITLES = ("対照：追加機構OFF", "AVR-14", "TWK-40様リーク", "NMR-1様遅い電流", "RIM状態依存", "4候補すべて")
COLORS = ("#333333", "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd")


def main() -> None:
    with (OUT / "data.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 2201:
        raise RuntimeError(f"expected 2201 10-ms samples, got {len(rows)}")
    t = np.asarray([float(r["time_s"]) for r in rows])
    dt = float(np.median(np.diff(t)))
    summaries = []
    for cid in IDS:
        speed = np.asarray([float(r[f"{cid}.current_axis_speed_BL_s"]) for r in rows])
        q = np.asarray([float(r[f"{cid}.q"]) for r in rows])
        mask = (t >= 8) & (t <= 22) & np.isfinite(speed)
        backward = speed[mask] < 0
        q_values = q[mask]
        q_int = np.sum(.5*(q_values[:-1]+q_values[1:])*np.diff(t[mask]))
        summary = {"id": cid, "title": TITLES[IDS.index(cid)],
                   "mean_speed": float(np.mean(speed[mask])),
                   "backward_fraction": float(np.mean(backward)),
                   "longest_backward_bout_s": longest_run(backward, dt),
                   "q_integral": float(q_int),
                   "max_abs_voltage_mV": max(float(np.max(np.abs([float(r[f"{cid}.{cell}.V_mV"]) for r in rows])))
                                              for cell in ("ASHL", "AIBL", "RIML", "AVAL", "AVBL", "RIAL", "RIVL", "VB01", "VD01")),
                   "max_module_current_mean_pA": max(abs(float(r[f"{cid}.module_external_current_mean_pA"])) for r in rows),
                   "max_abs_avr14_replacement_edge_pA": max(abs(float(r[f"{cid}.AVR14_edge_replacement_current_mean_pA"])) for r in rows),
                   "max_nmr1_slow_state": max(abs(float(r[f"{cid}.NMR1_slow_state_mean"])) for r in rows)}
        summaries.append(summary)
    render_gif(rows, t)
    write_report(summaries)
    actual = sorted(p.name for p in OUT.iterdir())
    if actual != ["data.csv", "report.md", "result.gif"]:
        raise RuntimeError(f"expected only report/data/GIF, found {actual}")
    print(json.dumps(summaries, ensure_ascii=False, indent=2))


def longest_run(values: np.ndarray, dt: float) -> float:
    best = current = 0
    for value in values:
        current = current + 1 if value else 0
        best = max(best, current)
    return best*dt


def conditions_scale(path: Path) -> float:
    return float(json.loads(path.read_text())["sensory_frontend"]["current_scale"])


def render_gif(rows: list[dict[str, str]], t: np.ndarray) -> None:
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import FontProperties
    from matplotlib.animation import FuncAnimation, PillowWriter

    trajectories = {}
    for cid in IDS:
        trajectories[cid] = (np.asarray([float(r[f"{cid}.head_x"]) for r in rows]),
                             np.asarray([float(r[f"{cid}.head_y"]) for r in rows]))
    xs = np.concatenate([v[0] for v in trajectories.values()]); ys = np.concatenate([v[1] for v in trajectories.values()])
    padx, pady = max(np.ptp(xs)*.04, .05), max(np.ptp(ys)*.04, .05)
    jp = FontProperties(fname=str(ROOT / "fundamental/worm/assets/ipag.ttf"))
    fig, axes = plt.subplots(2, 3, figsize=(12, 7), constrained_layout=True)
    line_artists, head_artists = [], []
    for ax, cid, title, color in zip(axes.flat, IDS, TITLES, COLORS):
        ax.set_title(title, fontsize=11, fontproperties=jp)
        ax.set_xlim(xs.min()-padx, xs.max()+padx); ax.set_ylim(ys.min()-pady, ys.max()+pady)
        ax.set_aspect("equal", adjustable="box"); ax.grid(alpha=.2)
        ax.set_xlabel("Cook/PPC x", fontproperties=jp); ax.set_ylabel("Cook/PPC y", fontproperties=jp)
        line, = ax.plot([], [], color=color, linewidth=1.1, alpha=.75)
        head, = ax.plot([], [], "o", color=color, markersize=4)
        line_artists.append(line); head_artists.append(head)
    stamp = fig.suptitle("感覚入力から後退候補機構への比較 | t=0.00 s", fontsize=13, fontproperties=jp)
    frames = np.arange(0, len(t), max(1, round(.1/(t[1]-t[0]))))
    def update(k: int):
        for j, cid in enumerate(IDS):
            x, y = trajectories[cid]
            line_artists[j].set_data(x[:k+1], y[:k+1])
            head_artists[j].set_data([x[k]], [y[k]])
        stamp.set_text(f"感覚入力から後退候補機構への比較 | t={t[k]:.2f} s")
        stamp.set_fontproperties(jp)
        return [*line_artists, *head_artists, stamp]
    FuncAnimation(fig, update, frames=frames, interval=100, blit=False).save(
        OUT/"result.gif", writer=PillowWriter(fps=10), dpi=90)
    plt.close(fig)


def write_report(summaries: list[dict]) -> None:
    lines = ["# 感覚入力から後退候補機構への比較", "",
             "## 実験条件", "",
             f"W-N02/N03のlive smooth-boundary感覚フロントエンド、感覚電流{conditions_scale(CONDITION)}倍、M1（Zou 2018のASH→AIB仮説）ON、公式gentle posterior touch presetの前進開始入力を共通化。seed 8202027、22秒、10 ms記録、標準許容差。Neural solverはCUDA.jl GPU、身体ODEはCPU Tsit5、PPC結合は10 msごと。追加制御器なし。入力スケール・モジュール式は仮定を含み、公式実験の再現ではない。", "",
             f"感覚電流{conditions_scale(CONDITION)}倍は{'診断的な非生理的スケール' if conditions_scale(CONDITION) != 1 else '現行の基準スケール（未校正）'}。各条件で最大選定神経電位が大きく逸脱しうる。結果はこのモデル・条件での観測に限定する。", "",
             "## 8–22秒の後退指標", "",
             "| 条件 | 追加候補 | 平均現在体軸速度 (BL/s) | 後退サンプル割合 | 最長連続後退 (s) | q積分 | 最大|V|対象神経 (mV) |", "|---|---|---:|---:|---:|---:|---:|"]
    for s in summaries:
        lines.append(f"| {s['id']} | {s['title']} | {s['mean_speed']:.4f} | {s['backward_fraction']:.3f} | {s['longest_backward_bout_s']:.2f} | {s['q_integral']:.3f} | {s['max_abs_voltage_mV']:.1f} |")
    lines += ["", "後退は各10 msのCOM変位をその時点の頭部体軸へ射影し、負の速度で定義。後退割合は負速度の時間割合。旋回・忌避の完成とは扱わない。GIFは全22秒の頭部軌跡を10 fps・共通縮尺で表示する。", "",
              "## 接続と制約", "",
              "- AVR-14: 既存AIB→RIM辺のCook電流を受容体状態を介した抑制性電流に置換し、二重計上を避けた。ECl=-60 mV、tau=0.15秒は仮定。鼻接触で得た知見をW-N03物質へ適用する妥当性は未確認。",
              "- TWK-40様AVAリーク: 0.1 nS、EK=-70 mVを仮定し、AVAへオーム電流を加算。TWK-40密度・作動点の再現ではない。",
              "- NMR-1様電流: AVAへ向かう興奮性Cook辺のうち候補辺を選び、25%を遅い状態へ置換。tau_on=0.15秒、tau_off=2秒、電流成分率と対象辺は実装仮定。",
              "- RIM状態依存: RIMの低域通過ゲートproxyからAVBへ-5 pA/cell相当の電流を加算。0.5秒・電流尺度は仮定。Cook既存gap/chemical辺を維持したが、状態依存の放出・gapゲート切替を完全には再現していない。",
              "- 感覚→運動の入口、M1、閾値方針は全条件共通。感覚電流500倍とM1の今回の物質への適用は仮説である。",
              "- `data.csv`には10 ms時系列のq/適応、ASH電流、選定神経V/Vth/V−Vth/gate、module current、AVA/RIM状態proxy、筋活動、head/COM座標、現在体軸速度を保存。", "",
              "## 出典と条件ファイル", "",
              "一次資料の範囲と仮定: [`experiments/worm/H_ASH/sources.md`](../../experiments/worm/H_ASH/sources.md)。再現条件: [`conditions/reversal_module_candidates.json`](../../experiments/worm/H_ASH/conditions/reversal_module_candidates.json)。", "",
              "一条件・一seedの仮説比較。機構の生理的妥当性、500倍電流の妥当性、他seedへの一般化を示さない。"]
    (OUT/"report.md").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    main()
