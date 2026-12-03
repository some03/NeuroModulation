"""Run fixed-waveform ASH/AWB current-scale probes for 08-8."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/08-8_sensory_gain_diagnostic_20261203"
SOURCE = ROOT / "results/08-8_temporal_odor_20261203/runs/E_awb_current_connected/timeseries.npz"
RUNNER = ROOT / "fundamental/worm/run.sh"
DURATION_S = 12.0
DT_S = 0.01
SEED = 8202027
CONDITIONS = {
    "scale_1x": (1.0, 1.0),
    "ash_100x": (100.0, 1.0),
    "ash_500x": (500.0, 1.0),
    "awb_100x": (1.0, 100.0),
    "awb_500x": (1.0, 500.0),
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with np.load(SOURCE) as source:
        nsteps = round(DURATION_S / DT_S) + 1
        replay = {
            "sensory_current_pA": np.asarray(source["sensory_current_pA"][:nsteps], dtype=float),
            "sensory_q": np.asarray(source["sensory_q"][:nsteps], dtype=float),
            "sensory_adaptation": np.asarray(source["sensory_adaptation"][:nsteps], dtype=float),
        }
    if any(a.shape[0] != nsteps for a in replay.values()):
        raise ValueError("source 08-8 trace is too short for the requested replay")
    raw_trace = np.asarray(replay["sensory_current_pA"], dtype="<f8").tobytes()
    temporal_input = np.asarray(replay["sensory_q"], dtype="<f8").tobytes()

    with tempfile.TemporaryDirectory(prefix="08-8-sensory-replay-") as temp:
        replay_path = Path(temp) / "fixed_08_8_trace.npz"
        np.savez_compressed(replay_path, **replay)
        run_status = {}
        for label, (ash_scale, awb_scale) in CONDITIONS.items():
            out = OUT / "runs" / label
            if (out / "run_manifest.json").is_file():
                prior = json.loads((out / "run_manifest.json").read_text())
                if prior.get("status") == "completed":
                    run_status[label] = "completed"
                    continue
            if out.exists():
                # Preserve a failed/incomplete directory as evidence; do not
                # overwrite it or let it prevent independent gain arms.
                run_status[label] = "incomplete_output_preserved"
                continue
            cmd = [str(RUNNER), "--input", "gentle_posterior_touch", "--duration-s", str(DURATION_S),
                   "--seed", str(SEED), "--allow-truncated-preset", "--field-mode", "smooth_boundary",
                   "--field-width-native", "2.0", "--field-boundary-native", "10.24",
                   "--field-normal-x", "-1", "--field-normal-y", "0", "--sensory-gain-pA", "5",
                   "--sensory-adapter", "odor_module", "--sensory-threshold-mode", "include",
                   "--sensory-replay-npz", str(replay_path), "--sensory-current-scale", str(ash_scale),
                   "--tanimoto-temporal-odor-adapter", "--tanimoto-awb-current-scale", str(awb_scale),
                   "--record-sensory-pathway-currents", "--out", str(out.relative_to(ROOT))]
            env = os.environ.copy()
            env["JULIA_EXECUTABLE"] = "/work/a-uchida/.juliaup/bin/julialauncher"
            completed = subprocess.run(cmd, cwd=ROOT, env=env, text=True,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if completed.returncode:
                failed_dir = OUT / "runs"
                failed_dir.mkdir(parents=True, exist_ok=True)
                (failed_dir / f"{label}.failed.log").write_text(completed.stdout)
                run_status[label] = f"failed_exit_{completed.returncode}"
            else:
                run_status[label] = "completed"

    manifest = {
        "task": "08-8 fixed sensory waveform gain diagnostic",
        "status": "completed",
        "diagnostic_only": True,
        "official_experiment_reproduction": False,
        "source_run": "results/08-8_temporal_odor_20261203/runs/E_awb_current_connected/",
        "source_timeseries_sha256": sha256(SOURCE.read_bytes()),
        "replay": {
            "duration_s": DURATION_S, "dt_s": DT_S, "samples": nsteps,
            "seed": SEED,
            "replay_input_npz": "runs/replay_input.npz",
            "sensory_current_targets": ["ASHL", "ASHR"],
            "sensory_current_pA_sha256": sha256(raw_trace),
            "q_sha256": sha256(temporal_input),
            "ASH_current_trace_fixed_across_conditions": True,
            "q_and_adaptation_trace_fixed_across_conditions": True,
            "body_to_field_feedback": "disabled for replay; q/current are fixed saved traces",
        },
        "common": {
            "base_input": "gentle_posterior_touch preset; all 6.75 s exact nonzero samples retained",
            "initial_state_and_seed": "same official constructor and seed; matched hashes checked below",
            "field_parameters": {"normal": [-1.0, 0.0], "boundary_native": 10.24, "width_native": 2.0},
            "threshold_mode": "include; unchanged across all gain arms",
            "solver": "standard run_baseline.py defaults",
            "feedback_controllers": "no direct turn/reversal controller; AWB temporal adapter is enabled at the requested scale",
            "pathway_recording": "selected postsynaptic net chemical/electrical current plus selected chemical edge current; positive means effective inward current in Cook dv equation",
        },
        "conditions": {k: {"ash_sensory_current_scale": v[0], "awb_current_scale": v[1],
                           "run_dir": f"runs/{k}/", "status": run_status.get(k, "not_run")} for k, v in CONDITIONS.items()},
    }
    run_manifests = {k: json.loads((OUT / "runs" / k / "run_manifest.json").read_text())
                     for k in CONDITIONS if (OUT / "runs" / k / "run_manifest.json").is_file()}
    matching_runs = list(run_manifests.values())
    manifest["matching"] = {
        "all_initial_state_hashes_equal": len({m["initial_state_sha256"] for m in matching_runs}) == 1 if matching_runs else False,
        "all_base_input_hashes_equal": len({m["effective_input_sha256"] for m in matching_runs}) == 1 if matching_runs else False,
        "all_seed_equal": len({m["seed"] for m in matching_runs}) == 1 if matching_runs else False,
        "all_duration_equal": len({m["duration_s"] for m in matching_runs}) == 1 if matching_runs else False,
    }
    manifest["completed_run_count"] = len(run_manifests)
    manifest["failed_or_incomplete_conditions_continue"] = True
    if not all(manifest["matching"].values()):
        manifest["status"] = "completed_with_condition_failures_or_matching_error"
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
