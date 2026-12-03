"""Read-only trend and event-order observer; never emits motor commands."""
from dataclasses import dataclass


@dataclass
class ObserverState:
    last_phase: str = "unclassified"
    sequence_index: int = 0


def observe(state: ObserverState, q: float, q_previous: float, activity: dict[str, float], dt_s: float,
            *, event_threshold: float = 0.5) -> dict[str, float | str]:
    if dt_s <= 0 or not 0 <= q <= 1 or not 0 <= q_previous <= 1:
        raise ValueError("invalid q or timestep")
    if any(not 0 <= float(v) <= 1 for v in activity.values()):
        raise ValueError("activity must be normalized to [0,1]")
    on = lambda n: float(activity.get(n, 0.0)) >= event_threshold
    # Labels are observations of an ordered trace, not a timer-driven state machine.
    if on("RMD") and on("SMD") and on("RIV"):
        phase = "turn-associated"
    elif on("SAA") and on("RMD") and not on("SMD"):
        phase = "reversal-associated"
    elif on("SMB") and not on("RMD"):
        phase = "forward-head-swing-associated"
    else:
        phase = "unclassified"
    expected = {
        ("forward-head-swing-associated", "reversal-associated"),
        ("reversal-associated", "turn-associated"),
        ("turn-associated", "forward-head-swing-associated"),
    }
    transitioned = phase != state.last_phase and (state.last_phase, phase) in expected
    if transitioned:
        state.sequence_index += 1
    if phase != "unclassified":
        state.last_phase = phase
    return {"dq_proxy_per_s": (q - q_previous) / dt_s, "observed_phase": phase,
            "ordered_transition": bool(transitioned), "sequence_index": state.sequence_index}
