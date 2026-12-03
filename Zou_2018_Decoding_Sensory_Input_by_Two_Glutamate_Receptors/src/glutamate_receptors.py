"""Dimensionless GLR-1/GLR-5 component based on Zou et al. (2018).

Kinetics are explicit modeling assumptions; this is not a biophysical receptor
model and does not emit calibrated current.
"""
from dataclasses import dataclass


@dataclass
class ReceptorState:
    glr1: float = 0.0
    glr5: float = 0.0
    store_ca: float = 0.0


def step(state: ReceptorState, glutamate_drive: float, dt_s: float, *,
         glr1_on: bool = True, glr5_on: bool = True,
         tau_glr1_s: float = 0.15, tau_glr5_s: float = 1.5,
         tau_store_s: float = 4.0, store_gain: float = 0.6) -> tuple[ReceptorState, dict[str, float]]:
    if not 0 <= glutamate_drive <= 1 or dt_s <= 0:
        raise ValueError("glutamate_drive must be in [0,1] and dt_s positive")
    target = glutamate_drive / (0.5 + glutamate_drive) if glutamate_drive else 0.0
    a1, a5 = min(dt_s / tau_glr1_s, 1.0), min(dt_s / tau_glr5_s, 1.0)
    r1 = state.glr1 + a1 * (target - state.glr1) if glr1_on else 0.0
    r5 = state.glr5 + a5 * (target - state.glr5) if glr5_on else 0.0
    target_ca = store_gain * r5 if glr5_on else 0.0
    ca = state.store_ca + min(dt_s / tau_store_s, 1.0) * (target_ca - state.store_ca)
    nxt = ReceptorState(r1, r5, ca)
    return nxt, {"glr1_drive": r1, "glr5_drive": r5, "store_ca_proxy": ca}
