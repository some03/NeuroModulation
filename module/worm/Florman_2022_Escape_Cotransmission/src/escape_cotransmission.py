"""Source-scoped, uncalibrated Florman & Alkema (2022) escape proxy.

This separates RIM tyramine targets (AVB/LGC-55) from FLP-18 targets
(NPR-5-positive muscle). All kinetics and gains are explicit model choices.
"""
from dataclasses import dataclass


@dataclass
class State:
    tyramine: float = 0.0
    flp18: float = 0.0


def step(state: State, rim_activity: float, ava_activity: float, dt_s: float, *,
         tau_tyramine_s: float = 0.5, tau_flp18_s: float = 2.0,
         avb_current_gain_pA: float = 5.0,
         muscle_force_gain: float = 0.2) -> tuple[State, dict[str, float]]:
    if not (0 <= rim_activity <= 1 and 0 <= ava_activity <= 1 and dt_s > 0):
        raise ValueError("activities must be normalized and dt_s positive")
    tyr = state.tyramine + min(dt_s / tau_tyramine_s, 1.0) * (rim_activity - state.tyramine)
    release = max(rim_activity, ava_activity)
    flp = state.flp18 + min(dt_s / tau_flp18_s, 1.0) * (release - state.flp18)
    return State(tyr, flp), {
        "tyramine_proxy": tyr,
        "flp18_proxy": flp,
        "avb_hyperpolarizing_current_pA": -avb_current_gain_pA * tyr,
        "muscle_force_multiplier": 1.0 + muscle_force_gain * flp,
    }
