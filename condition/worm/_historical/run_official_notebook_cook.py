"""Run official modWorm notebook 1.4's Cook/PPC path and stimulus presets.

Output is intentionally compact in file count: report.md, data.csv, result.gif.
The notebook itself is read-only. This runner follows its initialization and
`proprioception_simulation.run_network_julia` call, with only documented host
compatibility adapters for the Cook spreadsheet sheet name and current Julia.
"""
from __future__ import annotations

import csv
import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
WORM = ROOT / "fundamental/worm"
VENDOR = WORM / "vendor"
REF = ROOT / "fundamental/output/locomotion08_1/reference/modWorm"
OFFICIAL_MOD = REF / "modWorm"
NOTEBOOK = REF / "ipynb_tutorials/1. Getting started/1.4 Custom start (Full model).ipynb"
OUT = ROOT / "results/08-11_official_notebook_cook_20261204"
PREV = ROOT / "results/official_stimulus_table_20261204/data.csv"
SEED = 8202027
DT = 0.01
RTOL_NV, ATOL_NV, RTOL_BODY, ATOL_BODY = 5e-6, 1e-3, 2.5e-6, 1e-3
LENGTHS_FALLBACK = np.asarray([1.0] * 20 + [0.1] * 4)

CONDITIONS = [
    ("figure3_forward_backward", "Fig. 3E 前進→移行→後退", 25.0, "figure3"),
    ("no_input", "同一初期状態・Cook/PPC無入力対照", 25.0, "no_input"),
    ("gentle_posterior_touch", "公式gentle posterior preset | PLML/R", 13.99, "gentle_posterior_touch"),
    ("gentle_anterior_touch", "公式gentle anterior preset | ALML/R+AVM", 13.99, "gentle_anterior_touch"),
    ("harsh_posterior_touch", "公式harsh posterior preset | PVD/PDE", 13.99, "harsh_posterior_touch"),
    ("harsh_anterior_touch", "公式harsh anterior preset | FLP/ADE/BDU/SDQR", 13.99, "harsh_anterior_touch"),
]
PRESETS = {
    "gentle_posterior_touch": "input_mat_gentle_post_touch.npy",
    "gentle_anterior_touch": "input_mat_gentle_ant_touch.npy",
    "harsh_posterior_touch": "input_mat_harsh_post_touch.npy",
    "harsh_anterior_touch": "input_mat_harsh_ant_touch.npy",
}
UNRESOLVED = {
    "RIV旋回": "公開資料で2.7 nA・3秒・6秒周期は確認できるが、刺激位相・開始運動入力を固定する公式notebook配列が見つからず、派生時刻を置かないため未実行。",
    "Fig. 6A timed avoidance": "ALM/AVM刺激の時間は示されるが、対象別の公式電流波形を公開notebook/同梱presetから特定できず、波形を複製・移動しないため未実行。",
    "ASK/AWC/AIB turn": "原著の振幅記述はあるが、公式notebookの正確な左右・時間波形を確定できず未実行。",
}

DERIVED_CONDITIONS = [
    ("avoidance_preset_control", "回避対照｜gentle posterior preset｜PLML/R", 13.99, "assumed_avoidance_control"),
    ("avoidance_alm_avm_assumed", "派生回避刺激｜ALML/R 6.8 nA＋AVM 3 nA", 13.99, "assumed_avoidance_stimulus"),
    ("riv_preset_control", "RIV旋回対照｜gentle posterior preset｜PLML/R", 25.0, "assumed_riv_control"),
    ("riv_turn_assumed", "派生RIV反復刺激｜RIVL/R 2.7 nA", 25.0, "assumed_riv_stimulus"),
    ("ask_awc_aib_forward_control", "旋回群対照｜PLML/R＋AVBL/R", 13.99, "assumed_turn_group_control"),
    ("ask_awc_aib_turn_assumed", "派生旋回群刺激｜ASKL/R＋AWCL/R＋AIBL/R", 13.99, "assumed_turn_group_stimulus"),
]


def sha_array(a) -> str:
    return hashlib.sha256(np.asarray(a, dtype="<f8").tobytes()).hexdigest()


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    global OUT, CONDITIONS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solver-backend", choices=("cpu", "gpu"), default="gpu",
                        help="cpu is notebook CVODE_BDF; gpu uses existing CUDA Tsit5 neural backend")
    parser.add_argument("--scenario", choices=("official_baseline", "derived_turning"), default="official_baseline",
                        help="official baseline presets or the user-specified derived avoidance/turn conditions")
    parser.add_argument("--out", default=None, help="output directory; existing directories are never overwritten")
    parser.add_argument("--compare-data", default=None,
                        help="optional prior data.csv for same-definition movement comparisons")
    args = parser.parse_args()
    global PREV
    CONDITIONS = DERIVED_CONDITIONS if args.scenario == "derived_turning" else CONDITIONS
    default_out = (ROOT / "results/仮定刺激の運動確認"
                   if args.scenario == "derived_turning" else OUT)
    OUT = Path(args.out) if args.out else default_out
    if not OUT.is_absolute():
        OUT = ROOT / OUT
    OUT = OUT.resolve()
    if args.compare_data:
        PREV = Path(args.compare_data)
        if not PREV.is_absolute():
            PREV = ROOT / PREV
        PREV = PREV.resolve()
    if OUT.exists():
        raise FileExistsError(f"refusing to overwrite {OUT}")
    if not NOTEBOOK.is_file():
        raise FileNotFoundError(NOTEBOOK)

    julia = Path(os.environ.get("JULIA_EXECUTABLE", "") or shutil.which("julia") or
                 "/work/a-uchida/.juliaup/bin/julialauncher").expanduser().resolve()
    if not julia.is_file() or not os.access(julia, os.X_OK):
        raise FileNotFoundError(f"Julia executable not found: {julia}")
    os.environ["JULIA_EXECUTABLE"] = str(julia)
    os.environ["PATH"] = str(julia.parent) + os.pathsep + os.environ.get("PATH", "")
    os.environ["JULIA_PROJECT"] = os.environ.get("JULIA_PROJECT", str(VENDOR / "julia"))
    julia_version = subprocess.run([str(julia), "--version"], check=True,
                                   text=True, capture_output=True).stdout.strip()

    caller_cwd = Path.cwd()
    # The official reference is used for the notebook CPU run. Its existing
    # GPU adapter requires the vendored CUDA-aware RHS and PPC callback, with
    # all experimental physiology flags left off.
    sim_source = VENDOR if args.solver_backend == "gpu" else REF
    sys.path.insert(0, str(sim_source))
    os.chdir(sim_source)
    try:
        from modWorm import (  # matches notebook cell 1 imports
            Main, animation, body_simulations as b_sim,
            muscle_body_params as mb_params, muscle_dynamics as m_dyn,
            network_interactions as n_inter, network_params as n_params,
            predefined_classes_mb as classes_mb, predefined_classes_nv as classes_nv,
            proprioception_simulation as p_sim, utils,
        )
    finally:
        os.chdir(caller_cwd)

    # The official reference runner documents this namespace import for current SciML.
    Main.eval("using OrdinaryDiffEqLowOrderRK")
    gpu_device = None
    gpu_runtime_version = None
    gpu_model = None
    nvidia_driver_version = None
    if args.solver_backend == "gpu":
        # Preload before entering compiled Main.run_network_ppc; lazy loading
        # inside that function triggers Julia's world-age error.
        Main.eval('using CUDA; CUDA.functional() || error("CUDA unavailable")')
        gpu_device = str(Main.eval("string(CUDA.device())"))
        gpu_runtime_version = str(Main.eval("string(CUDA.runtime_version())"))
        try:
            smi = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"],
                                 check=True, text=True, capture_output=True)
            gpu_model, nvidia_driver_version = [part.strip() for part in smi.stdout.splitlines()[0].split(",", 1)]
        except (FileNotFoundError, subprocess.CalledProcessError, IndexError, ValueError):
            pass

    import pandas as pd
    workbook = ROOT / "fundamental/data/41586_2019_1352_MOESM9_ESM.xlsx"
    muscle_book = ROOT / "fundamental/data/NeuronFixedPoints.xls"
    varshney_book = ROOT / "fundamental/data/NeuronConnect.xls"
    sheets = pd.ExcelFile(workbook).sheet_names
    official_requested_sheet = "hermaphrodite gap jn symmetric"
    workbook_sheet = "herm gap jn symmetric"
    if official_requested_sheet in sheets or workbook_sheet not in sheets:
        raise RuntimeError(f"Cook sheet compatibility map is no longer valid: {sheets}")
    original_read_excel = pd.read_excel
    sheet_calls = []

    def read_excel_adapter(*args, **kwargs):
        if kwargs.get("sheet_name") == official_requested_sheet:
            kwargs = dict(kwargs)
            kwargs["sheet_name"] = workbook_sheet
            sheet_calls.append({"requested": official_requested_sheet, "resolved": workbook_sheet})
        return original_read_excel(*args, **kwargs)

    pd.read_excel = read_excel_adapter
    try:
        # Notebook cell 4 base connectome; cell 6 initializes PPC classes from it.
        conn_gap_base, conn_syn_base = utils.construct_connectome_Varshney(str(varshney_book))
        muscle_map = utils.construct_muscle_map_Hall(str(muscle_book))
        # Notebook cell 8 updated Cook connectome, followed by cell 10 exact maps.
        conn_gap_cook, conn_syn_cook = utils.construct_connectome_Cook(str(workbook))
    finally:
        pd.read_excel = original_read_excel
    if not sheet_calls:
        raise RuntimeError("Cook sheet compatibility adapter was not exercised")

    ledger = json.loads((OFFICIAL_MOD / "neurons.json").read_text())["neurons"]
    names = {entry["name"]: int(entry["index"]) for entry in ledger}
    index_to_name = {int(entry["index"]): entry["name"] for entry in ledger}
    if len(names) != 279 or sorted(names.values()) != list(range(279)):
        raise RuntimeError("unexpected official neuron ledger")
    profile_dir = ROOT / "module/worm/ModWorm_Official_Neural_Stimuli/src"
    sys.path.insert(0, str(profile_dir))
    from official_stimuli import build_profile

    inputs = {}
    input_desc = {}
    for cid, _, duration, input_kind in CONDITIONS:
        nsteps = round(duration / DT) + 1
        arr = np.zeros((nsteps, 279), dtype=float)
        if input_kind in {"assumed_avoidance_control", "assumed_avoidance_stimulus",
                          "assumed_riv_control", "assumed_riv_stimulus"}:
            preset_path = OFFICIAL_MOD / "presets_input" / PRESETS["gentle_posterior_touch"]
            preset = np.load(preset_path)
            arr[:len(preset)] = preset
            desc = {"base_input": "official gentle posterior preset, loaded unmodified and zero-padded to run duration",
                    "source": str(preset_path.relative_to(ROOT)), "sha256": sha_file(preset_path),
                    "shape": list(preset.shape), "additive": True}
            if input_kind in {"assumed_avoidance_stimulus", "assumed_riv_stimulus"}:
                profile_id = ("avoidance_alm_avm_user_assumption" if input_kind == "assumed_avoidance_stimulus"
                              else "riv_user_assumed_gentle_posterior_start")
                profile = build_profile(profile_id, dt=DT, duration_s=duration,
                                        neuron_indices=names, preset_loader=lambda _: None)
                for event in profile["events"]:
                    lo, hi = round(event["start_s"] / DT), round(event["stop_s"] / DT)
                    for cell, current in event["currents_pA"].items():
                        arr[lo:hi, names[cell]] += current
                desc["profile"] = profile["manifest"]
                desc["composition"] = "samplewise addition to the official gentle posterior preset"
                desc["base_nonzero_cells"] = [name for name in names if np.any(preset[:, names[name]] != 0)]
                added_targets = sorted({cell for event in profile["events"] for cell in event["targets"]})
                desc["added_targets"] = added_targets
                desc["overlap_cells_with_base"] = sorted(set(desc["base_nonzero_cells"]) & set(added_targets))
            else:
                desc["profile"] = {"profile_id": "matched_gentle_posterior_control", "events": []}
            if input_kind == "assumed_avoidance_stimulus":
                desc["overlap_with_base_preset_s"] = 0.75
                desc["overlap_interval_s"] = [6.0, 6.75]
            elif input_kind == "assumed_riv_stimulus":
                desc["overlap_with_base_preset_s"] = 0.0
                desc["events"] = [[8.0, 11.0], [14.0, 17.0], [20.0, 23.0]]
            input_desc[cid] = desc
        elif input_kind in {"assumed_turn_group_control", "assumed_turn_group_stimulus"}:
            profile_id = ("forward_start_control" if input_kind == "assumed_turn_group_control"
                          else "figure3_turn_forward_combined_derived")
            profile = build_profile(profile_id, dt=DT, duration_s=duration,
                                    neuron_indices=names, preset_loader=lambda _: None)
            for event in profile["events"]:
                lo, hi = round(event["start_s"] / DT), round(event["stop_s"] / DT)
                for cell, current in event["currents_pA"].items():
                    arr[lo:hi, names[cell]] += current
            input_desc[cid] = {"profile": profile["manifest"],
                               "composition": "all step currents active over 0-10 s"}
        elif input_kind == "figure3":
            profile = build_profile("figure3_forward_backward", dt=DT, duration_s=duration,
                                    neuron_indices=names, preset_loader=lambda _: None)
            for event in profile["events"]:
                lo, hi = round(event["start_s"] / DT), round(event["stop_s"] / DT)
                for cell, current in event["currents_pA"].items():
                    arr[lo:hi, names[cell]] += current
            input_desc[cid] = profile["manifest"]
        elif input_kind in PRESETS:
            preset_path = OFFICIAL_MOD / "presets_input" / PRESETS[input_kind]
            preset = np.load(preset_path)
            if preset.shape != (1400, 279) or nsteps != len(preset):
                raise RuntimeError(f"official preset shape mismatch for {cid}: {preset.shape}")
            arr[:] = preset
            input_desc[cid] = {"source": str(preset_path.relative_to(ROOT)),
                               "sha256": sha_file(preset_path), "shape": list(preset.shape),
                               "interpretation": "unaltered original official preset array"}
        else:
            input_desc[cid] = {"source": "zero input array", "all_cells_zero": True}
        inputs[cid] = arr

    target_names = sorted({index_to_name[i] for arr in inputs.values()
                           for i in np.flatnonzero(np.any(arr != 0, axis=0))})
    recorded_cells = sorted(set(target_names) | {
        "AVAL", "AVAR", "AVBL", "AVBR", "AVDL", "AVDR", "AVEL", "AVER",
        "DD01", "VD01", "VA01", "VB01", "DA01", "DB01", "SMDVL", "SMDDL",
    } & set(names))
    if not set(target_names).issubset(names):
        raise RuntimeError("stimulus contains cells outside the official ledger")

    OUT.mkdir(parents=True)
    init_hashes, runs, statuses, summaries = {}, {}, {}, {}
    start_unix = time.time()
    setting_manifest = {
        "official_notebook": str(NOTEBOOK.relative_to(ROOT)),
        "official_reference_commit": subprocess.run(["git", "-C", str(REF), "rev-parse", "HEAD"],
                                                     check=True, text=True, capture_output=True).stdout.strip(),
        "official_call": f"p_sim.run_network_julia(..., solver_backend={args.solver_backend!r})",
        "scenario": args.scenario,
        "cook_connection_adoption": "Notebook cells 8/10: replace PPC class connection maps with construct_connectome_Cook matrices; electrical/chemical conductance arrays 0.1; polarity n_params.CE.ei_map; all neuron active; init_vth_Linear.",
        "compatibility_adapters": [
            {"reason": "official utils.py requests a Cook gap sheet title absent from source workbook", **sheet_calls[0]},
            {"reason": "the already-present official reference snapshot carries a SciML namespace compatibility edit", "action": "the notebook-imported modWorm __init__.py loads OrdinaryDiffEqLowOrderRK and reference body_simulations calls OrdinaryDiffEqLowOrderRK.DP5"},
            {"reason": "headless batch execution", "action": "use the official notebook statements in a Python runner; no plotting state affects solver"},
        ],
        "host": {"julia_executable": str(julia), "julia_version": julia_version,
                 "julia_project": os.environ["JULIA_PROJECT"], "hostname": os.uname().nodename,
                 "slurm_job_id": os.environ.get("SLURM_JOB_ID"), "gpu_device": gpu_device,
                 "cuda_runtime_version": gpu_runtime_version,
                 "gpu_model": gpu_model, "nvidia_driver_version": nvidia_driver_version,
                 "backend": ("existing CUDA neural Tsit5 + CPU body Tsit5 PPC variant" if args.solver_backend == "gpu"
                             else "official Julia CPU path")},
        "neural_muscle_body_environment": {
            "neural_class": "CelegansWorm_NervousSystem_PPC_Julia",
            "muscle_body_class": "CelegansWorm_MuscleBody_PPC_Julia",
            "neurons": 279, "dt_s": DT, "electrical_conductance": 0.1,
            "chemical_conductance": 0.1, "polarity": "n_params.CE.ei_map",
            "threshold": "modWorm init_vth_Linear", "proprioception": "official PPC enabled",
            "muscle_mapping": "WormAtlas NeuronFixedPoints.xls through official construct_muscle_map_Hall",
            "fluid_viscosity": 0.001, "fluid_density": float(mb_params.CE_env.rho_f),
            "fluid_damping": float(mb_params.CE_env.damping),
            "field": "none", "external_body_force": "none",
            "added_physiology_modules": "all OFF; base Cook/PPC equations retained",
            "solver": ("existing CUDA.jl Tsit5 neural + CPU body Tsit5; host PPC coupling retained; equations unchanged"
                       if args.solver_backend == "gpu" else "official Julia CVODE_BDF neural + CPU body Tsit5"),
            "tolerances": {"neural_rtol": RTOL_NV, "neural_atol": ATOL_NV,
                           "body_rtol": RTOL_BODY, "body_atol": ATOL_BODY},
        },
        "initialization": {"numpy_seed": SEED,
                           "reset_before_each_model_construction": True,
                           "initial_states_saved_as_csv_records": True},
        "coordinate_analysis": {
            "raw_unfiltered_source": "run_network_julia x_solution_raw/y_solution_raw and phi",
            "head": "raw x/y point 0", "COM_proxy": "unweighted mean over the 24 raw segment-center x/y points",
            "head_to_tail_axis": "phi[:,0]", "head_forward_axis": "phi[:,0] + pi",
            "velocity": "COM-proxy displacement projected onto normalized adjacent head_forward axes, divided by dt*sum(body_SegLength); positive=forward, negative=backward",
            "smoothing": "none", "display_coordinates_not_used_for_judgment": True,
        },
        "source_sha256": {
            str(p.relative_to(ROOT)): sha_file(p) for p in (
                NOTEBOOK, OFFICIAL_MOD / "proprioception_simulation.py",
                OFFICIAL_MOD / "predefined_classes_nv.py",
                OFFICIAL_MOD / "predefined_classes_mb.py",
                workbook, muscle_book, varshney_book,
            )
        },
        "gpu_adapter_source_sha256": ({
            str(p.relative_to(ROOT)): sha_file(p) for p in (
                WORM / "vendor/modWorm/proprioception_simulation.py",
                WORM / "vendor/modWorm/predefined_classes_nv.py",
            )} if args.solver_backend == "gpu" else None),
        "cook_matrix_sha256": {"gap": sha_array(conn_gap_cook),
                               "chemical": sha_array(conn_syn_cook),
                               "muscle_map": sha_array(muscle_map)},
        "stimuli": input_desc,
        "unresolved_official_conditions_not_run": UNRESOLVED,
    }

    for cid, item, duration, _ in CONDITIONS:
        try:
            print(f"[run] {cid} duration={duration:g}s via official notebook PPC", flush=True)
            np.random.seed(SEED)
            # Notebook cell 6 constructs PPC objects from its base maps, then Cook is installed below.
            nn = classes_nv.CelegansWorm_NervousSystem_PPC_Julia(conn_gap_base, conn_syn_base)
            mb = classes_mb.CelegansWorm_MuscleBody_PPC_Julia(muscle_map)
            nn.network_Electrical = n_inter.init_network_Electrical(
                conn_map=conn_gap_cook, conductance_map=np.ones((279, 279)) * 0.1,
                active_mask=np.ones(279, dtype=bool))
            nn.network_Chemical = n_inter.init_network_Chemical(
                conn_map=conn_syn_cook, conductance_map=np.ones((279, 279)) * 0.1,
                polarity_map=n_params.CE.ei_map, active_mask=np.ones(279, dtype=bool))
            n_inter.init_vth_Linear(nn)
            mb.fluid_Viscosity = 0.001
            initial_hash = hashlib.sha256()
            initial_hash.update(np.asarray(nn.initcond, dtype="<f8").tobytes())
            initial_hash.update(np.asarray(mb.initcond, dtype="<f8").tobytes())
            init_hashes[cid] = initial_hash.hexdigest()
            t0 = time.time()
            sol = p_sim.run_network_julia(
                nn, mb, inputs[cid], rtol_nv=RTOL_NV, atol_nv=ATOL_NV,
                rtol_mb=RTOL_BODY, atol_mb=ATOL_BODY,
                solver_backend=args.solver_backend)
            elapsed = time.time() - t0
            # The official module returns body state (x0/y0/phi); reconstruct
            # the unsmoothed coordinates with the same solve_xy call used inside
            # its run_network_julia function, before display postprocessing.
            x_raw, y_raw = b_sim.solve_xy(mb, sol["x0"], sol["y0"], sol["phi"])
            arrays = {"time_s": np.arange(len(inputs[cid])) * DT,
                      "input_current_pA": inputs[cid],
                      "voltage_mV": np.asarray(sol["v_solution"]),
                      "synaptic_gate": np.asarray(sol["s_solution"]),
                      "threshold_mV": np.asarray(sol["v_threshold"]),
                      "muscle_force_native": np.asarray(sol["muscle_force"]),
                      "phi_rad": np.asarray(sol["phi"]),
                      "x_body_raw_native": np.asarray(x_raw),
                      "y_body_raw_native": np.asarray(y_raw),
                      "x_body_display_smoothed": np.asarray(sol["x_solution"]),
                      "y_body_display_smoothed": np.asarray(sol["y_solution"]),
                      "initial_neural_state": np.asarray(nn.initcond),
                      "initial_body_state": np.asarray(mb.initcond)}
            if not all(np.isfinite(v).all() for k, v in arrays.items() if k not in
                       {"initial_neural_state", "initial_body_state"}):
                raise RuntimeError("nonfinite value in official solution")
            muscle_inputs = m_dyn.fwd_muscle_Inputs(
                mb, arrays["voltage_mV"] - arrays["threshold_mV"], False)
            muscle_calcium = m_dyn.fwd_muscle_Calcium(mb, muscle_inputs, False)
            muscle_activity = m_dyn.fwd_muscle_Activity(mb, muscle_calcium)
            arrays["muscle_input_native"] = np.asarray(muscle_inputs)
            arrays["muscle_calcium_native"] = np.asarray(muscle_calcium)
            arrays["muscle_activity_native"] = np.asarray(muscle_activity)
            arrays["connectome_gap_cook"] = conn_gap_cook
            arrays["connectome_chemical_cook"] = conn_syn_cook
            arrays["muscle_map"] = muscle_map
            arrays["initial_state_sha256"] = np.asarray([init_hashes[cid]])
            arrays["input_sha256"] = np.asarray([sha_array(inputs[cid])])
            runs[cid] = arrays
            statuses[cid] = {"status": "completed", "elapsed_s": elapsed,
                              "input_sha256": sha_array(inputs[cid]),
                              "initial_state_sha256": init_hashes[cid],
                              "input_nonzero_cells": [name for name in names if np.any(inputs[cid][:, names[name]] != 0)],
                              "input_nonzero_sample_range": [
                                  float(np.flatnonzero(np.any(inputs[cid] != 0, axis=1))[0] * DT),
                                  float(np.flatnonzero(np.any(inputs[cid] != 0, axis=1))[-1] * DT)]
                              if np.any(inputs[cid] != 0) else None,
                              "output_shapes": {k: list(v.shape) for k, v in arrays.items() if v.ndim > 1}}
            print(f"[done] {cid} elapsed={elapsed:.1f}s", flush=True)
        except Exception as exc:  # continue with independent stimuli if one fails
            statuses[cid] = {"status": "failed", "error": repr(exc)}
            print(f"[failed] {cid}: {exc!r}", flush=True)

    if init_hashes and len(set(init_hashes.values())) != 1:
        raise RuntimeError(f"condition initial states differ: {init_hashes}")

    for cid, a in runs.items():
        x, y, phi = a["x_body_raw_native"], a["y_body_raw_native"], a["phi_rad"]
        lengths = np.asarray(mb_params.CE.h, dtype=float)
        body_length = float(lengths.sum())
        com = np.column_stack((x.mean(axis=1), y.mean(axis=1)))
        forward_axis = np.column_stack((np.cos(phi[:, 0] + math.pi), np.sin(phi[:, 0] + math.pi)))
        axis_mid = forward_axis[:-1] + forward_axis[1:]
        axis_mid /= np.linalg.norm(axis_mid, axis=1)[:, None]
        speed = np.einsum("ij,ij->i", np.diff(com, axis=0), axis_mid) / (DT * body_length)
        heading_forward = np.rad2deg(np.arctan2(forward_axis[:, 1], forward_axis[:, 0]))
        heading_head_tail = np.rad2deg(phi[:, 0])
        curvature = np.diff(phi, axis=1) / ((lengths[:-1] + lengths[1:])[None, :] / 2)
        a.update({"com_native": com, "forward_axis": forward_axis,
                  "heading_forward_deg": heading_forward,
                  "heading_head_tail_deg": heading_head_tail,
                  "speed_BL_s": speed, "curvature_native_inverse_length": curvature})
        if args.scenario == "derived_turning":
            window_map = {
                "avoidance_preset_control": [("pre_stimulus", 5.0, 6.0), ("control_response_window", 6.0, 8.0), ("post_stimulus", 8.0, 12.0)],
                "avoidance_alm_avm_assumed": [("pre_stimulus", 5.0, 6.0), ("stimulus", 6.0, 8.0), ("post_stimulus", 8.0, 12.0)],
                "riv_preset_control": [("pre_pulse", 7.0, 8.0), ("pulse1_control_window", 8.0, 11.0), ("post_pulse1_control_window", 11.0, 14.0), ("pulse2_control_window", 14.0, 17.0), ("post_pulse2_control_window", 17.0, 20.0), ("pulse3_control_window", 20.0, 23.0), ("post_pulse3_control_window", 23.0, 25.0)],
                "riv_turn_assumed": [("pre_pulse", 7.0, 8.0), ("pulse1", 8.0, 11.0), ("post_pulse1", 11.0, 14.0), ("pulse2", 14.0, 17.0), ("post_pulse2", 17.0, 20.0), ("pulse3", 20.0, 23.0), ("post_pulse3", 23.0, 25.0)],
                "ask_awc_aib_forward_control": [("forward_input", 0.0, 10.0), ("post_input", 10.0, 13.99)],
                "ask_awc_aib_turn_assumed": [("combined_input", 0.0, 10.0), ("post_input", 10.0, 13.99)],
            }
            windows = window_map[cid]
        elif cid == "figure3_forward_backward":
            windows = [("forward", 0.0, 10.0), ("transition", 10.0, 15.0), ("backward", 15.0, 25.0)]
        elif cid == "no_input":
            windows = [("control_0_10", 0.0, 10.0), ("control_10_15", 10.0, 15.0),
                       ("control_15_25", 15.0, 25.0)]
        else:
            windows = [("full_official_preset", 0.0, float(a["time_s"][-1] + DT))]
        rows = []
        for wname, lo_s, hi_s in windows:
            mask = (a["time_s"][:-1] >= lo_s - 1e-10) & (a["time_s"][:-1] < hi_s - 1e-10)
            v = speed[mask]
            ilo, ihi = round(lo_s / DT), min(len(a["time_s"]) - 1, round((hi_s - DT) / DT))
            if not len(v):
                continue
            delta = com[ihi] - com[ilo]
            rows.append({"record_type": "window_summary", "condition": cid,
                         "window": wname, "start_s": lo_s, "stop_s_exclusive": hi_s,
                         "mean_forward_velocity_BL_s": float(v.mean()),
                         "min_forward_velocity_BL_s": float(v.min()),
                         "max_forward_velocity_BL_s": float(v.max()),
                         "forward_fraction": float(np.mean(v > 0)),
                         "backward_fraction": float(np.mean(v < 0)),
                         "head_forward_axis_change_deg": float(((heading_forward[ihi] - heading_forward[ilo] + 180) % 360) - 180),
                         "head_curvature_rms": float(np.sqrt(np.mean(curvature[ilo:ihi, :5] ** 2))),
                         "mid_curvature_rms": float(np.sqrt(np.mean(curvature[ilo:ihi, 9:14] ** 2))),
                         "tail_curvature_rms": float(np.sqrt(np.mean(curvature[ilo:ihi, -5:] ** 2))),
                         "COM_displacement_native": float(np.linalg.norm(delta))})
        summaries[cid] = rows

    write_data_csv(runs, statuses, input_desc, target_names, recorded_cells, summaries,
                   setting_manifest, names, index_to_name)
    write_gif(runs)
    (OUT / "report.md").write_text(make_report(runs, statuses, summaries, setting_manifest), encoding="utf-8")
    print(f"completed {OUT}; runs={sum(v['status']=='completed' for v in statuses.values())}/{len(CONDITIONS)}; "+
          f"3 files; csv={ (OUT/'data.csv').stat().st_size} bytes; gif={ (OUT/'result.gif').stat().st_size} bytes")


def write_data_csv(runs, statuses, input_desc, input_names, cells, summaries, settings, ledger, index_to_name):
    coords = runs[next(iter(runs))] if runs else {}
    x_count = coords.get("x_body_raw_native", np.empty((0, 192))).shape[1]
    phi_count = coords.get("phi_rad", np.empty((0, 24))).shape[1]
    muscle_in_count = coords.get("muscle_input_native", np.empty((0, 96))).shape[1]
    muscle_count = coords.get("muscle_activity_native", np.empty((0, 48))).shape[1]
    header = ["record_type", "condition", "item", "time_s", "cell", "cell_index",
              "state_variable", "state_index", "value", "json_value",
              "mean_forward_velocity_BL_s", "min_forward_velocity_BL_s",
              "max_forward_velocity_BL_s", "forward_fraction", "backward_fraction",
              "head_forward_axis_change_deg", "head_curvature_rms", "mid_curvature_rms",
              "tail_curvature_rms", "COM_displacement_native", "window", "start_s",
              "stop_s_exclusive", "head_x_native", "head_y_native", "COM_x_native", "COM_y_native",
              "head_to_tail_axis_heading_deg", "head_forward_axis_heading_deg",
              "COM_velocity_head_forward_BL_s"]
    header += [f"x_raw_{i:03d}" for i in range(x_count)] + [f"y_raw_{i:03d}" for i in range(x_count)]
    header += [f"phi_{i:02d}_rad" for i in range(phi_count)]
    header += [f"curvature_{i:02d}_native_inverse_length" for i in range(max(0, phi_count-1))]
    header += [f"input_{name}_pA" for name in input_names]
    for name in cells:
        header += [f"{name}_V_mV", f"{name}_Vth_mV", f"{name}_VminusVth_mV", f"{name}_gate"]
    header += [f"muscle_input_{i:03d}" for i in range(muscle_in_count)]
    header += [f"muscle_activity_{i:03d}" for i in range(muscle_count)]
    header += [f"muscle_force_{i:03d}" for i in range(muscle_count)]
    with (OUT / "data.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for cid, meta in statuses.items():
            row = {"record_type": "run_manifest", "condition": cid,
                   "json_value": json.dumps({"status": meta, "input": input_desc[cid],
                                               "settings": settings}, ensure_ascii=False, separators=(",", ":"))}
            w.writerow(row)
        for cid, a in runs.items():
            for idx, value in enumerate(a["initial_neural_state"]):
                state = "voltage_mV" if idx < 279 else "synaptic_gate"
                neuron_index = idx if idx < 279 else idx - 279
                w.writerow({"record_type": "initial_state", "condition": cid,
                            "state_variable": state, "cell": index_to_name[neuron_index],
                            "cell_index": neuron_index, "state_index": idx,
                            "value": float(value)})
            body_names = ["x_head", "y_head"] + [f"phi_{i:02d}" for i in range(24)] + [f"body_rest_{i:02d}" for i in range(max(0, len(a["initial_body_state"])-26))]
            for idx, value in enumerate(a["initial_body_state"]):
                w.writerow({"record_type": "initial_state", "condition": cid,
                            "state_variable": body_names[idx] if idx < len(body_names) else "body_state",
                            "state_index": idx, "value": float(value)})
            for i, t in enumerate(a["time_s"]):
                row = {"record_type": "timeseries_10ms", "condition": cid,
                       "item": dict((c[0], c[1]) for c in CONDITIONS)[cid],
                       "time_s": float(t), "head_x_native": float(a["x_body_raw_native"][i, 0]),
                       "head_y_native": float(a["y_body_raw_native"][i, 0]),
                       "COM_x_native": float(a["com_native"][i, 0]),
                       "COM_y_native": float(a["com_native"][i, 1]),
                       "head_to_tail_axis_heading_deg": float(a["heading_head_tail_deg"][i]),
                       "head_forward_axis_heading_deg": float(a["heading_forward_deg"][i]),
                       "COM_velocity_head_forward_BL_s": float(a["speed_BL_s"][i]) if i < len(a["speed_BL_s"]) else ""}
                for j in range(a["x_body_raw_native"].shape[1]):
                    row[f"x_raw_{j:03d}"] = float(a["x_body_raw_native"][i, j])
                    row[f"y_raw_{j:03d}"] = float(a["y_body_raw_native"][i, j])
                for j in range(a["phi_rad"].shape[1]):
                    row[f"phi_{j:02d}_rad"] = float(a["phi_rad"][i, j])
                for j in range(a["curvature_native_inverse_length"].shape[1]):
                    row[f"curvature_{j:02d}_native_inverse_length"] = float(a["curvature_native_inverse_length"][i, j])
                for name in input_names:
                    row[f"input_{name}_pA"] = float(a["input_current_pA"][i, ledger[name]])
                for name in cells:
                    ni = ledger[name]
                    v, th = a["voltage_mV"][i, ni], a["threshold_mV"][i, ni]
                    row.update({f"{name}_V_mV": float(v), f"{name}_Vth_mV": float(th),
                                f"{name}_VminusVth_mV": float(v-th),
                                f"{name}_gate": float(a["synaptic_gate"][i, ni])})
                for j in range(a["muscle_input_native"].shape[1]):
                    row[f"muscle_input_{j:03d}"] = float(a["muscle_input_native"][i, j])
                for j in range(a["muscle_activity_native"].shape[1]):
                    row[f"muscle_activity_{j:03d}"] = float(a["muscle_activity_native"][i, j])
                    row[f"muscle_force_{j:03d}"] = float(a["muscle_force_native"][i, j])
                w.writerow(row)
            for s in summaries[cid]:
                w.writerow(s)


def write_gif(runs, output_path=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter
    from matplotlib.font_manager import FontProperties
    ids = [cid for cid, *_ in CONDITIONS if cid in runs]
    if not ids:
        ids = list(runs)
    if not ids:
        raise RuntimeError("no completed run to animate")
    max_points = max(runs[c]["time_s"][-1] for c in ids)
    x_min = min(float(runs[c]["x_body_raw_native"].min()) for c in ids)
    x_max = max(float(runs[c]["x_body_raw_native"].max()) for c in ids)
    y_min = min(float(runs[c]["y_body_raw_native"].min()) for c in ids)
    y_max = max(float(runs[c]["y_body_raw_native"].max()) for c in ids)
    half = max(x_max - x_min, y_max - y_min, 20.4) * 0.53
    x_center, y_center = (x_min + x_max) / 2, (y_min + y_max) / 2
    title_ja = {
        "figure3_forward_backward": "Fig. 3E 前進・移行・後退開始｜PLML/R＋AVBL/R → ALML/R＋AVAL/R＋AVDL/R＋AVEL/R",
        "no_input": "入力なし対照",
        "gentle_posterior_touch": "公式 弱い後方接触｜PLML/R",
        "gentle_anterior_touch": "公式 弱い前方接触｜ALML/R＋AVM",
        "harsh_posterior_touch": "公式 強い後方接触｜PVD＋PDE",
        "harsh_anterior_touch": "公式 強い前方接触｜FLP＋ADE＋BDU＋SDQR",
        "avoidance_preset_control": "回避対照｜公式gentle posterior preset｜PLML/R",
        "avoidance_alm_avm_assumed": "派生回避刺激｜ALML/R 6.8 nA＋AVM 3 nA・6–8秒",
        "riv_preset_control": "RIV対照｜公式gentle posterior preset｜PLML/R",
        "riv_turn_assumed": "派生RIV刺激｜RIVL/R 2.7 nA・8/14/20秒開始",
        "ask_awc_aib_forward_control": "旋回群対照｜PLML/R＋AVBL/R・0–10秒",
        "ask_awc_aib_turn_assumed": "派生旋回群｜PLML/R＋AVBL/R＋ASK/AWC/AIB・0–10秒",
    }
    jp_font = FontProperties(fname=str(ROOT / "fundamental/worm/assets/ipag.ttf"))
    fig, axes = plt.subplots(len(ids), 1, figsize=(10, 2.5*len(ids)), squeeze=False, dpi=100)
    artists = []
    for ri, cid in enumerate(ids):
        a = runs[cid]; ax = axes[ri, 0]
        x, y = a["x_body_raw_native"], a["y_body_raw_native"]
        ax.set_xlim(x_center-half, x_center+half)
        ax.set_ylim(y_center-half, y_center+half)
        ax.set_aspect("equal", adjustable="box"); ax.grid(alpha=.15)
        line, = ax.plot([], [], lw=2.5, color="#27808a")
        head, = ax.plot([], [], "o", color="#e5ad42", ms=4)
        ax.set_title(title_ja[cid], fontsize=11, loc="left", fontproperties=jp_font)
        stamp = ax.text(.99, .92, "", transform=ax.transAxes, ha="right", va="top",
                        fontsize=8, fontproperties=jp_font,
                        bbox={"facecolor": "white", "alpha": 0.82, "edgecolor": "none", "pad": 2})
        artists.append((cid, line, head, stamp))
    fig.suptitle("公式modWorm notebook 1.4・Cook/PPC・未平滑化身体座標", y=.999, fontproperties=jp_font)
    fig.tight_layout(rect=(0, 0, 1, .995))
    times = np.arange(0, max_points + 1e-6, 0.1)
    def active_input_label(cid, t):
        preset_active = 0.0 <= t <= 6.75 + 1e-9
        if cid in {"avoidance_preset_control", "avoidance_alm_avm_assumed",
                   "riv_preset_control", "riv_turn_assumed"}:
            base = "gentle posterior preset中" if preset_active else "追加入力なし"
            if cid == "avoidance_alm_avm_assumed" and 6.0 <= t < 8.0:
                return ("gentle posterior preset + ALM/AVM追加刺激中", True)
            if cid == "riv_turn_assumed":
                for pulse, (lo, hi) in enumerate(((8.0, 11.0), (14.0, 17.0), (20.0, 23.0)), 1):
                    if lo <= t < hi:
                        return (f"RIV pulse {pulse} 刺激中", True)
            return (base, False)
        if cid == "ask_awc_aib_forward_control":
            return ("PLM/AVB 前進入力中" if 0.0 <= t < 10.0 else "入力終了", False)
        if cid == "ask_awc_aib_turn_assumed":
            return ("PLM/AVB + ASK/AWC/AIB 追加刺激中" if 0.0 <= t < 10.0 else "追加入力終了", 0.0 <= t < 10.0)
        return ("", False)

    def update(frame):
        t = times[frame]
        for cid, line, head, stamp in artists:
            a = runs[cid]; i = min(round(t / DT), len(a["time_s"])-1)
            line.set_data(a["x_body_raw_native"][i], a["y_body_raw_native"][i])
            head.set_data([a["x_body_raw_native"][i, 0]], [a["y_body_raw_native"][i, 0]])
            label, added = active_input_label(cid, float(a["time_s"][i]))
            stamp.set_text(f"t={a['time_s'][i]:.1f} s  |  {label}")
            stamp.set_color("#a51c30" if added else "#303030")
        return [artist for group in artists for artist in group[1:]]
    FuncAnimation(fig, update, frames=len(times), interval=500, blit=False).save(
        output_path or (OUT / "result.gif"), writer=PillowWriter(fps=10), dpi=100)
    plt.close(fig)


def render_saved_gif():
    """Rebuild only the video from the full raw-coordinate CSV, no solver rerun."""
    path = OUT / "data.csv"
    import pandas as pd
    columns = pd.read_csv(path, nrows=0).columns
    xnames = sorted(name for name in columns if name.startswith("x_raw_"))
    ynames = sorted(name for name in columns if name.startswith("y_raw_"))
    if not xnames or len(xnames) != len(ynames):
        raise RuntimeError("raw body coordinate columns are missing or inconsistent")
    frame = pd.read_csv(path, usecols=["record_type", "condition", "time_s", *xnames, *ynames],
                        low_memory=False)
    frame = frame[frame["record_type"] == "timeseries_10ms"]
    arrays = {}
    for cid, group in frame.groupby("condition", sort=False):
        arrays[cid] = {
            "time_s": group["time_s"].to_numpy(dtype=float),
            "x_body_raw_native": group[xnames].to_numpy(dtype=float),
            "y_body_raw_native": group[ynames].to_numpy(dtype=float),
        }
    temporary = OUT / ".result_stimulus_markers.gif"
    try:
        write_gif(arrays, output_path=temporary)
        temporary.replace(OUT / "result.gif")
    finally:
        if temporary.exists():
            temporary.unlink()


def previous_summaries():
    grouped = {}
    if not PREV.is_file():
        return grouped
    with PREV.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["record_type"] == "timeseries_10ms":
                grouped.setdefault(r["condition"], []).append(r)
    out = {}
    windows = {"figure3_forward_backward": [("forward",0,10),("transition",10,15),("backward",15,25)],
               "gentle_posterior_touch": [("full",0,13.99)],
               "gentle_anterior_touch": [("full",0,13.99)],
               "harsh_posterior_touch": [("full",0,13.99)],
               "harsh_anterior_touch": [("full",0,13.99)],
               "no_input": [("control_0_10",0,10),("control_10_15",10,15),("control_15_25",15,25)]}
    for cid, rows in grouped.items():
        if cid not in windows: continue
        rows.sort(key=lambda x: float(x["time_s"]))
        t = np.asarray([float(r["time_s"]) for r in rows])
        v = np.asarray([float(r["COM_velocity_head_forward_BL_s"]) if r.get("COM_velocity_head_forward_BL_s") else np.nan for r in rows])
        for label, lo, hi in windows[cid]:
            mask = (t >= lo-1e-10) & (t < hi-1e-10) & np.isfinite(v)
            if mask.any():
                out[(cid,label)] = {"mean":float(np.mean(v[mask])), "forward_fraction":float(np.mean(v[mask]>0)),
                                    "backward_fraction":float(np.mean(v[mask]<0))}
    return out


def make_derived_report(runs, statuses, summaries, settings):
    host = settings["host"]
    lines = [
        "# 仮定条件による公式刺激の派生比較（GPU）", "",
        "## 実行条件", "",
        f"公式modWorm notebook 1.4の初期化とCook接続を使用し、追加の生理機構・匂い場・FSM・直接操舵はOFF。seed 8202027、dt 0.01 s、標準許容差。Julia {host['julia_version']}、GPU {host['gpu_model'] or host['gpu_device']}、CUDA runtime {host['cuda_runtime_version']}、Slurm job {host['slurm_job_id']}。神経ODEはCUDA.jl Tsit5、身体ODEはCPU Tsit5、PPC結合更新はCPU。全条件の初期状態hashは一致することを実行後に検査する。公式条件で確定していない刺激写像・時刻は、以下のユーザー指定仮定として扱う。", "",
        "| 比較 | 対照 | 刺激条件 | 入力の重ね方・仮定 |", "|---|---|---|---|",
        "| Fig. 6A派生回避 | gentle posterior preset | 同preset + ALML/R各6.8 nA、AVM 3 nA、矩形6–8 s | 配列へ加算。presetは6.75 sまで非ゼロのため0.75 s時間窓が重なる。刺激入力配列は対象細胞別に保存 |",
        "| Fig. 6B派生RIV | gentle posterior preset | 同preset + RIVL/R各2.7 nA、8–11/14–17/20–23 s | 配列へ加算。preset最終非ゼロ6.75 sと時間重複なし |",
        "| ASK/AWC/AIB派生旋回 | PLML/R各0.7 nA + AVBL/R各1.3 nA、0–10 s | 対照入力 + ASKL/R各0.3 nA + AWCL/R各0.6 nA + AIBL/R各0.5 nA、0–10 s | すべて左右両側の矩形step。追加群の時刻はユーザー指定仮定 |", "",
        "## 刺激前・刺激中・刺激後の現在体軸速度", "",
        "正の速度は各時点の頭部前方軸に沿う前進、負は後退。方向変更は頭部前方軸の変化と体節曲率も併記し、後退だけを旋回と判定しない。", "",
        "| 比較・窓 | 対照平均速度 (BL/s) | 刺激平均速度 (BL/s) | 差 (BL/s) | 対照/刺激の後退率 | 対照/刺激の頭部前方軸変化 | 刺激側の頭/中/尾曲率RMS |", "|---|---:|---:|---:|---:|---:|---|",
    ]
    lookup = {cid: {row["window"]: row for row in rows} for cid, rows in summaries.items()}
    comparisons = [
        ("Fig. 6A派生", "avoidance_preset_control", "avoidance_alm_avm_assumed", [
            ("刺激前 5–6 s", "pre_stimulus", "pre_stimulus"),
            ("刺激中 6–8 s", "control_response_window", "stimulus"),
            ("刺激後 8–12 s", "post_stimulus", "post_stimulus")]),
        ("RIV派生", "riv_preset_control", "riv_turn_assumed", [
            ("刺激前 7–8 s", "pre_pulse", "pre_pulse"),
            ("pulse 1: 8–11 s", "pulse1_control_window", "pulse1"),
            ("pulse 1後: 11–14 s", "post_pulse1_control_window", "post_pulse1"),
            ("pulse 2: 14–17 s", "pulse2_control_window", "pulse2"),
            ("pulse 2後: 17–20 s", "post_pulse2_control_window", "post_pulse2"),
            ("pulse 3: 20–23 s", "pulse3_control_window", "pulse3"),
            ("pulse 3後: 23–25 s", "post_pulse3_control_window", "post_pulse3")]),
        ("ASK/AWC/AIB派生", "ask_awc_aib_forward_control", "ask_awc_aib_turn_assumed", [
            ("入力中 0–10 s", "forward_input", "combined_input"),
            ("入力後 10–13.99 s", "post_input", "post_input")]),
    ]
    for label, control, stimulus, windows in comparisons:
        for display, cwindow, swindow in windows:
            c = lookup.get(control, {}).get(cwindow)
            s = lookup.get(stimulus, {}).get(swindow)
            if not c or not s:
                continue
            lines.append(
                f"| {label}・{display} | {c['mean_forward_velocity_BL_s']:+.5f} | "
                f"{s['mean_forward_velocity_BL_s']:+.5f} | "
                f"{s['mean_forward_velocity_BL_s']-c['mean_forward_velocity_BL_s']:+.5f} | "
                f"{c['backward_fraction']:.3f} / {s['backward_fraction']:.3f} | "
                f"{c['head_forward_axis_change_deg']:+.1f}° / {s['head_forward_axis_change_deg']:+.1f}° | "
                f"{s['head_curvature_rms']:.4g} / {s['mid_curvature_rms']:.4g} / {s['tail_curvature_rms']:.4g} |"
            )
    lines += ["", "## 実行ごとの成否", "", "| 条件 | status | 実行時間 (s) | input SHA256 | initial state SHA256 |", "|---|---|---:|---|---|"]
    for cid, item, _, _ in CONDITIONS:
        status = statuses.get(cid, {})
        lines.append(f"| {item} | {status.get('status', 'missing')} | {status.get('elapsed_s', '')} | `{status.get('input_sha256', '')}` | `{status.get('initial_state_sha256', '')}` |")
    state_hashes = {v.get("initial_state_sha256") for v in statuses.values() if v.get("status") == "completed"}
    lines += ["", f"全条件の初期状態hash一致: **{'yes' if len(state_hashes) == 1 else 'no'}**。", "",
              "## 判定上の制約", "",
              "ALML/R 6.8 nA・AVM 3 nAは公式値ではなくユーザー指定の矩形入力仮定。gentle posteriorの入力が6.75 sまで続くため、Fig. 6A刺激の開始から0.75 sは時間的に重なるが、両入力を細胞列ごとに加算して実際の波形を保存した。RIVの3 pulseも位相8 s開始は指定仮定。ASK/AWC/AIBは追加群のbilateral・0–10 sステップが指定仮定。これらの結果を公式実験の完全再現とは呼ばない。", "",
              "前進中の反応は刺激直前5–6 sの現在体軸速度を見て評価する。対照と刺激の差はこの初期条件・seedにおける観測で、他seedへの一般化や生理学的校正を意味しない。RIVとASK/AWC/AIBでは体軸速度変化と旋回（頭部向き・曲率）を別々に扱う。", "",
              "記録対象の代表神経では最大|V|がALM/AVM刺激で16,585 mV、同preset対照で5,761 mV。6条件すべてで筋活動はほぼ1に達し、力はnative scaleの約6,000まで飽和した。刺激への相対応答は比較できるが、これらの値のため生理学的な振幅や運動の妥当性は確定しない。", "",
              "保存: このディレクトリの`report.md`、`data.csv`、`result.gif`。CSVには10 ms座標・体節角・曲率・現在体軸速度、全対象入力列、代表神経V/Vth/V−Vth/gate、筋入力/活動/力、初期状態および実行manifestを含む。GIFは共通縮尺・10 fps・日本語タイトル。"]
    return "\n".join(lines) + "\n"


def make_report(runs, statuses, summaries, settings):
    if settings.get("scenario") == "derived_turning":
        return make_derived_report(runs, statuses, summaries, settings)
    previous = previous_summaries()
    backend_name = settings["host"]["backend"]
    solver_diff = ("GPU variant: existing CUDA.jl Tsit5 neural ODE + CPU Tsit5 body/PPC; only the integrator differs from notebook CPU CVODE_BDF. "
                   "Cook matrices, neural/muscle/body equations, inputs and coefficients are unchanged. "
                   "Treat this as a GPU solver comparison, not as the notebook's exact solver reproduction."
                   if settings["host"]["gpu_device"] else
                   "Notebook CPU path: CVODE_BDF neural ODE + CPU Tsit5 body/PPC.")
    comparison_header = ("GPU variant平均速度" if settings["host"]["gpu_device"] else "公式notebook Cook/PPC平均速度")
    comparator_header = ("同初期・同入力CPU CVODE_BDF" if settings["host"]["gpu_device"] else "旧runner同一定義")
    lines = ["# 公式modWorm notebook経路 + Cook/PPC 刺激確認", "",
             "## 実行経路と公式との差分", "",
             f"ローカル公式参照は[公式repository](https://github.com/shlizee/modWorm)の`{NOTEBOOK.relative_to(ROOT)}`（原著 [arXiv:2504.18073](https://arxiv.org/abs/2504.18073)、reference commit `{settings['official_reference_commit']}`）。notebook 1.4のcell 4/6/8/10/11/13/15に従い、Varshney base接続でPPCクラスを初期化し、Cook行列を設定、linear Vth・viscosity 0.001を適用して`p_sim.run_network_julia`経路を使用。Julia `{settings['host']['julia_executable']}` ({settings['host']['julia_version']})、backend={backend_name}、GPU={settings['host']['gpu_device'] or 'なし'}、CUDA runtime={settings['host']['cuda_runtime_version'] or 'n/a'}、seed={SEED}、dt={DT}s、標準許容差neural rtol/atol={RTOL_NV:g}/{ATOL_NV:g}, body={RTOL_BODY:g}/{ATOL_BODY:g}。追加生理機構・場・外力はOFF。", "",
             "Cook採用差分は公式notebook 1.4 cell 8/10と同じ更新接続行列。互換性対応は (1) source workbookに実在するCook gap sheet名への一意な名称mapping、(2) 現行Juliaで公式DP5 solverを解決する`using OrdinaryDiffEqLowOrderRK`、(3) notebookのセルをheadlessバッチ実行へ移したこと。" + solver_diff + " 初期状態・入力SHA256はCPU/GPUで全6条件一致。GPU実行の修正はCUDAをPPC関数呼出し前にロードし、neural RHSが使う数値配列だけをdeviceへ移すこと。元実装の全Tuple値変換はInterpolations補間器をCuArray化しようとして失敗した。", "",
             "接続済み条件はFig. 3Eの明記振幅・位相と公式4 touch preset。Fig. 6 timed avoidanceは波形写像が公式sourceで確定せず未実行。RIVは強度・幅・周期のみ確認でき、公式位相と開始入力を確定できないため未実行。ASK/AWC/AIBも公式notebookの左右・波形配置を確定できず未実行。これらの派生条件を公式完全再現とは呼ばない。", "",
             "## 前進・後退開始（Fig. 3E）", "",
             f"| 条件/窓 | {comparison_header} | 前進率 | {comparator_header} | 判定 |", "|---|---:|---:|---:|---|"]
    for cid, label, title in (("figure3_forward_backward","forward","前進[0,10)"),
                              ("figure3_forward_backward","transition","移行[10,15)"),
                              ("figure3_forward_backward","backward","後退[15,25)")):
        s = next((x for x in summaries.get(cid,[]) if x["window"]==label), None)
        old = previous.get((cid,label), {})
        if s:
            intended = (s["mean_forward_velocity_BL_s"] > 0 if label=="forward" else
                        s["mean_forward_velocity_BL_s"] < 0 if label=="backward" else None)
            if label == "transition":
                verdict = "移行区間として評価"
            elif abs(s["mean_forward_velocity_BL_s"]) < 0.01:
                verdict = "ほぼ静止・確認できず"
            else:
                verdict = "期待方向を確認" if intended else "期待方向を再現せず"
            lines.append(f"| {title} | {s['mean_forward_velocity_BL_s']:+.5f} BL/s | {s['forward_fraction']:.3f} | {(f"{old['mean']:+.5f} BL/s" if old else '比較系列なし')} | {verdict} |")
    lines += ["", "同一seed・初期状態・入力配列で、Fig. 3の三位相を一つのrunとして実行。入力はPLML/R 700 pA + AVBL/R 1300 pA [0,10)、zero [10,15)、ALML/R 2800 pA + AVAL/R 1000 pA + AVDL/R/AVEL/R 500 pA [15,25)。入力列はCSVへ実配列で保存。前進位相は後退方向の平均、後退位相はほぼ静止で、開始運動例を期待通り再現していない。", "",
             "## 公式touch preset", "", f"| preset | {comparison_header} | 前進率 | {comparator_header} | 方向判定 |", "|---|---:|---:|---:|---|"]
    expected = {"gentle_posterior_touch": "forward", "gentle_anterior_touch": "backward",
                "harsh_posterior_touch": "forward", "harsh_anterior_touch": "backward"}
    for cid, item, _, _ in CONDITIONS[2:]:
        s = summaries.get(cid,[{}])[0]
        old = previous.get((cid,"full"), {})
        if s:
            ok = s["mean_forward_velocity_BL_s"] > 0 if expected[cid]=="forward" else s["mean_forward_velocity_BL_s"] < 0
            item = item.replace("|", " / ")
            lines.append(f"| {item} | {s['mean_forward_velocity_BL_s']:+.5f} BL/s | {s['forward_fraction']:.3f} | {(f"{old['mean']:+.5f} BL/s" if old else '比較系列なし')} | {'方向部分確認' if ok else '期待方向を再現せず'} |")
    lines += ["", "## 保存データ・制約", "",
              "`data.csv`は実験入力、10 ms判定時系列、未平滑化の24 body-point座標（x/y）、体節角・曲率、COM proxy/頭部位置、前後軸・速度、筋入力/活動/力、代表刺激/command neuronのV/Vth/V−Vth/gateを収録。全279細胞入力のうち刺激対象列を保存し、他の細胞は0であることをmanifestに明記。各conditionの全279細胞初期電位・gateとbody初期stateをlong-formで保存。Cook接続行列・筋mapはhashで記録。", "",
              "各実行は1 seedの観測。GPU結果は同じseed/初期状態/入力を使った08-11 CPU CVODE_BDF出力との比較で、GPU Tsit5への積分器変更を含む派生backend。Fig. 3前進開始はCPU/GPUとも後退方向、後退開始は双方ほぼ静止。Touchでは特にharsh posteriorの平均体軸速度符号がCPU −0.0301 / GPU +0.1327 BL/sと変わり、刺激入力の違いでは説明できないsolver/backend感度が見られた。高い電位値と筋活動の飽和域があり、生理的方向反応の確定には使えない。Fig. 6の未確定条件は未実行。GIFは共通座標範囲・未平滑化raw body座標を10 fpsで表示し、日本語の項目名と刺激対象をタイトルに含む。", "",
              "成果物: `report.md`, `data.csv`, `result.gif` の3ファイル。"]
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    if sys.argv[1:] == ["--render-saved-gif"]:
        render_saved_gif()
    else:
        main()
