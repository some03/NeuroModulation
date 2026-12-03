"""Derived GLR-1/GLR-5 receptor proxy, scoped to ASH→AIB quinine evidence.

GLR-1 uses a lower activation threshold and faster kinetics than GLR-5. The
Hill threshold, time constants, receptor mixture, and all scales are explicit
simulation assumptions, not fitted channel equations or an odor model.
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
    target1 = glutamate_drive / (0.25 + glutamate_drive) if glutamate_drive else 0.0
    drive2 = glutamate_drive * glutamate_drive
    target5 = drive2 / (0.65 * 0.65 + drive2) if drive2 else 0.0
    a1, a5 = min(dt_s / tau_glr1_s, 1.0), min(dt_s / tau_glr5_s, 1.0)
    r1 = state.glr1 + a1 * (target1 - state.glr1) if glr1_on else 0.0
    r5 = state.glr5 + a5 * (target5 - state.glr5) if glr5_on else 0.0
    target_ca = store_gain * r5 if glr5_on else 0.0
    ca = state.store_ca + min(dt_s / tau_store_s, 1.0) * (target_ca - state.store_ca)
    nxt = ReceptorState(r1, r5, ca)
    return nxt, {"glr1_drive": r1, "glr5_drive": r5, "store_ca_proxy": ca}
