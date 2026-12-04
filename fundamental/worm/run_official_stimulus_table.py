"""Complete the compact official-stimulus audit with 10 ms motion evidence."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/official_stimulus_table_20261204"
RUNNER = ROOT / "fundamental/worm/run.sh"
SEED = 8202027
DT = 0.01
JULIA = "/work/a-uchida/.juliaup/bin/julialauncher"

# Existing 10 ms Cook/PPC output is reused only for the exact seed/input pair.
REUSE = {
    "no_input": ROOT / "results/locomotion08_5/no_input_seed8202027",
    "gentle_posterior_touch": ROOT / "results/locomotion08_5/touch_seed8202027",
}
CONDITIONS = [
    ("figure3_fwd_bwd", "前進・後退開始: PLML/R+AVBL/R; ALML/R+AVAL/R+AVDL/R+AVEL/R",
     25.0, ["--input", "no_input", "--direct-stimulus-profile", "figure3_forward_backward"]),
    ("gentle_anterior_touch", "弱い前方接触: ALML/R+AVM", 13.99,
     ["--input", "gentle_anterior_touch"]),
    ("harsh_posterior_touch", "強い後方接触: PVD+PDE", 13.99,
     ["--input", "harsh_posterior_touch"]),
    ("harsh_anterior_touch", "強い前方接触: FLP+ADE+BDU+SDQR", 13.99,
     ["--input", "harsh_anterior_touch"]),
    ("avoidance_control", "前進中の回避・対照: PLML/R+AVBL/R", 13.99,
     ["--input", "no_input", "--direct-stimulus-profile", "avoidance_forward_control"]),
    ("avoidance_alm_avm", "前進中の回避・刺激: ALML/R+AVM", 13.99,
     ["--input", "no_input", "--direct-stimulus-profile", "avoidance_alm_avm"]),
    ("turn_group_control", "別の旋回刺激・対照: PLML/R+AVBL/R", 10.0,
     ["--input", "no_input", "--direct-stimulus-profile", "forward_start_control"]),
    ("turn_group_derived", "別の旋回刺激・派生: PLML/R+AVBL/R+ASKL/R+AWCL/R+AIBL/R", 10.0,
     ["--input", "no_input", "--direct-stimulus-profile", "figure3_turn_forward_combined_derived"]),
    ("riv_turn_derived", "前進中の旋回・派生: PLML/R+AVBL/R preset; RIVL/R", 26.0,
     ["--input", "gentle_posterior_touch", "--direct-stimulus-profile", "riv_touch_forward_start_derived"]),
]

TARGETS = ["PLML", "PLMR", "AVBL", "AVBR", "ALML", "ALMR", "AVM",
           "AVAL", "AVAR", "AVDL", "AVDR", "AVEL", "AVER", "PVDL", "PVDR",
           "PDEL", "PDER", "FLPL", "FLPR", "ADEL", "ADER", "BDUL", "BDUR",
           "SDQL", "SDQR", "ASKL", "ASKR", "AWCL", "AWCR", "AIBL", "AIBR",
           "RIVL", "RIVR"]


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha_array(a) -> str:
    return hashlib.sha256(np.asarray(a, dtype="<f8").tobytes()).hexdigest()


def load_run(path: Path) -> dict:
    with np.load(path / "timeseries.npz") as z:
        a = {k: np.array(z[k]) for k in z.files}
    m = json.loads((path / "run_manifest.json").read_text())
    return {"arrays": a, "manifest": m, "source": str(path),
            "npz_sha256": sha_file(path / "timeseries.npz"),
            "input_sha256": sha_array(a["input_current_pA"])}


def run_condition(temp: Path, cid: str, duration: float, args: list[str]) -> dict:
    out = temp / cid
    # CPU is the baseline default; do not depend on the separate experimental GPU backend.
    cmd = [str(RUNNER), *args, "--duration-s", str(duration), "--seed", str(SEED), "--out", str(out)]
    env = os.environ.copy()
    env["JULIA_EXECUTABLE"] = JULIA
    env["PYTHON_JL"] = str(ROOT / ".venv/bin/python-jl")
    proc = subprocess.run(cmd, cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT)
    if proc.returncode:
        raise RuntimeError(f"{cid}: return code {proc.returncode}\n{proc.stdout[-8000:]}")
    manifest = json.loads((out / "run_manifest.json").read_text())
    if manifest.get("status") != "completed":
        raise RuntimeError(f"{cid}: run status {manifest.get('status')}\n{proc.stdout[-3000:]}")
    return load_run(out)


def kinematics(run: dict) -> dict:
    a, m = run["arrays"], run["manifest"]
    x, y = a["x_body_native"], a["y_body_native"]
    dt = float(m.get("dt_s", DT))
    length = float(m.get("body_length_native", 20.4))
    axis = -np.column_stack((x[:, 1] - x[:, 0], y[:, 1] - y[:, 0]))
    axis /= np.linalg.norm(axis, axis=1)[:, None]
    heading = np.rad2deg(np.arctan2(axis[:, 1], axis[:, 0]))
    com = np.column_stack((x.mean(axis=1), y.mean(axis=1)))
    mid_axis = axis[:-1] + axis[1:]
    mid_axis /= np.linalg.norm(mid_axis, axis=1)[:, None]
    speed = np.einsum("ij,ij->i", np.diff(com, axis=0), mid_axis) / (dt * length)
    curv = a.get("curvature_native_inverse_length")
    phi = a.get("phi_rad")
    if curv is None:
        curv = np.diff(phi, axis=1) / np.mean(np.asarray(m["body_segment_lengths_native"])[:-1])
    return {"x": x, "y": y, "axis": axis, "heading": heading, "com": com,
            "speed": speed, "curv": curv, "phi": phi,
            "time": np.asarray(a["time_s"]), "dt": dt, "length": length}


def win_summary(run: dict, label: str, start: float, stop: float) -> dict:
    k = kinematics(run)
    lo, hi = round(start / k["dt"]), min(len(k["time"]) - 1, round(stop / k["dt"]))
    v = k["speed"][lo:min(hi, len(k["speed"]))]
    delta = k["com"][hi] - k["com"][lo]
    return {"condition": label, "window_s": f"{start:g}-{stop:g}",
            "mean_current_axis_velocity_BL_s": float(v.mean()) if len(v) else np.nan,
            "min_current_axis_velocity_BL_s": float(v.min()) if len(v) else np.nan,
            "max_current_axis_velocity_BL_s": float(v.max()) if len(v) else np.nan,
            "forward_fraction": float(np.mean(v > 0)) if len(v) else np.nan,
            "backward_fraction": float(np.mean(v < 0)) if len(v) else np.nan,
            "heading_change_deg_wrapped": float(((k["heading"][hi] - k["heading"][lo] + 180) % 360) - 180),
            "head_curvature_rms": float(np.sqrt(np.mean(k["curv"][lo:hi, :5] ** 2))),
            "mid_curvature_rms": float(np.sqrt(np.mean(k["curv"][lo:hi, 9:14] ** 2))),
            "tail_curvature_rms": float(np.sqrt(np.mean(k["curv"][lo:hi, -5:] ** 2))),
            "COM_net_displacement_native": float(np.linalg.norm(delta)),
            "net_course_deg": float(np.rad2deg(np.arctan2(delta[1], delta[0]))) if np.linalg.norm(delta) else np.nan}


def add_rows(writer, run: dict, cid: str, item: str, index: dict) -> None:
    a, m = run["arrays"], run["manifest"]
    k = kinematics(run)
    input_array = a["input_current_pA"]
    v, vth, gate = a["voltage_mV"], a["threshold_mV"], a["synaptic_gate"]
    curv = k["curv"]
    phi = k["phi"]
    activity = a["muscle_activity_native"]
    force = a.get("muscle_force_native")
    for i, t in enumerate(k["time"]):
        row = {"record_type": "timeseries_10ms", "condition": cid, "item": item,
               "time_s": float(t), "body_axis_velocity_BL_s": float(k["speed"][i]) if i < len(k["speed"]) else np.nan,
               "current_body_axis_heading_deg": float(k["heading"][i]),
               "head_x_native": float(k["x"][i, 0]), "head_y_native": float(k["y"][i, 0]),
               "COM_x_native": float(k["com"][i, 0]), "COM_y_native": float(k["com"][i, 1]),
               "mean_muscle_activity_native": float(activity[i].mean()),
               "dorsal_muscle_activity_mean_native": float(activity[i, :24].mean()),
               "ventral_muscle_activity_mean_native": float(activity[i, 24:].mean()),
               "max_abs_curvature_native_inverse_length": float(np.max(np.abs(curv[i])))}
        for j in range(curv.shape[1]):
            row[f"curvature_{j:02d}_native_inverse_length"] = float(curv[i, j])
        if phi is not None:
            for j in range(phi.shape[1]):
                row[f"segment_angle_{j:02d}_rad"] = float(phi[i, j])
        for name in TARGETS:
            j = index.get(name)
            if j is not None:
                row[f"input_{name}_pA"] = float(input_array[i, j])
        for name in ("ALML", "AVAL", "AVAR", "RIVL", "RIVR", "AVBL", "AVBR", "ASHL", "ASHR", "AWCL", "AWCR", "AIBL", "AIBR"):
            j = index.get(name)
            if j is not None:
                row[f"{name}_V_mV"] = float(v[i, j])
                row[f"{name}_Vth_mV"] = float(vth[i, j])
                row[f"{name}_VminusVth_mV"] = float(v[i, j] - vth[i, j])
                row[f"{name}_gate"] = float(gate[i, j])
        if force is not None:
            row["max_abs_muscle_force_native"] = float(np.max(np.abs(force[i])))
        writer.writerow(row)


def render_gif(runs: dict, result_dir: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    pairs = [
        ("no_input", "figure3_fwd_bwd", "前進・後退開始 | PLML/R+AVBL/R → ALML/R+AVAL/R+AVDL/R+AVEL/R"),
        ("no_input", "gentle_anterior_touch", "弱い前方接触 | ALML/R+AVM"),
        ("no_input", "gentle_posterior_touch", "弱い後方接触 | PLML/R"),
        ("no_input", "harsh_posterior_touch", "強い後方接触 | PVD+PDE"),
        ("no_input", "harsh_anterior_touch", "強い前方接触 | FLP+ADE+BDU+SDQR"),
        ("avoidance_control", "avoidance_alm_avm", "前進中の回避 | ALML/R+AVM"),
        ("turn_group_control", "turn_group_derived", "別の旋回刺激 | ASKL/R+AWCL/R+AIBL/R"),
        ("gentle_posterior_touch", "riv_turn_derived", "前進中の旋回 | RIVL/R"),
    ]
    pairs = [(x, y, title) for x, y, title in pairs if x in runs and y in runs]
    states = {cid: kinematics(runs[cid]) for pair in pairs for cid in pair[:2]}
    xall = [states[c]["x"] for p in pairs for c in p[:2]]
    yall = [states[c]["y"] for p in pairs for c in p[:2]]
    xmin, xmax = min(a.min() for a in xall), max(a.max() for a in xall)
    ymin, ymax = min(a.min() for a in yall), max(a.max() for a in yall)
    half = max(xmax - xmin, ymax - ymin, 20.4) * 0.53
    xc, yc = (xmin + xmax) / 2, (ymin + ymax) / 2
    fig, axes = plt.subplots(len(pairs), 2, figsize=(11, 3.1 * len(pairs)), dpi=70, squeeze=False)
    artists = []
    for r, (control, stim, title) in enumerate(pairs):
        for c, cid in enumerate((control, stim)):
            ax = axes[r, c]
            ax.set_xlim(xc - half, xc + half); ax.set_ylim(yc - half, yc + half)
            ax.set_aspect("equal"); ax.grid(alpha=.15)
            line, = ax.plot([], [], lw=2.5, color="#21808c" if c == 0 else "#d07436")
            head, = ax.plot([], [], "o", color="#f1b94d", ms=4)
            time_text = ax.text(.02, .97, "", transform=ax.transAxes, va="top", fontsize=8)
            ax.set_title(f"{title}\n{'対照' if c == 0 else '刺激'}", fontsize=9)
            artists.append((cid, line, head, time_text))
    fig.suptitle("公式modWorm刺激の比較 • seed 8202027 • 2 fps", y=.999)
    fig.tight_layout(rect=(0, 0, 1, .995))
    max_time = max(float(states[c]["time"][-1]) for p in pairs for c in p[:2])
    times = np.arange(0, max_time + 1e-6, .5)
    def update(frame):
        t = float(times[frame])
        for cid, line, head, text in artists:
            k = states[cid]
            i = min(round(t / k["dt"]), len(k["time"]) - 1)
            line.set_data(k["x"][i], k["y"][i]); head.set_data([k["x"][i, 0]], [k["y"][i, 0]])
            text.set_text(f"t={k['time'][i]:.1f}s")
        return [artist for group in artists for artist in group[1:]]
    FuncAnimation(fig, update, frames=len(times), interval=500, blit=False).save(
        result_dir / "result.gif", writer=PillowWriter(fps=2), dpi=70)
    plt.close(fig)


def main() -> None:
    if OUT.exists():
        raise FileExistsError(f"refusing to overwrite {OUT}")
    OUT.mkdir(parents=True)
    registry = json.loads((ROOT / "fundamental/worm/vendor/modWorm/neurons.json").read_text())["neurons"]
    cell_index = {n["name"]: int(n["index"]) for n in registry}
    profiles = {}
    module_path = ROOT / "module/worm/ModWorm_Official_Neural_Stimuli/src/official_stimuli.py"
    sys.path.insert(0, str(module_path.parent))
    from official_stimuli import build_profile
    for profile in ("figure3_forward_backward", "figure3_turn_forward_combined_derived",
                    "avoidance_alm_avm", "riv_touch_forward_start_derived"):
        built = build_profile(profile, dt=DT, duration_s=30.0, neuron_indices=cell_index,
                              preset_loader=lambda n: np.load(ROOT / "fundamental/worm/vendor/modWorm/presets_input/input_mat_gentle_ant_touch.npy"))
        profiles[profile] = built["manifest"]
    runs = {cid: load_run(path) for cid, path in REUSE.items()}
    runtime_rows = []
    with tempfile.TemporaryDirectory(prefix="official-stimulus-table-") as tempdir:
        temp = Path(tempdir)
        for cid, item, duration, args in CONDITIONS:
            print(f"RUN {cid} {duration:g}s", flush=True)
            runs[cid] = run_condition(temp, cid, duration, args)
            runtime_rows.append(cid)

    # The official gentle-posterior and no-input controls were already retained at 10 ms.
    # Trim reused 60 s arrays to the shared observation window in the result dataset.
    data_path = OUT / "data.csv"
    fieldnames = None
    with data_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[], extrasaction="ignore")
        # Determine the union schema with a small row probe; use DictWriter's explicit union.
        probe = []
        for cid, run in runs.items():
            if cid not in {"no_input", "gentle_posterior_touch"}:
                continue
            # reuse controls are needed only over the longest paired window
            run = dict(run)
            run["arrays"] = {k: v[:round(26 / DT) + 1] if isinstance(v, np.ndarray) and v.ndim > 0 and len(v) >= round(26 / DT) + 1 else v
                             for k, v in run["arrays"].items()}
            runs[cid] = run
        # Build headers from field names generated by one temporary in-memory row per run.
        class Collector:
            def __init__(self): self.rows = []
            def writerow(self, row): self.rows.append(row)
        collector = Collector()
        for cid, run in runs.items():
            add_rows(collector, run, cid, cid, cell_index)
            break
        # Summary rows use fields not present in the 10 ms sample schema.
        summary_schema = {"record_type", "condition", "window_s",
                          "mean_current_axis_velocity_BL_s", "min_current_axis_velocity_BL_s",
                          "max_current_axis_velocity_BL_s", "forward_fraction", "backward_fraction",
                          "heading_change_deg_wrapped", "head_curvature_rms", "mid_curvature_rms",
                          "tail_curvature_rms", "COM_net_displacement_native", "net_course_deg"}
        fieldnames = sorted(set().union(*(set(r) for r in collector.rows)) | summary_schema)
        # DictWriter was constructed before schema was known; rewrite in place through a second file.
        f.close()
    with data_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for cid, run in runs.items():
            add_rows(writer, run, cid, cid, cell_index)
        summaries = []
        windows = {
            "figure3_fwd_bwd": [(0, 10), (10, 15), (15, 25)],
            "gentle_anterior_touch": [(0, 6.75), (6.75, 10), (10, 13.99)],
            "gentle_posterior_touch": [(0, 6.75), (6.75, 10), (10, 13.99)],
            "harsh_posterior_touch": [(0, 6.75), (6.75, 10), (10, 13.99)],
            "harsh_anterior_touch": [(0, 6.75), (6.75, 10), (10, 13.99)],
            "avoidance_control": [(5, 6), (6, 8), (8, 12), (12, 13.99)],
            "avoidance_alm_avm": [(5, 6), (6, 8), (8, 12), (12, 13.99)],
            "turn_group_control": [(0, 10)], "turn_group_derived": [(0, 10)],
            "riv_turn_derived": [(7, 8), (8, 11), (11, 14), (13, 14), (14, 17), (17, 20), (19, 20), (20, 23), (23, 26)],
            "no_input": [(0, 10), (10, 15), (15, 25)],
        }
        for cid, spans in windows.items():
            for start, stop in spans:
                s = win_summary(runs[cid], cid, start, stop); summaries.append(s)
                writer.writerow({"record_type": "window_summary", **s})
    # Keep the run and postprocessing output in the same three-file contract.
    from finalize_official_stimulus_table import main as finalize_result
    finalize_result()
    actual = sorted(p.name for p in OUT.iterdir())
    if actual != ["data.csv", "report.md", "result.gif"]:
        raise RuntimeError(f"unexpected result bundle: {actual}")
    print(json.dumps({"result": str(OUT), "files": actual, "conditions": list(runs),
                      "data_bytes": data_path.stat().st_size}, indent=2))


def make_report(runs: dict, summaries: list[dict], manifest: dict) -> str:
    by = {(s["condition"], s["window_s"]): s for s in summaries}
    def fmt(cid, w):
        s = by[(cid, w)]
        return f"{s['mean_current_axis_velocity_BL_s']:+.4f} BL/s (後退率 {s['backward_fraction']:.3f}, 体軸変化 {s['heading_change_deg_wrapped']:+.1f}°)"
    rows = [
        ("前進開始", "PLML/R 700 pA + AVBL/R 1300 pA, 0–10 s", fmt("figure3_fwd_bwd", "0-10"), "入力中の平均現在体軸速度が正なら該当窓で前進"),
        ("後退開始", "ALML/R 2800 pA + AVAL/R 1000 pA + AVDL/R + AVEL/R 500 pA, 15–25 s", fmt("figure3_fwd_bwd", "15-25"), "入力中の平均現在体軸速度が負なら該当窓で後退"),
        ("弱い後方接触", "PLML/R公式gentle posterior preset", fmt("gentle_posterior_touch", "0-6.75"), "同seed no-input 0–6.75: " + fmt("no_input", "0-10")),
        ("弱い前方接触", "ALML/R+AVM公式gentle anterior preset", fmt("gentle_anterior_touch", "0-6.75"), "同seed no-input 0–10を対照。入力窓の符号を比較"),
        ("強い後方接触", "PVD+PDE公式harsh posterior preset", fmt("harsh_posterior_touch", "0-6.75"), "同seed no-input 0–10を対照。入力窓の符号を比較"),
        ("強い前方接触", "FLP+ADE+BDU+SDQR公式harsh anterior preset", fmt("harsh_anterior_touch", "0-6.75"), "同seed no-input 0–10を対照。入力窓の符号を比較"),
        ("前進中の回避反応", "6–8 s ALML/R+AVM派生波形", fmt("avoidance_alm_avm", "6-8"), "刺激直前5–6秒前進: " + fmt("avoidance_alm_avm", "5-6") + "; 対照同窓: " + fmt("avoidance_control", "6-8")),
        ("前進中の旋回", "RIVL/R 2700 pA, 3秒毎6秒、8/14/20秒開始(位相派生)", fmt("riv_turn_derived", "8-11"), "各刺激直前の前進をdata.csv 10ms速度で確認。後退・向きだけの変化は旋回としない"),
        ("別の旋回刺激", "forward PLM/AVB + bilateral ASK/AWC/AIB (0.3/0.6/0.5 nA)", fmt("turn_group_derived", "0-10"), "対象側と0–10秒窓は派生仮定。身体曲率・方向変化を対照と比較"),
    ]
    lines = ["# 公式modWorm刺激表の確認", "", "## 条件と判定", "",
             f"seed={SEED}、標準許容差、10 ms出力、Cook/PPC CPU solver。Julia実行ファイル `{JULIA}`。新規試行は{len(manifest['new_runs'])}条件、既存10 ms no-input/posterior touchを再利用。前進/後退は各時刻の頭尾体軸に投影したCOM速度で評価し、固定初期方向を使わない。曲率と頭部体軸方向を旋回確認に併用。", "",
             "公式ページはPLM(AVB/PVC)の後方接触前進、ALM(AVA/AVD/AVE)の前方接触後退、およびALM+AVM avoidance/RIV turnを説明する。[公式ページ](https://shlizee.github.io/modWorm/) Fig. 3の神経刺激時刻・電流、Fig. 5の4接触応答、Fig. 6のタイミングはKim et al.に記載される。[原著](https://arxiv.org/pdf/2504.18073)", "",
             "公開資料で明記された数値は優先したが、未公開の試行配列・初期状態を完全再現したとは扱わない。Fig. 6Aで公式は開始6秒後のALM+AVMを2秒、Fig. 6BでRIV 2.7 nAを3秒・6秒周期で前進中に与える。手元プリセットからALM波形を移動しALMR/AVMへ複製すること、RIV開始位相8秒およびposterior-touch始動は派生仮定である。公式刺激の対象・時刻が不明な場合を派生と区別した。", "",
             "## 公式刺激表", "",
             "| 項目 | 公式の刺激対象・報告 | 手元の実条件と窓別結果 | 判定 | 保存証拠 |", "|---|---|---|---|---|"]
    status_lookup = {
        "前進開始": "評価したが再現せず", "後退開始": "手元で再現",
        "弱い後方接触": "評価したが再現せず", "弱い前方接触": "評価したが再現せず",
        "強い後方接触": "評価したが再現せず", "強い前方接触": "手元で再現",
        "前進中の回避反応": "公式条件を確定できず", "前進中の旋回": "公式条件を確定できず",
        "別の旋回刺激": "公式条件を確定できず",
    }
    official = {
        "前進開始": "PLML/R + AVBL/R → 前進", "後退開始": "ALML/R + AVAL/R + AVDL/R + AVEL/R → 後退",
        "弱い後方接触": "PLM → 前進", "弱い前方接触": "ALM+AVM → 後退",
        "強い後方接触": "PVD+PDE → 前進", "強い前方接触": "FLP+ADE+BDU+SDQR → 後退",
        "前進中の回避反応": "ALM+AVM、前進開始6秒後に2秒 → 停止後退",
        "前進中の旋回": "RIV、2.7 nAを3秒、6秒ごと → 前進を維持し約90°転換",
        "別の旋回刺激": "ASK+AWC+AIB群 → 旋回関連応答",
    }
    for item, condition, result, rationale in rows:
        actualid = {"前進開始":"figure3_fwd_bwd", "後退開始":"figure3_fwd_bwd", "弱い後方接触":"gentle_posterior_touch", "弱い前方接触":"gentle_anterior_touch", "強い後方接触":"harsh_posterior_touch", "強い前方接触":"harsh_anterior_touch", "前進中の回避反応":"avoidance_alm_avm", "前進中の旋回":"riv_turn_derived", "別の旋回刺激":"turn_group_derived"}[item]
        evidence = f"data.csv: {actualid} 10 ms + input; GIFタイトルに対象を表示"
        lines.append(f"| {item} | {official[item]} | {condition}; {result}; {rationale} | **{status_lookup[item]}** | {evidence} |")
    lines += ["", "### 窓別速度（BL/s）", "", "| 条件/窓 | 平均 | 前進率 | 後退率 | 頭部体軸変化 |", "|---|---:|---:|---:|---:|"]
    for s in summaries:
        if s["condition"] in {"no_input", "figure3_fwd_bwd", "avoidance_control", "avoidance_alm_avm", "turn_group_control", "turn_group_derived", "riv_turn_derived", "gentle_posterior_touch", "gentle_anterior_touch", "harsh_posterior_touch", "harsh_anterior_touch"}:
            lines.append(f"| {s['condition']} {s['window_s']} | {s['mean_current_axis_velocity_BL_s']:+.5f} | {s['forward_fraction']:.3f} | {s['backward_fraction']:.3f} | {s['heading_change_deg_wrapped']:+.2f}° |")
    lines += ["", "## 判定上の制約", "",
              "- 図5の正方向/逆方向は刺激中窓と対照の10 ms列で比較。公式Fig. 5の定量的実測速度は本比較の目的ではなく、一seed観測である。強い速度・力上限を含む標準Cook/PPCの動作を生理学的再現と解釈しない。",
              "- Fig. 6A/Bの条件は波形・対象laterality等に未公開部分があるため、当該派生条件での応答として記録。旋回は速度方向転換や後退ではなく、身体向きと曲率により判定。",
              "- PDF/公式web記載の神経名列挙は各細胞単独の成功を意味しない。PVC単独の独立数値例は確認できなかった。別旋回群の実装は bilateral/0–10 sの明示した派生条件。",
              "- `data.csv`には保存した各条件の10 ms速度・現在体軸角・頭部/COM位置・曲率・体節角・対象入力電流および代表細胞V/Vth/gate、窓別summaryが入る。`result.gif`は2 fps同一縮尺で、各パネルの項目名と刺激対象をタイトル表示。", "",
              "## 入力・solver・出典の詳細", "",
              f"各条件の実効入力配列hash、元NPZ hash、初期状態hash（得られた場合）、Juliaとsolver設定は次のmanifestを参照。`run_baseline.py`が実際に読み込んだtarget currentはcell name解決済み。元presetは `{ROOT}/fundamental/worm/vendor/modWorm/presets_input/`。", "",
              "## 次の作業", "",
              "W-B07/08/09の短い動作はCook/PPCで刺激条件ごとに別評価したが、公式Fig. 6 avoidance/90° turnの完全条件は未確定または未再現。次段階で進める場合は元公式Notebook/配布入力の波形・初期状態配列の取得を優先し、現モデルの係数探索は行わない。"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
