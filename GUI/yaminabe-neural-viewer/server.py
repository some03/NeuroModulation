#!/usr/bin/env python3
"""Local GUI + bounded API for running the official GPU PPC simulation."""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
VIEWER = Path(__file__).resolve().parent
DIST = VIEWER / "dist"
RESULTS = ROOT / "results" / "gui_created"
RUN_SCRIPT = ROOT / "fundamental" / "worm" / "run.sh"
GPU_LOCK = threading.Lock()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_catalogs():
    catalog = load_json(DIST / "data" / "catalog.json")
    stim = load_json(DIST / "data" / "stimulation-worm.json")
    paper = load_json(DIST / "data" / "cook2019-herm.json")
    neurons = load_json(ROOT / "fundamental" / "worm" / "vendor" / "modWorm" / "neurons.json")["neurons"]
    return ({item["id"]: item for item in catalog["modules"]},
            {item["id"]: item for item in catalog["conditions"]},
            {item["id"]: item for item in stim["stimulations"]}, paper, neurons)


def body_fraction(point, centerline):
    lengths = [math.dist(a[:2], b[:2]) for a, b in zip(centerline, centerline[1:])]
    total, traversed, best = sum(lengths), 0.0, (float("inf"), 0.0)
    px, py = point[:2]
    for a, b, length in zip(centerline, centerline[1:], lengths):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / max(dx * dx + dy * dy, 1e-12)))
        distance = math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)
        fraction = (traversed + t * length) / total
        if distance < best[0]: best = (distance, fraction)
        traversed += length
    return round(best[1], 5)


def official_initial_head_native():
    """Return the head point used by the official default body initialization.

    Mirrors vendor/modWorm/body_simulations.py:init_Initcond and solve_xy_single
    with the default 24-segment body from muscle_body_params.py.
    """
    x_nodes = np.linspace(0.0, 2.0 * math.pi, 25)
    y_nodes = np.sin(x_nodes)
    phi_head = math.asin(float(y_nodes[1] - y_nodes[0]))
    first_segment_length = 1.0
    return (-0.5 * first_segment_length * math.cos(phi_head),
            -0.5 * first_segment_length * math.sin(phi_head))


def json_numeric(values, digits=5):
    """Convert numeric arrays to JSON-safe lists, preserving missing values as null."""
    array = np.asarray(values, dtype=float)
    rounded = np.round(array, digits).astype(object)
    rounded[~np.isfinite(array)] = None
    return rounded.tolist()


def selected_condition(item):
    path = (ROOT / item["path"]).resolve()
    if ROOT not in path.parents or not path.is_file():
        raise ValueError(f"条件ファイルを読み込めません: {item.get('id')}")
    return load_json(path)


def module_args(ids, module_catalog):
    args, unsupported = [], []
    flags = {
        "Mellem_2002_ASH_AVA_Glutamatergic": ["--mellem-ash-ava-adapter"],
        "Zou_2018_Decoding_Sensory_Input_by_Two_Glutamate_Receptors": ["--m1-glr-adapter"],
        "Florman_2022_Escape_Cotransmission": ["--florman-escape-adapter"],
        "Tanimoto_2017_Temporal_Odor_Avoidance": ["--tanimoto-temporal-odor-adapter", "--sensory-adapter", "odor_module"],
        "Cheng_2021_AWB_Intensity_Transduction": ["--cheng-awb-intensity-adapter"],
        "Kramer_2026_Neural_Sequences_Directed_Olfactory_Turning": ["--m3-saa-smd-adapter"],
    }
    reversal = {"AVR14_AIB_RIM_Disinhibition": "avr14", "AVA_TWK40_Leak_Hypothesis": "twk40",
                "NMR1_AVA_Slow_Current_Hypothesis": "nmr1", "RIM_State_Dependent_Locomotion_Hypothesis": "rim_state"}
    for module_id in ids:
        item = module_catalog.get(module_id)
        folder = Path(item["path"]).name if item else module_id
        if folder in flags:
            args.extend(flags[folder])
        elif folder in reversal:
            args.extend(["--reversal-module-set", reversal[folder]])
        elif folder in {"CUDA_Neural_ODE_Solver", "CUDA_Body_Axis_Kinematics", "ModWorm_Official_Neural_Stimuli",
                        "PPC_Extension_Bridge", "Project_2026_Odor_Sensory_Adapter",
                        "Hiroki_2022_Salt_Context_Decoding", "Vidal_Saez_2024_Multiscale_Salt",
                        "Hironaka_Sumi_2025_ASER_AIY", "Matsumoto_2024_SMBD_Phase_Integration"}:
            continue
        else:
            unsupported.append(folder)
    if unsupported:
        raise ValueError("この実行経路に未接続のモジュール: " + ", ".join(unsupported))
    rev = [args[i + 1] for i, value in enumerate(args[:-1]) if value == "--reversal-module-set"]
    if rev:
        args = [value for i, value in enumerate(args) if value != "--reversal-module-set" and not (i and args[i - 1] == "--reversal-module-set")]
        args.extend(["--reversal-module-set", ",".join(rev)])
    return args


def condition_parameters(condition):
    duration = condition.get("duration_s")
    seed = condition.get("seed")
    for key in ("solver", "settings", "simulation", "numerical", "test", "run_settings"):
        block = condition.get(key)
        if isinstance(block, dict):
            duration = duration or block.get("duration_s")
            seed = seed or block.get("seed")
    inp = condition.get("input")
    input_name = inp if isinstance(inp, str) else None
    if isinstance(inp, dict):
        for key in ("preset", "base_preset", "base_input", "input_id"):
            candidate = inp.get(key)
            if isinstance(candidate, str) and candidate in {"gentle_posterior_touch", "gentle_anterior_touch", "harsh_anterior_touch", "harsh_posterior_touch", "no_input"}:
                input_name = candidate
                break
        if not input_name:
            file = str(inp.get("preset_file", ""))
            input_name = next((name for name in ("gentle_posterior_touch", "gentle_anterior_touch", "harsh_anterior_touch", "harsh_posterior_touch") if name in file), None)
    experience = condition.get("experience", {})
    salt_experience = experience.get("NaCl_mM") if isinstance(experience, dict) else None
    test = condition.get("test", {}) if isinstance(condition.get("test"), dict) else {}
    if input_name not in {"gentle_posterior_touch", "gentle_anterior_touch", "harsh_anterior_touch", "harsh_posterior_touch", "no_input"}:
        input_name = None
    vth = condition.get("gpu_vth_policy") or (condition.get("solver", {}).get("vth") if isinstance(condition.get("solver"), dict) else None)
    return float(duration) if duration else None, int(seed) if seed else 8202027, input_name, salt_experience, test, vth


def resolve_stimulation(stimulus_id, stimulus_catalog):
    presets, events, visited, resolved_ids = [], [], set(), []
    preset_ids = {"gentle_posterior_touch", "gentle_anterior_touch", "harsh_anterior_touch", "harsh_posterior_touch", "no_input"}

    def visit(item_id):
        if item_id in visited:
            return
        visited.add(item_id)
        resolved_ids.append(item_id)
        item = stimulus_catalog.get(item_id)
        if not item:
            raise ValueError(f"刺激の組み合わせ先がありません: {item_id}")
        data = item.get("data") or {}
        for child in data.get("combine_with", []):
            visit(child)
        if item_id in preset_ids:
            presets.append(item_id)
        elif data.get("origin") == "official_preset" and item_id in preset_ids:
            presets.append(item_id)
        elif data.get("kind") == "direct" and data.get("targets") and data.get("intervals_s"):
            events.append({"id": item_id, "targets": data["targets"],
                           "intervals_s": data["intervals_s"], "source": data.get("source", data.get("origin"))})

    visit(stimulus_id)
    return (presets[0] if presets else "no_input"), events, resolved_ids


def make_recording(run_items, paper, neurons, stimulus_id, stimulus, selected_modules, module_catalog, condition_ids, metadata):
    by_cell = {cell["id"]: cell for cell in paper["cells"]}
    cells = [by_cell[row["name"]] for row in neurons]
    cell_ids = {cell["id"] for cell in cells}
    edges = [edge for edge in paper["edges"] if edge["source"] in cell_ids and edge["target"] in cell_ids]
    runs = []
    for run_id, label, npz_path, manifest_path, condition_data in run_items:
        with np.load(npz_path) as series:
            times = series["time_s"].astype(float).tolist()
            voltage = np.round(series["voltage_mV"], 5).tolist()
            inputs = np.round(series["input_current_pA"], 5).tolist()
            muscles_array = series["muscle_activity_native"]
            muscles = np.round(muscles_array[:, :48], 5).tolist()
            x, y = series["x_body_native"], series["y_body_native"]
            body = [[[float(px), float(py)] for px, py in zip(xi, yi)][::-1] for xi, yi in zip(x, y)]
            threshold = series["threshold_mV"]
            response_array = series["voltage_mV"] - threshold
            response = np.round(response_array, 5).tolist()
            q = series["sensory_q"].astype(float).tolist() if "sensory_q" in series else None
            cell_indices = {row["name"]: i for i, row in enumerate(neurons)}
            trace_cells = {name for name in ("ASER", "AIBL", "AIBR", "AIYL", "AIYR", "SMBDL", "SMBDR") if name in cell_indices}
            cell_signals = {name: {"voltage": np.round(series["voltage_mV"][:, cell_indices[name]], 5).tolist(),
                                   "vth": np.round(threshold[:, cell_indices[name]], 5).tolist(),
                                   "response": np.round(response_array[:, cell_indices[name]], 5).tolist(),
                                   "gate": np.round(series["synaptic_gate"][:, cell_indices[name]], 5).tolist()}
                            for name in trace_cells} if "synaptic_gate" in series else {}
            salt_context = {}
            for output_key, npz_key in (("nacl_mM", "salt_nacl_mM"), ("context", "salt_context_state"),
                ("dag", "salt_dag_state"), ("pkc", "salt_pkc_state"), ("unc64", "salt_unc64_state"),
                ("release", "salt_aser_release"), ("aibCurrent_pA", "salt_aib_current_pA"),
                ("aiyCurrent_pA", "salt_aiy_current_pA"), ("smbdCurrent_pA", "salt_smbd_current_pA")):
                if npz_key in series:
                    salt_context[output_key] = json_numeric(series[npz_key])
            if "salt_experience_time_s" in series:
                salt_context["experienceTrace"] = {key: series[f"salt_experience_{key}"].tolist()
                    for key in ("time_s", "nacl_mM", "food_present", "context", "dag", "pkc", "unc64", "release")
                    if f"salt_experience_{key}" in series}
            axis_speed = np.round(series["axis_speed_BL_s"], 5).tolist() if "axis_speed_BL_s" in series else None
            muscle_activity_mean = np.round(series["muscle_activity_mean"], 5).tolist() if "muscle_activity_mean" in series else None
            muscle_force_mean = np.round(series["muscle_force_mean"], 5).tolist() if "muscle_force_mean" in series else None
        manifest = load_json(manifest_path)
        salt_manifest = manifest.get("salt_context") or {}
        if not salt_manifest:
            salt_context = None
        elif salt_manifest.get("experience_checkpoint"):
            salt_context["checkpoint"] = salt_manifest["experience_checkpoint"]
        if salt_context is not None and salt_manifest.get("experience_schedule"):
            salt_context["schedule"] = salt_manifest["experience_schedule"]
            salt_context["transferWaitS"] = salt_manifest.get("transfer_wait_s", 0.0)
            salt_context["experienceSource"] = salt_manifest.get("experience_source", "configured")
            experience_end = max(item["stop_s"] for item in salt_context["schedule"])
            salt_context["phaseIntervals"] = {"experience": [0.0, experience_end],
                "transfer": [experience_end, experience_end + salt_context["transferWaitS"]],
                "test": [0.0, times[-1]]}
        if salt_context is not None:
            all_module_effects = {
                "Hiroki_2022_Salt_Context_Decoding": {"targets": ["AIBL", "AIBR"], "mode": "add", "series": "aibCurrent_pA"},
                "Vidal_Saez_2024_Multiscale_Salt": {"targets": ["ASER", "AIBL", "AIBR"], "mode": "state-mediated release", "series": "dag/pkc/unc64/release"},
                "Hironaka_Sumi_2025_ASER_AIY": {"targets": ["AIYR"], "mode": "replace ASER→AIYR edge and add current", "series": "aiyCurrent_pA"},
                "Matsumoto_2024_SMBD_Phase_Integration": {"targets": ["SMBDL", "SMBDR"], "mode": "add", "series": "smbdCurrent_pA"},
            }
            selected_folders = {Path(module_catalog[module_id]["path"]).name for module_id in selected_modules}
            salt_context["moduleEffects"] = {key: value for key, value in all_module_effects.items() if key in selected_folders}
        run = {"id": run_id, "label": label, "times": times, "voltage": voltage,
               "inputs": inputs, "response": response, "muscles": muscles, "body": body, "controller": {"state": "unused"},
               "cellSignals": cell_signals, "saltContext": salt_context,
               "axisSpeed": axis_speed, "muscleActivityMean": muscle_activity_mean, "muscleForceMean": muscle_force_mean,
               "comparisonSet": metadata.get("comparisonSet"),
               "comparisonBaselineId": metadata.get("comparisonBaselineIds", {}).get(run_id),
               "evaluation": "GPU計算完了", "seed": manifest.get("seed"),
               "initialHash": manifest.get("initial_state_sha256"),
               "config": {"solver_backend": "gpu", "modules": selected_modules,
                          "condition": condition_data.get("condition_id") or condition_data.get("id") or run_id.split("::", 1)[-1],
                          "stimulation": stimulus_id, "enabledModuleIds": selected_modules,
                          "rawResultDirectory": npz_path.parent.relative_to(ROOT).as_posix(),
                          "runManifest": manifest_path.relative_to(ROOT).as_posix(),
                          **metadata.get("runInputConfigs", {}).get(run_id, {})},
               "initialSaltCondition": metadata.get("saltInitialConditions", {}).get(run_id),
               "stimulationIds": metadata.get("stimulationIds", [stimulus_id]),
               "moduleStates": {module_id: "ON" for module_id in selected_modules},
               "replayMetadata": metadata}
        if q is not None:
            run["concentration"] = [round(float(value), 6) for value in q]
        if metadata.get("boundaries"):
            run["field"] = {"boundaries": metadata["boundaries"], "schedule": metadata.get("schedule", [])}
        runs.append(run)
    anatomy = dict(paper["anatomy"], nuclei=[{**row, "bodyFraction": body_fraction(row["position"], paper["anatomy"]["centerline"])}
                                               for row in paper["anatomy"]["nuclei"] if row["id"] in cell_ids])
    modules = [{"id": "external-input", "label": "外部刺激", "targets": [],
                "quantity": "入力電流", "unit": "pA", "provenance": "選択した刺激・条件・モジュール"}]
    modules.extend({"id": module_id, "label": module_catalog[module_id]["label"], "targets": [],
                    "quantity": "モデル機構", "unit": "状態", "provenance": module_catalog[module_id].get("path", "")}
                   for module_id in selected_modules)
    return {"format": "yaminabe-replay/1", "title": "新規GPU実行",
            "recordedCellCount": len(cells), "networkReference": "COOK 2019",
            "layoutKind": "schematic", "cells": cells, "edges": edges,
            "muscles": [{"id": f"muscle-{i + 1:02d}"} for i in range(48)],
            "modules": modules,
            "units": {"voltage": "mV", "inputs": "pA", "muscles": "a.u.", "body": "Cook/PPC native", "concentration": "q"},
            "voltageRange": [-70, -20], "responseRange": [-20, 20], "responseLabel": "V−Vth",
            "runs": runs, "anatomy": anatomy, "networkReference": "COOK 2019",
            "provenance": {"citation": paper["provenance"]["citation"],
                           "note": "fundamental/worm/run_baseline.pyのGPU経路。神経ODEはCUDA、PPC/bodyはCPU。初期姿勢は公式初期値。配置された境界の濃度q最大値を入力として使用。"}}


def execute(payload):
    module_catalog, condition_catalog, stim_catalog, paper, neurons = load_catalogs()
    slurm_job_id = str(payload.get("slurmJobId") or "").strip()
    if not re.fullmatch(r"[0-9]{1,12}", slurm_job_id):
        raise ValueError("GPUジョブIDを入力してください")
    stimulus_id = payload.get("stimulusId")
    if stimulus_id not in stim_catalog:
        raise ValueError("刺激を選択してください")
    stimulus = stim_catalog[stimulus_id].get("data") or {}
    base_input, direct_events, resolved_stimulus_ids = resolve_stimulation(stimulus_id, stim_catalog)
    condition_ids = payload.get("conditionIds") or []
    module_ids = payload.get("moduleIds") or []
    if len(condition_ids) > 20:
        raise ValueError("条件は20件以内で選択してください")
    if any(value not in condition_catalog for value in condition_ids):
        raise ValueError("選択した条件がカタログにありません")
    if any(value not in module_catalog for value in module_ids):
        raise ValueError("選択したモジュールがカタログにありません")
    if not condition_ids:
        condition_ids = [""]
    is_field = stimulus.get("kind") == "environment_to_sensory_current" or str(stimulus.get("kind", "")).startswith("environmental_")
    points = payload.get("stimulusPoints") or []
    salt_options = payload.get("saltOptions") or {}
    experience_schedule = salt_options.get("experienceSchedule") or []
    if len(experience_schedule) > 64:
        raise ValueError("経験スケジュールは64区間以内にしてください")
    if any(not isinstance(item.get("foodPresent"), bool) for item in experience_schedule):
        raise ValueError("経験区間の餌条件を選択してください")
    experience_schedule = [{"start_s": float(item["startS"]), "stop_s": float(item["stopS"]),
                            "nacl_mM": float(item["naclM"]), "food_present": item["foodPresent"]}
                           for item in experience_schedule]
    previous_stop = 0.0
    for segment in experience_schedule:
        if (not all(np.isfinite(segment[key]) for key in ("start_s", "stop_s", "nacl_mM"))
                or abs(segment["start_s"] - previous_stop) > 1e-8 or segment["stop_s"] <= segment["start_s"]
                or segment["nacl_mM"] < 0 or segment["stop_s"] > 21600):
            raise ValueError("経験区間は0秒から隙間なく並べ、終了時刻を開始より後、濃度を0以上にしてください")
        previous_stop = segment["stop_s"]
    transfer_waits = salt_options.get("transferWaitsS", [salt_options.get("transferWaitS", 0.0)]) or [0.0]
    transfer_waits = [float(value) for value in transfer_waits]
    if len(transfer_waits) > 6 or any(not np.isfinite(value) or not 0 <= value <= 21600 for value in transfer_waits):
        raise ValueError("移送時間は0〜21600秒、6点以内で指定してください")
    experience_source = salt_options.get("experienceSource", "acquired")
    if experience_source not in {"acquired", "configured"}:
        raise ValueError("経験情報の参照元が不正です")
    experience_schedules = [("forward", experience_schedule)] if experience_schedule else [("configured", [])]
    if experience_schedule and salt_options.get("reverseExperience") and len(experience_schedule) > 1:
        reversed_schedule, at = [], 0.0
        for segment in reversed(experience_schedule):
            duration = segment["stop_s"] - segment["start_s"]
            reversed_schedule.append({**segment, "start_s": at, "stop_s": at + duration})
            at += duration
        experience_schedules.append(("reverse", reversed_schedule))
    experience_variants = [{"label": (f"{'F' if direction == 'forward' else 'R'}{wait:g}s" if schedule else "fixed"),
                            "schedule": schedule, "wait_s": wait}
                           for direction, schedule in experience_schedules for wait in transfer_waits]
    if len(experience_variants) * len(condition_ids) > 20:
        raise ValueError("条件と経験方向・移送時間の組み合わせは20 run以内にしてください")
    if len(points) > 32:
        raise ValueError("境界場は32個以内にしてください")
    requested_duration = payload.get("durationS")
    if requested_duration is not None and (not np.isfinite(float(requested_duration)) or not 0.01 <= float(requested_duration) <= 120):
        raise ValueError("実行時間は0.01〜120秒で指定してください")
    boundaries = []
    width = float((stimulus.get("field") or {}).get("width_native", 2.0))
    for point in points:
        nx, ny = map(float, point["normal"])
        x, y = float(point["x"]), float(point["y"])
        if not all(np.isfinite(v) for v in (nx, ny, x, y)) or abs(np.hypot(nx, ny) - 1.0) > 1e-8 or width <= 0 or abs(x) > 30 or abs(y) > 30:
            raise ValueError("刺激境界の指定値が不正です")
        schedule = point.get("schedule") or [{"time": 0.0, "scale": 1.0}]
        if len(schedule) > 32 or not schedule or any(not np.isfinite(float(item["time"])) or not np.isfinite(float(item["scale"])) or float(item["time"]) < 0 or float(item["time"]) > 120 or float(item["scale"]) < 0 or float(item["scale"]) > 500 for item in schedule):
            raise ValueError("境界ごとの濃度変化は有効な時刻・倍率を32点以内で指定してください")
        if any(float(right["time"]) <= float(left["time"]) for left, right in zip(schedule, schedule[1:])):
            raise ValueError("各境界の濃度倍率は時刻順に指定してください")
        boundaries.append({"normal": [nx, ny], "boundary": nx * x + ny * y,
                           "width": width, "anchor": [x, y], "schedule": schedule})
    if is_field and not boundaries:
        raise ValueError("環境刺激には刺激境界を1つ以上配置してください")
    if not is_field and stimulus.get("kind") != "direct":
        raise ValueError("この刺激種別は現在GPU経路に未接続です")
    mod_args = module_args(module_ids, module_catalog)
    RESULTS.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    result_id = f"new_{stamp}_{os.urandom(3).hex()}"
    result_dir = RESULTS / result_id
    result_dir.mkdir()
    run_items = []
    run_specs = [(condition_id, variant) for variant in experience_variants for condition_id in condition_ids]
    baseline_condition = next((condition_id for condition_id in condition_ids
                               if "control" in Path(condition_id).name.lower()), condition_ids[0] if condition_ids else "")
    comparison_baselines = {}
    run_input_configs = {}
    salt_initial_conditions = {}
    for index, (condition_id, experience_variant) in enumerate(run_specs):
        experience_schedule = experience_variant["schedule"]
        transfer_wait_s = experience_variant["wait_s"]
        experience_label = experience_variant["label"]
        condition = selected_condition(condition_catalog[condition_id]) if condition_id else {}
        condition_duration, seed, input_name, salt_experience, test_params, vth_policy = condition_parameters(condition)
        duration = payload.get("durationS") or condition_duration
        if not duration and direct_events:
            duration = max(stop for event in direct_events for _, stop in event["intervals_s"])
        input_name = input_name or base_input
        if is_field and duration and any(float(item["time"]) > float(duration) for boundary in boundaries for item in boundary["schedule"]):
            raise ValueError("濃度倍率の時刻は実行時間以内に指定してください")
        srun = shutil.which("srun")
        if not srun:
            raise RuntimeError("Slurmのsrunが見つかりません。GPU runnerを計算ノードへ送れないため実行を中止しました")
        args = [srun, f"--jobid={slurm_job_id}", "--overlap", "--gres=gpu:1",
                "--ntasks=1", "--export=ALL", "--kill-on-bad-exit=1",
                "bash", str(RUN_SCRIPT), "--solver-backend", "gpu", "--gpu-vth-policy", vth_policy if vth_policy in {"base", "frozen"} else "frozen",
                "--input", input_name, "--seed", str(seed), "--out", str(result_dir / f"condition_{index + 1:02d}"),
                *mod_args]
        if duration:
            args.extend(["--duration-s", str(float(duration)), "--allow-truncated-preset"])
        if is_field:
            field_rows = [[*item["normal"], item["boundary"], item["width"]] for item in boundaries]
            args.extend(["--field-mode", "smooth_boundary", "--field-normal-x", str(boundaries[0]["normal"][0]),
                         "--field-normal-y", str(boundaries[0]["normal"][1]), "--field-boundary-native", str(boundaries[0]["boundary"]),
                         "--field-width-native", str(width), "--field-boundaries-json", json.dumps(field_rows),
                         "--field-schedules-json", json.dumps([item["schedule"] for item in boundaries])])
            gain = test_params.get("sensory_gain_pA", stimulus.get("gain_pA"))
            multiplier = stimulus.get("multiplier")
            if gain is not None:
                args.extend(["--sensory-gain-pA", str(float(gain))])
            if multiplier is not None and float(multiplier) != 1.0:
                args.extend(["--sensory-current-scale", str(float(multiplier)), "--allow-live-sensory-scale-diagnostic"])
            folders = {Path(module_catalog[module_id]["path"]).name for module_id in module_ids}
            salt_base = "Hiroki_2022_Salt_Context_Decoding" in folders
            if experience_schedule and not salt_base:
                raise ValueError("経験スケジュールにはHiroki塩モジュールを選択してください")
            salt_extensions = {"Vidal_Saez_2024_Multiscale_Salt", "Hironaka_Sumi_2025_ASER_AIY", "Matsumoto_2024_SMBD_Phase_Integration"}
            enabled_extensions = folders & salt_extensions
            if enabled_extensions and not salt_base:
                raise ValueError("塩の拡張モジュールにはHiroki基盤モジュールも選択してください")
            if salt_base:
                if salt_experience is None and not experience_schedule:
                    raise ValueError("塩経験モジュールにはNaCl_mMを持つ条件を選択してください")
                salt_options = payload.get("saltOptions") or {}
                include_ash = bool(salt_options.get("includeAshInput", False))
                if not include_ash:
                    if "--sensory-gain-pA" in args:
                        args[args.index("--sensory-gain-pA") + 1] = "0"
                    else:
                        args.extend(["--sensory-gain-pA", "0"])
                configured_experience = salt_experience if salt_experience is not None else experience_schedule[-1]["nacl_mM"]
                args.extend(["--salt-experience-mM", str(float(configured_experience))])
                contrast = test_params.get("field_concentration_contrast_scale", (stimulus.get("field") or {}).get("contrast_scale"))
                if contrast is not None:
                    args.extend(["--salt-concentration-contrast-scale", str(float(contrast))])
                initial_head = salt_options.get("initialHeadM")
                q_head = 0.0
                contrast_value = float(contrast if contrast is not None else 1.0)
                head_x, head_y = official_initial_head_native()
                for boundary in boundaries:
                    nx, ny = boundary["normal"]
                    signed = (nx * head_x + ny * head_y - boundary["boundary"]) / boundary["width"]
                    spatial_q = 1.0 / (1.0 + math.exp(-max(-60.0, min(60.0, signed))))
                    scale = float(boundary["schedule"][0]["scale"])
                    q_head = max(q_head, max(0.0, min(1.0, 0.5 + scale * (spatial_q - 0.5))))
                if initial_head in (None, ""):
                    initial_head = max(0.0, 50.0 + (q_head - 0.5) * 150.0 * contrast_value)
                initial_head = float(initial_head)
                if not np.isfinite(initial_head) or initial_head < 0:
                    raise ValueError("初期頭部NaCl濃度は0以上で指定してください")
                args.extend(["--salt-initial-head-mM", str(initial_head), "--salt-initial-q", str(q_head)])
                salt_initial_conditions[f"{experience_label}::{condition_id or 'default'}"] = {
                    "headPositionNative": [head_x, head_y], "q": q_head,
                    "nacl_mM": initial_head,
                }
                if salt_options.get("experienceIndependent"):
                    args.append("--salt-experience-independent")
                if experience_schedule:
                    schedule_path = result_dir / f"experience-schedule-{index + 1:02d}.json"
                    schedule_path.write_text(json.dumps(experience_schedule, ensure_ascii=False), encoding="utf-8")
                    args.extend(["--salt-experience-schedule-json", str(schedule_path),
                                 "--salt-transfer-wait-s", str(transfer_wait_s),
                                 "--salt-experience-source", experience_source])
                if "Vidal_Saez_2024_Multiscale_Salt" in enabled_extensions:
                    args.append("--salt-vidal-module")
                if "Hironaka_Sumi_2025_ASER_AIY" in enabled_extensions:
                    args.append("--salt-hironaka-module")
                if "Matsumoto_2024_SMBD_Phase_Integration" in enabled_extensions:
                    args.append("--salt-matsumoto-module")
                if salt_options.get("contextOnlyOff") or condition.get("history_dependent_state_enabled") is False:
                    args.append("--salt-history-off")
        else:
            if any(Path(module_catalog[module_id]["path"]).name in {"Tanimoto_2017_Temporal_Odor_Avoidance", "Cheng_2021_AWB_Intensity_Transduction", "Hiroki_2022_Salt_Context_Decoding", "Vidal_Saez_2024_Multiscale_Salt", "Hironaka_Sumi_2025_ASER_AIY", "Matsumoto_2024_SMBD_Phase_Integration"} for module_id in module_ids):
                raise ValueError("選択したモジュールは環境場刺激が必要です")
            if any(Path(module_catalog[module_id]["path"]).name in {"Tanimoto_2017_Temporal_Odor_Avoidance", "Cheng_2021_AWB_Intensity_Transduction"} for module_id in module_ids):
                raise ValueError("選択したモジュールは環境場刺激が必要です")
            if direct_events:
                direct_path = result_dir / "direct-stimulus.json"
                direct_path.write_text(json.dumps({"id": stimulus_id, "name": stimulus.get("name"),
                                                   "kind": "direct", "events": direct_events}, ensure_ascii=False), encoding="utf-8")
                args.extend(["--direct-stimulus-json", str(direct_path)])
        run_id = f"{experience_label}::{condition_id or 'default'}"
        run_input_configs[run_id] = {
            "startingInput": input_name,
            "environmentAshInputEnabled": bool(salt_options.get("includeAshInput", False)) if is_field and salt_base else bool(is_field),
        }
        env = os.environ.copy()
        completed = subprocess.run(args, cwd=ROOT, text=True, capture_output=True, env=env)
        if completed.returncode:
            stderr = completed.stderr or ""
            stdout = completed.stdout or ""
            (result_dir / f"runner_{index + 1:02d}.stderr.log").write_text(stderr, encoding="utf-8")
            if stdout:
                (result_dir / f"runner_{index + 1:02d}.stdout.log").write_text(stdout, encoding="utf-8")
            detail = stderr or stdout or "runner returned a non-zero exit status without output"
            if len(detail) > 4800:
                detail = detail[:1800] + "\n…中略…\n" + detail[-2800:]
            detail += f"\n詳細ログ: {result_dir / f'runner_{index + 1:02d}.stderr.log'}"
            raise RuntimeError(f"GPU実行に失敗しました。{detail}")
        output = result_dir / f"condition_{index + 1:02d}"
        manifest = load_json(output / "run_manifest.json")
        comparison_baselines[run_id] = f"{experience_label}::{baseline_condition or 'default'}"
        run_label = f"{experience_label} · {Path(condition_id).name if condition_id else stimulus_id}"
        run_items.append((run_id, run_label,
                          output / "timeseries.npz", output / "run_manifest.json", condition))
    metadata = {"stimulusId": stimulus_id, "stimulationIds": resolved_stimulus_ids, "conditionIds": condition_ids,
                "moduleIds": module_ids, "boundaries": boundaries, "slurmJobId": slurm_job_id,
                "comparisonSet": result_id,
                "comparisonBaselineIds": comparison_baselines,
                "runInputConfigs": run_input_configs,
                "saltInitialConditions": salt_initial_conditions,
                "experienceVariants": experience_variants,
                "experienceSource": experience_source if experience_schedule else "configured",
                "initialBody": "official constructor; zero offset; zero degrees"}
    recording = make_recording(run_items, paper, neurons, stimulus_id, stimulus, module_ids, module_catalog, condition_ids, metadata)
    recording["title"] = result_id
    replay_path = result_dir / "replay.json"
    replay_path.write_text(json.dumps(recording, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return {"recording": recording, "resultId": result_id}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DIST), **kwargs)

    def do_GET(self):
        if self.path == "/api/results":
            RESULTS.mkdir(parents=True, exist_ok=True)
            items = [{"id": path.name, "label": path.name} for path in sorted(RESULTS.iterdir()) if path.is_dir() and (path / "replay.json").is_file()]
            body = json.dumps(items, ensure_ascii=False).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body); return
        match = re.fullmatch(r"/api/result/([A-Za-z0-9_-]+)", unquote(self.path))
        if match:
            path = RESULTS / match.group(1) / "replay.json"
            if path.is_file():
                body = path.read_bytes(); self.send_response(200); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body); return
            self.send_error(404); return
        if self.path.startswith("/api/"):
            self.send_error(404); return
        return super().do_GET()

    def do_POST(self):
        if self.path != "/api/run":
            self.send_error(404); return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 1_000_000:
                raise ValueError("設定データが大きすぎます")
            payload = json.loads(self.rfile.read(length))
            if not GPU_LOCK.acquire(blocking=False):
                raise RuntimeError("GPU実行中です。完了後にもう一度実行してください")
            try:
                result = execute(payload)
            finally:
                GPU_LOCK.release()
            body, status = json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode(), 200
        except Exception as error:
            body, status = json.dumps({"error": str(error)}, ensure_ascii=False).encode(), 400
        self.send_response(status); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5173"))
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError:
        server = ThreadingHTTPServer(("127.0.0.1", port + 1), Handler)
    print(f"YAMINABE local GPU viewer: http://127.0.0.1:{server.server_port}/")
    server.serve_forever()
