"""Cell-name-resolved current recipes for published modWorm neural stimuli."""
from __future__ import annotations

import numpy as np

MODULE_ID = "modworm_official_neural_stimuli"
SOURCE = "Kim et al. (2025), arXiv:2504.18073"


def _event(name, start_s, stop_s, currents_nA):
    currents_pA = {cell: float(value) * 1000.0 for cell, value in currents_nA.items()}
    return {"profile_event": name, "start_s": float(start_s), "stop_s": float(stop_s),
            "targets": list(currents_pA), "currents_pA": currents_pA,
            "source_amplitude_nA": {key: float(value) for key, value in currents_nA.items()}}


def build_profile(profile_id, *, dt, duration_s, neuron_indices, preset_loader):
    """Build sample-aligned events. Resolve names against the caller's registry."""
    fwd = _event("figure3_forward", 0, 10, {
        "PLML": 0.7, "PLMR": 0.7, "AVBL": 1.3, "AVBR": 1.3,
    })
    if profile_id == "figure3_forward_backward":
        back = _event("figure3_backward", 15, 25, {
            "ALML": 2.8, "ALMR": 2.8,
            "AVAL": 1.0, "AVAR": 1.0,
            "AVDL": 0.5, "AVDR": 0.5,
            "AVEL": 0.5, "AVER": 0.5,
        })
        events = [fwd, back]
        details = "Exact reported Fig. 3E bilateral amplitudes and phase durations; transition is zero input."
        published_schedule_match = True
    elif profile_id == "forward_start_control":
        events = [fwd]
        details = "Fig. 3E 0.7 nA PLM + 1.3 nA AVB forward-start segment, 0-10 s; no added stimulus."
        published_schedule_match = True
    elif profile_id == "avoidance_forward_control":
        events = [fwd | {"stop_s": 6.0}]
        details = "Derived matched control for Fig. 6A: same PLM/AVB forward-initiation recipe for 0-6 s, no ALM/AVM pulse."
        published_schedule_match = False
    elif profile_id == "turn_ask_awc_aib":
        events = [_event("turn_group_derived_bilateral", 0, 10, {
            "ASKL": 0.3, "ASKR": 0.3,
            "AWCL": 0.6, "AWCR": 0.6,
            "AIBL": 0.5, "AIBR": 0.5,
        })]
        details = "Reported amplitudes; bilateral homologs and 0-10 s constant exposure are derived due unspecified side and array timing."
        published_schedule_match = False
    elif profile_id == "figure3_turn_forward_combined_derived":
        turn = _event("figure3_turn_group_derived_bilateral", 0, 10, {
            "ASKL": 0.3, "ASKR": 0.3,
            "AWCL": 0.6, "AWCR": 0.6,
            "AIBL": 0.5, "AIBR": 0.5,
        })
        events = [fwd, turn]
        details = "Adds the reported ASK/AWC/AIB currents to the reported 0-10 s PLM/AVB forward recipe; bilateral targets and 0-10 s turn-group timing are explicit derived assumptions."
        published_schedule_match = False
    elif profile_id == "avoidance_alm_avm":
        ant = np.asarray(preset_loader("gentle_anterior_touch"), dtype=float)
        source_index = neuron_indices["ALML"]
        count = round(2.0 / dt)
        source = ant[:count, source_index].copy()
        if source.shape != (count,):
            raise ValueError("gentle anterior preset is shorter than the 2 s derived pulse")
        wave = {"profile_event": "avoidance_derived_ALM_AVM_waveform", "start_s": 6.0,
                "stop_s": 8.0, "targets": ["ALML", "ALMR", "AVM"],
                "source_preset": source, "source_cell": "ALML",
                "source_preset_id": "modWorm/presets_input/input_mat_gentle_ant_touch.npy",
                "source_segment_s": [0.0, 2.0]}
        events = [fwd | {"stop_s": 6.0}, wave]
        details = "Reported 6 s onset / 2 s duration; first 2 s of official ALML preset shifted to 6 s and copied to ALMR/AVM as an explicit derived mapping assumption."
        published_schedule_match = False
    elif profile_id == "riv_turn":
        events = [fwd | {"stop_s": 10.0}]
        for start in (6.0, 12.0, 18.0):
            events.append({"profile_event": "RIV_2p7nA_repeat_6s_derived_phase",
                           "start_s": start, "stop_s": start + 3.0,
                           "targets": ["RIVL", "RIVR"],
                           "currents_pA": {"RIVL": 2700.0, "RIVR": 2700.0},
                           "source_amplitude_nA": {"RIVL": 2.7, "RIVR": 2.7}})
        details = "Published bilateral RIV magnitude/duration/6 s recurrence retained; first pulse starts at 6 s after a published PLM+AVB forward-start recipe (derived context)."
        published_schedule_match = False
    elif profile_id == "riv_touch_forward_start_derived":
        events = []
        # A locally verified posterior-touch preset produces forward body-axis
        # velocity around 7-8 s. The source specifies 3 s pulses every 6 s but
        # not their phase relative to the locomotion trigger; choose phase 8 s
        # to avoid the 0-6.75 s startup-current interval.
        for start in (8.0, 14.0, 20.0):
            events.append({"profile_event": "RIV_2p7nA_repeat_6s_derived_phase",
                           "start_s": start, "stop_s": start + 3.0,
                           "targets": ["RIVL", "RIVR"],
                           "currents_pA": {"RIVL": 2700.0, "RIVR": 2700.0},
                           "source_amplitude_nA": {"RIVL": 2.7, "RIVR": 2.7}})
        details = "Published bilateral RIV magnitude, 3 s pulse duration, and 6 s recurrence; phase 8 s and gentle-posterior-touch startup are derived to begin after an observed forward interval and avoid overlapping startup input."
        published_schedule_match = False
    else:
        raise ValueError(f"unknown direct stimulus profile: {profile_id}")

    for event in events:
        for cell in event["targets"]:
            if cell not in neuron_indices:
                raise KeyError(f"cell absent from local registry: {cell}")
        if event["start_s"] < 0 or event["stop_s"] > duration_s + 1e-9:
            raise ValueError(f"duration {duration_s} s cannot contain profile event {event['profile_event']}")
    manifest_events = []
    for event in events:
        row = {k: v for k, v in event.items() if k != "source_preset"}
        if "source_preset" in event:
            row["waveform_sample_count"] = int(len(event["source_preset"]))
            row["waveform_values_pA"] = event["source_preset"].tolist()
        manifest_events.append(row)
    manifest = {
        "module_id": MODULE_ID, "source": SOURCE, "profile_id": profile_id,
        "published_schedule_match": published_schedule_match,
        "complete_source_condition_reproduction": False,
        "official_condition_reproduction": False,
        "reported_vs_derived": details,
        "dt_s": float(dt), "events": manifest_events,
        "current_units": "pA per target cell",
        "baseline_input": "combined samplewise additive into standard Cook/PPC external input array",
    }
    return {"events": events, "manifest": manifest}
