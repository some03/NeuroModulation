# Repository implementation rules

This document defines the repository-specific file formats, execution entry points, identifiers, precedence and generation commands. The research-wide principles are in [`../foundation-and-evidence-module-guidelines.md`](../foundation-and-evidence-module-guidelines.md). The current implementation is not fully normalized; current behavior and known gaps are stated explicitly below.

## 1. Directory responsibilities

| Path | Responsibility | Current use and boundary |
| --- | --- | --- |
| `fundamental/` | Adopted baseline and execution entry | `fundamental/worm/run.sh` launches `run_baseline.py` through the Julia Python bridge. The worm baseline and vendored upstream code are under `fundamental/worm/`. |
| `module/<target>/` | Reusable mechanism implementations and adapters | Worm additions are under `module/worm/`. Mechanism calculation belongs in module components; integration and unit conversion belong in an adapter/bridge. Human hearing/vision modules do not yet have a corresponding `module/human/` tree. |
| `stimulation/<target>/` | Stimulus definitions, input waveform and scale | For worm, `stimulation/worm.json` indexes definitions in `stimulation/worm/<stimulus-id>/condition.json`. This is the active stimulus registry. |
| `condition/<target>/` | Model, input and comparison configuration | Worm conditions are grouped below `condition/worm/`; condition files may have nested comparison directories. The path relative to `condition/worm/`, without `.json`, is the viewer catalog ID. |
| `results/<purpose>/` | Executed runs, effective manifests, analysis and evidence | New GUI runs are stored under `results/gui_created/<run-set>/`; other experiments use purpose-specific directories and may split distinct input scales into separate directories. Do not rename or remove historical results as a documentation cleanup. |
| `GUI/` | Condition selection, execution request and result display | `GUI/yaminabe-neural-viewer/` reads generated catalogs, invokes the existing GPU runner through Slurm, and converts saved data to the viewer format. It is not the scientific source of truth for model equations. |
| `docs/` | Repository-specific specifications and task documentation | `docs/implementation-rules.md` is the repository map; `GUI/yaminabe-neural-viewer/DATA_FORMAT.md` owns the viewer JSON contract. |

`experiments/` is not the active condition registry in the current tree. Older documents may refer to `experiments/worm/`; treat those references as historical unless the path exists and is explicitly migrated. Use `condition/<target>/` for new conditions and keep previous result paths intact. `fundamental/output/`, root-level project prototypes, and older result layouts are historical artifacts; do not silently reinterpret them as current runner output.

For other organisms, follow the same responsibility split using paths such as `module/human/`, `condition/human/`, and `stimulation/human/` when those registries are adopted. A target-specific path is not evidence that a model or execution route exists.

## 2. IDs, registration and formats

### 2.1 Modules

- The runtime/catalog ID is currently the module directory basename, for example `Project_2026_Odor_Sensory_Adapter`.
- `GUI/yaminabe-neural-viewer/scripts/build-catalog.py` scans `module/worm/*/`, uses the directory basename as `catalog.modules[].id`, and reads the first README heading as the display label.
- `module.json` is per-module metadata. Its `module_id`, `version`, `inputs`, `states`, `outputs`, `targets`, `status` and `implementation_scope` fields are not yet governed by one enforced schema. Some `module_id` values differ in case or spelling from the directory/runtime ID.
- Do not rename directories to reconcile historical IDs. Preserve the directory ID and add an explicit alias/mapping when a stable metadata ID is needed. A catalog entry alone does not mean the module is connected or active.
- Trace a module from directory and `module.json`, through the adapter/bridge and runner flag, to its enabled fields in the run manifest. Record separately: registered, supported by a given execution path, and enabled for a particular run.

### 2.2 Stimulations

- The worm index is `stimulation/worm.json` (`schema_version: "2.0"`). Each entry has a stable `id`, `directory`, `kind`, `origin`, `targets`, optional `scale`, and `condition_file`.
- The per-stimulation definition in `stimulation/worm/<id>/condition.json` is the source for waveform, targets, amplitude/current, unit, timing, scale and provenance. `worm.json` is the index, not a second independently edited waveform definition.
- The generated viewer index is `GUI/yaminabe-neural-viewer/dist/data/stimulation-worm.json`. The generator combines the index and per-stimulation definition; edit the source files and regenerate instead of hand-editing generated data.
- Stimulation IDs are currently directory IDs. Preserve them when correcting display names or moving result runs.

### 2.3 Conditions

- A worm condition ID is its path relative to `condition/worm/`, without the `.json` suffix; a nested file therefore has a nested ID.
- Condition JSON files are heterogeneous and currently do not declare one common `schema_version`. Preserve source-specific keys; add a versioned schema only with an explicit compatibility adapter.
- `build-catalog.py` discovers JSON files inside `conditions/` directories, includes their contents in `catalog.json`, and uses the JSON filename/path as the catalog ID. Condition folder name is not necessarily an ID stored inside the file.
- `O_` and `H_` describe input provenance as defined in the common guide. They do not describe module selection or outcome.
- `fundamental/worm/run_config.py` is the shared pure-Python source for resolving condition files, stimulus IDs, module IDs, seeds and execution settings. Its preflight path does not import NumPy, Julia, CUDA or Slurm.
- Legacy condition documents are read through explicit typed adapters. Historical `recorded_run_manifest` and result references are provenance only; they are not used to fill missing run settings. Multi-variant documents require an explicit `variant_id`. Unrecognized prose is not used to infer settings.

### 2.4 Runs and result JSON

- The CLI writes its raw run directory at `--out`, including `run_manifest.json`, time-series NPZ and summary data. `run_manifest.json` is the execution record for effective numerical/model settings, source hashes, runtime details, direct-stimulus resolution and module flags.
- The GUI creates a result set named `results/gui_created/new_<timestamp>_<nonce>/`; each selected condition is run into `condition_NN/`. The replay JSON `runs[].id` is a viewer identity, not a substitute for the raw run path or manifest.
- The viewer interchange format is `format: "yaminabe-replay/1"`; its contract is [`GUI/yaminabe-neural-viewer/DATA_FORMAT.md`](../GUI/yaminabe-neural-viewer/DATA_FORMAT.md). Keep raw data and replay conversion linked by result path, condition/stimulation/module IDs and run manifest.
- `config.modules` in a run identifies the modules selected for that run. `moduleStates` records the emitted ON/OFF state where present. Historical files without a state entry mean “unrecorded,” not OFF. Catalog registration and execution-path support must not be inferred from `moduleStates`.
- Results with different main stimulus multipliers or concentration scales belong in distinct purpose/scale directories. Seed, backend, duration and timestamps distinguish runs inside that grouping. Existing results may retain older naming; document their mapping rather than moving them.

## 3. Configuration resolution and execution paths

### 3.1 Current entry points

| Path | Entry | Current behavior |
| --- | --- | --- |
| CLI | `fundamental/worm/run.sh ...` | `run.sh` resolves Julia and invokes `fundamental/worm/run_baseline.py` using `PYTHON_JL` (default: root `.venv/bin/python-jl`). The shared resolver defaults to GPU and `frozen`; a seed is required from the condition or an explicit option. |
| GPU/CLI or batch | Same `run.sh`; set `solver_backend` in the condition or explicitly pass `--solver-backend gpu` | Uses the GPU neural solver; PPC/body coupling remains on its existing path. Record the actual backend and tolerances in the run manifest. |
| GUI GPU | `python3 GUI/yaminabe-neural-viewer/server.py` | Requires a Slurm job ID. The API invokes `srun --jobid=… --gres=gpu:1 …` and passes flags to the same baseline runner. It does not launch a second scientific implementation. |

Julia resolution in `run.sh` is `JULIA_EXECUTABLE` → `PATH` → `~/.juliaup/bin/julia`; it exports the selected absolute executable and uses `fundamental/worm/vendor/julia/` as the Julia project. `PYTHON_JL` overrides the Python bridge path. Record executable, version, project and relevant environment/configuration in the manifest when they affect execution.

### 3.2 Shared precedence and resolved configuration

The CLI (`run_baseline.py --condition-id …`) and GUI `/api/resolve` and `/api/run` call the same `resolve_run_config(s)` implementation. The precedence is common defaults → condition JSON → explicit CLI/GUI overrides. An explicit empty `module_ids` list replaces the condition list. `0` and `false` are values, not missing values. The GUI marks only edited controls as overrides. It supports GPU execution only and rejects a CPU condition instead of silently changing its backend; changing it requires an explicit `solver_backend=gpu` override.

No seed is implicit: a condition or explicit override must supply one. `seeds` is a replacement list, is validated for range and duplicates, and expands into one run per seed; paired conditions use the same seed list and record comparison links. The common Vth default is `frozen`; `base` remains an explicit choice. A CPU request with `frozen` is rejected because that execution path does not implement it. No automatic backend or Vth fallback occurs. The shared resolver also normalizes experience schedules, food flags, transfer waits and reversed schedule variants. Environment placement is supplied as `field_anchors`; the resolver derives the boundaries using the effective field width.

Use `python3 fundamental/worm/run_baseline.py --resolve-config --condition-id <ID>` to inspect the resolved config without launching Julia, GPU or Slurm. Use `--compare-condition-ids <ID1> <ID2> --seeds 1 2` to preview a paired multi-seed comparison. `--overrides-json` accepts explicit values including `0`, `false` and `"module_ids": []`. The GUI provides the same preflight through `/api/resolve` and displays the returned JSON before starting a run. Unchanged GUI controls are omitted from overrides; select GPU explicitly to replace a CPU condition.

The shared resolver reads `stimulation/worm.json` and its condition files for the selected `stimulation_id`, including `combine_with`, preset arrays, direct events and environment parameters. If duration is omitted, it is derived from the selected preset and any longer direct-stimulus interval. Per-run manifests include the condition path and content hash, resolved config, override before/after values, resolver/source hash, seed-specific computational hash, active module IDs, and comparison seed/condition. GUI and CLI execution arguments are generated from that resolved config. Settings that this Cook/PPC route cannot represent (including unsupported initial-state payloads or module wiring) fail during preflight.

## 4. Module connection contract

Every module/adapter registration should identify, as applicable:

- supported baseline/profile, execution path and CPU/GPU support;
- input IDs, units and sampling/update time;
- internal state and initialization/carry/reset behavior;
- output and target IDs, units, sign convention and scale;
- dependency, conflict and interaction with existing paths;
- additive, differential, replacement or parallel action;
- individual OFF versus zero-gain semantics;
- effects on equilibrium/Vth, normalization and downstream output;
- provenance, evidence level, assumptions and invalid-use conditions.

Put the mechanism equation/state transition in the module, and baseline-specific wiring and conversions in its adapter/bridge. A runner flag may select a module, but must not contain a second copy of its biological equation. Verify the registered entry point is the file actually imported/called by each advertised execution path.

## 5. Result and display contract

The JSON contract and array ordering are defined in `GUI/yaminabe-neural-viewer/DATA_FORMAT.md`. In addition:

- time samples describe states at a time; interval inputs must state whether they apply to the preceding or following interval;
- condition/run arrays must preserve cell/edge/body-point ordering and identify that ordering;
- `null` is missing/unrecorded; numeric zero is a measured or applied zero. Never serialize JSON `NaN` or `Infinity`;
- when the final saved state has no following integration step, save actual state variables at the final time, but mark currents that would only be applied on a next step as missing;
- provide units, sign, time origin and sampling interval for each series. Distinguish acquired, transferred and test time origins for experience schedules;
- display downsampling, rounding and interpolation must be recorded and must not replace the source time series used for analysis;
- large-data aggregation must use bounded/iterative algorithms rather than spreading a long series into function arguments;
- do not synthesize an activity or effect trace from a connection graph and present it as a recorded value.

## 6. Catalogs and generated artifacts

`GUI/yaminabe-neural-viewer/scripts/build-catalog.py` generates:

- `dist/data/catalog.json` from `module/worm/*/module.json`, README headings, and condition files under `condition/worm/`;
- `dist/data/stimulation-worm.json` from `stimulation/worm.json` and each indexed `condition_file`.

Regenerate both with:

```bash
cd GUI/yaminabe-neural-viewer
python3 scripts/build-catalog.py
```

The source files are authoritative; generated catalog JSON is not hand-edited. The current generated catalog has no top-level schema version, and module/condition source files are not validated against a formal JSON Schema. Do not claim schema enforcement until it exists.

Salt replay/demo artifacts have two source-data rebuild paths:

```bash
python3 GUI/yaminabe-neural-viewer/scripts/build-salt-demo.py
python3 GUI/yaminabe-neural-viewer/scripts/rebuild-salt-demo.py
```

Both read existing result directories; the first also writes a summary/report under its result output. They are result converters, not simulation runners. Their output must remain valid JSON with non-finite values converted to `null`.

## 7. Change and verification practice

When changing shared code, inspect the registered entry point and call path first. Verify the directly affected contract: IDs and referenced paths, effective config, module ON/OFF scope, retained state, raw-to-viewer conversion, missing/final samples, and large arrays as applicable. Use short representative runs only when shared scientific execution behavior changed; documentation-only changes do not require a long GPU run.

Current audit gaps to close without breaking historic results:

- condition JSON does not yet have a repository-wide schema or shared resolver;
- CLI and GUI defaults differ for seed and Vth policy;
- module metadata IDs are not always identical to runtime directory IDs;
- generated catalogs have no declared schema version or automated source-schema validation;
- older `experiments/` references and legacy result layouts require explicit mapping, not destructive migration.
