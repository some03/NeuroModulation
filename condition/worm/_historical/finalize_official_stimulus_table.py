"""Finalize report, valid window-summary rows, and comparison GIF from 08-10 CSV."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "results/official_stimulus_table_20261204"
CSV_PATH = OUT / "data.csv"
JULIA = "/work/a-uchida/.juliaup/bin/julialauncher"
LENGTHS = np.asarray([1.0] * 20 + [0.1] * 4)
WINDOWS = {
    "no_input": [(0, 6.75), (0, 10), (10, 15), (15, 25)],
    "gentle_posterior_touch": [(0, 6.75), (6.75, 10), (10, 13.99), (7, 8), (8, 11), (11, 14), (13, 14), (14, 17), (17, 20), (19, 20), (20, 23), (23, 26)],
    "figure3_fwd_bwd": [(0, 10), (10, 15), (15, 25)],
    "gentle_anterior_touch": [(0, 6.75), (6.75, 10), (10, 13.99)],
    "harsh_posterior_touch": [(0, 6.75), (6.75, 10), (10, 13.99)],
    "harsh_anterior_touch": [(0, 6.75), (6.75, 10), (10, 13.99)],
    "avoidance_control": [(5, 6), (6, 8), (8, 12), (12, 13.99)],
    "avoidance_alm_avm": [(5, 6), (6, 8), (8, 12), (12, 13.99)],
    "turn_group_control": [(0, 10)], "turn_group_derived": [(0, 10)],
    "riv_turn_derived": [(7, 8), (8, 11), (11, 14), (13, 14), (14, 17), (17, 20), (19, 20), (20, 23), (23, 26)],
}
ITEMS = {
    "no_input": "無入力対照",
    "gentle_posterior_touch": "弱い後方接触: PLML/R",
    "figure3_fwd_bwd": "前進・後退開始: PLML/R+AVBL/R; ALML/R+AVAL/R+AVDL/R+AVEL/R",
    "gentle_anterior_touch": "弱い前方接触: ALML/R+AVM",
    "harsh_posterior_touch": "強い後方接触: PVDL/R+PDEL/R",
    "harsh_anterior_touch": "強い前方接触: FLPL/R+ADEL/R+BDUL/R+SDQR",
    "avoidance_control": "前進中回避の対照: PLML/R+AVBL/R",
    "avoidance_alm_avm": "前進中回避刺激: ALML/R+AVM",
    "turn_group_control": "別の旋回刺激対照: PLML/R+AVBL/R",
    "turn_group_derived": "別の旋回刺激派生: PLML/R+AVBL/R+ASKL/R+AWCL/R+AIBL/R",
    "riv_turn_derived": "前進中旋回派生: PLML/R preset + RIVL/R",
}


def wrap(deg):
    return (deg + 180.0) % 360.0 - 180.0


def read_rows():
    with CSV_PATH.open(newline="") as f:
        rows = list(csv.DictReader(f))
    grouped = defaultdict(list)
    for r in rows:
        if r["record_type"] == "timeseries_10ms":
            grouped[r["condition"]].append(r)
    for rs in grouped.values():
        rs.sort(key=lambda r: float(r["time_s"]))
        # The first saved segment angle points head-to-tail. Forward is its
        # opposite. Recompute the reported axis and signed COM speed from the
        # same saved quantities for every condition; retain legacy fields.
        times = np.asarray([float(r["time_s"]) for r in rs])
        phi0 = np.asarray([float(r["segment_angle_00_rad"]) for r in rs])
        axis = np.column_stack((np.cos(phi0 + math.pi), np.sin(phi0 + math.pi)))
        com = np.asarray([[float(r["COM_x_native"]), float(r["COM_y_native"])] for r in rs])
        if len(rs) > 1:
            axis_mid = axis[:-1] + axis[1:]
            axis_mid /= np.linalg.norm(axis_mid, axis=1)[:, None]
            dt = np.diff(times)
            speed = np.einsum("ij,ij->i", np.diff(com, axis=0), axis_mid) / (dt * 20.4)
        else:
            speed = np.asarray([])
        for i, r in enumerate(rs):
            r["head_to_tail_axis_heading_phi0_deg"] = f"{math.degrees(phi0[i]):.12g}"
            r["head_forward_axis_heading_phi0_deg"] = f"{math.degrees(phi0[i] + math.pi):.12g}"
            r["COM_velocity_head_forward_BL_s"] = f"{speed[i]:.12g}" if i < len(speed) else ""

    # Determine stimulus windows from the actual saved input arrays, using any
    # exact non-zero value (the exponential preset tails remain part of input).
    for cid in ("gentle_posterior_touch", "gentle_anterior_touch",
                "harsh_posterior_touch", "harsh_anterior_touch"):
        rs = grouped[cid]
        cols = [k for k in rs[0] if k.startswith("input_") and k.endswith("_pA")]
        active = [i for i, r in enumerate(rs)
                  if any(abs(float(r[k] or 0.0)) > 0.0 for k in cols)]
        if active:
            start = float(rs[active[0]]["time_s"])
            stop = float(rs[active[-1]]["time_s"])
            end = float(rs[-1]["time_s"])
            old_spans = WINDOWS[cid]
            keep = [span for span in old_spans
                    if (cid == "gentle_posterior_touch" and span[0] >= 7.0)
                    or span[0] >= stop + 0.01]
            WINDOWS[cid] = [(start, stop + 0.01), (stop + 0.01, end + 0.01), *keep]
    return grouped


def summarize(grouped):
    sums = []
    for cid, spans in WINDOWS.items():
        rs = grouped[cid]
        times = np.asarray([float(r["time_s"]) for r in rs])
        vel = np.asarray([float(r["COM_velocity_head_forward_BL_s"]) if r["COM_velocity_head_forward_BL_s"] else np.nan for r in rs])
        head = np.asarray([float(r["head_forward_axis_heading_phi0_deg"]) for r in rs])
        com = np.asarray([[float(r["COM_x_native"]), float(r["COM_y_native"])] for r in rs])
        curv = np.asarray([[float(r[f"curvature_{i:02d}_native_inverse_length"]) for i in range(23)] for r in rs])
        for start, stop in spans:
            mask = (times >= start - 1e-9) & (times < stop - 1e-9) & np.isfinite(vel)
            ix = np.flatnonzero((times >= start - 1e-9) & (times < stop - 1e-9))
            if not mask.any() or len(ix) < 2:
                continue
            lo, hi = ix[0], ix[-1]
            v = vel[mask]
            delta = com[hi] - com[lo]
            sums.append({
                "record_type": "window_summary", "condition": cid, "item": ITEMS[cid],
                "window_s": f"{start:g}-{stop:g}",
                "mean_head_forward_velocity_BL_s": float(np.mean(v)),
                "min_head_forward_velocity_BL_s": float(np.min(v)),
                "max_head_forward_velocity_BL_s": float(np.max(v)),
                "forward_fraction": float(np.mean(v > 0)), "backward_fraction": float(np.mean(v < 0)),
                "heading_change_deg_wrapped": float(wrap(head[hi] - head[lo])),
                "head_curvature_rms": float(np.sqrt(np.mean(curv[lo:hi, :5] ** 2))),
                "mid_curvature_rms": float(np.sqrt(np.mean(curv[lo:hi, 9:14] ** 2))),
                "tail_curvature_rms": float(np.sqrt(np.mean(curv[lo:hi, -5:] ** 2))),
                "COM_net_displacement_native": float(np.linalg.norm(delta)),
                "net_course_deg": float(np.rad2deg(np.arctan2(delta[1], delta[0]))) if np.linalg.norm(delta) else np.nan,
            })
    return sums


def save_csv(grouped, summaries):
    with CSV_PATH.open(newline="") as f:
        reader = csv.DictReader(f)
        old_fields = reader.fieldnames
        list(reader)
        old_rows = [r for rs in grouped.values() for r in rs]
    fields = sorted(set(old_fields) | set().union(*(set(r) for r in old_rows))
                    | set().union(*(set(s) for s in summaries)))
    fields = [f for f in fields if f not in {"record_type", "condition"}] + ["record_type", "condition"]
    with CSV_PATH.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader(); w.writerows(old_rows); w.writerows(summaries)


def current_hash(rs):
    cols = sorted(k for k in rs[0] if k.startswith("input_") and k.endswith("_pA"))
    a = np.asarray([[float(r[c] or 0.0) for c in cols] for r in rs], dtype="<f8")
    return hashlib.sha256(a.tobytes()).hexdigest(), cols


def render_gif(grouped):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    pairs = [
        ("no_input", "figure3_fwd_bwd", "Fig. 3 forward/backward start\nPLML/R + AVBL/R; ALML/R + AVAL/R + AVDL/R + AVEL/R"),
        ("no_input", "gentle_posterior_touch", "Gentle posterior touch\nPLML/R"),
        ("no_input", "gentle_anterior_touch", "Gentle anterior touch\nALML/R + AVM"),
        ("no_input", "harsh_posterior_touch", "Harsh posterior touch\nPVDL/R + PDEL/R"),
        ("no_input", "harsh_anterior_touch", "Harsh anterior touch\nFLPL/R + ADEL/R + BDUL/R + SDQR"),
        ("avoidance_control", "avoidance_alm_avm", "Timed avoidance\nALML/R + AVM"),
        ("turn_group_control", "turn_group_derived", "Turn group\nASKL/R + AWCL/R + AIBL/R"),
        ("gentle_posterior_touch", "riv_turn_derived", "RIV turn\nRIVL/R"),
    ]
    def chain(row):
        theta = np.asarray([float(row[f"segment_angle_{i:02d}_rad"]) for i in range(24)])
        dx = LENGTHS * np.cos(theta); dy = LENGTHS * np.sin(theta)
        x = np.r_[float(row["head_x_native"]), float(row["head_x_native"]) + np.cumsum(dx)]
        y = np.r_[float(row["head_y_native"]), float(row["head_y_native"]) + np.cumsum(dy)]
        return x, y
    traces = {}
    for pair in pairs:
        for cid in pair[:2]:
            if cid in traces: continue
            rs = grouped[cid]
            traces[cid] = {"rows": rs, "t": np.asarray([float(r["time_s"]) for r in rs]),
                           "xys": [chain(r) for r in rs]}
    all_x = np.concatenate([xy[0] for trace in traces.values() for xy in trace["xys"][::50]])
    all_y = np.concatenate([xy[1] for trace in traces.values() for xy in trace["xys"][::50]])
    pad = 4.0; xmin, xmax = all_x.min()-pad, all_x.max()+pad; ymin, ymax=all_y.min()-pad, all_y.max()+pad
    cx, cy = (xmin+xmax)/2, (ymin+ymax)/2; half=max(xmax-xmin,ymax-ymin)/2
    fig, axes = plt.subplots(len(pairs), 2, figsize=(14, 3.6*len(pairs)), dpi=90, squeeze=False)
    artists=[]
    for ri,(control,stim,title) in enumerate(pairs):
        for ci,cid in enumerate((control,stim)):
            ax=axes[ri,ci]; ax.set_xlim(cx-half,cx+half); ax.set_ylim(cy-half,cy+half); ax.set_aspect("equal"); ax.grid(alpha=.15)
            color="#227d85" if ci==0 else "#d47b36"
            body,=ax.plot([],[],lw=2.2,color=color); head,=ax.plot([],[],"o",ms=4,color="#f0b94e")
            comtrail,=ax.plot([],[],lw=.7,alpha=.55,color=color); stamp=ax.text(.02,.97,"",transform=ax.transAxes,va="top",fontsize=8)
            ax.set_title(f"{title}\n{'Control' if ci==0 else 'Stimulus'}",fontsize=10)
            artists.append((cid,body,head,comtrail,stamp))
    fig.suptitle("Official modWorm stimulus table • raw 10 ms Cook/PPC trajectory • 10 fps",y=.999,fontsize=16)
    fig.tight_layout(rect=(0,0,1,.995))
    maxt=max(trace["t"][-1] for trace in traces.values()); frame_times=np.arange(0,maxt+.001,.1)
    def update(fi):
        t=frame_times[fi]
        for cid,body,head,trail,stamp in artists:
            tr=traces[cid]; idx=min(round(t/.01),len(tr["t"])-1); x,y=tr["xys"][idx]
            body.set_data(x,y); head.set_data([x[0]],[y[0]])
            ts=tr["t"][:idx+1]; stride=max(1,round(.5/.01)); ids=np.arange(0,len(ts),stride)
            trail.set_data([float(tr["rows"][j]["COM_x_native"]) for j in ids],
                           [float(tr["rows"][j]["COM_y_native"]) for j in ids])
            stamp.set_text(f"t={tr['t'][idx]:.1f}s")
        return [a for group in artists for a in group[1:]]
    FuncAnimation(fig,update,frames=len(frame_times),interval=100,blit=False).save(OUT/"result.gif",writer=PillowWriter(fps=10),dpi=90)
    plt.close(fig)


def report_text(grouped, sums):
    lookup={(s["condition"],s["window_s"]):s for s in sums}
    def met(cid,win):
        s=lookup[(cid,win)]
        return f"v={s['mean_head_forward_velocity_BL_s']:+.4f} BL/s, 後退率={s['backward_fraction']:.3f}, 頭部前方軸角変化={s['heading_change_deg_wrapped']:+.1f}°"
    checks = [
        ("前進開始","PLML/R+AVBL/R, 700/1300 pA, 0–10 s","figure3_fwd_bwd","0-10","評価したが再現せず"),
        ("後退開始","ALML/R 2800 pA + AVAL/R 1000 pA + AVDL/R+AVEL/R 500 pA, 15–25 s","figure3_fwd_bwd","15-25","評価したが再現せず"),
        ("弱い後方接触","PLML/R official gentle-posterior preset","gentle_posterior_touch",None,"部分確認"),
        ("弱い前方接触","ALML/R+AVM official gentle-anterior preset","gentle_anterior_touch",None,"評価したが再現せず"),
        ("強い後方接触","PVDL/R+PDEL/R official harsh-posterior preset","harsh_posterior_touch",None,"評価したが再現せず"),
        ("強い前方接触","FLPL/R+ADEL/R+BDUL/R+SDQR official harsh-anterior preset","harsh_anterior_touch",None,"部分確認"),
        ("前進中の回避反応","ALML/R preset-derived waveform + AVM, 6–8 s","avoidance_alm_avm","6-8","公式条件を確定できず"),
        ("前進中の旋回","RIVL/R 2700 pA, 3 s at 8/14/20 s, derived phase","riv_turn_derived","20-23","公式条件を確定できず"),
        ("別の旋回刺激","forward PLM/AVB + bilateral ASK/AWC/AIB; derived timing/side","turn_group_derived","0-10","公式条件を確定できず"),
    ]
    # Determine current effective pulse targets from saved input columns.
    lines=["# 公式modWorm刺激表の確認", "", "## 条件と出典", "",
           "Kim et al. Fig. 3Eの0–10秒前進、10–15秒遷移、15–25秒後退の対象・電流を確認した。Fig. 5の4接触方向とFig. 6Aの6秒後2秒ALM+AVM、Fig. 6BのRIV 2.7 nA・3秒・6秒間隔も原著本文/図注と照合した。[原著 §3.3/3.6/3.7](https://arxiv.org/pdf/2504.18073) [公式シナリオ説明](https://shlizee.github.io/modWorm/)",
           "",
           "seed=8202027、dt=0.01 s、標準許容差 (neural rtol=5e-6/atol=1e-3; body rtol=2.5e-6/atol=1e-3)、Cook/PPC CPU (CVODE_BDF neural + Tsit5 body)。新規9条件と既存no-input/gentle-posterior raw 10 ms系列2本を使用。Julia `/work/a-uchida/.juliaup/bin/julialauncher`, version 1.13.1。判定は全条件共通でCOM差分をphi0+180°（頭部前方軸）へ投影した速度で再計算。phi0（頭から尾への向き）と頭部前方軸を別々に保存する。GIFの中心線は保存segment angleとbody segment lengthから描画。", "",
           "RIV刺激前の0–8秒では、PLML/R入力と24体節角は完全一致した。旧保存軸の最大34.846°差はphi0由来の共通軸へ再計算すると解消するが、保存COMの隣接10 ms変位は最大0.02384 native unit（平均差0.00763）異なる。再計算速度も最大差0.1101、絶対差平均0.02378 BL/s（対照平均+0.04832、RIV条件+0.04483 BL/s）残る。角度と入力の一致に対し位置/並進の系列が異なるため、RIV前運動の対照は同一でなく、刺激効果の確定は保留。保存済み座標からはこの位置系列差の由来を分離できず、同一ランナーでの対照/RIV対を追加すれば初めて再現性を判定できる。", "",
           "Fig. 6の正確な試行波形・初期状態は公開資料/ローカルpresetから確定しない部分が残る。ALM波形の移動、AVMへの複製、RIV位相8秒、posterior-touch始動、ASK/AWC/AIB左右対称・0–10秒窓は派生仮定であり、公式完全再現とは呼ばない。公式ページがPVCも挙げるが、PVC単独の独立した数値刺激例は確認できなかった。細胞名は現行ledgerからindexへ解決し、数値indexを直書きしていない。", "",
           "## 完了した刺激表", "",
           "| 項目 | 公式対象・報告 | 実条件・刺激窓の平均現在体軸速度 | 判定/理由 | 保存先 |",
           "|---|---|---|---|---|"]
    for item,official,cid,win,status in checks:
        if win is None:
            start, stop = WINDOWS[cid][0]
            win = f"{start:g}-{stop:g}"
        s=lookup[(cid,win)]
        target={"前進開始":"PLML/R+AVBL/R","後退開始":"ALML/R+AVAL/R+AVDL/R+AVEL/R","弱い後方接触":"PLML/R","弱い前方接触":"ALML/R+AVM","強い後方接触":"PVDL/R+PDEL/R","強い前方接触":"FLPL/R+ADEL/R+BDUL/R+SDQR","前進中の回避反応":"ALML/R+AVM","前進中の旋回":"RIVL/R","別の旋回刺激":"ASKL/R+AWCL/R+AIBL/R"}[item]
        actual=f"{met(cid,win)}; head/mid/tail curvature RMS={s['head_curvature_rms']:.4g}/{s['mid_curvature_rms']:.4g}/{s['tail_curvature_rms']:.4g}"
        reason={
          "前進開始":"期待した前進に対し刺激窓は負方向。Cook/PPCで再現せず。",
          "後退開始":"平均はほぼ0で後退率も約半分、明確な刺激窓の後退を再現せず。",
          "弱い後方接触":"無入力の同seed対照より前進寄りだが刺激中後退sampleもあり部分確認。",
          "弱い前方接触":"刺激中も前進寄りで公式の後退方向と不一致。",
          "強い後方接触":"刺激中の体軸速度は負方向で公式の前進方向と不一致。",
          "強い前方接触":"刺激中に後退優勢。方向は公式報告と一致するが完全条件再現ではない。",
          "前進中の回避反応":"刺激前5–6 sは"+met("avoidance_alm_avm","5-6")+"。刺激前進条件を満たさず、刺激条件は対照より後退が弱まった。公式の誘発反応を確認できない。",
          "前進中の旋回":"8 s pulse前7–8 sは"+met("riv_turn_derived","7-8")+"。20–23 sは"+actual+"。RIV条件は派生位相で、公式写像は未確定。",
          "別の旋回刺激":"対照は"+met("turn_group_control","0-10")+"、派生群刺激は"+actual+"。前進開始中の比較ではなく群の正確な時刻・左右も未確定。"
        }[item]
        input_sha,columns=current_hash(grouped[cid])
        lines.append(f"| {item} | {official} | {target}; {win}秒; {actual} | **{status}** — {reason} | `{cid}` 10 ms rows; target-input SHA256 `{input_sha[:16]}…` |")
    lines += ["", "## 刺激前・中・後の対照比較", "", "| 比較窓 | 対照速度 | 刺激速度 | 身体軸角差(対照/刺激) | 判定 |", "|---|---:|---:|---:|---|"]
    pairs=[("ALM/AVM 5–6 s 前進条件確認","avoidance_control","5-6","avoidance_alm_avm","5-6"),
           ("ALM/AVM 6–8 s","avoidance_control","6-8","avoidance_alm_avm","6-8"),
           ("ALM/AVM 8–12 s","avoidance_control","8-12","avoidance_alm_avm","8-12"),
           ("ASK/AWC/AIB 0–10 s","turn_group_control","0-10","turn_group_derived","0-10"),
           ("RIV pre 7–8 s","gentle_posterior_touch","7-8","riv_turn_derived","7-8"),
           ("RIV pulse 1: 8–11 s","gentle_posterior_touch","8-11","riv_turn_derived","8-11"),
           ("RIV pulse 1 post: 11–14 s","gentle_posterior_touch","11-14","riv_turn_derived","11-14"),
           ("RIV pulse 2: 14–17 s","gentle_posterior_touch","14-17","riv_turn_derived","14-17"),
           ("RIV pulse 3: 20–23 s","gentle_posterior_touch","20-23","riv_turn_derived","20-23")]
    for label,c,w,d,vw in pairs:
        a,b=lookup[(c,w)],lookup[(d,vw)]
        lines.append(f"| {label} | {a['mean_head_forward_velocity_BL_s']:+.5f} BL/s | {b['mean_head_forward_velocity_BL_s']:+.5f} BL/s | {a['heading_change_deg_wrapped']:+.2f}° / {b['heading_change_deg_wrapped']:+.2f}° | 曲率RMS・入力はdata.csv |")
    lines += ["", "## 10 ms時系列・入力設定", "",
              "`data.csv`は全11条件の全保存10 ms行と再計算window_summaryを保持する。旧列`body_axis_velocity_BL_s`/`current_body_axis_heading_deg`は互換用として残し、今回の判定には使わない。新列`head_to_tail_axis_heading_phi0_deg`、`head_forward_axis_heading_phi0_deg`、`COM_velocity_head_forward_BL_s`は全条件へ同じ式を適用。", "",
              "- Fig. 3: PLML/R 700 pA + AVBL/R 1300 pA [0,10); zero drive [10,15); ALML/R 2800, AVAL/R 1000, AVDL/R+AVEL/R 500 pA [15,25)。",
              f"- Fig. 5: official preset arraysを使用。CSVの全非ゼロ最終時刻はgentle posterior {WINDOWS['gentle_posterior_touch'][0][1]-0.01:.2f}s、gentle anterior {WINDOWS['gentle_anterior_touch'][0][1]-0.01:.2f}s、harsh posterior {WINDOWS['harsh_posterior_touch'][0][1]-0.01:.2f}s、harsh anterior {WINDOWS['harsh_anterior_touch'][0][1]-0.01:.2f}s。各評価窓には波形全体を含む（実効1e-9 pA以上の終端とは区別）。no-input対照もseed 8202027。",
              "- Fig. 6A derived: Fig. 3 PLM/AVB前進入力[0,6); gentle-anterior ALML波形の最初の2 sを6–8 sへ時間移動し、ALMR/AVMへ複製。元preset側の波形を保つ。",
              "- Fig. 6B derived: gentle-posterior touch start input。RIVL/Rそれぞれ2700 pA [8,11), [14,17), [20,23)。刺激前を含む区間別数値は上の統一再計算値を参照。",
              "- ASK/AWC/AIB derived: forward-start profileとbilateral groupを同時に[0,10); ASK 300, AWC 600, AIB 500 pA/cell。符号・laterality・期間の一部は原著表現からの仮定。", "",
              "全試行は同一seed・初期化経路。新規試行のfull NPZ/runner manifestは一時領域の後処理で破棄されたため、結果の再判定データはdata.csvの全10ms運動・入力列として保持した。新規試行は初期状態hashを保存できなかった点を制約に記録し、入力hashは対象入力列のCSV再計算値。", "",
              "## まとめ", "",
              "判定値は全条件を同じ座標/軸式で再集計した窓別表に示す。RIVは対照のCOM変位差が刺激前から残るため、その条件間差をRIVの因果的効果として解釈しない。前進開始中回避の対照条件・前方接触の全波形窓の評価は、それぞれ保存結果の範囲で記載し、公式完全再現とは扱わない。", "",
              "成果物は report.md / data.csv / result.gif の3ファイル。GIFパネルのタイトルに項目名と対象刺激を入れ、全比較で同一スケール・10 fpsを使用。"]
    return "\n".join(lines)+"\n"


def main():
    grouped=read_rows(); sums=summarize(grouped); save_csv(grouped,sums)
    render_gif(grouped)
    (OUT/"report.md").write_text(report_text(grouped,sums))
    print(f"completed {OUT}; csv_rows={sum(map(len,grouped.values()))}+{len(sums)}; gif={ (OUT/'result.gif').stat().st_size} bytes")


if __name__ == "__main__": main()
