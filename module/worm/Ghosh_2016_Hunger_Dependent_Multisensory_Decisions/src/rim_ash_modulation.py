"""Assumption-explicit RIM/tyramine/TYRA-2/ASH state component."""
from dataclasses import dataclass


@dataclass
class State:
    tyramine: float = 0.0
    tyra2: float = 0.0


def step(state: State, rim_activity: float, food_deprivation: float, dt_s: float, *,
         release_scale: float = 1.0, tau_release_s: float = 0.5,
         tau_receptor_s: float = 1.0, modulation_gain: float = 0.5) -> tuple[State, dict[str, float]]:
    """Illustrative hypothesis: deprivation suppresses RIM release proxy."""
    if not (0 <= rim_activity <= 1 and 0 <= food_deprivation <= 1 and dt_s > 0):
        raise ValueError("inputs must be in [0,1] and dt_s positive")
    release_target = release_scale * rim_activity * (1.0 - food_deprivation)
    tyr = state.tyramine + min(dt_s / tau_release_s, 1.0) * (release_target - state.tyramine)
    receptor_target = tyr / (0.5 + tyr) if tyr else 0.0
    rec = state.tyra2 + min(dt_s / tau_receptor_s, 1.0) * (receptor_target - state.tyra2)
    gain = 1.0 + modulation_gain * rec
    nxt = State(tyr, rec)
    return nxt, {"tyramine_proxy": tyr, "tyra2_occupancy_proxy": rec, "ash_gain_candidate": gain}
