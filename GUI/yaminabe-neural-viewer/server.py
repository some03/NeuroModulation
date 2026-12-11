#!/usr/bin/env python3
"""Local GUI + bounded API for running the official GPU PPC simulation."""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from fundamental.worm.run_config import (effective_config_fingerprint, expand_experience_variants,
    resolve_run_configs, runner_arguments)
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


def resolve_gui_configs(payload, module_catalog, condition_catalog, stim_catalog):
    """GUI preflight and execution share this same pure resolver path."""
    condition_ids = payload.get("conditionIds") or []
    if len(condition_ids) > 20 or any(value not in condition_catalog for value in condition_ids):
        raise ValueError("選択した条件がカタログにありません（最大20件）")
    selected_stimulus_id = payload.get("stimulusId")
    if selected_stimulus_id is not None and selected_stimulus_id not in stim_catalog:
        raise ValueError("選択した刺激がカタログにありません")
    overrides = dict(payload.get("overrides") or {})
    # An untouched selector is only a displayed default; the condition's stimulation remains authoritative.
    if selected_stimulus_id is not None:
        overrides["stimulus_id"] = selected_stimulus_id
    if payload.get("seedList") is not None:
        overrides["seeds"] = payload["seedList"]
    if payload.get("durationS") is not None:
        overrides["duration_s"] = float(payload["durationS"])
    if "moduleIds" in payload:
        overrides["module_ids"] = [Path(module_catalog[item]["path"]).name for item in payload["moduleIds"]]
    salt = payload.get("saltOptions") or {}
    if salt:
        if "includeAshInput" in salt:
            overrides["environment_ash_enabled"] = bool(salt["includeAshInput"])
        if salt.get("initialHeadM") not in (None, ""):
            overrides["salt_initial_head_mM"] = float(salt["initialHeadM"])
        if "experienceIndependent" in salt:
            overrides["salt_experience_independent"] = bool(salt["experienceIndependent"])
        if "contextOnlyOff" in salt:
            overrides["salt_history_off"] = bool(salt["contextOnlyOff"])
        if "experienceSource" in salt:
            overrides["salt_experience_source"] = salt["experienceSource"]
        if "experienceSchedule" in salt:
            overrides["salt_experience_schedule"] = [
                {"start_s": item.get("startS"), "stop_s": item.get("stopS"),
                 "nacl_mM": item.get("naclM"), "food_present": item.get("foodPresent")}
                for item in salt["experienceSchedule"]]
        if "transferWaitsS" in salt:
            overrides["salt_transfer_waits_s"] = salt["transferWaitsS"]
        elif "transferWaitS" in salt:
            overrides["salt_transfer_waits_s"] = [salt["transferWaitS"]]
        if "reverseExperience" in salt:
            overrides["salt_reverse_experience"] = bool(salt["reverseExperience"])
    ids = [condition_catalog[item]["path"] for item in condition_ids]
    if not ids: ids = [None]
    resolved = resolve_run_configs(ids, overrides, project_root=ROOT)
    resolved_stimuli = {config.get("stimulus_id") for config in resolved["conditions"] if config.get("stimulus_id")}
    if selected_stimulus_id is not None:
        resolved_stimuli = {selected_stimulus_id}
    if not resolved_stimuli:
        raise ValueError("刺激を条件JSONで指定するか、GUIで選択してください")
    if len(resolved_stimuli) != 1:
        raise ValueError("比較する条件でstimulation_idが異なります。共通の刺激を明示してください")
    stimulus_id = next(iter(resolved_stimuli))
    if stimulus_id not in stim_catalog:
        raise ValueError(f"刺激IDがGUIカタログにありません: {stimulus_id}")
    stimulus = stim_catalog[stimulus_id].get("data") or {}
    is_field = stimulus.get("kind") == "environment_to_sensory_current" or str(stimulus.get("kind", "")).startswith("environmental_")
    points = payload.get("stimulusPoints") or []
    if is_field:
        if not points:
            raise ValueError("環境刺激には刺激境界を1つ以上配置してください")
        overrides["field_anchors"] = points
        # Keep the selected stimulation definition's spatial width. This makes
        # GUI-placed boundaries use the same field profile as saved experiments.
        if "sensoryGainPA" in salt:
            overrides["sensory_gain_pA"] = float(salt["sensoryGainPA"])
        resolved = resolve_run_configs(ids, overrides, project_root=ROOT)
    for gui_id, config in zip(condition_ids or [None], resolved["conditions"]):
        if config["solver_backend"] != "gpu":
            raise ValueError("GUIはGPU実行のみ対応です。条件のCPU指定を保ったため実行できません。GPUへ変更する場合は明示的にsolver_backend=gpuを上書きしてください")
        if config.get("duration_s") is not None and not 0.01 <= float(config["duration_s"]) <= 120:
            raise ValueError("GUIの実行時間は0.01〜120秒で指定してください")
        folders = {Path(module_catalog[module_id]["path"]).name for module_id in config.get("module_ids", [])}
        salt_base = "Hiroki_2022_Salt_Context_Decoding" in folders
        salt_extensions = {"Vidal_Saez_2024_Multiscale_Salt", "Hironaka_Sumi_2025_ASER_AIY",
                           "Matsumoto_2024_SMBD_Phase_Integration"}
        if (config.get("salt_experience_schedule") or config.get("salt_experience_mM") is not None) and not salt_base:
            raise ValueError("塩経験条件にはHiroki塩モジュールを選択してください")
        if folders & salt_extensions and not salt_base:
            raise ValueError("塩の拡張モジュールにはHiroki基盤モジュールも選択してください")
        if not is_field and folders & (salt_extensions | {"Hiroki_2022_Salt_Context_Decoding",
                "Tanimoto_2017_Temporal_Odor_Avoidance", "Cheng_2021_AWB_Intensity_Transduction"}):
            raise ValueError("選択したモジュールは環境場刺激が必要です")
        # Resolve every runner-facing option during preflight, before Slurm/GPU use.
        runner_arguments(dict(config, seed=config["seeds"][0]))
        config["gui_condition_id"] = gui_id or ""
    resolved["condition_ids"] = condition_ids
    return resolved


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
            static_input_max = json_numeric(np.max(np.abs(series["input_current_pA"]), axis=1))
            sensory = np.asarray(series["sensory_current_pA"], dtype=float)
            sensory_input_max = json_numeric(np.max(np.abs(sensory), axis=1) if sensory.ndim == 2 else np.abs(sensory))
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
               "inputs": inputs, "staticInputMaxPA": static_input_max, "sensoryInputMaxPA": sensory_input_max, "response": response, "muscles": muscles, "body": body, "controller": {"state": "unused"},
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
        run_input = metadata.get("runInputConfigs", {}).get(run_id, {})
        field_data = run_input.get("field") or metadata.get("boundaries")
        if field_data:
            run["field"] = {"boundaries": field_data, "schedule": metadata.get("schedule", [])}
        runs.append(run)
    anatomy = dict(paper["anatomy"], nuclei=[{**row, "bodyFraction": body_fraction(row["position"], paper["anatomy"]["centerline"])}
                                               for row in paper["anatomy"]["nuclei"] if row["id"] in cell_ids])
    modules = [{"id": "external-input", "label": "静的入力（環境感覚電流は別系列）", "targets": [],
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
    resolved_set = resolve_gui_configs(payload, module_catalog, condition_catalog, stim_catalog)
    module_ids = list(dict.fromkeys(module_id for config in resolved_set["conditions"]
                                   for module_id in config.get("module_ids", [])))
    slurm_job_id = str(payload.get("slurmJobId") or "").strip()
    if not re.fullmatch(r"[0-9]{1,12}", slurm_job_id):
        raise ValueError("GPUジョブIDを入力してください")
    stimulus_id = payload.get("stimulusId") or next((config.get("stimulus_id") for config in resolved_set["conditions"]
                                                       if config.get("stimulus_id")), None)
    if stimulus_id not in stim_catalog:
        raise ValueError("刺激を選択してください")
    stimulus = stim_catalog[stimulus_id].get("data") or {}
    resolved_stimulus_ids = resolved_set["conditions"][0].get("stimulation_ids") or [stimulus_id]
    condition_ids = payload.get("conditionIds") or []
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
    variants_by_condition = {config.get("gui_condition_id") or "": expand_experience_variants(config)
                             for config in resolved_set["conditions"]}
    experience_variants = [variant for variants in variants_by_condition.values() for variant in variants]
    if sum(len(variants) for variants in variants_by_condition.values()) > 20:
        raise ValueError("条件と経験方向・移送時間の組み合わせは20 run以内にしてください")
    if sum(len(variants_by_condition[config.get("gui_condition_id") or ""]) * len(config["seeds"])
           for config in resolved_set["conditions"]) > 20:
        raise ValueError("条件×seed×経験比較は20 run以内にしてください")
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
    if resolved_set["conditions"][0].get("field_boundaries"):
        config = resolved_set["conditions"][0]
        schedules = config.get("field_schedules") or []
        anchors = config.get("field_anchors") or []
        boundaries = [{"normal": [row[0], row[1]], "boundary": row[2], "width": row[3],
                       "anchor": ([anchors[index]["x"], anchors[index]["y"]] if index < len(anchors) else None),
                       "schedule": schedules[index] if index < len(schedules) else [{"time": 0.0, "scale": 1.0}]}
                      for index, row in enumerate(config["field_boundaries"])]
    if is_field and not boundaries:
        raise ValueError("環境刺激には刺激境界を1つ以上配置してください")
    if not is_field and stimulus.get("kind") != "direct":
        raise ValueError("この刺激種別は現在GPU経路に未接続です")
    RESULTS.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    result_id = f"new_{stamp}_{os.urandom(3).hex()}"
    result_dir = RESULTS / result_id
    result_dir.mkdir()
    run_items = []
    run_specs = [(config.get("gui_condition_id") or "", variant, seed, config)
                 for config in resolved_set["conditions"]
                 for variant in variants_by_condition[config.get("gui_condition_id") or ""]
                 for seed in config["seeds"]]
    baseline_condition = next((condition_id for condition_id in condition_ids
                               if "control" in Path(condition_id).name.lower()), condition_ids[0] if condition_ids else "")
    comparison_baselines = {}
    run_input_configs = {}
    salt_initial_conditions = {}
    for index, (condition_id, experience_variant, resolved_seed, config) in enumerate(run_specs):
        experience_schedule = experience_variant["schedule"]
        transfer_wait_s = experience_variant["wait_s"]
        experience_label = experience_variant["label"]
        experience_source = config.get("salt_experience_source", "acquired")
        exp_config = config.get("experience", {})
        test_params = exp_config.get("test", {}) if isinstance(exp_config, dict) else {}
        salt_experience = exp_config.get("NaCl_mM") if isinstance(exp_config, dict) else None
        duration, seed = config.get("duration_s"), resolved_seed
        input_name, vth_policy = config["input"], config["vth_policy"]
        run_modules = config.get("module_ids", [])
        run_direct_events = config.get("direct_stimulus_events", [])
        if not duration and run_direct_events:
            duration = max(stop for event in run_direct_events for _, stop in event["intervals_s"])
        if is_field and duration and any(float(item["time"]) > float(duration) for boundary in boundaries for item in boundary["schedule"]):
            raise ValueError("濃度倍率の時刻は実行時間以内に指定してください")
        srun = shutil.which("srun")
        if not srun:
            raise RuntimeError("Slurmのsrunが見つかりません。GPU runnerを計算ノードへ送れないため実行を中止しました")
        effective_run_config = dict(config, seed=seed, seeds=[seed],
                                    salt_experience_schedule=experience_schedule,
                                    salt_transfer_wait_s=transfer_wait_s,
                                    salt_transfer_waits_s=[], salt_reverse_experience=False,
                                    experience_variant_label=experience_label)
        args = [srun, f"--jobid={slurm_job_id}", "--overlap", "--gres=gpu:1",
                "--ntasks=1", "--export=ALL", "--kill-on-bad-exit=1",
                "bash", str(RUN_SCRIPT), "--overrides-json", json.dumps({
                    key: effective_run_config[key] for key in ("module_ids", "environment_ash_enabled", "salt_experience_schedule")
                }), *runner_arguments(effective_run_config), "--out", str(result_dir / f"condition_{index + 1:02d}")]
        if duration: args.append("--allow-truncated-preset")
        if is_field:
            folders = {Path(module_catalog[module_id]["path"]).name for module_id in run_modules}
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
                include_ash = bool(config.get("environment_ash_enabled", True))
                if not include_ash:
                    if "--sensory-gain-pA" in args:
                        args[args.index("--sensory-gain-pA") + 1] = "0"
                    else:
                        args.extend(["--sensory-gain-pA", "0"])
                configured_experience = salt_experience if salt_experience is not None else experience_schedule[-1]["nacl_mM"]
                if "--salt-experience-mM" not in args:
                    args.extend(["--salt-experience-mM", str(float(configured_experience))])
                contrast = config.get("salt_concentration_contrast_scale")
                if contrast is not None and "--salt-concentration-contrast-scale" not in args:
                    args.extend(["--salt-concentration-contrast-scale", str(float(contrast))])
                initial_head = config.get("salt_initial_head_mM")
                q_head = float(config.get("salt_initial_q", 0.5))
                contrast_value = float(contrast if contrast is not None else 1.0)
                head_x, head_y = official_initial_head_native()
                if config.get("sources", {}).get("salt_initial_head_mM") == "common_default":
                    initial_head = max(0.0, 50.0 + (q_head - 0.5) * 150.0 * contrast_value)
                initial_head = float(initial_head)
                if not np.isfinite(initial_head) or initial_head < 0:
                    raise ValueError("初期頭部NaCl濃度は0以上で指定してください")
                for flag, value in (("--salt-initial-head-mM", initial_head), ("--salt-initial-q", q_head)):
                    if flag in args: args[args.index(flag) + 1] = str(value)
                    else: args.extend([flag, str(value)])
                salt_initial_conditions[f"{experience_label}::{condition_id or 'default'}"] = {
                    "headPositionNative": [head_x, head_y], "q": q_head,
                    "nacl_mM": initial_head,
                }
                if config.get("salt_experience_independent") and "--salt-experience-independent" not in args:
                    args.append("--salt-experience-independent")
                if experience_schedule:
                    schedule_path = result_dir / f"experience-schedule-{index + 1:02d}.json"
                    schedule_path.write_text(json.dumps(experience_schedule, ensure_ascii=False), encoding="utf-8")
                    args.extend(["--salt-experience-schedule-json", str(schedule_path),
                                 "--salt-transfer-wait-s", str(transfer_wait_s),
                                 "--salt-experience-source", experience_source])
                if "Vidal_Saez_2024_Multiscale_Salt" in enabled_extensions and "--salt-vidal-module" not in args:
                    args.append("--salt-vidal-module")
                if "Hironaka_Sumi_2025_ASER_AIY" in enabled_extensions and "--salt-hironaka-module" not in args:
                    args.append("--salt-hironaka-module")
                if "Matsumoto_2024_SMBD_Phase_Integration" in enabled_extensions and "--salt-matsumoto-module" not in args:
                    args.append("--salt-matsumoto-module")
                if config.get("salt_history_off"):
                    args.append("--salt-history-off")
        else:
            if any(Path(module_catalog[module_id]["path"]).name in {"Tanimoto_2017_Temporal_Odor_Avoidance", "Cheng_2021_AWB_Intensity_Transduction", "Hiroki_2022_Salt_Context_Decoding", "Vidal_Saez_2024_Multiscale_Salt", "Hironaka_Sumi_2025_ASER_AIY", "Matsumoto_2024_SMBD_Phase_Integration"} for module_id in run_modules):
                raise ValueError("選択したモジュールは環境場刺激が必要です")
            if any(Path(module_catalog[module_id]["path"]).name in {"Tanimoto_2017_Temporal_Odor_Avoidance", "Cheng_2021_AWB_Intensity_Transduction"} for module_id in run_modules):
                raise ValueError("選択したモジュールは環境場刺激が必要です")
        if run_direct_events:
            direct_path = result_dir / f"direct-stimulus-{index + 1:02d}.json"
            direct_path.write_text(json.dumps({"id": stimulus_id, "name": stimulus.get("name"),
                                               "kind": "direct", "events": run_direct_events}, ensure_ascii=False), encoding="utf-8")
            args.extend(["--direct-stimulus-json", str(direct_path)])
        run_id = f"{experience_label}::{condition_id or 'default'}"
        run_input_configs[run_id] = {
            "startingInput": input_name,
            "environmentAshInputEnabled": (config.get("sensory_gain_pA", 0.0) > 0) if is_field else False,
            "experienceVariant": experience_label,
            "transferWaitS": transfer_wait_s,
            "experienceSchedule": experience_schedule,
            "experienceSource": experience_source,
            "field": [{"normal": [row[0], row[1]], "boundary": row[2], "width": row[3],
                       "anchor": ([config["field_anchors"][index]["x"], config["field_anchors"][index]["y"]]
                                  if index < len(config.get("field_anchors", [])) else None),
                       "schedule": (config.get("field_schedules", [])[index]
                                    if index < len(config.get("field_schedules", [])) else [{"time": 0.0, "scale": 1.0}])}
                      for index, row in enumerate(config.get("field_boundaries", []))],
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
        manifest["condition_id"] = condition_id or None
        manifest["condition_path"] = config.get("condition_path")
        manifest["condition_sha256"] = config.get("condition_sha256")
        actual = manifest.get("effective_config", {})
        compared = ("input", "duration_s", "sensory_gain_pA", "field_mode", "module_ids", "seed")
        differences = {key: {"expected": effective_run_config.get(key), "actual": actual.get(key)}
                       for key in compared if actual.get(key) != effective_run_config.get(key)}
        for key, expected, observed in (
                ("recorded_start_input", effective_run_config["input"], manifest.get("condition")),
                ("recorded_duration_s", effective_run_config["duration_s"], manifest.get("duration_s")),
                ("recorded_seed", seed, manifest.get("seed"))):
            if expected != observed:
                differences[key] = {"expected": expected, "actual": observed}
        field_record = manifest.get("environment_field") or {}
        if effective_run_config["field_mode"] == "smooth_boundary":
            if field_record.get("gain_pA") != effective_run_config["sensory_gain_pA"]:
                differences["recorded_environment_gain"] = {"expected": effective_run_config["sensory_gain_pA"], "actual": field_record.get("gain_pA")}
        audit = {"gui_request": payload, "resolved_config": effective_run_config,
                 "runner_arguments": args, "differences": differences, "passed": not differences}
        (output / "condition_consistency.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if differences:
            raise RuntimeError("実行manifestと要求条件が一致しません: " + json.dumps(differences, ensure_ascii=False))
        manifest["config_resolver_version"] = resolved_set.get("resolver_version")
        manifest["config_resolver_sha256"] = config.get("resolver_sha256")
        manifest["comparison_seed"] = seed
        manifest["compare_with"] = [f"{experience_label}::{other or 'default'}" for other in condition_ids if other != condition_id]
        (output / "run_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        comparison_baselines[run_id] = f"{experience_label}::{baseline_condition or 'default'}"
        run_label = f"{experience_label} · {Path(condition_id).name if condition_id else stimulus_id}"
        run_items.append((run_id, run_label,
                          output / "timeseries.npz", output / "run_manifest.json", config))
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
        if self.path not in {"/api/run", "/api/resolve"}:
            self.send_error(404); return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 1_000_000:
                raise ValueError("設定データが大きすぎます")
            payload = json.loads(self.rfile.read(length))
            if self.path == "/api/resolve":
                catalogs = load_catalogs()
                result = resolve_gui_configs(payload, catalogs[0], catalogs[1], catalogs[2])
            else:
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
