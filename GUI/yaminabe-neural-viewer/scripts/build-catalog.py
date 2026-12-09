#!/usr/bin/env python3
"""Build the lightweight module and condition chooser catalog for the viewer."""

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
VIEWER = ROOT / "GUI" / "yaminabe-neural-viewer"


def heading(path: Path, fallback: str) -> str:
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("# "):
                return line[2:].strip()
    return fallback.replace("_", " ")


def paper_sources(folder: Path) -> list[dict[str, str]]:
    sources: list[dict[str, str]] = []
    module_file = folder / "module.json"
    metadata = {}
    if module_file.exists():
        try:
            metadata = json.loads(module_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass

    def add(label: str, url: str) -> None:
        url = url.rstrip(".,;]}\"'")
        if url.startswith("https://doi.org/") and not any(item["url"] == url for item in sources):
            sources.append({"label": label.strip() or url.removeprefix("https://doi.org/"), "url": url})
        elif url.startswith("https://arxiv.org/") and not any(item["url"] == url for item in sources):
            sources.append({"label": label.strip() or "arXiv", "url": url})
        elif url.startswith("https://pubmed.ncbi.nlm.nih.gov/") and not any(item["url"] == url for item in sources):
            sources.append({"label": label.strip() or "PubMed", "url": url})

    for filename in ("README.md", "sources.md"):
        path = folder / filename
        if not path.exists():
            continue
        content = path.read_text(encoding="utf-8", errors="replace")
        for label, url in re.findall(r"\[([^\]]+)\]\((https?://[^)]+)\)", content):
            add(label, url)

    source_text = str(metadata.get("source", ""))
    source_url = metadata.get("source_url")
    if source_url:
        add(source_text, str(source_url))
    for citation in source_text.split(";"):
        dois = re.findall(r"10\.\d{4,9}/[^\s,;]+", citation)
        for doi in dois:
            add(citation.split("doi:", 1)[0].strip(" ;") or source_text, f"https://doi.org/{doi}")
    for pmid in re.findall(r"PMID\s*:?\s*(\d+)", source_text, re.IGNORECASE):
        add(source_text, f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/")
    return sources


def module_metadata(folder: Path) -> dict:
    try:
        return json.loads((folder / "module.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


modules = []
for folder in sorted((ROOT / "module" / "worm").iterdir()):
    if not folder.is_dir() or folder.name.startswith(".") or folder.name == "__pycache__":
        continue
    metadata = module_metadata(folder)
    modules.append({
        "id": folder.name,
        "label": heading(folder / "README.md", folder.name),
        "path": folder.relative_to(ROOT).as_posix(),
        "sources": paper_sources(folder),
        "scope": metadata.get("implementation_scope", metadata.get("scope", "")),
        "targets": metadata.get("targets", []),
        "inputs": metadata.get("inputs", []),
        "states": metadata.get("states", []),
        "outputs": metadata.get("outputs", []),
        "status": metadata.get("status", ""),
    })

conditions = []
condition_root = ROOT / "condition" / "worm"
for folder in sorted(condition_root.iterdir()):
    if not folder.is_dir() or folder.name.startswith("_"):
        continue
    for condition_file in sorted(path for path in folder.rglob("*.json")
                                 if "conditions" in path.parts and not any(part.startswith("_") for part in path.relative_to(condition_root).parts)):
        try:
            condition = json.loads(condition_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        display_id = condition_file.parent.parent.name if condition_file.stem == "condition" else condition_file.stem
        conditions.append({
            "id": condition_file.relative_to(condition_root).with_suffix("").as_posix(),
            "label": str(display_id),
            "group": heading(folder / "README.md", folder.name),
            "path": condition_file.relative_to(ROOT).as_posix(),
            "data": condition,
        })

output = VIEWER / "dist" / "data" / "catalog.json"
output.write_text(json.dumps({"modules": modules, "conditions": conditions}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Wrote {len(modules)} modules and {len(conditions)} conditions to {output}")

stimulation_index = json.loads((ROOT / "stimulation" / "worm.json").read_text(encoding="utf-8"))
indexed_stimulations = {item.get("id"): item for item in stimulation_index.get("stimulations", [])}
directory_stimulations = []
for folder in sorted((ROOT / "stimulation" / "worm").iterdir()):
    if not folder.is_dir() or folder.name.startswith("_"):
        continue
    condition_file = folder / "condition.json"
    try:
        stimulus = json.loads(condition_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        continue
    item = {**indexed_stimulations.get(folder.name, {}), "id": stimulus.get("stimulus_id") or stimulus.get("id") or folder.name,
            "directory": folder.relative_to(ROOT).as_posix(),
            "condition_file": condition_file.relative_to(ROOT).as_posix()}
    item["name"] = stimulus.get("name") or item.get("name") or item["id"].replace("_", " ")
    if item["id"] == "nacl_context_experience_1x":
        item["name"] = stimulus.get("name") or "塩経験・濃度条件（1×）"
    elif item["id"] == "nacl_context_experience_500x":
        item["name"] = stimulus.get("name") or "塩経験・濃度条件（500×）"
    item["gain_pA"] = stimulus.get("gain_pA", item.get("gain_pA"))
    item["multiplier"] = stimulus.get("multiplier", item.get("multiplier"))
    item["targets"] = stimulus.get("targets", item.get("targets", []))
    item["data"] = stimulus
    directory_stimulations.append(item)
stimulation_index["stimulations"] = directory_stimulations
stimulation_output = VIEWER / "dist" / "data" / "stimulation-worm.json"
stimulation_output.write_text(json.dumps(stimulation_index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Wrote {len(stimulation_index.get('stimulations', []))} stimulations to {stimulation_output}")

stimulation_by_id = {item["id"]: item for item in directory_stimulations}

def resolve_stimulation(condition: dict) -> str | None:
    explicit = condition.get("stimulation_id") or condition.get("stimulus_id")
    stimulus = condition.get("stimulus", {})
    if explicit in stimulation_by_id:
        return explicit
    if isinstance(stimulus, dict):
        explicit = stimulus.get("stimulation_id") or stimulus.get("stimulus_id")
        if explicit in stimulation_by_id:
            return explicit
        multiplier = stimulus.get("multiplier")
        gain = stimulus.get("gain_pA")
        if multiplier is not None:
            for item in directory_stimulations:
                if item.get("scale") != multiplier:
                    continue
                condition_path = ROOT / item.get("condition_file", "")
                try:
                    metadata = json.loads(condition_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    metadata = {}
                if gain is None or metadata.get("gain_pA") == gain:
                    return item["id"]
    return None


def result_profile(directory: Path, manifest: dict) -> dict:
    module_catalog = manifest.get("module_catalog", {})
    profiles = []
    for condition in manifest.get("conditions", []):
        module_ids = []
        for name in condition.get("module_names", []):
            entry = module_catalog.get(name, {})
            path = entry.get("directory", name)
            module_ids.append(Path(path).name)
        reference = condition.get("condition_file_reference") or condition.get("condition_file")
        condition_id = None
        if reference:
            condition_id = str(reference).removeprefix("condition/worm/").removesuffix(".json")
        stimulus_id = resolve_stimulation(condition)
        profiles.append({**condition, "moduleIds": module_ids,
                         "conditionId": condition_id, "stimulationId": stimulus_id})
    return {"resultDirectory": directory.relative_to(ROOT).as_posix(), "conditions": profiles}


demo_sources = [VIEWER / "dist" / "data" / "demo-reversal-candidates.json",
                VIEWER / "dist" / "data" / "demo-reversal-candidates-scale100.json",
                VIEWER / "dist" / "data" / "demo-reversal-candidates-scale500.json"]
demo_sets = {}
for demo_file in demo_sources:
    if not demo_file.exists():
        continue
    try:
        demo = json.loads(demo_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        continue
    if demo.get("runs"):
        demo_sets[demo["runs"][0].get("comparisonSet")] = demo["runs"]

result_profiles = {}
for result_file in sorted((ROOT / "results").rglob("condition_modules.json")):
    try:
        manifest = json.loads(result_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        continue
    available = {item.get("condition_name"): item for item in manifest.get("conditions", []) if item.get("condition_name")}
    if not available:
        continue
    for comparison_set, runs in demo_sets.items():
        matched_names = [next((name for name in available if run.get("id", "").endswith("_" + name)), None) for run in runs]
        if not matched_names or any(name is None for name in matched_names):
            continue
        scale_match = re.search(r"_scale(\d+)", comparison_set or "")
        if scale_match and result_file.parent.name != f"感覚入力後退機構比較_{scale_match.group(1)}倍":
            continue
        if scale_match and any(item.get("stimulus", {}).get("multiplier") != int(scale_match.group(1))
                               for item in (available[name] for name in matched_names)):
            continue
        existing = result_profiles.get(comparison_set)
        if existing and existing.get("resultDirectory", "").find("reversal_candidates_") == -1:
            continue
        profile = result_profile(result_file.parent, manifest)
        catalog_ids = {item["id"] for item in conditions}
        for item in profile["conditions"]:
            if item.get("conditionId") not in catalog_ids:
                # Older result manifests may reference a pre-migration flat condition path.
                match = next((record for record in conditions
                              if record["data"].get("condition_id") == item.get("condition_name")
                              and record["data"].get("stimulus", {}).get("multiplier") == item.get("stimulus", {}).get("multiplier")), None)
                item["conditionId"] = match["id"] if match else None
        result_profiles[comparison_set] = profile

result_output = VIEWER / "dist" / "data" / "reversal-condition-modules.json"
result_output.write_text(json.dumps(result_profiles, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
print(f"Wrote {len(result_profiles)} result chooser profiles to {result_output}")

# The primary replay combines result directories into one recording. Attach the
# corresponding setup to each run so selecting it also selects module/condition/stimulus.
primary_recording = VIEWER / "dist" / "data" / "result-cook.json"
if primary_recording.exists():
    recording = json.loads(primary_recording.read_text(encoding="utf-8"))
    run_choosers = {}
    for source in recording.get("provenance", {}).get("source", []):
        source_path = ROOT / source
        config_path = source_path.parent / "condition_modules.json"
        try:
            manifest = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        references = {item.get("id"): item for item in manifest.get("experiment_refs", {}).get("conditions", [])}
        conditions_by_name = {item.get("condition_name"): item for item in manifest.get("conditions", []) if item.get("condition_name")}
        module_catalog = manifest.get("module_catalog", {})
        for run_id in set(references) | set(conditions_by_name):
            reference = references.get(run_id, {})
            condition = conditions_by_name.get(run_id, {})
            module_names = reference.get("module_ids") or condition.get("module_names", [])
            module_ids = []
            for name in module_names:
                path = module_catalog.get(name, {}).get("directory", name)
                module_ids.append(Path(path).name)
            condition_path = reference.get("path") or condition.get("condition_file_reference") or condition.get("condition_file")
            condition_id = str(condition_path).removeprefix("condition/worm/").removesuffix(".json") if condition_path else f"results/{source_path.parent.name}/{run_id}"
            stimulation_ids = reference.get("stimulation_ids", [])
            if not stimulation_ids:
                stimulus_id = resolve_stimulation(condition)
                stimulation_ids = [stimulus_id] if stimulus_id else []
            run_choosers[run_id] = {"moduleIds": module_ids, "conditionId": condition_id,
                                    "stimulationId": stimulation_ids[0] if stimulation_ids else None,
                                    "stimulationIds": stimulation_ids,
                                    "conditionLabel": run_id if not condition_path else None,
                                    "resultDirectory": source_path.parent.relative_to(ROOT).as_posix(),
                                    "resultConditionDirectory": run_id}
    for run in recording.get("runs", []):
        if run.get("id") in run_choosers:
            run["chooser"] = run_choosers[run["id"]]
    primary_recording.write_text(json.dumps(recording, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Attached chooser metadata to {sum('chooser' in run for run in recording.get('runs', []))} primary result runs")
