"""Pure-Python condition normalization and effective run configuration.

This module deliberately has no imports from Julia, CUDA, Slurm or the GUI.
It is the single source for condition/override precedence and seed expansion.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RESOLVER_VERSION = "1.0"
DEFAULTS: dict[str, Any] = {
    "solver_backend": "gpu", "vth_policy": "frozen", "input": "gentle_posterior_touch",
    "solver_body_path": "existing PPC body path",
    "duration_s": None, "dt_s": 0.01,
    "tolerances": {"rtol_nv": 5e-6, "atol_nv": 1e-3, "rtol_body": 2.5e-6, "atol_body": 1e-3},
    "protocol": "none", "protocol_start_s": 4.0, "sensory_gain_pA": 5.0,
    "sensory_current_scale": 1.0, "sensory_threshold_mode": "include",
    "field_mode": "none", "field_width_native": 2.0, "field_boundary_native": 0.0,
    "field_normal_x": -1.0, "field_normal_y": 0.0, "module_ids": [],
    "field_boundaries": [], "field_anchors": [], "field_schedule": [], "field_schedules": [],
    "direct_stimulus_events": [], "stimulus_id": None, "initial_state": None, "experience": {},
    "variant_id": None,
    "stimulation_ids": [], "stimulation_definition": {}, "module_parameters": {},
    "environment_ash_enabled": True,
    "allow_truncated_preset": False, "sensory_adapter": "native", "sensory_replay_npz": None,
    "allow_live_sensory_scale_diagnostic": False, "tanimoto_awb_current_scale": 1.0,
    "record_sensory_pathway_currents": False, "direct_stimulus_profile": None, "riv_side": "bilateral",
    "salt_experience_mM": None, "salt_concentration_contrast_scale": 1.0,
    "salt_history_off": False, "salt_experience_independent": False,
    "salt_experience_schedule": [], "salt_transfer_wait_s": 0.0,
    "salt_transfer_waits_s": [], "salt_reverse_experience": False,
    "salt_experience_source": "acquired", "salt_initial_head_mM": 50.0, "salt_initial_q": 0.5,
}
COMPUTE_EXCLUDE = {"output", "out", "slurm_job_id", "display", "display_settings", "job_id", "compare_conditions"}
INPUTS = {"no_input", "gentle_posterior_touch", "gentle_anterior_touch", "harsh_posterior_touch", "harsh_anterior_touch"}
ALIASES = {
    "M1": "Zou_2018_Decoding_Sensory_Input_by_Two_Glutamate_Receptors",
    "M1_Zou2018_ASH_AIB": "Zou_2018_Decoding_Sensory_Input_by_Two_Glutamate_Receptors",
    "avr14": "AVR14_AIB_RIM_Disinhibition", "twk40": "AVA_TWK40_Leak_Hypothesis",
    "nmr1": "NMR1_AVA_Slow_Current_Hypothesis", "rim_state": "RIM_State_Dependent_Locomotion_Hypothesis",
}


class ConfigError(ValueError):
    pass


def resolve_stimulation_definition(stimulation_id: str, *, project_root: Path | str = PROJECT_ROOT) -> dict:
    """Resolve stimulus IDs and combine_with links from the authoritative stimulation registry."""
    root = Path(project_root)
    index_path = root / "stimulation/worm.json"
    if not index_path.is_file(): raise ConfigError("stimulation/worm.jsonがありません")
    index = json.loads(index_path.read_text(encoding="utf-8"))
    entries = {item["id"]: item for item in index.get("stimulations", [])}
    visited, ids, definitions = set(), [], []
    def visit(item_id):
        if item_id in visited: return
        visited.add(item_id)
        item = entries.get(item_id)
        if not item: raise ConfigError(f"stimulation IDが登録されていません: {item_id}")
        definition_path = (root / item["condition_file"]).resolve()
        if root not in definition_path.parents or not definition_path.is_file():
            raise ConfigError(f"stimulation condition_fileがありません: {item_id}")
        definition = json.loads(definition_path.read_text(encoding="utf-8"))
        ids.append(item_id)
        for child in definition.get("combine_with", []): visit(child)
        definitions.append({"index": item, "definition": definition, "path": str(definition_path),
                            "sha256": _sha(definition_path.read_bytes())})
    visit(stimulation_id)
    presets = [row["definition"].get("stimulus_id", row["index"]["id"]) for row in definitions
               if row["definition"].get("origin") == "official_preset" and row["definition"].get("stimulus_id", row["index"]["id"]) in INPUTS]
    if len(set(presets)) > 1: raise ConfigError("複数の公式開始presetが結合されています")
    events = []
    fields = []
    for row in definitions:
        definition = row["definition"]
        if definition.get("kind") == "direct" and definition.get("origin") != "official_preset" and definition.get("intervals_s"):
            events.append({"id": definition.get("stimulus_id", row["index"]["id"]),
                           "targets": definition.get("targets", []),
                           "intervals_s": definition["intervals_s"], "source": definition.get("source", definition.get("origin"))})
        if definition.get("kind", "").startswith("environment"):
            fields.append({"stimulus_id": row["index"]["id"], "kind": definition.get("kind"),
                           "gain_pA": definition.get("gain_pA"), "multiplier": definition.get("multiplier", 1.0),
                           "field": definition.get("field"), "adaptation": definition.get("adaptation"),
                           "targets": definition.get("targets"), "path": row["path"], "sha256": row["sha256"]})
    return {"stimulation_id": stimulation_id, "stimulation_ids": ids,
            "preset_input": presets[0] if presets else None, "direct_stimulus_events": events,
            "environment": fields, "definitions": definitions,
            "index_sha256": _sha(index_path.read_bytes())}


def _preset_duration_s(input_id: str, root: Path) -> float | None:
    preset_id = "gentle_posterior_touch" if input_id == "no_input" else input_id
    path = root / "stimulation" / "worm" / preset_id / "condition.json"
    if not path.is_file(): return None
    definition = json.loads(path.read_text(encoding="utf-8"))
    samples, dt = definition.get("array_samples"), definition.get("dt_s")
    if isinstance(samples, int) and isinstance(dt, (int, float)) and samples > 0 and math.isfinite(dt) and dt > 0:
        return (samples - 1) * dt
    return None


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def effective_config_fingerprint(config: dict, seed: int | None = None) -> str:
    """Hash only settings that affect a scientific run, with its selected seed."""
    excluded = COMPUTE_EXCLUDE | {"sources", "overrides", "condition_path", "condition_sha256",
                                  "condition_id", "seed", "seeds", "runs", "effective_config_sha256",
                                  "resolver_sha256", "resolver_version", "experience_variant_label"}
    scientific = {key: value for key, value in config.items() if key not in excluded}
    if seed is not None:
        scientific["seed"] = seed
    return _sha(_canonical(scientific))


def _put(target: dict, sources: dict, key: str, value: Any, source: str) -> None:
    if value is None:
        return
    if key in target and target[key] != value and sources.get(key, "").startswith("condition"):
        raise ConfigError(f"条件内の別名が矛盾しています: {key} ({sources[key]} と {source})")
    target[key], sources[key] = value, source


def _module_ids(value: Any, registry: dict[str, str]) -> list[str]:
    if value is None:
        return []
    if isinstance(value, dict):
        value = [key for key, state in value.items() if state is True or (isinstance(state, dict) and state.get("enabled") is True)]
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise ConfigError("module_ids/modules は文字列の配列または明示的な有効状態の辞書で指定してください")
    result = []
    for item in value:
        item = ALIASES.get(item, item)
        resolved = registry.get(item, item if item in registry.values() else None)
        if resolved is None:
            raise ConfigError(f"未登録のモジュールIDです: {item}")
        if resolved not in result:
            result.append(resolved)
    return result


def _module_registry(root: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    base = root / "module" / "worm"
    if base.is_dir():
        for path in base.glob("*/module.json"):
            try:
                doc = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            folder = path.parent.name
            result[folder] = folder
            mid = doc.get("module_id")
            if isinstance(mid, str):
                result[mid] = folder
    for alias, canonical in ALIASES.items():
        result.setdefault(alias, canonical)
    return result


def _condition_values(doc: dict, module_registry: dict[str, str]) -> tuple[dict, dict]:
    values: dict[str, Any] = {}
    sources: dict[str, str] = {}
    def add(key, value, loc):
        _put(values, sources, key, value, f"condition:{loc}")

    # Versioned and legacy run blocks; historical recorded_run_manifest is intentionally excluded.
    for block_name in ("run", "test", "run_settings", "simulation", "settings"):
        block = doc.get(block_name)
        if isinstance(block, dict):
            for key in ("seed", "seeds", "duration_s", "dt_s", "solver_backend", "vth_policy", "gpu_vth_policy", "initial_state", "tolerances"):
                if key in block:
                    canonical = {"gpu_vth_policy": "vth_policy"}.get(key, key)
                    add(canonical, block[key], f"{block_name}.{key}")
    for key in ("seed", "seeds", "duration_s", "dt_s", "initial_state", "solver_backend", "vth_policy", "gpu_vth_policy"):
        if key in doc:
            canonical = "vth_policy" if key == "gpu_vth_policy" else key
            add(canonical, doc[key], key)
    for key in ("stimulus_id", "stimulation_id"):
        if isinstance(doc.get(key), str): add("stimulus_id", doc[key], key)
    for key in ("protocol", "protocol_start_s", "sensory_gain_pA", "sensory_current_scale", "sensory_threshold_mode",
                "field_mode", "field_width_native", "field_boundary_native", "field_normal_x", "field_normal_y",
                "field_boundaries", "field_anchors", "field_schedule", "field_schedules", "allow_truncated_preset"):
        if key in doc: add(key, doc[key], key)
    if "start_input" in doc:
        known_start_inputs = {
            "official gentle posterior preset": "gentle_posterior_touch",
            "official gentle posterior preset unchanged": "gentle_posterior_touch",
            "official gentle posterior preset unchanged, used as forward-start input": "gentle_posterior_touch",
            "official gentle posterior preset (PLML/PLMR), unmodified": "gentle_posterior_touch",
            "official gentle anterior preset": "gentle_anterior_touch",
        }
        value = doc["start_input"]
        if value in known_start_inputs: add("input", known_start_inputs[value], "start_input")

    solver = doc.get("solver")
    model = doc.get("model")
    if isinstance(solver, str):
        solver_map = {
            "CPU": "cpu", "CPU CVODE_BDF neural; CPU Tsit5 body and PPC coupling": "cpu",
            "GPU CUDA neural Tsit5; CPU body Tsit5 and PPC coupling": "gpu",
            "GPU neural / CPU body PPC": "gpu", "GPU CUDA Tsit5": "gpu", "gpu": "gpu",
        }
        if solver not in solver_map: raise ConfigError(f"未対応のsolver指定です: {solver}")
        add("solver_backend", solver_map[solver], "solver")
    for block_name, block in (("solver", solver), ("model", model)):
        if isinstance(block, dict):
            if block_name == "solver" and "body" in block:
                if block["body"] != "existing PPC body path":
                    raise ConfigError(f"この実行経路に未対応のbody solverです: {block['body']}")
                add("solver_body_path", block["body"], "solver.body")
            if block_name == "solver" and "neural" in block:
                neural = block["neural"]
                neural_map = {"GPU CUDA Tsit5": "gpu", "CPU CVODE_BDF": "cpu", "CPU CVODE_BDF neural": "cpu"}
                if neural not in neural_map:
                    raise ConfigError(f"未対応のneural solverです: {neural}")
                add("solver_backend", neural_map[neural], "solver.neural")
            for key, dest in (("backend", "solver_backend"), ("solver_backend", "solver_backend"), ("vth", "vth_policy"), ("vth_policy", "vth_policy")):
                if key in block:
                    value = block[key]
                    if dest == "vth_policy" and value == "base; fixed across conditions": value = "base"
                    if dest == "vth_policy" and value not in {"base", "frozen"}:
                        raise ConfigError(f"未対応のVth方式です: {block_name}.{key}={value}")
                    if dest == "solver_backend" and value not in {"cpu", "gpu"}:
                        raise ConfigError(f"未対応のsolver backendです: {block_name}.{key}={value}")
                    add(dest, value, f"{block_name}.{key}")
            if block_name == "model" and "add_on_modules" in block:
                raw = block["add_on_modules"]
                if isinstance(raw, dict):
                    raw = [name for name, enabled in raw.items() if enabled is True]
                add("module_ids", _module_ids(raw, module_registry), "model.add_on_modules")
    model_configuration = doc.get("model_configuration")
    if isinstance(model_configuration, dict) and "gpu_vth_policy" in model_configuration:
        if model_configuration["gpu_vth_policy"] not in {"base", "frozen"}:
            raise ConfigError(f"未対応のVth方式です: {model_configuration['gpu_vth_policy']}")
        add("vth_policy", model_configuration["gpu_vth_policy"], "model_configuration.gpu_vth_policy")
    inp = doc.get("input")
    if isinstance(inp, str):
        add("input", inp, "input")
    elif isinstance(inp, dict):
        for key in ("preset_id", "preset", "base_preset", "base_input", "input_id"):
            if key in inp:
                value = inp[key]
                if isinstance(value, str) and value in INPUTS:
                    add("input", value, f"input.{key}")
                elif key in {"preset_id", "input_id"} and value is not None:
                    raise ConfigError(f"未対応のinput presetです: input.{key}={value}")
        if isinstance(inp.get("stimulation_id"), str): add("stimulus_id", inp["stimulation_id"], "input.stimulation_id")
        for key in ("events", "direct_stimulus_events"):
            if key in inp:
                events = inp[key]
                if not isinstance(events, list): raise ConfigError(f"input.{key}は配列で指定してください")
                normalized = []
                for event in events:
                    if not isinstance(event, dict): raise ConfigError("刺激eventはobjectで指定してください")
                    start, stop = event.get("start_s"), event.get("stop_s")
                    targets = event.get("targets") or []
                    currents = event.get("currents_pA", event.get("currents_nA"))
                    if isinstance(currents, dict):
                        multiplier = 1000.0 if "currents_nA" in event else 1.0
                        targets = [{"cell": cell, "current_pA": float(current) * multiplier} for cell, current in currents.items()]
                    if start is None or stop is None or not targets:
                        raise ConfigError("刺激eventにはstart_s/stop_sと対象・電流が必要です")
                    normalized.append({"id": event.get("id", event.get("name")), "targets": targets,
                                      "intervals_s": [[start, stop]], "source": event.get("source", "condition event")})
                add("direct_stimulus_events", normalized, f"input.{key}")
                if "input" not in values:
                    add("input", "no_input", f"input.{key} provides the complete explicit current schedule")
    for key in ("input_preset", "base_input"):
        if key in doc:
            add("input", doc[key], key)

    def flatten_tolerances(value):
        if not isinstance(value, dict): return value
        result = {}
        for prefix, block in value.items():
            if isinstance(block, dict):
                suffix = "nv" if prefix in {"neural", "neuron"} else ("body" if prefix == "body" else prefix)
                for key in ("rtol", "atol"):
                    if key in block: result[f"{key}_{suffix}"] = block[key]
            elif prefix in {"rtol_nv", "atol_nv", "rtol_body", "atol_body"}: result[prefix] = block
        return result
    if isinstance(doc.get("tolerances"), dict): add("tolerances", flatten_tolerances(doc["tolerances"]), "tolerances")
    if isinstance(solver, dict) and isinstance(solver.get("tolerances"), dict): add("tolerances", flatten_tolerances(solver["tolerances"]), "solver.tolerances")
    if isinstance(model, dict) and isinstance(model.get("solver_detail"), dict):
        detail = model["solver_detail"]
        if "backend" in detail: add("solver_backend", detail["backend"], "model.solver_detail.backend")

    # Explicit module schemas used by extant conditions.
    if "module_ids" not in values:
        for key in ("module_ids", "modules", "module_names"):
            if key in doc:
                add("module_ids", _module_ids(doc[key], module_registry), key)
                break
    additional = doc.get("additional_modules")
    if isinstance(additional, dict):
        enabled = [item.get("module_id", key) if isinstance(item, dict) else key
                   for key, item in additional.items()
                   if item is True or (isinstance(item, dict) and item.get("enabled") is True)]
        if enabled: add("module_ids", _module_ids(enabled, module_registry), "additional_modules")
    if "module_ids" not in values and isinstance(doc.get("existing_module"), dict):
        enabled = [k for k, v in doc["existing_module"].items() if v is True]
        add("module_ids", _module_ids(enabled, module_registry), "existing_module")

    # Only typed numerical input settings are imported; prose is never interpreted.
    frontend = doc.get("sensory_frontend")
    if isinstance(frontend, dict):
        if "current_scale" in frontend: add("sensory_current_scale", frontend["current_scale"], "sensory_frontend.current_scale")
        if "threshold_includes_sensory" in frontend: add("sensory_threshold_mode", "include" if frontend["threshold_includes_sensory"] else "exclude", "sensory_frontend.threshold_includes_sensory")
    stimulus = doc.get("stimulus")
    if isinstance(stimulus, dict):
        if "gain_pA" in stimulus: add("sensory_gain_pA", stimulus["gain_pA"], "stimulus.gain_pA")
        if "multiplier" in stimulus: add("sensory_current_scale", stimulus["multiplier"], "stimulus.multiplier")
        if "threshold_includes_sensory" in stimulus:
            add("sensory_threshold_mode", "include" if stimulus["threshold_includes_sensory"] else "exclude", "stimulus.threshold_includes_sensory")
    if "threshold_mode" in doc:
        mode = doc["threshold_mode"]
        if mode in {"include", "exclude"}: add("sensory_threshold_mode", mode, "threshold_mode")
    experience = doc.get("experience")
    test = doc.get("test")
    exp = dict(experience) if isinstance(experience, dict) else {}
    if isinstance(test, dict): exp["test"] = test
    if exp: add("experience", exp, "experience/test")
    if isinstance(experience, dict) and isinstance(experience.get("NaCl_mM"), (int, float)):
        add("salt_experience_mM", experience["NaCl_mM"], "experience.NaCl_mM")
    if isinstance(experience, dict):
        schedule = experience.get("schedule")
        if schedule is None and all(key in experience for key in ("NaCl_mM", "conditioning_duration_s", "food_present")):
            schedule = [{"start_s": 0.0, "stop_s": experience["conditioning_duration_s"],
                         "nacl_mM": experience["NaCl_mM"], "food_present": experience["food_present"]}]
        if schedule is not None:
            if not isinstance(schedule, list): raise ConfigError("experience.scheduleは配列で指定してください")
            add("salt_experience_schedule", schedule, "experience.schedule")
    if isinstance(doc.get("transfer_wait_s"), (int, float)):
        add("salt_transfer_wait_s", doc["transfer_wait_s"], "transfer_wait_s")
    if "transfer_waits_s" in doc: add("salt_transfer_waits_s", doc["transfer_waits_s"], "transfer_waits_s")
    if "reverse_experience" in doc: add("salt_reverse_experience", doc["reverse_experience"], "reverse_experience")
    if isinstance(test, dict):
        for source_key, target_key in (("duration_s", "duration_s"), ("seed", "seed"),
                                       ("sensory_gain_pA", "sensory_gain_pA"),
                                       ("field_concentration_contrast_scale", "salt_concentration_contrast_scale"),
                                       ("initial_head_mM", "salt_initial_head_mM"),
                                       ("initial_NaCl_mM", "salt_initial_head_mM"), ("initial_q", "salt_initial_q")):
            if source_key in test: add(target_key, test[source_key], f"test.{source_key}")
    if doc.get("history_dependent_state_enabled") is False: add("salt_history_off", True, "history_dependent_state_enabled")
    params = doc.get("module_parameters", doc.get("module_parameter_assumptions"))
    if isinstance(params, dict):
        add("module_parameters", params, "module_parameters" if "module_parameters" in doc else "module_parameter_assumptions")
    # Legacy explicit piecewise sensory-current tables are converted to ordinary direct events.
    current_table, targets = doc.get("current_pA_per_cell"), doc.get("targets")
    if isinstance(current_table, dict) and isinstance(targets, list) and targets:
        events = []
        for interval, current in current_table.items():
            match = re.fullmatch(r"\s*([0-9.]+)\s*<=\s*t\s*(?:<|<=)\s*([0-9.]+)\s*", interval)
            if not match: raise ConfigError(f"未対応のcurrent_pA_per_cell区間表記: {interval}")
            start, stop = map(float, match.groups())
            events.append({"id": "sensory_current_interval", "targets": [{"cell": cell, "current_pA": float(current)} for cell in targets],
                           "intervals_s": [[start, stop]], "source": "condition.current_pA_per_cell"})
        # This table is a direct current recipe; make the base electrical preset explicit only via start_input.
        add("direct_stimulus_events", events, "current_pA_per_cell")
        if "input" not in values: add("input", "no_input", "current_pA_per_cell default base input")
    return values, sources


def _validate(config: dict) -> None:
    seeds = config.get("seeds")
    if seeds is None and config.get("seed") is not None: seeds = [config["seed"]]
    if not isinstance(seeds, list) or not seeds:
        raise ConfigError("seed未指定です。条件JSONまたは明示的な上書きでseed/seedsを指定してください")
    if any(isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= 2**32 - 1 for seed in seeds):
        raise ConfigError("seedは乱数生成器で扱える0〜2^32−1の整数で指定してください")
    if len(set(seeds)) != len(seeds): raise ConfigError("重複seedがあります")
    config["seeds"] = seeds
    config["seed"] = seeds[0] if len(seeds) == 1 else None
    if config.get("input") not in INPUTS: raise ConfigError(f"未対応の入力presetです: {config.get('input')}")
    if config.get("protocol") not in {"none", "ash_sensory", "anterior_preset_shift", "timed_touch_avoidance", "timed_touch_avoidance_waveform", "riv_turn"}:
        raise ConfigError(f"未対応のprotocolです: {config.get('protocol')}")
    if config.get("sensory_threshold_mode") not in {"include", "exclude"}:
        raise ConfigError("sensory_threshold_modeはincludeまたはexcludeです")
    if config.get("sensory_adapter") not in {"native", "odor_module"}:
        raise ConfigError("sensory_adapterはnativeまたはodor_moduleです")
    for key in ("sensory_gain_pA", "sensory_current_scale", "tanimoto_awb_current_scale",
                "field_width_native", "field_boundary_native", "field_normal_x", "field_normal_y",
                "protocol_start_s", "salt_concentration_contrast_scale"):
        value = config.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ConfigError(f"{key}は有限の数値で指定してください")
    if config["sensory_current_scale"] < 0 or config["tanimoto_awb_current_scale"] < 0 or config["salt_concentration_contrast_scale"] < 0:
        raise ConfigError("sensory/AWB/濃度倍率は0以上で指定してください")
    if config["field_width_native"] <= 0 or config["protocol_start_s"] < 0:
        raise ConfigError("field_width_nativeは正数、protocol_start_sは0以上で指定してください")
    if config.get("field_mode") not in {"none", "smooth_boundary"}:
        raise ConfigError("field_modeはnoneまたはsmooth_boundaryです")
    if config.get("solver_backend") not in {"cpu", "gpu"}: raise ConfigError("solver_backendはcpuまたはgpuです")
    if config.get("solver_body_path") != "existing PPC body path":
        raise ConfigError("このCook/PPC実行経路はexisting PPC body pathのみ対応しています")
    if config.get("vth_policy") not in {"base", "frozen"}: raise ConfigError("Vth方式はbaseまたはfrozenです")
    if config["solver_backend"] == "cpu" and config["vth_policy"] == "frozen":
        raise ConfigError("CPU実行経路はfrozen Vthに未対応です。明示的にvth_policy=baseを指定してください")
    duration = config.get("duration_s")
    if duration is not None and (isinstance(duration, bool) or not isinstance(duration, (int, float)) or not math.isfinite(duration) or duration <= 0):
        raise ConfigError("duration_sは有限の正数で指定してください")
    dt = config.get("dt_s")
    if not isinstance(dt, (int, float)) or not math.isfinite(dt) or abs(dt - .01) > 1e-12:
        raise ConfigError("現在のCook/PPC連成経路はdt_s=0.01のみ対応しています")
    tol = config.get("tolerances")
    if not isinstance(tol, dict): raise ConfigError("tolerancesはオブジェクトで指定してください")
    for key in ("rtol_nv", "atol_nv", "rtol_body", "atol_body"):
        if key in tol and (not isinstance(tol[key], (int, float)) or not math.isfinite(tol[key]) or tol[key] <= 0):
            raise ConfigError(f"{key}は有限の正数で指定してください")
    events = config.get("direct_stimulus_events", [])
    if not isinstance(events, list): raise ConfigError("direct_stimulus_eventsは配列で指定してください")
    for event in events:
        if not isinstance(event, dict) or not isinstance(event.get("targets"), list) or not isinstance(event.get("intervals_s"), list):
            raise ConfigError("直接刺激eventにはtargets/intervals_sが必要です")
        if not event["targets"] or not event["intervals_s"]: raise ConfigError("直接刺激eventの対象または時間区間が空です")
        for target in event["targets"]:
            if not isinstance(target, dict) or not isinstance(target.get("cell"), str): raise ConfigError("直接刺激targetにはcell IDが必要です")
            current = target.get("current_pA", target.get("peak_pA"))
            if isinstance(current, bool) or not isinstance(current, (int, float)) or not math.isfinite(current):
                raise ConfigError(f"{target.get('cell')}の電流が有限数ではありません")
        for interval in event["intervals_s"]:
            if not isinstance(interval, (list, tuple)) or len(interval) != 2:
                raise ConfigError("直接刺激区間は[start_s, stop_s]で指定してください")
            start, stop = interval
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in (start, stop)) or start < 0 or stop <= start:
                raise ConfigError("直接刺激の時間区間が不正です")
    schedule = config.get("salt_experience_schedule", [])
    if not isinstance(schedule, list) or len(schedule) > 64:
        raise ConfigError("salt_experience_scheduleは64区間以内の配列で指定してください")
    previous_stop = 0.0
    for segment in schedule:
        if not isinstance(segment, dict) or any(key not in segment for key in ("start_s", "stop_s", "nacl_mM", "food_present")):
            raise ConfigError("経験区間にはstart_s/stop_s/nacl_mM/food_presentが必要です")
        numeric = (segment["start_s"], segment["stop_s"], segment["nacl_mM"])
        if (any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) for value in numeric)
                or not isinstance(segment["food_present"], bool) or abs(segment["start_s"] - previous_stop) > 1e-8
                or segment["stop_s"] <= segment["start_s"] or segment["nacl_mM"] < 0):
            raise ConfigError("経験区間は時刻順に連続し、終了>開始、濃度>=0で指定してください")
        previous_stop = segment["stop_s"]
    waits = config.get("salt_transfer_waits_s", [])
    if not isinstance(waits, list) or len(waits) > 6 or any(isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or not 0 <= value <= 21600 for value in waits):
        raise ConfigError("salt_transfer_waits_sは0〜21600秒の数値を6個以内で指定してください")
    if not isinstance(config.get("salt_reverse_experience"), bool):
        raise ConfigError("salt_reverse_experienceはbooleanで指定してください")
    if config.get("salt_experience_source") not in {"acquired", "configured"}:
        raise ConfigError("salt_experience_sourceはacquiredまたはconfiguredです")
    for key in ("salt_initial_head_mM", "salt_initial_q", "salt_transfer_wait_s"):
        value = config.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ConfigError(f"{key}は有限の非負数で指定してください")
    if config.get("salt_initial_q", 0) > 1:
        raise ConfigError("salt_initial_qは0〜1で指定してください")
    for key in ("salt_history_off", "salt_experience_independent", "environment_ash_enabled",
                "allow_truncated_preset", "allow_live_sensory_scale_diagnostic", "record_sensory_pathway_currents"):
        if not isinstance(config.get(key), bool):
            raise ConfigError(f"{key}はbooleanで指定してください")
    boundaries = config.get("field_boundaries", [])
    if not isinstance(boundaries, list) or len(boundaries) > 32:
        raise ConfigError("field_boundariesは32個以内の配列で指定してください")
    for boundary in boundaries:
        if (not isinstance(boundary, (list, tuple)) or len(boundary) != 4
                or any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) for value in boundary)
                or math.hypot(boundary[0], boundary[1]) <= 0 or boundary[3] <= 0):
            raise ConfigError("field_boundariesは[normal_x, normal_y, boundary, width]の有限数値で指定してください")
    for schedule_key in ("field_schedules",):
        schedules = config.get(schedule_key, [])
        if not isinstance(schedules, list) or (schedules and boundaries and len(schedules) != len(boundaries)):
            raise ConfigError(f"{schedule_key}の個数はfield_boundariesに合わせてください")
        for schedule in schedules:
            if not isinstance(schedule, list) or not schedule or len(schedule) > 32:
                raise ConfigError(f"{schedule_key}は各境界に1〜32点を指定してください")
            previous_time = -1.0
            for point in schedule:
                try: at, scale = float(point["time"]), float(point["scale"])
                except (KeyError, TypeError, ValueError): raise ConfigError(f"{schedule_key}のtime/scaleが不正です") from None
                if not math.isfinite(at) or not math.isfinite(scale) or at < 0 or at <= previous_time or scale < 0:
                    raise ConfigError(f"{schedule_key}は時刻順かつ倍率0以上で指定してください")
                previous_time = at
    anchors = config.get("field_anchors", [])
    if not isinstance(anchors, list) or len(anchors) > 32:
        raise ConfigError("field_anchorsは32個以内の配列で指定してください")
    for anchor in anchors:
        try:
            normal = anchor["normal"]
            nx, ny = float(normal[0]), float(normal[1])
            x, y = float(anchor["x"]), float(anchor["y"])
            schedule = anchor.get("schedule") or [{"time": 0.0, "scale": 1.0}]
            if (not all(math.isfinite(value) for value in (nx, ny, x, y))
                    or abs(math.hypot(nx, ny) - 1.0) > 1e-8 or abs(x) > 30 or abs(y) > 30
                    or config.get("field_width_native", 0) <= 0 or not isinstance(schedule, list) or not schedule or len(schedule) > 32):
                raise ValueError
            previous_time = -1.0
            for point in schedule:
                time_s, scale = float(point["time"]), float(point["scale"])
                if not math.isfinite(time_s) or not math.isfinite(scale) or not 0 <= time_s <= 120 or not 0 <= scale <= 500 or time_s <= previous_time:
                    raise ValueError
                previous_time = time_s
        except (KeyError, IndexError, TypeError, ValueError):
            raise ConfigError("field_anchorsの座標・単位法線・濃度scheduleが不正です") from None


def resolve_run_config(condition_id: str | None = None, explicit_overrides: dict | None = None,
                       *, project_root: Path | str = PROJECT_ROOT, condition_data: dict | None = None,
                       source_label: str | None = None) -> dict:
    """Resolve one condition plus explicit overrides into canonical experiment config."""
    root = Path(project_root).resolve()
    raw = condition_data
    condition_path = None
    if raw is None and condition_id:
        candidate = Path(condition_id)
        if not candidate.is_absolute():
            if candidate.suffix == ".json": candidate = root / candidate
            else: candidate = root / "condition" / "worm" / (str(candidate) + ".json")
        candidate = candidate.resolve()
        base = (root / "condition" / "worm").resolve()
        if base not in candidate.parents or not candidate.is_file():
            raise ConfigError(f"condition ID/fileを解決できません: {condition_id}")
        condition_path = candidate
        try: raw = json.loads(candidate.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc: raise ConfigError(f"条件JSONが不正です: {candidate}: {exc}") from exc
    if raw is not None and not isinstance(raw, dict): raise ConfigError("condition JSONのrootはobjectである必要があります")
    doc = raw or {}
    requested_overrides = explicit_overrides or {}
    variants = doc.get("conditions")
    variant_id = requested_overrides.get("variant_id")
    if isinstance(variants, list) and variants:
        if variant_id is None:
            raise ConfigError("この条件JSONは複数variantを含みます。variant_idを明示してください")
        matches = [variant for variant in variants if isinstance(variant, dict) and variant.get("id") == variant_id]
        if len(matches) != 1:
            raise ConfigError(f"variant_idが一意に一致しません: {variant_id}")
        doc = dict(doc)
        selected = matches[0]
        if "reversal_modules" in selected:
            doc["modules"] = selected["reversal_modules"]
        for key in ("seed", "duration_s", "dt_s", "solver_backend", "vth_policy", "input", "module_ids"):
            if key in selected: doc[key] = selected[key]
    registry = _module_registry(root)
    condition, provenance = _condition_values(doc, registry)
    config = dict(DEFAULTS)
    sources = {key: "common_default" for key in config}
    for key, value in condition.items():
        if key == "tolerances": config[key] = {**config[key], **value}
        else: config[key] = value
        sources[key] = provenance[key]
    overrides = requested_overrides
    if not isinstance(overrides, dict): raise ConfigError("explicit_overridesはobjectで指定してください")
    compare_conditions = overrides.get("compare_conditions", [])
    if not isinstance(compare_conditions, list) or any(not isinstance(item, str) for item in compare_conditions):
        raise ConfigError("compare_conditionsはcondition IDの配列で指定してください")
    if len(set(compare_conditions)) != len(compare_conditions):
        raise ConfigError("compare_conditionsに重複IDがあります")
    unknown = set(overrides) - set(DEFAULTS) - {"seed", "seeds", "condition_id", "stimulation_id", "output", "out", "slurm_job_id", "compare_conditions"}
    if unknown: raise ConfigError("未対応の明示設定: " + ", ".join(sorted(unknown)))
    override_changes = {}
    for key, value in overrides.items():
        if key in {"condition_id", "compare_conditions", "slurm_job_id"}: continue
        canonical = {"gpu_vth_policy": "vth_policy", "stimulation_id": "stimulus_id"}.get(key, key)
        before = config.get(canonical)
        if canonical == "tolerances" and isinstance(value, dict): config[canonical] = {**config.get(canonical, {}), **value}
        elif canonical == "module_ids": config[canonical] = _module_ids(value, registry)
        else: config[canonical] = value
        sources[canonical] = "explicit_override"
        override_changes[canonical] = {"from": "condition" if canonical in condition else "common_default",
                                       "before": before, "after": config[canonical], "specified_by": "CLI/GUI"}
    if "seeds" in overrides:
        if "seed" in overrides: raise ConfigError("seedとseedsを同時指定できません")
        old_seeds = condition.get("seeds", [condition["seed"]] if "seed" in condition else None)
        config["seeds"] = overrides["seeds"]
        override_changes["seeds"] = {"from": "condition" if old_seeds is not None else "common_default",
                                      "before": old_seeds, "after": overrides["seeds"], "specified_by": "CLI/GUI"}
    elif "seed" in overrides:
        old_seed = condition.get("seed", (condition.get("seeds") or [None])[0])
        config["seeds"] = [overrides["seed"]]
        override_changes["seeds"] = {"from": "condition" if old_seed is not None else "common_default",
                                      "before": old_seed, "after": [overrides["seed"]], "specified_by": "CLI/GUI"}
    elif "seeds" in condition: config["seeds"] = condition["seeds"]
    elif "seed" in condition: config["seeds"] = [condition["seed"]]
    config["condition_id"] = condition_id
    config["compare_conditions"] = list(overrides.get("compare_conditions", []))
    config["condition_path"] = str(condition_path) if condition_path else source_label
    config["condition_sha256"] = _sha(condition_path.read_bytes()) if condition_path else (_sha(_canonical(doc)) if raw is not None else None)
    config["sources"] = sources
    config["overrides"] = override_changes
    _validate(config)
    if not isinstance(config.get("module_parameters"), dict): raise ConfigError("module_parametersはobjectで指定してください")
    for key, value in config["module_parameters"].items():
        if key == "assumption_note":
            if not isinstance(value, str): raise ConfigError("module_parameters.assumption_noteは文字列で指定してください")
        elif key == "smbd_phase_mode":
            if value not in ("relative_neck_v1", "legacy_world_angle"):
                raise ConfigError("module_parameters.smbd_phase_modeはrelative_neck_v1またはlegacy_world_angle")
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ConfigError(f"module_parameters.{key}は有限の数値で指定してください")
    supported_salt_parameters = {"conditioning_duration_s", "context_tau_s", "release_gain", "receptor_gain_pA",
        "field_range_mM", "reference_mM", "dag_derivative_scale", "dag_tau_s", "dag_pkc_gain", "pkc_tau_s",
        "pkc_width_mM", "unc64_tau_s", "unc64_gain", "aiy_gain_pA", "aiy_reference_release", "smbd_gain_pA",
        "smbd_phase_lag_s", "smbd_phase_mode", "assumption_note"}
    unsupported_parameters = set(config["module_parameters"]) - supported_salt_parameters
    if unsupported_parameters:
        raise ConfigError("この実行経路に未対応のmodule parameter: " + ", ".join(sorted(unsupported_parameters)))
    if config["module_parameters"] and not (set(config.get("module_ids", [])) & {
        "Hiroki_2022_Salt_Context_Decoding", "Vidal_Saez_2024_Multiscale_Salt",
        "Hironaka_Sumi_2025_ASER_AIY", "Matsumoto_2024_SMBD_Phase_Integration"}):
        raise ConfigError("塩モジュール未選択で塩module_parametersが指定されています")
    if config.get("salt_experience_schedule") and "conditioning_duration_s" in config["module_parameters"]:
        if config["salt_experience_schedule"][-1].get("stop_s") != config["module_parameters"]["conditioning_duration_s"]:
            raise ConfigError("経験scheduleとmodule_parameters.conditioning_duration_sが一致しません")
    if config.get("direct_stimulus_events"):
        neuron_file = root / "fundamental/worm/vendor/modWorm/neurons.json"
        if neuron_file.is_file():
            names = {row.get("name") for row in json.loads(neuron_file.read_text(encoding="utf-8")).get("neurons", [])}
            unknown = sorted({target["cell"] for event in config["direct_stimulus_events"] for target in event["targets"]} - names)
            if unknown: raise ConfigError("細胞台帳にない刺激対象: " + ", ".join(unknown))
        if config.get("duration_s") is None:
            config["duration_s"] = max(stop for event in config["direct_stimulus_events"] for _, stop in event["intervals_s"])
            config["sources"]["duration_s"] = "derived_from_direct_stimulus_interval"
    if config.get("stimulus_id"):
        stimulation = resolve_stimulation_definition(config["stimulus_id"], project_root=root)
        config["stimulation_ids"] = stimulation["stimulation_ids"]
        config["stimulation_definition"] = stimulation
        config["sources"]["stimulation_ids"] = sources.get("stimulus_id", "condition_stimulation")
        if sources.get("input", "common_default") == "common_default":
            config["input"] = stimulation["preset_input"] or "no_input"
            config["sources"]["input"] = "stimulation_definition"
        if config["stimulus_id"] == "no_input":
            config.update(field_mode="none", field_boundaries=[], field_anchors=[],
                          field_schedule=[], field_schedules=[], sensory_gain_pA=0.0,
                          environment_ash_enabled=False, direct_stimulus_events=[])
        config["stimulation_definition"]["execution_policy"] = {
            "adopted": ["preset_input", "direct_stimulus_events", "environment"],
            "descriptive_only": ["modules", "experience_conditions", "duration_s", "seed"],
            "note": "NaCl場の選択は経験プロトコルを有効化しません。経験は条件JSONまたは明示scheduleで指定します。"}
        condition_events = config.get("direct_stimulus_events", [])
        config["direct_stimulus_events"] = condition_events + stimulation["direct_stimulus_events"]
        if stimulation["environment"]:
            field = stimulation["environment"][-1]
            if sources.get("sensory_gain_pA") == "common_default" and field["gain_pA"] is not None:
                config["sensory_gain_pA"] = field["gain_pA"]
                config["sources"]["sensory_gain_pA"] = "stimulation_definition"
            if sources.get("sensory_current_scale") == "common_default":
                config["sensory_current_scale"] = field["multiplier"]
                config["sources"]["sensory_current_scale"] = "stimulation_definition"
            if sources.get("field_mode") == "common_default":
                config["field_mode"] = "smooth_boundary"
                config["sources"]["field_mode"] = "stimulation_definition"
            field_data = field.get("field") or {}
            if field_data:
                if field_data.get("contrast_scale") is not None and sources.get("salt_concentration_contrast_scale") == "common_default":
                    config["salt_concentration_contrast_scale"] = field_data["contrast_scale"]
                    config["sources"]["salt_concentration_contrast_scale"] = "stimulation_definition"
                if sources.get("field_width_native") == "common_default":
                    config["field_width_native"] = field_data.get("width_native", config["field_width_native"])
                    config["sources"]["field_width_native"] = "stimulation_definition"
                if sources.get("field_boundary_native") == "common_default":
                    config["field_boundary_native"] = field_data.get("boundary_native", config["field_boundary_native"])
                    config["sources"]["field_boundary_native"] = "stimulation_definition"
                normal = field_data.get("normal") or [config["field_normal_x"], config["field_normal_y"]]
                if sources.get("field_normal_x") == "common_default" and sources.get("field_normal_y") == "common_default":
                    config["field_normal_x"], config["field_normal_y"] = normal
                    config["sources"]["field_normal_x"] = config["sources"]["field_normal_y"] = "stimulation_definition"
                if not config.get("field_boundaries"):
                    config["field_boundaries"] = [[normal[0], normal[1], config["field_boundary_native"], config["field_width_native"]]]
    if config.get("field_anchors"):
        width = float(config["field_width_native"])
        config["field_boundaries"] = [[float(anchor["normal"][0]), float(anchor["normal"][1]),
                                        float(anchor["normal"][0]) * float(anchor["x"]) + float(anchor["normal"][1]) * float(anchor["y"]),
                                        width] for anchor in config["field_anchors"]]
        config["field_schedules"] = [anchor.get("schedule") or [{"time": 0.0, "scale": 1.0}]
                                      for anchor in config["field_anchors"]]
        config["sources"]["field_boundaries"] = config["sources"]["field_schedules"] = "explicit_field_placement"
        if config.get("direct_stimulus_events") and config.get("duration_s") is None:
            config["duration_s"] = max(stop for event in config["direct_stimulus_events"] for _, stop in event["intervals_s"])
            config["sources"]["duration_s"] = "derived_from_direct_stimulus_interval"
    if not config.get("environment_ash_enabled"):
        old_gain = config.get("sensory_gain_pA")
        config["sensory_gain_pA"] = 0.0
        config["sources"]["sensory_gain_pA"] = sources.get("environment_ash_enabled", "explicit_override")
        if "environment_ash_enabled" in overrides:
            override_changes["sensory_gain_pA"] = {"from": sources.get("sensory_gain_pA", "stimulation_definition"),
                                                    "before": old_gain, "after": 0.0,
                                                    "specified_by": "environment_ash_enabled=false"}
    if ("Hiroki_2022_Salt_Context_Decoding" in config.get("module_ids", [])
            and config.get("field_boundaries")
            and config["sources"].get("salt_initial_q") == "common_default"):
        x_nodes = [math.sin(2 * math.pi / 24), 0.0]
        phi_head = math.asin(x_nodes[0] - x_nodes[1])
        head_xy = (-0.5 * math.cos(phi_head), -0.5 * math.sin(phi_head))
        schedule_rows = config.get("field_schedules") or []
        q_head = 0.0
        for index, (nx, ny, boundary, width) in enumerate(config["field_boundaries"]):
            signed = (nx * head_xy[0] + ny * head_xy[1] - boundary) / width
            spatial_q = 1.0 / (1.0 + math.exp(-max(-60.0, min(60.0, signed))))
            row_schedule = schedule_rows[index] if index < len(schedule_rows) else []
            scale = float(row_schedule[0].get("scale", 1.0)) if row_schedule else 1.0
            q_head = max(q_head, max(0.0, min(1.0, 0.5 + scale * (spatial_q - 0.5))))
        config["salt_initial_q"] = q_head
        config["sources"]["salt_initial_q"] = "derived_from_official_initial_head_and_field"
        if config["sources"].get("salt_initial_head_mM") == "common_default":
            params = config["module_parameters"]
            reference = float(params.get("reference_mM", 50.0))
            range_mM = float(params.get("field_range_mM", 150.0))
            config["salt_initial_head_mM"] = max(0.0, reference + (q_head - 0.5) * range_mM * config["salt_concentration_contrast_scale"])
            config["sources"]["salt_initial_head_mM"] = "derived_from_initial_q_and_salt_mapping"
    if config.get("duration_s") is None:
        preset_duration = _preset_duration_s(config["input"], root)
        event_duration = max((stop for event in config.get("direct_stimulus_events", [])
                              for _, stop in event["intervals_s"]), default=0.0)
        candidates = [value for value in (preset_duration, event_duration or None) if value is not None]
        if candidates:
            config["duration_s"] = max(candidates)
            config["sources"]["duration_s"] = ("derived_from_preset_and_direct_stimulus" if event_duration
                                                   else "stimulation_definition" if config.get("stimulus_id")
                                                   else "preset_definition")
    _validate(config)
    if config.get("direct_stimulus_events"):
        neuron_file = root / "fundamental/worm/vendor/modWorm/neurons.json"
        if neuron_file.is_file():
            names = {row.get("name") for row in json.loads(neuron_file.read_text(encoding="utf-8")).get("neurons", [])}
            unknown = sorted({target["cell"] for event in config["direct_stimulus_events"] for target in event["targets"]} - names)
            if unknown: raise ConfigError("細胞台帳にない刺激対象: " + ", ".join(unknown))
    # Reject unsupported module/backend wiring during preflight, before Julia, Slurm or GPU launch.
    module_runner_arguments(config.get("module_ids", []), project_root=root)
    modules = set(config.get("module_ids", []))
    salt_base = "Hiroki_2022_Salt_Context_Decoding" in modules
    salt_extensions = {"Vidal_Saez_2024_Multiscale_Salt", "Hironaka_Sumi_2025_ASER_AIY",
                       "Matsumoto_2024_SMBD_Phase_Integration"}
    if modules & salt_extensions and not salt_base:
        raise ConfigError("塩の拡張モジュールにはHiroki塩基盤モジュールが必要です")
    if config.get("salt_experience_schedule") and not salt_base:
        raise ConfigError("経験scheduleにはHiroki塩基盤モジュールが必要です")
    if salt_base and config.get("salt_experience_mM") is None and not config.get("salt_experience_schedule"):
        raise ConfigError("Hiroki塩モジュールにはsalt_experience_mMまたは経験scheduleが必要です")
    if ((modules & {"Tanimoto_2017_Temporal_Odor_Avoidance", "Cheng_2021_AWB_Intensity_Transduction"})
            and (config.get("field_mode") != "smooth_boundary" or not config.get("field_boundaries"))):
        raise ConfigError("Tanimoto/Chengモジュールには接続済みのenvironment fieldが必要です")
    if config.get("initial_state") is not None:
        raise ConfigError("このCook/PPC実行経路は条件で指定されたinitial_state形式に未対応です")
    computational = {k: v for k, v in config.items() if k not in COMPUTE_EXCLUDE and k not in {"sources", "overrides", "condition_path", "condition_sha256", "seed", "seeds", "condition_id"}}
    config["effective_config_sha256"] = _sha(_canonical(computational))
    config["resolver_version"] = RESOLVER_VERSION
    config["resolver_sha256"] = _sha(Path(__file__).read_bytes())
    config["runs"] = [{"seed": seed, "condition_id": condition_id, "compare_with": config["compare_conditions"] or None,
                       "effective_config_sha256": effective_config_fingerprint(config, seed)}
                      for seed in config["seeds"]]
    return config


def resolve_run_configs(condition_ids: list[str], explicit_overrides: dict | None = None, **kwargs) -> dict:
    """Resolve a paired condition set; each condition is crossed with the same seed list."""
    if not condition_ids: condition_ids = [None]
    if len(set(condition_ids)) != len(condition_ids): raise ConfigError("比較condition IDが重複しています")
    resolved = [resolve_run_config(cid, explicit_overrides, **kwargs) for cid in condition_ids]
    seeds = resolved[0]["seeds"]
    if any(item["seeds"] != seeds for item in resolved[1:]):
        raise ConfigError("対応比較のcondition間でseed一覧が一致しません。seed上書きを明示してください")
    for config in resolved:
        config["compare_conditions"] = [other["condition_id"] for other in resolved if other is not config]
        for run in config["runs"]:
            run["compare_with"] = config["compare_conditions"] or None
    rows = []
    for seed in seeds:
        for config in resolved:
            rows.append({"condition_id": config["condition_id"], "seed": seed,
                         "effective_config_sha256": _sha(_canonical({k: v for k, v in config.items() if k not in {"runs", "effective_config_sha256", "resolver_sha256", "seed", "seeds", "sources", "overrides", "condition_path", "condition_sha256", "compare_conditions"}} | {"seed": seed})),
                         "compare_with": [other["condition_id"] for other in resolved if other is not config]})
    return {"conditions": resolved, "runs": rows, "resolver_version": RESOLVER_VERSION}


def expand_experience_variants(config: dict) -> list[dict]:
    """Expand one resolved experience schedule into direction × transfer-wait run recipes."""
    schedule = config.get("salt_experience_schedule") or []
    waits = config.get("salt_transfer_waits_s") or [config.get("salt_transfer_wait_s", 0.0)]
    directions = [("forward", schedule)] if schedule else [("configured", [])]
    if schedule and config.get("salt_reverse_experience") and len(schedule) > 1:
        reversed_schedule, at = [], 0.0
        for segment in reversed(schedule):
            duration = segment["stop_s"] - segment["start_s"]
            reversed_schedule.append({**segment, "start_s": at, "stop_s": at + duration})
            at += duration
        directions.append(("reverse", reversed_schedule))
    return [{"label": (f"{'F' if direction == 'forward' else 'R'}{wait:g}s" if rows else "fixed"),
             "schedule": rows, "wait_s": wait}
            for direction, rows in directions for wait in waits]


def module_runner_arguments(module_ids: list[str], *, project_root: Path | str = PROJECT_ROOT) -> list[str]:
    """Translate runtime module IDs to supported baseline flags (shared by CLI/GUI)."""
    root = Path(project_root)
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
    non_runner = {"CUDA_Neural_ODE_Solver", "CUDA_Body_Axis_Kinematics", "ModWorm_Official_Neural_Stimuli",
                  "PPC_Extension_Bridge", "Project_2026_Odor_Sensory_Adapter", "Hiroki_2022_Salt_Context_Decoding",
                  "Vidal_Saez_2024_Multiscale_Salt", "Hironaka_Sumi_2025_ASER_AIY", "Matsumoto_2024_SMBD_Phase_Integration"}
    result, reversal_ids = [], []
    for module_id in module_ids:
        if module_id in flags: result.extend(flags[module_id])
        elif module_id in reversal: reversal_ids.append(reversal[module_id])
        elif module_id in non_runner: continue
        else: raise ConfigError(f"この実行経路に未接続のモジュール: {module_id}")
    if reversal_ids:
        result.extend(["--reversal-module-set", ",".join(reversal_ids)])
    return result


def runner_arguments(config: dict) -> list[str]:
    """Scientific CLI flags derived only from an already-resolved configuration."""
    mapping = {
        "input": "--input", "duration_s": "--duration-s", "seed": "--seed",
        "solver_backend": "--solver-backend", "vth_policy": "--gpu-vth-policy",
        "sensory_gain_pA": "--sensory-gain-pA", "sensory_current_scale": "--sensory-current-scale",
        "field_mode": "--field-mode", "field_width_native": "--field-width-native",
        "field_boundary_native": "--field-boundary-native", "field_normal_x": "--field-normal-x",
        "field_normal_y": "--field-normal-y", "protocol": "--protocol",
        "protocol_start_s": "--protocol-start-s", "sensory_threshold_mode": "--sensory-threshold-mode",
        "sensory_adapter": "--sensory-adapter", "sensory_replay_npz": "--sensory-replay-npz",
        "tanimoto_awb_current_scale": "--tanimoto-awb-current-scale", "direct_stimulus_profile": "--direct-stimulus-profile",
        "riv_side": "--riv-side",
        "salt_experience_mM": "--salt-experience-mM", "salt_concentration_contrast_scale": "--salt-concentration-contrast-scale",
        "salt_transfer_wait_s": "--salt-transfer-wait-s", "salt_experience_source": "--salt-experience-source",
        "salt_initial_head_mM": "--salt-initial-head-mM", "salt_initial_q": "--salt-initial-q",
    }
    args = []
    for key, flag in mapping.items():
        value = config.get(key)
        if value is not None:
            args.extend([flag, str(value)])
    for key, flag in (("rtol_nv", "--rtol-nv"), ("atol_nv", "--atol-nv"),
                      ("rtol_body", "--rtol-body"), ("atol_body", "--atol-body")):
        value = config.get("tolerances", {}).get(key)
        if value is not None: args.extend([flag, str(value)])
    args.extend(module_runner_arguments(config.get("module_ids", [])))
    if config.get("module_parameters"):
        args.extend(["--module-parameters-json", json.dumps(config["module_parameters"], separators=(",", ":"))])
    for key, flag in (("allow_truncated_preset", "--allow-truncated-preset"),
                      ("allow_live_sensory_scale_diagnostic", "--allow-live-sensory-scale-diagnostic"),
                      ("record_sensory_pathway_currents", "--record-sensory-pathway-currents")):
        if config.get(key): args.append(flag)
    folders = set(config.get("module_ids", []))
    salt_flags = {
        "Hiroki_2022_Salt_Context_Decoding": "--salt-experience-mM",
        "Vidal_Saez_2024_Multiscale_Salt": "--salt-vidal-module",
        "Hironaka_Sumi_2025_ASER_AIY": "--salt-hironaka-module",
        "Matsumoto_2024_SMBD_Phase_Integration": "--salt-matsumoto-module",
    }
    # Salt mechanisms are selected by runtime module ID, while the base module consumes an experience value.
    for folder, flag in salt_flags.items():
        if folder in folders and flag != "--salt-experience-mM": args.append(flag)
    if config.get("salt_history_off"): args.append("--salt-history-off")
    if config.get("salt_experience_independent"): args.append("--salt-experience-independent")
    if config.get("initial_state") is not None:
        raise ConfigError("このCook/PPC実行経路は条件で指定されたinitial_state形式に未対応です")
    boundaries = config.get("field_boundaries") or []
    if boundaries:
        args.extend(["--field-boundaries-json", json.dumps(boundaries, separators=(",", ":"))])
    if config.get("field_schedule"):
        args.extend(["--field-schedule-json", json.dumps(config["field_schedule"], separators=(",", ":"))])
    if config.get("field_schedules"):
        args.extend(["--field-schedules-json", json.dumps(config["field_schedules"], separators=(",", ":"))])
    if config.get("sensory_current_scale", 1.0) != 1.0 and config.get("field_mode") == "smooth_boundary":
        args.append("--allow-live-sensory-scale-diagnostic")
    return args
