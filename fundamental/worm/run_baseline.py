"""Run the locally verified official modWorm Cook/PPC profile."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))
from fundamental.worm.run_config import (ConfigError, expand_experience_variants,
    resolve_run_config, resolve_run_configs, runner_arguments)

WORM_ROOT = Path(__file__).resolve().parent
VENDOR_ROOT = WORM_ROOT / "vendor"
DATA_ROOT = PROJECT_ROOT / "fundamental" / "data"
PRESET_BY_INPUT = {
    "gentle_posterior_touch": Path("modWorm/presets_input/input_mat_gentle_post_touch.npy"),
    "gentle_anterior_touch": Path("modWorm/presets_input/input_mat_gentle_ant_touch.npy"),
    "harsh_anterior_touch": Path("modWorm/presets_input/input_mat_harsh_ant_touch.npy"),
    "harsh_posterior_touch": Path("modWorm/presets_input/input_mat_harsh_post_touch.npy"),
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def configure_julia_runtime() -> dict[str, str]:
    """Resolve Julia before modWorm imports PyJulia, independent of login PATH."""
    configured = os.environ.get("JULIA_EXECUTABLE")
    candidate = configured or shutil.which("julia")
    if not candidate:
        juliaup = Path.home() / ".juliaup" / "bin" / "julia"
        if juliaup.is_file():
            candidate = str(juliaup)
    if not candidate:
        raise FileNotFoundError(
            "Julia executable not found; set JULIA_EXECUTABLE or install Juliaup"
        )
    executable = Path(candidate).expanduser().resolve()
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise FileNotFoundError(f"JULIA_EXECUTABLE is not an executable file: {executable}")
    os.environ["JULIA_EXECUTABLE"] = str(executable)
    os.environ["PATH"] = str(executable.parent) + os.pathsep + os.environ.get("PATH", "")
    project = WORM_ROOT / "vendor" / "julia"
    os.environ["JULIA_PROJECT"] = str(project)
    version = subprocess.run(
        [str(executable), "--version"], check=True, capture_output=True, text=True
    ).stdout.strip()
    return {"executable": str(executable), "version": version, "project": str(project.resolve()),
            "resolution": "JULIA_EXECUTABLE > PATH > ~/.juliaup/bin/julia"}


def load_official():
    """Import modWorm with its expected asset root, then restore caller CWD."""
    cwd = Path.cwd()
    sys.path.insert(0, str(VENDOR_ROOT))
    os.chdir(VENDOR_ROOT)
    try:
        from modWorm import (  # noqa: PLC0415
            muscle_dynamics,
            muscle_body_params,
            network_interactions,
            network_params,
            predefined_classes_mb,
            predefined_classes_nv,
            proprioception_simulation,
            utils,
        )
    finally:
        os.chdir(cwd)
    return (muscle_dynamics, muscle_body_params, network_interactions,
            network_params, predefined_classes_mb, predefined_classes_nv,
            proprioception_simulation, utils)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition-id", help="condition/worm/<ID>.jsonを共通resolverで読み込む")
    ap.add_argument("--condition-file", help="condition/worm以下の条件JSON")
    ap.add_argument("--compare-condition-ids", nargs="+", help="同じseed一覧で対応比較するcondition ID群")
    ap.add_argument("--stimulation-id", help="stimulation/worm.jsonの刺激ID")
    ap.add_argument("--seeds", type=int, nargs="+", help="seed一覧を事前展開する")
    ap.add_argument("--overrides-json", help="明示上書きJSON object")
    ap.add_argument("--module-parameters-json", default=None, help="登録済みmodule parameterのJSON object")
    ap.add_argument("--resolve-config", action="store_true", help="Julia/GPUなしで実効設定を出力")
    ap.add_argument("--input", choices=("no_input", *PRESET_BY_INPUT), default=None)
    ap.add_argument("--duration-s", type=float, default=None,
                    help="Integration duration; the published preset is zero-padded if extended.")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--protocol", choices=("none", "ash_sensory", "anterior_preset_shift",
                                           "timed_touch_avoidance", "timed_touch_avoidance_waveform",
                                           "riv_turn"), default="none")
    ap.add_argument("--protocol-start-s", type=float, default=4.0)
    ap.add_argument("--direct-stimulus-profile", default=None,
                    help="apply a named, source-annotated direct neural stimulus profile")
    ap.add_argument("--direct-stimulus-json", default=None,
                    help="apply a JSON direct-current stimulus with targets, intervals_s, and current_pA")
    ap.add_argument("--riv-side", choices=("bilateral", "left", "right"), default="bilateral",
                    help="derived RIV pulse laterality; applies only to protocol=riv_turn")
    ap.add_argument("--sensory-gain-pA", type=float, default=None)
    ap.add_argument("--salt-experience-mM", type=float, default=None,
                    help="enable ASER salt-context hypothesis after conditioning at this NaCl concentration")
    ap.add_argument("--salt-concentration-contrast-scale", type=float, default=1.0,
                    help="diagnostic multiplier on field concentration deviation around the 50 mM reference")
    ap.add_argument("--salt-history-off", action="store_true",
                    help="diagnostic control: keep live salt sensing but freeze context state to zero")
    ap.add_argument("--salt-experience-independent", action="store_true",
                    help="control: remove conditioning experience from context and molecular pathways")
    ap.add_argument("--salt-experience-schedule-json", default=None,
                    help="path to a JSON schedule of isolated salt/food experience intervals before the behavioral test")
    ap.add_argument("--salt-transfer-wait-s", type=float, default=0.0,
                    help="state-only transfer interval after experience and before the reset behavioral test")
    ap.add_argument("--salt-experience-source", choices=("acquired", "configured"), default="acquired",
                    help="use checkpointed experience state or an externally configured experience value during test")
    ap.add_argument("--salt-initial-head-mM", type=float, default=50.0,
                    help="initial NaCl concentration at the head, used to initialize the concentration derivative")
    ap.add_argument("--salt-initial-q", type=float, default=0.5,
                    help="field q at the initial head position; used to anchor the requested initial head concentration")
    ap.add_argument("--salt-vidal-module", action="store_true", help="enable Vidal DAG/PKC/UNC64 proxy")
    ap.add_argument("--salt-hironaka-module", action="store_true", help="enable Hironaka ASER-AIY proxy")
    ap.add_argument("--salt-matsumoto-module", action="store_true", help="enable Matsumoto SMBD proxy")
    ap.add_argument("--salt-extended-modules", action="store_true",
                    help="enable Vidal-Saez DAG/PKC/UNC64, Hironaka ASER-AIY, and Matsumoto phase-gated SMBD proxies")
    ap.add_argument("--sensory-adapter", choices=("native", "odor_module"), default="native")
    ap.add_argument("--sensory-threshold-mode", choices=("include", "exclude"), default=None)
    ap.add_argument("--m1-glr-adapter", action="store_true",
                    help="replace present ASH->AIB chemical edges with a derived GLR-1/GLR-5 kinetic proxy")
    ap.add_argument("--mellem-ash-ava-adapter", action="store_true",
                    help="replace existing ASH->AVA Cook edge with a source-informed GLR-1/2 receptor-state proxy")
    ap.add_argument("--m3-saa-smd-adapter", action="store_true",
                    help="enable source-informed SAA-imbalance to SMD-current hypothesis adapter")
    ap.add_argument("--reversal-module-set", default="",
                    help="comma-separated candidate modules: avr14,twk40,nmr1,rim_state")
    ap.add_argument("--florman-escape-adapter", action="store_true",
                    help="enable derived RIM tyramine/FLP-18 AVB and muscle proxies from Florman et al. 2022")
    ap.add_argument("--tanimoto-temporal-odor-adapter", action="store_true",
                    help="enable derived AWB leaky integration of live odor decreases; no direct behavior command")
    ap.add_argument("--cheng-awb-intensity-adapter", action="store_true",
                    help="enable a source-informed, assumption-bearing intensity/opposite-polarity AWB current mapping")
    ap.add_argument("--sensory-replay-npz", default=None,
                    help="offline diagnostic replay of saved sensory_current_pA (N×2) and optional q/adaptation arrays")
    ap.add_argument("--sensory-current-scale", type=float, default=None,
                    help="diagnostic multiplier for a replayed ASH sensory-current waveform")
    ap.add_argument("--allow-live-sensory-scale-diagnostic", action="store_true",
                    help="permit a clearly marked, non-biological scale probe in closed-loop field mode")
    ap.add_argument("--tanimoto-awb-current-scale", type=float, default=1.0,
                    help="diagnostic multiplier for the Tanimoto AWB current waveform")
    ap.add_argument("--record-sensory-pathway-currents", action="store_true",
                    help="save selected Cook chemical-edge and net chemical/electrical currents")
    ap.add_argument("--allow-truncated-preset", action="store_true",
                    help="explicitly run a short prefix of an official input preset as a derived condition")
    ap.add_argument("--field-mode", choices=("none", "smooth_boundary"), default=None)
    ap.add_argument("--field-width-native", type=float, default=None)
    ap.add_argument("--field-boundary-native", type=float, default=None)
    ap.add_argument("--field-normal-x", type=float, default=None)
    ap.add_argument("--field-normal-y", type=float, default=None)
    ap.add_argument("--field-boundaries-json", default=None,
                    help="JSON array of [normal_x, normal_y, boundary_native, width_native] entries; q is the maximum across boundaries")
    ap.add_argument("--field-schedule-json", default=None,
                    help="JSON array of [time_s, concentration_contrast_scale] field keyframes, linearly interpolated")
    ap.add_argument("--field-schedules-json", default=None,
                    help="JSON array of per-boundary keyframe arrays [{time,scale}, ...]")
    ap.add_argument("--rtol-nv", type=float, default=None)
    ap.add_argument("--atol-nv", type=float, default=None)
    ap.add_argument("--rtol-body", type=float, default=None)
    ap.add_argument("--atol-body", type=float, default=None)
    ap.add_argument("--solver-backend", choices=("cpu", "gpu"), default=None,
                    help="use the official CPU stiff solver or the experimental CUDA neural solver")
    ap.add_argument("--gpu-vth-policy", choices=("base", "frozen"), default=None, help="GPU Vth baseline or frozen added mechanism equilibrium")
    ap.add_argument("--out", default="results/locomotion08_4/official_cook_baseline/cli_run")
    argv = sys.argv[1:]
    args = ap.parse_args()
    overrides = json.loads(args.overrides_json) if args.overrides_json else {}
    flag_fields = {
        "--input": "input", "--duration-s": "duration_s", "--seed": "seed",
        "--solver-backend": "solver_backend", "--gpu-vth-policy": "vth_policy",
        "--sensory-gain-pA": "sensory_gain_pA", "--sensory-current-scale": "sensory_current_scale",
        "--sensory-threshold-mode": "sensory_threshold_mode", "--field-mode": "field_mode",
        "--field-width-native": "field_width_native", "--field-boundary-native": "field_boundary_native",
        "--field-normal-x": "field_normal_x", "--field-normal-y": "field_normal_y",
        "--protocol": "protocol", "--protocol-start-s": "protocol_start_s",
        "--salt-experience-mM": "salt_experience_mM", "--salt-concentration-contrast-scale": "salt_concentration_contrast_scale",
        "--salt-transfer-wait-s": "salt_transfer_wait_s", "--salt-experience-source": "salt_experience_source",
        "--salt-initial-head-mM": "salt_initial_head_mM", "--salt-initial-q": "salt_initial_q",
        "--sensory-adapter": "sensory_adapter", "--sensory-replay-npz": "sensory_replay_npz",
        "--tanimoto-awb-current-scale": "tanimoto_awb_current_scale", "--direct-stimulus-profile": "direct_stimulus_profile",
        "--riv-side": "riv_side",
    }
    for flag, key in flag_fields.items():
        if flag in argv: overrides[key] = getattr(args, flag[2:].replace("-", "_"))
    if "--stimulation-id" in argv: overrides["stimulus_id"] = args.stimulation_id
    if "--module-parameters-json" in argv:
        overrides["module_parameters"] = json.loads(args.module_parameters_json)
    json_inputs = (("--field-boundaries-json", "field_boundaries_json", "field_boundaries"),
                   ("--field-schedule-json", "field_schedule_json", "field_schedule"),
                   ("--field-schedules-json", "field_schedules_json", "field_schedules"))
    for flag, arg_name, config_key in json_inputs:
        if flag in argv:
            raw_value = getattr(args, arg_name)
            overrides[config_key] = json.loads(raw_value) if raw_value else []
    if "--direct-stimulus-json" in argv:
        direct_doc = json.loads(Path(args.direct_stimulus_json).read_text(encoding="utf-8"))
        overrides["direct_stimulus_events"] = direct_doc.get("events") or [direct_doc]
    for flag, config_key in (("--salt-history-off", "salt_history_off"),
                             ("--salt-experience-independent", "salt_experience_independent"),
                             ("--allow-truncated-preset", "allow_truncated_preset"),
                             ("--allow-live-sensory-scale-diagnostic", "allow_live_sensory_scale_diagnostic"),
                             ("--record-sensory-pathway-currents", "record_sensory_pathway_currents")):
        if flag in argv: overrides[config_key] = True
    module_cli_map = {
        "--mellem-ash-ava-adapter": "Mellem_2002_ASH_AVA_Glutamatergic",
        "--m1-glr-adapter": "Zou_2018_Decoding_Sensory_Input_by_Two_Glutamate_Receptors",
        "--florman-escape-adapter": "Florman_2022_Escape_Cotransmission",
        "--tanimoto-temporal-odor-adapter": "Tanimoto_2017_Temporal_Odor_Avoidance",
        "--cheng-awb-intensity-adapter": "Cheng_2021_AWB_Intensity_Transduction",
        "--m3-saa-smd-adapter": "Kramer_2026_Neural_Sequences_Directed_Olfactory_Turning",
        "--salt-vidal-module": "Vidal_Saez_2024_Multiscale_Salt",
        "--salt-hironaka-module": "Hironaka_Sumi_2025_ASER_AIY",
        "--salt-matsumoto-module": "Matsumoto_2024_SMBD_Phase_Integration",
        "--salt-experience-mM": "Hiroki_2022_Salt_Context_Decoding",
    }
    explicit_module_ids = [module_id for flag, module_id in module_cli_map.items() if flag in argv]
    if "--reversal-module-set" in argv:
        raw = args.reversal_module_set.split(",")
        reverse_map = {"avr14": "AVR14_AIB_RIM_Disinhibition", "twk40": "AVA_TWK40_Leak_Hypothesis",
                       "nmr1": "NMR1_AVA_Slow_Current_Hypothesis", "rim_state": "RIM_State_Dependent_Locomotion_Hypothesis"}
        explicit_module_ids.extend(reverse_map.get(value, value) for value in raw if value)
    if explicit_module_ids:
        if "module_ids" in overrides:
            if not set(explicit_module_ids).issubset(overrides["module_ids"]):
                raise ValueError("module_idsと実行フラグが一致しません")
        else:
            overrides["module_ids"] = explicit_module_ids
    if "--salt-extended-modules" in argv:
        overrides["module_ids"] = list(dict.fromkeys((overrides.get("module_ids") or []) + [
            "Vidal_Saez_2024_Multiscale_Salt", "Hironaka_Sumi_2025_ASER_AIY", "Matsumoto_2024_SMBD_Phase_Integration"]))
    if args.seeds is not None: overrides["seeds"] = args.seeds
    tolerance_overrides = {name: getattr(args, name) for name, flag in
        (("rtol_nv", "--rtol-nv"), ("atol_nv", "--atol-nv"),
         ("rtol_body", "--rtol-body"), ("atol_body", "--atol-body")) if flag in argv}
    if tolerance_overrides: overrides["tolerances"] = {**overrides.get("tolerances", {}), **tolerance_overrides}
    if args.condition_id and args.condition_file:
        raise ConfigError("--condition-idと--condition-fileはどちらか一方だけ指定してください")
    if args.compare_condition_ids and (args.condition_id or args.condition_file):
        raise ConfigError("--compare-condition-idsと単一condition指定は同時に使えません")
    if args.compare_condition_ids:
        resolved_set = resolve_run_configs(args.compare_condition_ids, overrides)
        resolved = None
        configs = resolved_set["conditions"]
    else:
        resolved = resolve_run_config(args.condition_file or args.condition_id, overrides)
        resolved_set = {"conditions": [resolved], "runs": resolved["runs"],
                        "resolver_version": resolved["resolver_version"]}
        configs = resolved_set["conditions"]
    if args.resolve_config:
        print(json.dumps(resolved_set if args.compare_condition_ids else resolved,
                         ensure_ascii=False, indent=2, allow_nan=False))
        return
    if (len(configs) > 1 or any(len(config["seeds"]) > 1 or config.get("salt_transfer_waits_s")
                                or config.get("salt_reverse_experience") for config in configs)):
        child_args, i = [], 0
        while i < len(argv):
            value = argv[i]
            if value in {"--seed", "--out", "--overrides-json", "--condition-id", "--condition-file",
                         "--field-boundaries-json", "--field-schedule-json", "--field-schedules-json",
                         "--salt-experience-schedule-json", "--direct-stimulus-json"}:
                i += 2
                continue
            if value in {"--seeds", "--compare-condition-ids"}:
                i += 1
                while i < len(argv) and not argv[i].startswith("--"): i += 1
                continue
            if value != "--resolve-config": child_args.append(value)
            i += 1
        cleaned = {key: value for key, value in overrides.items() if key not in {"seed", "seeds"}}
        base_out = Path(args.out)
        for condition_index, config in enumerate(configs, start=1):
            condition_ref = config.get("condition_path") or config.get("condition_id")
            variants = expand_experience_variants(config)
            for variant_index, variant in enumerate(variants, start=1):
                for seed in config["seeds"]:
                    command = [sys.executable, str(Path(__file__).resolve()), *child_args]
                    child_overrides = dict(cleaned)
                    if config.get("compare_conditions"):
                        child_overrides["compare_conditions"] = config["compare_conditions"]
                    if config.get("salt_transfer_waits_s") or config.get("salt_reverse_experience"):
                        child_overrides["salt_transfer_wait_s"] = variant["wait_s"]
                        child_overrides["salt_transfer_waits_s"] = []
                        child_overrides["salt_reverse_experience"] = False
                        if config.get("salt_experience_schedule"):
                            child_overrides["salt_experience_schedule"] = variant["schedule"]
                    if child_overrides:
                        command.extend(["--overrides-json", json.dumps(child_overrides, separators=(",", ":"))])
                    if condition_ref:
                        command.extend(["--condition-file", str(condition_ref)])
                    command.extend(["--seed", str(seed), "--out",
                                    str(base_out / f"condition_{condition_index:02d}_variant_{variant_index:02d}_seed_{seed}")])
                    subprocess.run(command, check=True)
        return
    resolved = configs[0]
    for key in ("seed", "input", "duration_s", "solver_backend", "sensory_gain_pA", "sensory_current_scale",
                "sensory_threshold_mode", "field_mode", "field_width_native", "field_boundary_native",
                "field_normal_x", "field_normal_y", "protocol", "protocol_start_s", "salt_experience_mM",
                "salt_concentration_contrast_scale", "salt_transfer_wait_s", "salt_experience_source",
                "salt_initial_head_mM", "salt_initial_q", "sensory_adapter", "sensory_replay_npz",
                "tanimoto_awb_current_scale", "direct_stimulus_profile", "riv_side", "allow_truncated_preset",
                "allow_live_sensory_scale_diagnostic", "record_sensory_pathway_currents", "salt_history_off",
                "salt_experience_independent"):
        if hasattr(args, key): setattr(args, key, resolved.get(key))
    args.seed, args.gpu_vth_policy = resolved["seeds"][0], resolved["vth_policy"]
    for key in ("rtol_nv", "atol_nv", "rtol_body", "atol_body"):
        setattr(args, key, resolved["tolerances"].get(key))
    if resolved.get("module_ids"):
        mapped = runner_arguments(resolved)
        args.mellem_ash_ava_adapter = "--mellem-ash-ava-adapter" in mapped
        args.m1_glr_adapter = "--m1-glr-adapter" in mapped
        args.florman_escape_adapter = "--florman-escape-adapter" in mapped
        args.tanimoto_temporal_odor_adapter = "--tanimoto-temporal-odor-adapter" in mapped
        if args.tanimoto_temporal_odor_adapter: args.sensory_adapter = "odor_module"
        args.cheng_awb_intensity_adapter = "--cheng-awb-intensity-adapter" in mapped
        args.m3_saa_smd_adapter = "--m3-saa-smd-adapter" in mapped
        args.reversal_module_set = mapped[mapped.index("--reversal-module-set") + 1] if "--reversal-module-set" in mapped else ""
        args.salt_vidal_module = "--salt-vidal-module" in mapped
        args.salt_hironaka_module = "--salt-hironaka-module" in mapped
        args.salt_matsumoto_module = "--salt-matsumoto-module" in mapped
    if resolved.get("salt_history_off"): args.salt_history_off = True
    if resolved.get("salt_experience_independent"): args.salt_experience_independent = True
    if resolved.get("allow_truncated_preset"): args.allow_truncated_preset = True
    if resolved.get("field_boundaries"): args.field_boundaries_json = json.dumps(resolved["field_boundaries"])
    if resolved.get("field_schedule"): args.field_schedule_json = json.dumps(resolved["field_schedule"])
    if resolved.get("field_schedules"): args.field_schedules_json = json.dumps(resolved["field_schedules"])
    if resolved.get("module_parameters"):
        args.module_parameters_json = json.dumps(resolved["module_parameters"], separators=(",", ":"))
    import numpy as np
    from module.worm.Project_2026_Odor_Sensory_Adapter.src.odor_sensory import adapt_relative_stimulus
    temporary_condition_input = None
    if resolved.get("direct_stimulus_events") and not args.direct_stimulus_json:
        handle = tempfile.NamedTemporaryFile(mode="w", suffix=".json", prefix="resolved-stimulus-", encoding="utf-8", delete=False)
        with handle:
            json.dump({"kind": "direct", "events": resolved["direct_stimulus_events"]}, handle, allow_nan=False)
        temporary_condition_input = Path(handle.name)
        args.direct_stimulus_json = str(temporary_condition_input)
    if not np.isfinite(args.sensory_current_scale) or args.sensory_current_scale < 0:
        raise ValueError("sensory current scale must be finite and nonnegative")
    if not np.isfinite(args.tanimoto_awb_current_scale) or args.tanimoto_awb_current_scale < 0:
        raise ValueError("AWB current scale must be finite and nonnegative")
    if not np.isfinite(args.salt_concentration_contrast_scale) or args.salt_concentration_contrast_scale < 0:
        raise ValueError("salt concentration contrast scale must be finite and nonnegative")
    if args.sensory_current_scale != 1.0 and not args.sensory_replay_npz and not args.allow_live_sensory_scale_diagnostic:
        raise ValueError("sensory current scaling requires saved-wave replay or the explicit live diagnostic flag")
    if args.allow_live_sensory_scale_diagnostic and (args.sensory_current_scale == 1.0 or args.field_mode != "smooth_boundary"):
        raise ValueError("the live scale diagnostic requires a non-unit scale and smooth-boundary field")
    if args.tanimoto_awb_current_scale != 1.0 and not args.tanimoto_temporal_odor_adapter:
        raise ValueError("AWB current scaling requires --tanimoto-temporal-odor-adapter")
    if args.cheng_awb_intensity_adapter and args.tanimoto_temporal_odor_adapter:
        raise ValueError("use one AWB transduction/history adapter per run to prevent double counting")
    launched_source_hashes = {
        "runner": sha256(Path(__file__).resolve()),
        "ppc": sha256(WORM_ROOT / "vendor/modWorm/proprioception_simulation.py"),
        "network_interactions": sha256(WORM_ROOT / "vendor/modWorm/network_interactions.py"),
        "predefined_classes_nv": sha256(WORM_ROOT / "vendor/modWorm/predefined_classes_nv.py"),
    }
    julia_runtime = configure_julia_runtime()

    caller_cwd = Path.cwd()
    (m_dyn, mb_params, n_inter, n_params, classes_mb, classes_nv,
     ppc, utils) = load_official()
    if Path.cwd() != caller_cwd:
        raise RuntimeError("CWD was not restored after modWorm import")

    workbook = DATA_ROOT / "41586_2019_1352_MOESM9_ESM.xlsx"
    neuron_connect = DATA_ROOT / "NeuronConnect.xls"
    muscle_points = DATA_ROOT / "NeuronFixedPoints.xls"
    preset_rel = PRESET_BY_INPUT.get(args.input, PRESET_BY_INPUT["gentle_posterior_touch"])
    preset_path = VENDOR_ROOT / preset_rel
    preset = np.load(preset_path)
    if preset.ndim != 2 or preset.shape[1] != 279:
        raise ValueError(f"unexpected official input shape: {preset.shape}")
    # The PPC constructor uses 10 ms. CE.timescale is a separate 1 ms
    # neural-only default and does not define the notebook input sampling.
    dt = 0.01
    original_duration = (len(preset) - 1) * dt
    duration = original_duration if args.duration_s is None else args.duration_s
    if abs(duration / dt - round(duration / dt)) > 1e-8:
        raise ValueError("duration must be a multiple of the model timestep")
    if args.input != "no_input" and duration < original_duration and not args.allow_truncated_preset:
        raise ValueError("official touch runs must preserve the full official preset")
    nsteps = round(duration / dt) + 1
    stim = np.zeros((nsteps, 279), dtype=float)
    stim[:min(len(preset), nsteps)] = preset[:min(len(preset), nsteps)]
    if args.input == "no_input":
        stim.fill(0)
    direct_stimulus_manifest = None
    if args.direct_stimulus_profile:
        from module.worm.ModWorm_Official_Neural_Stimuli.src.official_stimuli import (
            build_profile,
        )
        registry = json.loads((VENDOR_ROOT / "modWorm/neurons.json").read_text())["neurons"]
        neuron_indices = {n["name"]: int(n["index"]) for n in registry}
        profile = build_profile(args.direct_stimulus_profile, dt=dt, duration_s=duration,
                                neuron_indices=neuron_indices,
                                preset_loader=lambda key: np.load(VENDOR_ROOT / PRESET_BY_INPUT[key]))
        for event in profile["events"]:
            targets = event["targets"]
            start_i, stop_i = round(event["start_s"] / dt), round(event["stop_s"] / dt)
            if start_i < 0 or stop_i > nsteps or stop_i <= start_i:
                raise ValueError(f"direct stimulus event outside run: {event}")
            if "source_preset_by_target" in event:
                for name, wave in event["source_preset_by_target"].items():
                    source = np.asarray(wave, dtype=float)
                    if source.shape != (stop_i - start_i,):
                        raise ValueError(f"preset matrix waveform length mismatch for {event['profile_event']} / {name}")
                    stim[start_i:stop_i, neuron_indices[name]] += source
            elif "source_preset" in event:
                source = np.asarray(event["source_preset"], dtype=float)
                if source.shape != (stop_i - start_i,):
                    raise ValueError(f"direct stimulus waveform length mismatch for {event['profile_event']}")
                for name in targets:
                    stim[start_i:stop_i, neuron_indices[name]] += source
            else:
                for name, value_pA in event["currents_pA"].items():
                    if name not in targets:
                        raise ValueError(f"current target is not declared: {name}")
                    stim[start_i:stop_i, neuron_indices[name]] += float(value_pA)
        direct_stimulus_manifest = profile["manifest"]
        direct_stimulus_manifest["resolved_target_indices_zero_based"] = {
            name: neuron_indices[name] for name in sorted({name for e in profile["events"] for name in e["targets"]})
        }
    if args.direct_stimulus_json:
        if args.direct_stimulus_profile:
            raise ValueError("choose either a direct stimulus profile or direct stimulus JSON")
        direct = json.loads(Path(args.direct_stimulus_json).read_text(encoding="utf-8"))
        neuron_indices = {n["name"]: int(n["index"]) for n in json.loads((VENDOR_ROOT / "modWorm/neurons.json").read_text())["neurons"]}
        events = direct.get("events") or [direct]
        applied_events = []
        for event in events:
            targets = event.get("targets", [])
            intervals = event.get("intervals_s", [])
            if not targets or not intervals:
                raise ValueError("each direct stimulus event needs targets and intervals_s")
            resolved_currents = {}
            for target in targets:
                name = target.get("cell")
                if name not in neuron_indices:
                    raise ValueError(f"unknown direct-stimulation cell: {name}")
                resolved_currents[name] = float(target.get("current_pA", target.get("peak_pA", 0.0)))
                if not np.isfinite(resolved_currents[name]):
                    raise ValueError(f"invalid direct-stimulation current: {name}")
            applied_intervals = []
            for interval in intervals:
                if not isinstance(interval, (list, tuple)) or len(interval) != 2:
                    raise ValueError(f"invalid stimulus interval: {interval}")
                start_s, stop_s = map(float, interval)
                start_i, stop_i = round(start_s / dt), round(stop_s / dt)
                if start_i < 0 or stop_i > nsteps or stop_i <= start_i:
                    raise ValueError(f"direct stimulus interval outside run: {interval}")
                for name, current in resolved_currents.items():
                    stim[start_i:stop_i, neuron_indices[name]] += current
                applied_intervals.append([start_i * dt, stop_i * dt])
            applied_events.append({"id": event.get("id"), "targets": sorted(resolved_currents),
                                   "currents_pA": resolved_currents, "intervals_s": applied_intervals,
                                   "source": event.get("source")})
        direct_stimulus_manifest = {"id": direct.get("id"), "name": direct.get("name"),
                                    "kind": direct.get("kind"), "events": applied_events,
                                    "application": "sample-aligned rectangular currents injected into Cook external-input matrix"}
    protocol_window = None
    sensory_q = np.zeros(nsteps, dtype=float)
    sensory_adaptation = np.zeros(nsteps, dtype=float)
    sensory_current = np.zeros(nsteps, dtype=float)
    sensory_replay = None
    if args.sensory_replay_npz:
        replay_path = Path(args.sensory_replay_npz)
        if not replay_path.is_absolute():
            replay_path = PROJECT_ROOT / replay_path
        with np.load(replay_path) as replay:
            replay_current = np.asarray(replay["sensory_current_pA"], dtype=float)
            if replay_current.shape != (nsteps, 2):
                raise ValueError(f"replay sensory_current_pA must have shape {(nsteps, 2)}, got {replay_current.shape}")
            sensory_replay = {"current": replay_current,
                              "q": np.asarray(replay["sensory_q"], dtype=float) if "sensory_q" in replay else np.zeros(nsteps),
                              "adaptation": np.asarray(replay["sensory_adaptation"], dtype=float) if "sensory_adaptation" in replay else np.zeros(nsteps),
                              "source": str(replay_path.resolve())}
    if sensory_replay is not None and args.field_mode != "smooth_boundary":
        raise ValueError("sensory-current replay requires --field-mode smooth_boundary")
    if args.protocol in ("ash_sensory",):
        names = {n["name"]: int(n["index"]) for n in json.loads((VENDOR_ROOT / "modWorm/neurons.json").read_text())["neurons"]}
        targets, start_s, stop_s = ("ASHL", "ASHR"), 1.0, 3.0
        sensory_q[round(start_s / dt):min(nsteps, round(stop_s / dt))] = 1.0
        sensory_adaptation, sensory_current = adapt_relative_stimulus(
            sensory_q, dt, gain_pA=args.sensory_gain_pA)
        for target in targets:
            stim[:, names[target]] += sensory_current
        protocol_window = {"targets": targets, "start_s": start_s, "stop_s": stop_s,
                           "sensory_gain_pA": args.sensory_gain_pA, "tau_s": 2.0,
                           "alpha": 0.5, "q_range": [0.0, 1.0],
                           "origin": "Project-derived sensory adapter; uncalibrated experiment profile"}
    elif args.protocol in ("anterior_preset_shift", "timed_touch_avoidance",
                           "timed_touch_avoidance_waveform", "riv_turn"):
        names = {n["name"]: int(n["index"]) for n in json.loads((VENDOR_ROOT / "modWorm/neurons.json").read_text())["neurons"]}
        start_i = round(args.protocol_start_s / dt)
        base_active_mask = np.any(stim != 0, axis=1).copy()
        base_active_samples = np.flatnonzero(base_active_mask)
        base_last_nonzero_s = float(base_active_samples[-1] * dt) if len(base_active_samples) else None
        gap_after_base_s = (args.protocol_start_s - base_last_nonzero_s - dt) if base_last_nonzero_s is not None else None
        if args.protocol == "anterior_preset_shift":
            ant_path = VENDOR_ROOT / PRESET_BY_INPUT["gentle_anterior_touch"]
            ant = np.load(ant_path)
            if start_i + len(ant) > nsteps:
                raise ValueError("duration must include the complete shifted anterior-touch preset")
            stim[start_i:start_i + len(ant)] += ant
            active = np.flatnonzero(np.max(np.abs(ant), axis=0) > 1e-9)
            active_samples = np.flatnonzero(np.any(np.abs(ant) > 1e-9, axis=1))
            exact_active_samples = np.flatnonzero(np.any(ant != 0, axis=1))
            added_active_mask = np.zeros(nsteps, dtype=bool)
            added_active_mask[start_i:start_i + len(ant)] = np.any(ant != 0, axis=1)
            overlap_samples = int(np.count_nonzero(base_active_mask & added_active_mask))
            protocol_window = {"kind": "time_shifted_official_gentle_anterior_preset",
                               "start_s": args.protocol_start_s,
                               "stop_s": args.protocol_start_s + int(exact_active_samples[-1]) * dt,
                               "shifted_array_end_s": args.protocol_start_s + (len(ant) - 1) * dt,
                               "last_nonzero_s": args.protocol_start_s + int(exact_active_samples[-1]) * dt,
                               "last_material_nonzero_s_abs_gt_1e-9_pA": args.protocol_start_s + int(active_samples[-1]) * dt,
                               "base_last_nonzero_s": base_last_nonzero_s,
                               "input_overlap_samples": overlap_samples,
                               "gap_after_base_s": gap_after_base_s,
                               "targets": [next(n["name"] for n in json.loads((VENDOR_ROOT / "modWorm/neurons.json").read_text())["neurons"] if n["index"] == int(i)) for i in active],
                               "max_current_pA_by_cell": {next(n["name"] for n in json.loads((VENDOR_ROOT / "modWorm/neurons.json").read_text())["neurons"] if n["index"] == int(i)): float(np.max(np.abs(ant[:, i]))) for i in active},
                               "combination": f"samplewise additive with posterior-touch start input; {overlap_samples} overlapping samples; {gap_after_base_s:.2f} s zero-sample gap after last base sample; values below 1e-9 pA retained",
                               "preset_sha256": sha256(ant_path), "official_condition_reproduction": False}
        elif args.protocol in ("timed_touch_avoidance", "timed_touch_avoidance_waveform"):
            # Explicit derived condition requested by the user: scale from the
            # ALM columns of the retained anterior preset; AVM receives that scale.
            alm_amp = float(max(np.max(np.abs(np.load(VENDOR_ROOT / PRESET_BY_INPUT["gentle_anterior_touch"])[:, names[c]])) for c in ("ALML", "ALMR")))
            targets = ("ALML", "ALMR", "AVM")
            if args.protocol == "timed_touch_avoidance_waveform":
                ant_path = VENDOR_ROOT / PRESET_BY_INPUT["gentle_anterior_touch"]
                ant = np.load(ant_path)
                source = ant[:, names["ALML"]]
                if start_i + len(source) > nsteps:
                    raise ValueError("duration must include the complete shifted ALM waveform")
                # Preserve the measured ALM waveform and apply the prior derived
                # target assumption: ALML/R plus AVM receive that same waveform.
                for target in targets:
                    stim[start_i:start_i + len(source), names[target]] += source
                active = np.flatnonzero(np.abs(source) > 1e-9)
                exact_active = np.flatnonzero(source != 0)
                added_active_mask = np.zeros(nsteps, dtype=bool)
                added_active_mask[start_i:start_i + len(source)] = source != 0
                overlap_samples = int(np.count_nonzero(base_active_mask & added_active_mask))
                protocol_window = {"kind": "derived_shifted_official_ALM_waveform",
                                   "targets": targets, "source_cell": "ALML",
                                   "start_s": args.protocol_start_s,
                                   "stop_s": args.protocol_start_s + int(exact_active[-1]) * dt,
                                   "shifted_array_end_s": args.protocol_start_s + (len(source) - 1) * dt,
                                   "last_nonzero_s": args.protocol_start_s + int(exact_active[-1]) * dt,
                                   "last_material_nonzero_s_abs_gt_1e-9_pA": args.protocol_start_s + int(active[-1]) * dt,
                                   "base_last_nonzero_s": base_last_nonzero_s,
                                   "input_overlap_samples": overlap_samples,
                                   "max_current_pA_by_cell": {name: float(np.max(np.abs(source))) for name in targets},
                                   "unit": "pA per cell",
                                   "assumption": "AVM and ALMR are assigned the original ALML preset waveform; ALM-to-AVM mapping remains a derived assumption",
                                   "combination": f"samplewise additive with posterior-touch start input; {overlap_samples} overlapping samples; {gap_after_base_s:.2f} s gap after last nonzero base input; values below 1e-9 pA retained in exact stored waveform",
                                   "source_preset_sha256": sha256(ant_path),
                                   "official_condition_reproduction": False}
            else:
                width_s = 2.0
                stop_i = min(nsteps, start_i + round(width_s / dt))
                for target in targets:
                    stim[start_i:stop_i, names[target]] += alm_amp
                protocol_window = {"kind": "derived_flat_pulse", "targets": targets,
                                   "start_s": args.protocol_start_s, "stop_s": stop_i * dt,
                                   "current_pA_each": alm_amp, "unit": "pA per cell",
                                   "assumption": "AVM receives the anterior-preset ALM peak scale; not an official input mapping",
                                   "combination": "samplewise additive with posterior-touch start input; overlap 4.00-6.00 s",
                                   "official_condition_reproduction": False}
        else:
            targets = {"bilateral": ("RIVL", "RIVR"), "left": ("RIVL",),
                       "right": ("RIVR",)}[args.riv_side]
            width_s, amp = 3.0, 2700.0
            stop_i = min(nsteps, start_i + round(width_s / dt))
            for target in targets:
                stim[start_i:stop_i, names[target]] += amp
            protocol_window = {"kind": "derived_flat_pulse", "targets": targets,
                               "start_s": args.protocol_start_s, "stop_s": stop_i * dt,
                               "current_pA_each": amp, "unit": "pA per cell",
                               "assumption": "2700 pA delivered separately to RIVL and RIVR as user-specified derived condition",
                               "riv_side_hypothesis": args.riv_side,
                               "combination": "samplewise additive with posterior-touch start input; overlap is recorded from actual input array",
                               "official_condition_reproduction": False}

    if direct_stimulus_manifest is not None:
        direct_stimulus_manifest["final_external_input_sha256"] = hashlib.sha256(
            np.asarray(stim, dtype="<f8").tobytes()).hexdigest()
        direct_stimulus_manifest["base_input_source"] = args.input

    # The upstream function requests a sheet title absent from the source workbook.
    import pandas as pd  # noqa: PLC0415
    sheets = pd.ExcelFile(workbook).sheet_names
    requested = "hermaphrodite gap jn symmetric"
    resolved_sheet = "herm gap jn symmetric"
    if resolved_sheet not in sheets or requested in sheets:
        raise RuntimeError("Cook gap sheet adapter is no longer a unique mapping")
    original_read_excel = pd.read_excel
    sheet_adapter_calls: list[dict[str, str]] = []

    def read_excel_adapter(*pargs, **kwargs):
        if kwargs.get("sheet_name") == requested:
            kwargs = dict(kwargs)
            kwargs["sheet_name"] = resolved_sheet
            sheet_adapter_calls.append({"requested": requested, "resolved": resolved_sheet})
        return original_read_excel(*pargs, **kwargs)

    pd.read_excel = read_excel_adapter
    try:
        conn_gap_base, conn_syn_base = utils.construct_connectome_Varshney(str(neuron_connect))
        conn_gap, conn_syn = utils.construct_connectome_Cook(str(workbook))
        muscle_map = utils.construct_muscle_map_Hall(str(muscle_points))
    finally:
        pd.read_excel = original_read_excel
    if not sheet_adapter_calls or Path.cwd() != caller_cwd:
        raise RuntimeError("sheet adapter or CWD restoration check failed")

    np.random.seed(args.seed)
    nn = classes_nv.CelegansWorm_NervousSystem_PPC_Julia(conn_gap_base, conn_syn_base)
    mb = classes_mb.CelegansWorm_MuscleBody_PPC_Julia(muscle_map)
    initial_state_hash = hashlib.sha256()
    initial_state_hash.update(np.asarray(nn.initcond, dtype="<f8").tobytes())
    initial_state_hash.update(np.asarray(mb.initcond, dtype="<f8").tobytes())
    if abs(float(nn.timescale) - dt) > 1e-12:
        raise RuntimeError(f"unexpected PPC timestep {nn.timescale}; expected {dt}")
    nn.network_Electrical = n_inter.init_network_Electrical(
        conn_map=conn_gap, conductance_map=np.ones((279, 279)) * 0.1,
        active_mask=np.ones(279, dtype=bool))
    nn.network_Chemical = n_inter.init_network_Chemical(
        conn_map=conn_syn, conductance_map=np.ones((279, 279)) * 0.1,
        polarity_map=n_params.CE.ei_map, active_mask=np.ones(279, dtype=bool))
    from module.worm.PPC_Extension_Bridge.src.configure import configure_extensions
    (m1_edges, neuron_names, reversal_modules, reversal_module_edges, nmr1_edges,
     mellem_edges, replacement_edges) = configure_extensions(args, nn, VENDOR_ROOT, PROJECT_ROOT)
    n_inter.init_vth_Linear(nn)
    mb.fluid_Viscosity = 0.001

    out = Path(args.out)
    if not out.is_absolute():
        out = PROJECT_ROOT / out
    if out.exists():
        raise FileExistsError(out)
    out.mkdir(parents=True)
    if resolved.get("salt_experience_schedule") and not args.salt_experience_schedule_json:
        schedule_path = out / "resolved_experience_schedule.json"
        schedule_path.write_text(json.dumps(resolved["salt_experience_schedule"], indent=2, allow_nan=False) + "\n", encoding="utf-8")
        args.salt_experience_schedule_json = str(schedule_path)
    if temporary_condition_input:
        shutil.copyfile(temporary_condition_input, out / "resolved_direct_stimulus.json")
        temporary_condition_input.unlink(missing_ok=True)
    started = time.time()
    sensory_field = None
    if args.field_mode == "smooth_boundary":
        names = {n["name"]: int(n["index"]) for n in json.loads((VENDOR_ROOT / "modWorm/neurons.json").read_text())["neurons"]}
        nx, ny = args.field_normal_x, args.field_normal_y
        norm = float(np.hypot(nx, ny))
        if abs(norm - 1.0) > 1e-9 or args.field_width_native <= 0:
            raise ValueError("field normal must be unit length and width positive")
        sensory_field = {"enabled": True, "indices": [names["ASHL"], names["ASHR"]],
                         "gain_pA": args.sensory_gain_pA, "tau_s": 2.0, "alpha": 0.5,
                         "current_scale": args.sensory_current_scale,
                         "include_sensory_in_threshold": args.sensory_threshold_mode == "include",
                         "normal_x": nx, "normal_y": ny,
                         "boundary_native": args.field_boundary_native,
                         "width_native": args.field_width_native,
                         "coordinate_units": "Cook/PPC native body coordinates",
                         "q_definition": "logistic((normal dot head_position - boundary_native)/width_native)"}
        parsed_boundaries = []
        if args.field_boundaries_json:
            boundaries = json.loads(args.field_boundaries_json)
            if not isinstance(boundaries, list) or not boundaries:
                raise ValueError("field boundaries must be a non-empty JSON list")
            parsed_boundaries = []
            for entry in boundaries:
                if not isinstance(entry, list) or len(entry) != 4:
                    raise ValueError("each field boundary must be [normal_x, normal_y, boundary_native, width_native]")
                bx, by, bb, bw = map(float, entry)
                if not all(np.isfinite(v) for v in (bx, by, bb, bw)) or abs(np.hypot(bx, by) - 1.0) > 1e-9 or bw <= 0:
                    raise ValueError(f"invalid field boundary: {entry}")
                parsed_boundaries.append([bx, by, bb, bw])
            sensory_field["boundaries_native"] = parsed_boundaries
            sensory_field["q_definition"] = "maximum of logistic fields across configured parallel-or-oriented boundaries"
        if args.field_schedule_json:
            schedule = json.loads(args.field_schedule_json)
            if not isinstance(schedule, list) or not schedule:
                raise ValueError("field schedule must be a non-empty JSON list")
            parsed_schedule = []
            for entry in schedule:
                if not isinstance(entry, list) or len(entry) != 2:
                    raise ValueError("each field schedule keyframe must be [time_s, concentration_contrast_scale]")
                at, scale = map(float, entry)
                if not np.isfinite(at) or not np.isfinite(scale) or at < 0 or at > duration or scale < 0 or (parsed_schedule and at <= parsed_schedule[-1][0]):
                    raise ValueError(f"invalid or unsorted field schedule keyframe: {entry}")
                parsed_schedule.append([at, scale])
            if abs(parsed_schedule[0][0]) > 1e-9:
                raise ValueError("the first field schedule keyframe must start at 0 seconds")
            sensory_field["schedule"] = parsed_schedule
            sensory_field["q_schedule_definition"] = "q(t,x,y)=clamp(0.5+scale(t)*(spatial_q(x,y)-0.5),0,1); linear interpolation between keyframes; hold last value after final keyframe"
        if args.field_schedules_json:
            schedules = json.loads(args.field_schedules_json)
            if not isinstance(schedules, list) or not parsed_boundaries or len(schedules) != len(parsed_boundaries):
                raise ValueError("field schedules must contain one schedule per field boundary")
            parsed_schedules = []
            for schedule in schedules:
                if not isinstance(schedule, list) or not schedule:
                    raise ValueError("each field boundary requires a non-empty schedule")
                parsed = []
                for entry in schedule:
                    if not isinstance(entry, dict) or not {"time", "scale"}.issubset(entry):
                        raise ValueError("each field keyframe must contain time and scale")
                    at, scale = float(entry["time"]), float(entry["scale"])
                    if not np.isfinite(at) or not np.isfinite(scale) or at < 0 or at > duration or scale < 0 or (parsed and at <= parsed[-1][0]):
                        raise ValueError(f"invalid or unsorted field schedule keyframe: {entry}")
                    parsed.append([at, scale])
                parsed_schedules.append(parsed)
            sensory_field["boundary_schedules"] = parsed_schedules
            sensory_field["q_schedule_definition"] = "each boundary has an independent concentration contrast scale; each schedule is linearly interpolated and holds its last value"
        if args.salt_experience_mM is not None:
            if not np.isfinite(args.salt_experience_mM) or args.salt_experience_mM < 0:
                raise ValueError("salt experience concentration must be finite and nonnegative")
            if not np.isfinite(args.salt_initial_head_mM) or args.salt_initial_head_mM < 0:
                raise ValueError("initial head NaCl concentration must be finite and nonnegative")
            if not np.isfinite(args.salt_initial_q) or not 0.0 <= args.salt_initial_q <= 1.0:
                raise ValueError("initial head q must be between 0 and 1")
            salt_vidal = args.salt_extended_modules or args.salt_vidal_module
            salt_hironaka = args.salt_extended_modules or args.salt_hironaka_module
            salt_matsumoto = args.salt_extended_modules or args.salt_matsumoto_module
            names.update({n["name"]: int(n["index"]) for n in json.loads((VENDOR_ROOT / "modWorm/neurons.json").read_text())["neurons"]})
            sensory_field["salt_context"] = {
                "experienced_mM": args.salt_experience_mM,
                "effective_experienced_mM": 50.0 if args.salt_experience_independent else args.salt_experience_mM,
                "experience_independent": args.salt_experience_independent,
                "history_enabled": not args.salt_history_off,
                "experience_source": "configured",
                "common_experience_pre_state": {"context": 0.0, "dag": 0.0, "pkc": 0.5, "unc64": 0.5},
                "test_reset_policy": "carry context/DAG/PKC-1/UNC-64 checkpoint; reset neural voltage/gates, body pose/position and muscle state to the official constructor",
                "experience_phase_scope": "state-only calculation; no body or neural-network integration during acquisition/transfer",
                "experience_state_rule": "derived hypothesis: food-present intervals move context toward clamp((NaCl_mM-50)/150,-1,1); no-food intervals do not update context",
                "transfer_state_rule": "derived hypothesis: context relaxes toward zero with tau_s; selected Vidal states continue toward their baseline with configured time constants",
                "aib_indices": [names["AIBL"], names["AIBR"]],
                "initial_test_mM": args.salt_initial_head_mM,
                "baseline_mM": args.salt_initial_head_mM - (args.salt_initial_q - 0.5) * 150.0 * args.salt_concentration_contrast_scale,
                "range_mM": 150.0, "initial_head_q": args.salt_initial_q,
                "tau_s": 30.0, "release_gain": 0.25, "receptor_gain_pA": 5.0,
                "exc_inhib_ratio": 0.5,
                "concentration_contrast_scale": args.salt_concentration_contrast_scale,
                "component_path": str((PROJECT_ROOT / "module/worm/Hiroki_2022_Salt_Context_Decoding/src/salt_context.jl").resolve()),
                "vidal_step_path": str((PROJECT_ROOT / "module/worm/Vidal_Saez_2024_Multiscale_Salt/src/step.jl").resolve()),
                "hironaka_step_path": str((PROJECT_ROOT / "module/worm/Hironaka_Sumi_2025_ASER_AIY/src/step.jl").resolve()),
                "matsumoto_step_path": str((PROJECT_ROOT / "module/worm/Matsumoto_2024_SMBD_Phase_Integration/src/step.jl").resolve()),
                "extended_modules": args.salt_extended_modules,
                "vidal_enabled": salt_vidal, "hironaka_enabled": salt_hironaka,
                "matsumoto_enabled": salt_matsumoto,
                "active_modules": [name for name, enabled in (("vidal_saez_2024_multiscale_salt", salt_vidal),
                    ("hironaka_sumi_2025_aser_aiy", salt_hironaka),
                    ("matsumoto_2024_smbd_phase_integration", salt_matsumoto)) if enabled],
                "aiy_index": names["AIYR"], "smbd_indices": [names["SMBDL"], names["SMBDR"]],
            }
            module_parameters = json.loads(args.module_parameters_json) if args.module_parameters_json else {}
            parameter_map = {
                "context_tau_s": "tau_s", "release_gain": "release_gain", "receptor_gain_pA": "receptor_gain_pA",
                "field_range_mM": "range_mM", "reference_mM": "baseline_mM",
                "dag_derivative_scale": "extension_derivative_scale", "dag_tau_s": "dag_tau_s",
                "dag_pkc_gain": "dag_pkc_gain", "pkc_tau_s": "pkc_tau_s", "pkc_width_mM": "pkc_width_mM",
                "unc64_tau_s": "unc64_tau_s", "unc64_gain": "unc64_gain",
                "aiy_gain_pA": "aiy_gain_pA", "aiy_reference_release": "aiy_reference",
                "smbd_gain_pA": "smbd_gain_pA",
                "smbd_phase_lag_s": "matsumoto_lag_s",
            }
            for source_key, target_key in parameter_map.items():
                if source_key in module_parameters:
                    sensory_field["salt_context"][target_key] = float(module_parameters[source_key])
            if "smbd_phase_mode" in module_parameters:
                mode = module_parameters["smbd_phase_mode"]
                if mode not in ("relative_neck_v1", "legacy_world_angle"):
                    raise ValueError("smbd_phase_mode must be relative_neck_v1 or legacy_world_angle")
                sensory_field["salt_context"]["matsumoto_mode"] = mode
            if "assumption_note" in module_parameters:
                sensory_field["salt_context"]["module_parameter_assumption_note"] = module_parameters["assumption_note"]
            if args.salt_experience_schedule_json:
                schedule_path = Path(args.salt_experience_schedule_json).resolve()
                try:
                    experience_schedule = json.loads(schedule_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError) as exc:
                    raise ValueError(f"cannot read salt experience schedule: {exc}") from exc
                if not isinstance(experience_schedule, list) or not experience_schedule:
                    raise ValueError("salt experience schedule must be a non-empty list")
                previous_stop = 0.0
                for segment in experience_schedule:
                    start, stop, concentration = (float(segment[key]) for key in ("start_s", "stop_s", "nacl_mM"))
                    if (not all(np.isfinite(v) for v in (start, stop, concentration)) or start < previous_stop
                            or stop <= start or concentration < 0 or not isinstance(segment.get("food_present"), bool)):
                        raise ValueError("experience intervals must be ordered, non-overlapping, and have nonnegative NaCl and a food flag")
                    previous_stop = stop
                if not np.isfinite(args.salt_transfer_wait_s) or args.salt_transfer_wait_s < 0:
                    raise ValueError("salt transfer wait must be finite and nonnegative")
                sensory_field["salt_context"].update({
                    "experience_schedule": experience_schedule,
                    "transfer_wait_s": args.salt_transfer_wait_s,
                    "experience_source": args.salt_experience_source,
                })
            if salt_vidal or salt_hironaka or salt_matsumoto:
                sensory_field["salt_context"].update({
                    "extension_derivative_scale": 5.0, "dag_tau_s": 0.5, "dag_pkc_gain": 1.0,
                    "pkc_tau_s": 2.0, "pkc_width_mM": 20.0, "unc64_tau_s": 2.0,
                    "unc64_gain": 0.2, "aiy_gain_pA": 5.0, "aiy_reference": 0.5,
                    "smbd_gain_pA": 0.05,
                    "extended_module_ids": sensory_field["salt_context"]["active_modules"],
                })
                for source_key, target_key in parameter_map.items():
                    if source_key in module_parameters:
                        sensory_field["salt_context"][target_key] = float(module_parameters[source_key])
            if salt_hironaka:
                # Replace the existing ASER->AIYR Cook chemical edge before applying Hironaka-style decoding.
                nn.network_Chemical[0, names["AIYR"], names["ASER"]] = 0.0
        if sensory_replay is not None:
            sensory_field["replay_current_pA"] = sensory_replay["current"]
            sensory_field["replay_q"] = sensory_replay["q"]
            sensory_field["replay_adaptation"] = sensory_replay["adaptation"]
            sensory_field["replay_q"] = sensory_replay["q"]
            sensory_field["replay_adaptation"] = sensory_replay["adaptation"]
            sensory_field["replay_source"] = sensory_replay["source"]
        if args.sensory_adapter == "odor_module":
            sensory_field["adapter_module_path"] = str(
                (PROJECT_ROOT / "module/worm/Project_2026_Odor_Sensory_Adapter/src/odor_sensory_components.jl").resolve())
            sensory_field["adapter_equation"] = "Project odor_field/native_field + odor_sense + adaptation_step; field width converted to preserve W-N03 q"
        if args.tanimoto_temporal_odor_adapter:
            sensory_field["temporal_odor_module"] = {
                "module_id": "tanimoto_2017_temporal_odor_avoidance_awb_integrator",
                "enabled": True,
                "targets": ["AWBL", "AWBR"],
                "tau_s": 25.0,
                "gain_pA_per_cell": 5.0,
                "diagnostic_current_scale": args.tanimoto_awb_current_scale,
                "q_span": 1.0,
                "input": ("leaky integration of negative q derivative from a fixed saved q trace (offline replay diagnostic)"
                          if sensory_replay is not None else "leaky integration of negative q derivative sampled from current live head position"),
                "mapping_scope": "derived assumption; source reports 2-nonanone AWB calcium dynamics, not W-N03 current mapping",
            }
        if args.record_sensory_pathway_currents:
            sensory_field["record_pathway_currents"] = True
            sensory_field["pathway_cells"] = ["ASHL", "ASHR", "AWBL", "AWBR", "AIBL", "AIBR",
                                               "RIAL", "RIAR", "RIVL", "RIVR", "AVAL", "AVAR",
                                               "AVBL", "AVBR", "VB01", "VD01"]
            sensory_field["pathway_cell_indices"] = [names[n] for n in sensory_field["pathway_cells"]]
            sensory_field["pathway_chemical_edges"] = [
                ["ASHL", "RIAL"], ["ASHR", "AIBR"], ["ASHR", "RIAR"],
                ["AWBL", "RIAL"], ["AWBR", "RIAR"], ["AIBR", "RIAL"],
                ["RIAL", "RIVL"], ["RIAL", "RIVR"], ["RIAR", "RIVL"],
                ["ASHL", "AVAL"], ["ASHL", "AVAR"], ["ASHR", "AVAL"], ["ASHR", "AVAR"],
            ]
            sensory_field["pathway_edge_indices"] = [[names[src], names[dst]]
                                                       for src, dst in sensory_field["pathway_chemical_edges"]]
    sol = ppc.run_network_julia(
        nn, mb, stim, rtol_nv=args.rtol_nv, atol_nv=args.atol_nv,
        rtol_mb=args.rtol_body, atol_mb=args.atol_body, sensory_field=sensory_field,
        solver_backend=args.solver_backend, gpu_vth_policy=args.gpu_vth_policy)
    solver_metadata = {str(k): str(v) for k, v in sol["solver_metadata"].items()}
    voltage = np.asarray(sol["v_solution"])
    gate = np.asarray(sol["s_solution"])
    threshold = np.asarray(sol["v_threshold"])
    force = np.asarray(sol["muscle_force"])
    phi = np.asarray(sol["phi"])
    x = np.asarray(sol["x_solution_raw"])
    y = np.asarray(sol["y_solution_raw"])
    x_display = np.asarray(sol["x_solution"])
    y_display = np.asarray(sol["y_solution"])
    if voltage.shape != (nsteps, 279) or not all(np.isfinite(a).all() for a in (voltage, gate, threshold, force, phi, x, y)):
        raise RuntimeError("non-finite or malformed official solution")

    normalized = voltage - threshold
    muscle_input = m_dyn.fwd_muscle_Inputs(mb, normalized, False)
    calcium_proxy = m_dyn.fwd_muscle_Calcium(mb, muscle_input, False)
    activity = m_dyn.fwd_muscle_Activity(mb, calcium_proxy)
    replay_force = m_dyn.fwd_muscle_Force(mb, activity)
    if args.florman_escape_adapter:
        replay_force[:-1] *= 1.0 + 0.2 * np.asarray(sol["florman_flp18"])[:-1, None]
    # Upstream PPC loop computes force before each step, leaving its final
    # saved row zero; the final row is never applied to the body.
    force_replay_error = float(np.max(np.abs(replay_force[:-1] - force[:-1])))
    if force_replay_error > 1e-7:
        raise RuntimeError(f"official muscle force replay did not match: {force_replay_error}")
    lengths = np.asarray(mb.body_SegLength)
    body_length = float(lengths.sum())
    curvature = np.diff(phi, axis=1) / ((lengths[:-1] + lengths[1:])[None, :] / 2)
    head = np.column_stack((x[:, 0], y[:, 0]))
    com = np.column_stack((x.mean(axis=1), y.mean(axis=1)))
    tangent = x[0, 1] - x[0, 0], y[0, 1] - y[0, 0]
    forward = -np.asarray(tangent) / np.linalg.norm(tangent)
    current_axis = -np.column_stack((x[:, 1] - x[:, 0], y[:, 1] - y[:, 0]))
    current_axis /= np.linalg.norm(current_axis, axis=1)[:, None]

    def motion(a: float, b: float) -> dict:
        lo, hi = round(a / dt), min(nsteps - 1, round(b / dt))
        points = head[lo:hi + 1]
        center = com[lo:hi + 1]
        cdelta = np.diff(center, axis=0)
        span = (hi - lo) * dt
        net = points[-1] - points[0]
        axis_mid = current_axis[lo:hi] + current_axis[lo+1:hi+1]
        axis_mid /= np.linalg.norm(axis_mid, axis=1)[:, None]
        signed_body_axis_speed = np.einsum("ij,ij->i", cdelta, axis_mid).mean() / (dt * body_length)
        return {
            "window_s": [a, hi * dt], "path_length_over_L": float(np.linalg.norm(cdelta, axis=1).sum() / body_length),
            "net_displacement_over_L": float(np.linalg.norm(net) / body_length),
            "forward_axis_mean_velocity_over_L_s": float(signed_body_axis_speed),
            "com_path_length_native": float(np.linalg.norm(cdelta, axis=1).sum()),
            "com_net_displacement_native": float(np.linalg.norm(center[-1] - center[0])),
        }

    windows = []
    if duration > 5:
        windows.append(motion(5, min(10, duration)))
    if duration > 10:
        windows.append(motion(10, duration))
    out_npz = out / "timeseries.npz"
    dynamic_sensory = args.field_mode == "smooth_boundary"
    sensory_q_saved = np.asarray(sol["environment_q"]) if dynamic_sensory else sensory_q
    sensory_adaptation_saved = np.asarray(sol["environment_adaptation"]) if dynamic_sensory else sensory_adaptation
    sensory_current_saved = np.asarray(sol["environment_ash_current"]) if dynamic_sensory else sensory_current
    sensory_head_position_saved = (np.asarray(sol["environment_head_position_native"])
                                   if dynamic_sensory else np.full((nsteps, 2), np.nan))
    nonzero_input_samples = np.flatnonzero(np.any(stim != 0.0, axis=1))
    material_input_samples = np.flatnonzero(np.any(np.abs(stim) > 1e-9, axis=1))
    saa_difference = (np.clip(gate[:, [neuron_names["SAADL"], neuron_names["SAADR"]]], 0.0, 1.0).mean(axis=1)
                      - np.clip(gate[:, [neuron_names["SAAVL"], neuron_names["SAAVR"]]], 0.0, 1.0).mean(axis=1))
    m3_current_saved = np.column_stack((args.m3_saa_smd_adapter * 5.0 * saa_difference,
                                        -args.m3_saa_smd_adapter * 5.0 * saa_difference))
    center_delta = np.diff(com, axis=0)
    axis_mid = current_axis[:-1] + current_axis[1:]
    axis_mid /= np.maximum(np.linalg.norm(axis_mid, axis=1)[:, None], 1e-12)
    axis_speed = np.concatenate(([0.0], np.einsum("ij,ij->i", center_delta, axis_mid) / (dt * body_length)))
    environment_field_manifest = dict(sensory_field) if sensory_field is not None else None
    if environment_field_manifest is not None:
        environment_field_manifest.pop("salt_context", None)
        for replay_key in ("replay_current_pA", "replay_q", "replay_adaptation"):
            environment_field_manifest.pop(replay_key, None)
    salt_experience_trace = ((sensory_field or {}).get("salt_context") or {}).get("experience_trace") or {}
    salt_experience_npz = {f"salt_experience_{key}": np.asarray(values)
                           for key, values in salt_experience_trace.items()}
    np.savez_compressed(
        out_npz, time_s=np.arange(nsteps) * dt, voltage_mV=voltage,
        synaptic_gate=gate, threshold_mV=threshold, input_current_pA=stim,
        feedback_voltage_mV=np.asarray(sol["feedback_voltage_mV"]),
        electrical_conductance_nS=np.asarray(nn.network_Electrical),
        chemical_parameters=np.asarray(nn.network_Chemical),
        muscle_input_native=muscle_input, calcium_proxy_native=calcium_proxy,
        muscle_activity_native=activity, muscle_force_native=force,
        axis_speed_BL_s=axis_speed, muscle_activity_mean=activity.mean(axis=1), muscle_force_mean=force.mean(axis=1),
        phi_rad=phi, curvature_native_inverse_length=curvature,
        x_body_native=x, y_body_native=y,
        x_body_display_smoothed=x_display, y_body_display_smoothed=y_display,
        center_of_mass_native=com, head_forward_axis_unit=forward,
        current_body_axis_unit=current_axis, sensory_q=sensory_q_saved,
        sensory_adaptation=sensory_adaptation_saved, sensory_current_pA=sensory_current_saved,
        sensory_head_position_native=sensory_head_position_saved,
        sensory_path_cell_chemical_current_pA=np.asarray(sol["sensory_path_cell_chemical_current_pA"]),
        sensory_path_cell_gap_current_pA=np.asarray(sol["sensory_path_cell_gap_current_pA"]),
        sensory_path_edge_current_pA=np.asarray(sol["sensory_path_edge_current_pA"]),
        m1_glr1_receptor_state=np.asarray(sol["m1_glr1"]),
        m1_glr5_receptor_state=np.asarray(sol["m1_glr5"]),
        m1_original_edge_current_pA=np.asarray(sol["m1_original_edge_current_pA"]),
        m1_replaced_edge_current_pA=np.asarray(sol["m1_replaced_edge_current_pA"]),
        m3_saa_smd_current_pA=m3_current_saved,
        tanimoto_awb_integrator_state=np.asarray(sol["tanimoto_awb_integrator_state"]),
        tanimoto_awb_current_pA=np.asarray(sol["tanimoto_awb_current_pA"]),
        tanimoto_q_derivative_per_s=np.asarray(sol["tanimoto_q_derivative_per_s"]),
        cheng_awb_low_branch=np.asarray(sol["cheng_awb_low_branch"]),
        cheng_awb_high_branch=np.asarray(sol["cheng_awb_high_branch"]),
        cheng_awb_current_pA=np.asarray(sol["cheng_awb_current_pA"]),
        florman_tyramine_state=np.asarray(sol["florman_tyramine"]),
        florman_flp18_state=np.asarray(sol["florman_flp18"]),
        florman_avb_current_pA=np.asarray(sol["florman_avb_current_pA"]),
        reversal_avr14_state=np.asarray(sol["reversal_avr14_state"]),
        reversal_nmr1_state=np.asarray(sol["reversal_nmr1_state"]),
        reversal_rim_state=np.asarray(sol["reversal_rim_state"]),
        reversal_external_current_pA=np.asarray(sol["reversal_external_current_pA"]),
        reversal_avr14_edge_current_pA=np.asarray(sol["reversal_avr14_edge_current_pA"]),
        reversal_nmr1_edge_current_pA=np.asarray(sol["reversal_nmr1_edge_current_pA"]),
        salt_nacl_mM=np.asarray(sol["salt_nacl_mM"]),
        salt_context_state=np.asarray(sol["salt_context_state"]),
        salt_aser_release=np.asarray(sol["salt_aser_release"]),
        salt_aib_current_pA=np.asarray(sol["salt_aib_current_pA"]),
        salt_dag_state=np.asarray(sol["salt_dag_state"]),
        salt_pkc_state=np.asarray(sol["salt_pkc_state"]),
        salt_unc64_state=np.asarray(sol["salt_unc64_state"]),
        salt_aiy_current_pA=np.asarray(sol["salt_aiy_current_pA"]),
        salt_smbd_current_pA=np.asarray(sol["salt_smbd_current_pA"]),
        salt_matsumoto_neck_angle_rad=np.asarray(sol["salt_matsumoto_neck_angle_rad"]),
        salt_matsumoto_neck_velocity_rad_s=np.asarray(sol["salt_matsumoto_neck_velocity_rad_s"]),
        salt_matsumoto_phase_gate=np.asarray(sol["salt_matsumoto_phase_gate"]),
        salt_matsumoto_nacl_response=np.asarray(sol["salt_matsumoto_nacl_response"]),
        salt_matsumoto_activity=np.asarray(sol["salt_matsumoto_activity"]),
        salt_matsumoto_base_activity=np.asarray(sol["salt_matsumoto_base_activity"]),
        salt_matsumoto_activity_excess=np.asarray(sol["salt_matsumoto_activity_excess"]),
        **salt_experience_npz)
    manifest = {
        "status": "completed", "baseline_id": "worm_modworm_cook_1_0_42_ppc_v1",
        "profile_class": "official_components_composed_profile",
        "source_commit": "10912b4e09c72ba3430573f0b93a48c6e86b5614",
        "condition": args.input, "input_preset": str(preset_rel) if args.input != "no_input" else None, "protocol": args.protocol,
        "input_preset_truncated": bool(args.input != "no_input" and duration < original_duration),
        "input_last_exact_nonzero_s": float(nonzero_input_samples[-1] * dt) if len(nonzero_input_samples) else None,
        "input_last_material_nonzero_gt_1e-9_pA_s": float(material_input_samples[-1] * dt) if len(material_input_samples) else None,
        "sensory_adapter": args.sensory_adapter if dynamic_sensory else None,
        "sensory_threshold_mode": args.sensory_threshold_mode if dynamic_sensory else None,
        "direct_behavior_controller": "disabled; no reversal/turn sequence is applied",
        "official_condition_modified": bool(
            (dynamic_sensory and args.sensory_threshold_mode == "exclude") or
            args.sensory_current_scale != 1.0 or
            bool(direct_stimulus_manifest) or
            args.tanimoto_temporal_odor_adapter or
            args.cheng_awb_intensity_adapter or
            args.m1_glr_adapter or args.mellem_ash_ava_adapter or bool(reversal_modules) or
            (sensory_replay is not None) or
            (args.input != "no_input" and duration < original_duration)),
        "condition_derivation": {
            "preset_prefix_only": bool(args.input != "no_input" and duration < original_duration),
            "sensory_current_excluded_from_Vth": bool(dynamic_sensory and args.sensory_threshold_mode == "exclude"),
            "sensory_current_scale_diagnostic_only": args.sensory_current_scale,
            "live_sensory_scale_diagnostic": bool(args.allow_live_sensory_scale_diagnostic),
            "tanimoto_awb_current_scale_diagnostic_only": args.tanimoto_awb_current_scale if args.tanimoto_temporal_odor_adapter else None,
            "pathway_current_recording": bool(args.record_sensory_pathway_currents),
            "derived_temporal_odor_module": bool(args.tanimoto_temporal_odor_adapter),
            "derived_cheng_awb_intensity_module": bool(args.cheng_awb_intensity_adapter),
            "derived_m1_glr_adapter": bool(args.m1_glr_adapter),
            "derived_mellem_ash_ava_adapter": bool(args.mellem_ash_ava_adapter),
            "derived_reversal_modules": sorted(reversal_modules),
            "saved_sensory_current_offline_replay": sensory_replay is not None,
            "direct_stimulus_profile": args.direct_stimulus_profile,
            "official_full_condition_reproduction": False if (args.sensory_current_scale != 1.0 or direct_stimulus_manifest or sensory_replay is not None or args.tanimoto_temporal_odor_adapter or args.cheng_awb_intensity_adapter or (args.input != "no_input" and duration < original_duration)) else None,
        },
        "runner_source_sha256": launched_source_hashes["runner"],
        "julia_runtime": julia_runtime,
        "ppc_source_sha256": launched_source_hashes["ppc"],
        "network_interactions_source_sha256": launched_source_hashes["network_interactions"],
        "predefined_classes_nv_source_sha256": launched_source_hashes["predefined_classes_nv"],
        "odor_sensory_component_sha256": sha256(PROJECT_ROOT / "module/worm/Project_2026_Odor_Sensory_Adapter/src/odor_sensory_components.jl") if dynamic_sensory and args.sensory_adapter == "odor_module" else None,
        "tanimoto_temporal_odor_adapter": {
            "enabled": bool(args.tanimoto_temporal_odor_adapter),
            "component_source_sha256": sha256(PROJECT_ROOT / "module/worm/Tanimoto_2017_Temporal_Odor_Avoidance/src/temporal_odor_response.jl"),
            "source": "Tanimoto et al. 2017, eLife 6:e21629, doi:10.7554/eLife.21629",
            "targets": ["AWBL", "AWBR"] if args.tanimoto_temporal_odor_adapter else [],
            "target_indices_zero_based": [neuron_names["AWBL"], neuron_names["AWBR"]] if args.tanimoto_temporal_odor_adapter else [],
            "tau_s": 25.0 if args.tanimoto_temporal_odor_adapter else None,
            "gain_pA_per_cell": 5.0 if args.tanimoto_temporal_odor_adapter else None,
            "diagnostic_current_scale": args.tanimoto_awb_current_scale if args.tanimoto_temporal_odor_adapter else None,
            "q_span": 1.0 if args.tanimoto_temporal_odor_adapter else None,
            "action": ("bounded leaky integral of negative replayed q derivative becomes bilateral AWB external current; existing Cook edges determine downstream effects; no behavioral command"
                       if sensory_replay is not None else "bounded leaky integral of negative live q derivative becomes bilateral AWB external current; existing Cook edges determine downstream effects; no behavioral command"),
            "assumptions": ["relative q substitutes for source 2-nonanone concentration", "state maps calcium response to normalized 0..1 proxy", "gain maps proxy to pA and is uncalibrated", "bilateral input symmetry"] if args.tanimoto_temporal_odor_adapter else [],
            "invalid_when": ["q is not an aversive-odor proxy", "source odor identity is assumed without evidence", "a calibrated receptor/current conversion is required"],
        },
        "cheng_awb_intensity_adapter": {
            "enabled": bool(args.cheng_awb_intensity_adapter),
            "source": "Cheng et al. 2021, Frontiers in Molecular Neuroscience 14:748214, doi:10.3389/fnmol.2021.748214",
            "component_source_sha256": sha256(PROJECT_ROOT / "module/worm/Cheng_2021_AWB_Intensity_Transduction/src/awb_intensity_response.jl"),
            "targets": ["AWBL", "AWBR"] if args.cheng_awb_intensity_adapter else [],
            "target_indices_zero_based": [neuron_names["AWBL"], neuron_names["AWBR"]] if args.cheng_awb_intensity_adapter else [],
            "input": "live unsmoothed head q from the W-N01/W-N02 field front end",
            "outputs": "opposing low-q inward and high-q outward current proxies summed into Cook external current at AWBL/AWBR",
            "gain_pA_per_cell": 5.0 if args.cheng_awb_intensity_adapter else None,
            "q_midpoint": 0.5 if args.cheng_awb_intensity_adapter else None,
            "slope_per_q": 12.0 if args.cheng_awb_intensity_adapter else None,
            "action": "per-step AWB external current; downstream Cook connectome and body determine movement; no directional controller",
            "assumptions": ["W-N03 relative q substitutes for source IAA concentration", "q=0.5 approximates crossover between tested low/high IAA concentrations", "sigmoid slope 12 per q and ±5 pA/cell are implementation assumptions", "bilateral AWBL/AWBR symmetric mapping", "source IAA results do not establish the same mapping for W-N03 material" ] if args.cheng_awb_intensity_adapter else [],
            "invalid_when": ["q is not a monotonic concentration proxy", "W-N03 material is assumed identical to IAA without evidence", "calibrated concentration-to-pA mapping is required"],
        },
        "protocol_window": protocol_window,
        "direct_stimulus_profile": direct_stimulus_manifest,
        "mellem_ash_ava_adapter": {
            "enabled": bool(args.mellem_ash_ava_adapter),
            "source": "Mellem et al. 2002 / Piggott et al. 2011, ASH-AVA glutamatergic transmission and GLR-1/GLR-2-dependent AVA currents",
            "targets": [[e[0], e[1]] for e in mellem_edges],
            "edge_current_column_order": [[e[0], e[1]] for e in mellem_edges],
            "action": "replace each existing ASH->AVA Cook edge once with a first-order fast receptor-open state that follows the ASH gate linearly; retained Cook conductance; 0 mV reversal",
            "assumptions": ["ASH gate is a glutamate-release proxy", "linear receptor occupancy and 0.15 s receptor-state tau are not specified by the cited experiments", "GLR-1/2 receptor state is represented by one normalized proxy", "not calibrated to W-N03 material"],
            "source_scope": "nose touch / optogenetic ASH activation, not the current W-N03 material",
        },
        "m1_glr_adapter": {"enabled": bool(args.m1_glr_adapter),
            "component_source_sha256": sha256(PROJECT_ROOT / "module/worm/Zou_2018_Decoding_Sensory_Input_by_Two_Glutamate_Receptors/src/glutamate_receptors.py"),
            "source_targets": [[edge[0], edge[1]] for edge in m1_edges],
            "edge_current_column_order": [[edge[0], edge[1]] for edge in m1_edges],
            "mechanism": "ASH synaptic gate proxy drives low-threshold/fast GLR-1 and high-threshold/slow GLR-5 states; present ASH->AIB chemical edge is replaced, not added twice",
            "glr1_tau_s": 0.15, "glr5_tau_s": 1.5,
            "glr1_weight": 0.7, "glr5_weight": 0.3,
            "reversal_mV": 0.0,
            "derived_assumptions": ["normalized activation curves", "time constants", "channel mixture weights"],
            "source_scope": "Zou et al. 2018 quinine input in ASH and GLR-1/GLR-5 in AIB; not calibrated to W-N03 odor"},
        "receptor_edge_models": [{
            "source": entry["edge"][0], "target": entry["edge"][1], "model": entry["model"],
            "glr1_tau_s": entry["glr1_tau_s"], "glr5_tau_s": entry["glr5_tau_s"],
            "glr1_weight": entry["glr1_weight"], "glr5_weight": entry["glr5_weight"],
            "glr1_mode_code": entry["glr1_mode"],
        } for entry in replacement_edges],
        "reversal_module_adapter": ({
            "enabled_modules": sorted(reversal_modules),
            "avr14": {"source_edges": [[e[0], e[1]] for e in reversal_module_edges],
                       "action": "replace native Cook AIB->RIM chemical current with first-order AVR-14-like inhibitory current",
                       "tau_s": 0.15, "chloride_reversal_mV": -60.0,
                       "assumption": "ECl and receptor kinetics are implementation hypotheses; nose-touch AIB/RIM evidence is not W-N03 validation"},
            "twk40": {"targets": ["AVAL", "AVAR"], "added_leak_nS": 0.1, "E_K_mV": -70.0,
                       "assumption": "Cook leak increment and E_K are illustrative, not measured TWK-40 parameters"},
            "nmr1": {"replaced_edge_fraction": 0.25,
                      "edges": [[e[0], e[1]] for e in nmr1_edges],
                      "tau_on_s": 0.15, "tau_off_s": 2.0,
                      "assumption": "slow component fraction and kinetics are illustrative; replaces part of native AVA excitation, not a fitted NMR-1 current"},
            "rim_state": {"targets": ["AVBL", "AVBR"], "state_tau_s": 0.5, "hyperpolarizing_current_pA": 5.0,
                           "assumption": "RIM gate-to-tyramine proxy and current scale are illustrative; Cook gap coupling remains intact"},
        } if reversal_modules else None),
        "m3_saa_smd_adapter": {"enabled": bool(args.m3_saa_smd_adapter),
            "component_source_sha256": sha256(PROJECT_ROOT / "module/worm/Kramer_2026_Neural_Sequences_Directed_Olfactory_Turning/src/sequence_observer.py"),
            "input_cells": ["SAADL", "SAADR", "SAAVL", "SAAVR"],
            "target_cells": ["SMDDL", "SMDDR", "SMDVL", "SMDVR"],
            "gain_pA": 5.0,
            "action": "instantaneous dorsal-minus-ventral SAA activity biases bilateral SMD external currents; added direct hypothesis, not a reported monosynaptic input or timed sequence controller",
            "source_scope": "Kramer et al. 2026 report SAA sensory/turn-angle-related activity and SMD turn execution/kinematics; gain and local mapping are derived assumptions"},
        "florman_escape_adapter": {"enabled": bool(args.florman_escape_adapter),
            "component_source_sha256": sha256(PROJECT_ROOT / "module/worm/Florman_2022_Escape_Cotransmission/src/escape_cotransmission.py"),
            "release_sources": ["RIML", "RIMR", "AVAL", "AVAR"],
            "tyramine_targets": ["AVBL", "AVBR"], "flp18_targets": "body muscle-force output",
            "mechanism": "RIM gate drives tyramine state and an AVB hyperpolarizing current proxy; RIM/AVA gates drive FLP-18 state and scale bilateral muscle force",
            "tyramine_tau_s": 0.5, "flp18_tau_s": 2.0, "avb_current_gain_pA": 5.0, "muscle_force_gain": 0.2,
            "units": {"current": "pA per AVB cell", "force_gain": "dimensionless multiplier"},
            "assumptions": ["RIM/AVA synaptic gates are normalized release proxies", "state kinetics and magnitudes", "AVB current substitutes for LGC-55 conductance", "FLP-18 scales all muscle force, without tissue-specific NPR-5 kinetics"],
            "source_scope": "Florman & Alkema 2022: escape-associated tyramine and FLP-18, LGC-55 targets, NPR-5 muscle action; mechanosensory escape only, not odor avoidance"},
        "sensory_replay": ({"source": sensory_replay["source"],
            "source_sha256": sha256(Path(sensory_replay["source"])),
            "current_trace_sha256": hashlib.sha256(np.asarray(sensory_replay["current"], dtype="<f8").tobytes()).hexdigest(),
            "diagnostic_current_scale": args.sensory_current_scale,
            "current_targets": ["ASHL", "ASHR"],
            "online_body_sampling": False} if sensory_replay else None),
        "sensory_pathway_current_diagnostic": ({
            "cells": sensory_field["pathway_cells"],
            "cell_indices_zero_based": sensory_field["pathway_cell_indices"],
            "chemical_edge_source_target": sensory_field["pathway_chemical_edges"],
            "chemical_edge_indices_zero_based_source_target": sensory_field["pathway_edge_indices"],
            "chem_current_sign": "positive is effective inward/depolarizing current in Cook dv equation",
            "gap_current_sign": "positive is effective inward/depolarizing current in Cook dv equation",
            "edge_current_sign": "positive is effective inward/depolarizing current at the receiving cell",
            "last_sample_recorded": "nsteps-1 neural coupling evaluations; final saved state has no following neural step",
        } if args.record_sensory_pathway_currents else None),
        "effective_input_sha256": hashlib.sha256(np.asarray(stim, dtype="<f8").tobytes()).hexdigest(),
        "initial_state_sha256": initial_state_hash.hexdigest(),
        "environment_field": environment_field_manifest,
        "salt_context": (None if not sensory_field or "salt_context" not in sensory_field else {
            **{key: value for key, value in sensory_field["salt_context"].items() if key != "experience_trace"},
            "concentration_mapping": "max(0, initial_head_mM + 150 * contrast_scale * (q - initial_head_q))",
            "history_control": ("context_state_off; experience still available to extended modules" if args.salt_history_off else "context enabled"),
            "experience_independent_control": bool(args.salt_experience_independent),
            "ash_input_enabled": args.sensory_gain_pA > 0.0,
            "conditioned_state_initial": float(nn.salt_conditioned_state),
            "test_state_initial": float(nn.salt_context_state[0]),
            "release_model": "relative proxy; clamped basal 0.5 + 0.25*state",
            "receptor_model": "derived GLR-1 excitation minus AVR-14 inhibition proxy; 5 pA scale; Cook mapping assumed",
            "threshold_policy": args.sensory_threshold_mode,
            "extended_modules_enabled": args.salt_extended_modules or args.salt_vidal_module or args.salt_hironaka_module or args.salt_matsumoto_module,
            "extended_module_assumptions": ({"Matsumoto": "relative-neck causal Eq.2/3/11 reduced proxy; Cook segment-centre resampling and state-to-pA map are assumptions", "other_modules": "Vidal DAG/PKC/UNC64 and Hironaka ASER-AIY proxies"} if (args.salt_extended_modules or args.salt_vidal_module or args.salt_hironaka_module or args.salt_matsumoto_module) else None),
            "matsumoto_phase_mode": sensory_field["salt_context"].get("matsumoto_mode", "relative_neck_v1") if sensory_field and "salt_context" in sensory_field else None,
        }),
        "environment_sampling_position": (("fixed saved q/current replay; no online body-to-field feedback" if sensory_replay is not None else "head position solved from live unsmoothed PPC body coordinates at every coupling time; the final t=tf field/current sample is recorded for observation but is not fed to a subsequent neural step") if dynamic_sensory else None),
        "input_preset_sha256": sha256(preset_path) if args.input != "no_input" else None,
        "input_original_duration_s": original_duration if args.input != "no_input" else None,
        "duration_s": duration, "zero_padded_after_preset": duration > original_duration,
        "dt_s": dt, "seed": args.seed,
        "condition_id": resolved.get("condition_id"),
        "condition_path": resolved.get("condition_path"),
        "condition_sha256": resolved.get("condition_sha256"),
        "effective_config": {**{key: value for key, value in resolved.items() if key not in {"runs"}},
                             "seed": args.seed, "seeds": [args.seed]},
        "effective_config_sha256": next((run["effective_config_sha256"] for run in resolved["runs"]
                                          if run["seed"] == args.seed), resolved.get("effective_config_sha256")),
        "config_resolver_version": resolved.get("resolver_version"),
        "config_resolver_sha256": resolved.get("resolver_sha256"),
        "solver": ("GPU CUDA Tsit5 neural + CPU Tsit5 body with PPC loop" if args.solver_backend == "gpu"
                   else "official CVODE_BDF neural + official Tsit5 body with PPC loop"),
        "solver_backend_requested": args.solver_backend,
        "gpu_vth_policy": args.gpu_vth_policy if args.solver_backend == "gpu" else None,
        "solver_backend_scope": "neural ODE on CUDA; body ODE and 10 ms PPC coupling remain CPU" if args.solver_backend == "gpu" else "CPU",
        "solver_metadata": solver_metadata,
        "rtol_nv": args.rtol_nv, "atol_nv": args.atol_nv,
        "rtol_body": args.rtol_body, "atol_body": args.atol_body,
        "official_notebook_settings": {"Cook_adjustments": True, "chemical_and_gap_nS_per_weight": 0.1,
            "official_polarity_map": True, "recomputed_Vth": True, "all_neurons_active": True,
            "sensory_current_in_input_dependent_Vth": (args.sensory_threshold_mode == "include") if dynamic_sensory else None,
            "proprioceptive_feedback": True, "fluid_viscosity": 0.001,
            "initial_body": "official sine-wave constructor; zero offset; zero degrees"},
        "sheet_adapter": sheet_adapter_calls,
        "body_length_native": body_length, "body_segment_count": int(mb.body_SegCount),
        "body_segment_lengths_native": lengths.tolist(),
        "shapes": {"voltage": list(voltage.shape), "muscle_input": list(muscle_input.shape),
            "calcium_proxy": list(calcium_proxy.shape), "activity": list(activity.shape),
            "force": list(force.shape), "curvature": list(curvature.shape), "body_xy": list(x.shape)},
        "muscle_force_replay_max_abs_error": force_replay_error,
        "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
        "windows_after_5s": windows,
        "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
        "voltage_range_mV": [float(voltage.min()), float(voltage.max())],
        "muscle_force_range_native": [float(force.min()), float(force.max())],
        "curvature_range_native_inverse_length": [float(curvature.min()), float(curvature.max())],
        "cwd_restored": str(Path.cwd()) == str(caller_cwd), "wall_s": time.time() - started,
        "timeseries_sha256": sha256(out_npz),
    }
    (out / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    salt_manifest = manifest.get("salt_context")
    if salt_manifest and salt_manifest.get("experience_checkpoint"):
        checkpoint = {key: salt_manifest[key] for key in (
            "common_experience_pre_state", "experience_schedule", "transfer_wait_s", "experience_source",
            "experience_checkpoint", "test_reset_policy", "experience_phase_scope") if key in salt_manifest}
        (out / "experience_checkpoint.json").write_text(json.dumps(checkpoint, indent=2) + "\n")
    print(json.dumps({"out": str(out), "manifest": manifest}, indent=2))


if __name__ == "__main__":
    main()
