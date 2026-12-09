"""Adapter setup for optional Cook/PPC extension modules."""
from __future__ import annotations
import json

def configure_extensions(args, nn, VENDOR_ROOT, PROJECT_ROOT):
    m1_edges = []
    if args.m1_glr_adapter:
        neuron_names = {n["name"]: int(n["index"]) for n in json.loads((VENDOR_ROOT / "modWorm/neurons.json").read_text())["neurons"]}
        for source in ("ASHL", "ASHR"):
            for target in ("AIBL", "AIBR"):
                si, ti = neuron_names[source], neuron_names[target]
                if nn.network_Chemical[0, ti, si] != 0:
                    m1_edges.append((source, target, si, ti))
        if not m1_edges:
            raise RuntimeError("M1 enabled but the Cook chemical matrix has no ASH->AIB edge")
    neuron_names = {n["name"]: int(n["index"]) for n in json.loads((VENDOR_ROOT / "modWorm/neurons.json").read_text())["neurons"]}
    reversal_modules = {item.strip() for item in args.reversal_module_set.split(",") if item.strip()}
    valid_reversal_modules = {"avr14", "twk40", "nmr1", "rim_state"}
    if reversal_modules - valid_reversal_modules:
        raise ValueError(f"unknown reversal module(s): {sorted(reversal_modules-valid_reversal_modules)}")
    reversal_module_edges = []
    if "avr14" in reversal_modules:
        for source in ("AIBL", "AIBR"):
            for target in ("RIML", "RIMR"):
                si, ti = neuron_names[source], neuron_names[target]
                if nn.network_Chemical[0, ti, si] != 0:
                    reversal_module_edges.append((source, target, si, ti))
        if not reversal_module_edges:
            raise RuntimeError("AVR-14 adapter requested but Cook has no AIB->RIM chemical edge")
    nmr1_edges = []
    if "nmr1" in reversal_modules:
        for source, si in neuron_names.items():
            for target in ("AVAL", "AVAR"):
                ti = neuron_names[target]
                if nn.network_Chemical[0, ti, si] != 0 and abs(nn.network_Chemical[1, ti, si]) < 1e-9:
                    nmr1_edges.append((source, target, si, ti))
        if not nmr1_edges:
            raise RuntimeError("NMR-1 adapter requested but no excitatory Cook chemical input to AVA was found")
    if reversal_modules:
        nn.reversal_adapter = {
            "enabled": True,
            "modules": sorted(reversal_modules),
            "avr14_edges": [[e[2], e[3]] for e in reversal_module_edges],
            "avr14_tau_s": 0.15, "avr14_ecl_mV": -60.0,
            "nmr1_edges": [[e[2], e[3]] for e in nmr1_edges],
            "nmr1_fraction": 0.25, "nmr1_tau_on_s": 0.15, "nmr1_tau_off_s": 2.0,
            "twk40_indices": [neuron_names["AVAL"], neuron_names["AVAR"]],
            "twk40_g_nS": 0.1, "twk40_ek_mV": -70.0,
            "rim_indices": [neuron_names["RIML"], neuron_names["RIMR"]],
            "rim_state_tau_s": 0.5, "rim_avb_indices": [neuron_names["AVBL"], neuron_names["AVBR"]],
            "rim_avb_gain_pA": 5.0,
        }
    mellem_edges = []
    if args.mellem_ash_ava_adapter:
        from module.worm.Mellem_2002_ASH_AVA_Glutamatergic.src.ash_ava_adapter import (
            cook_adapter_spec,
        )
        for source in ("ASHL", "ASHR"):
            for target in ("AVAL", "AVAR"):
                si, ti = neuron_names[source], neuron_names[target]
                if nn.network_Chemical[0, ti, si] != 0:
                    mellem_edges.append((source, target, si, ti))
        if not mellem_edges:
            raise RuntimeError("Mellem adapter enabled but no Cook ASH->AVA edge exists")
    # Both hypotheses replace distinct existing ASH chemical edges. They share
    # one generic receptor-edge engine, but retain edge-specific kinetics and
    # occupancy rules so enabling both never replaces or adds an edge twice.
    replacement_edges = []
    if args.m1_glr_adapter:
        replacement_edges.extend({
            "edge": edge, "model": "m1_glr1_glr5", "glr1_tau_s": 0.15,
            "glr5_tau_s": 1.5, "glr1_weight": 0.7, "glr5_weight": 0.3,
            "glr1_mode": 0,
        } for edge in m1_edges)
    if args.mellem_ash_ava_adapter:
        mellem_spec = cook_adapter_spec(
            [edge[2] for edge in mellem_edges], [edge[3] for edge in mellem_edges])
        replacement_edges.extend({
            "edge": edge, "model": "mellem_fast_linear", "glr1_tau_s": mellan_tau,
            "glr5_tau_s": float(mellem_spec["glr5_tau_s"]),
            "glr1_weight": float(mellem_spec["glr1_weight"]),
            "glr5_weight": float(mellem_spec["glr5_weight"]), "glr1_mode": 1,
        } for edge, mellan_tau in zip(mellem_edges, [float(mellem_spec["glr1_tau_s"])] * len(mellem_edges)))
    if replacement_edges:
        nn.m1_adapter = {
            "enabled": True,
            "source_indices": [entry["edge"][2] for entry in replacement_edges],
            "target_indices": [entry["edge"][3] for entry in replacement_edges],
            "glr1_tau_s": [entry["glr1_tau_s"] for entry in replacement_edges],
            "glr5_tau_s": [entry["glr5_tau_s"] for entry in replacement_edges],
            "glr1_weight": [entry["glr1_weight"] for entry in replacement_edges],
            "glr5_weight": [entry["glr5_weight"] for entry in replacement_edges],
            "glr1_mode": [entry["glr1_mode"] for entry in replacement_edges],
            "edge_models": [entry["model"] for entry in replacement_edges],
        }
    if args.m3_saa_smd_adapter:
        cell_groups = {
            "saa_dorsal_indices": ("SAADL", "SAADR"),
            "saa_ventral_indices": ("SAAVL", "SAAVR"),
            "smd_dorsal_indices": ("SMDDL", "SMDDR"),
            "smd_ventral_indices": ("SMDVL", "SMDVR"),
        }
        nn.m3_adapter = {"enabled": True, "gain_pA": 5.0,
                         **{key: [neuron_names[name] for name in pair] for key, pair in cell_groups.items()}}
    if args.florman_escape_adapter:
        nn.florman_adapter = {"enabled": True,
            "rim_indices": [neuron_names["RIML"], neuron_names["RIMR"]],
            "ava_indices": [neuron_names["AVAL"], neuron_names["AVAR"]],
            "avb_indices": [neuron_names["AVBL"], neuron_names["AVBR"]],
            "tyramine_tau_s": 0.5, "flp18_tau_s": 2.0,
            "avb_current_gain_pA": 5.0, "muscle_force_gain": 0.2}
    if args.tanimoto_temporal_odor_adapter:
        if args.field_mode != "smooth_boundary" or args.sensory_adapter != "odor_module":
            raise ValueError("the temporal odor adapter requires the live smooth-boundary odor sensory frontend")
        nn.tanimoto_temporal_odor_adapter = {
            "enabled": True,
            "awb_indices": [neuron_names["AWBL"], neuron_names["AWBR"]],
            "tau_s": 25.0,
            "gain_pA": 5.0,
            "q_span": 1.0,
            "current_scale": args.tanimoto_awb_current_scale,
            "component_path": str((PROJECT_ROOT / "module/worm/Tanimoto_2017_Temporal_Odor_Avoidance/src/temporal_odor_response.jl").resolve()),
        }
    if args.cheng_awb_intensity_adapter:
        nn.cheng_awb_intensity_adapter = {
            "enabled": True,
            "awb_indices": [neuron_names["AWBL"], neuron_names["AWBR"]],
            "gain_pA": 5.0,
            "q_midpoint": 0.5,
            "slope_per_q": 12.0,
            "component_path": str((PROJECT_ROOT / "module/worm/Cheng_2021_AWB_Intensity_Transduction/src/awb_intensity_response.jl").resolve()),
        }

    return (m1_edges, neuron_names, reversal_modules, reversal_module_edges, nmr1_edges, mellem_edges, replacement_edges)
