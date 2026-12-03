"""Uncalibrated octanol-like ASH sensory adapter used for W-N02/W-N03."""
from __future__ import annotations

import numpy as np


def smooth_boundary_q(x_native: float, y_native: float, *, width_native: float = 2.0,
                      normal: tuple[float, float] = (2**-0.5, 2**-0.5),
                      boundary_native: float = 0.0) -> float:
    """Smooth 0..1 relative field on one side of a native-coordinate boundary."""
    nx, ny = normal
    norm = float(np.hypot(nx, ny))
    if width_native <= 0 or not np.isfinite([x_native, y_native, width_native, nx, ny, boundary_native]).all():
        raise ValueError("invalid field parameters")
    if abs(norm - 1.0) > 1e-9:
        raise ValueError("normal must be a unit vector")
    z = (nx * x_native + ny * y_native - boundary_native) / width_native
    # Logistic, numerically stable for the small native-coordinate range used here.
    if z >= 0:
        return float(1 / (1 + np.exp(-z)))
    ez = np.exp(z)
    return float(ez / (1 + ez))


def adapt_relative_stimulus(q: np.ndarray, dt_s: float, *, gain_pA: float = 5.0,
                            tau_s: float = 2.0, alpha: float = 0.5) -> tuple[np.ndarray, np.ndarray]:
    """Map bounded relative q to ASH current using a forward Euler adaptation state."""
    q = np.asarray(q, dtype=float)
    if q.ndim != 1 or not np.isfinite(q).all() or np.any((q < 0) | (q > 1)):
        raise ValueError("q must be a finite one-dimensional relative intensity in [0, 1]")
    if dt_s <= 0 or tau_s <= 0 or gain_pA < 0 or not 0 <= alpha <= 1:
        raise ValueError("invalid sensory adapter parameters")
    b = np.zeros_like(q)
    current = np.zeros_like(q)
    for k in range(len(q)):
        if k:
            b[k] = b[k - 1] + dt_s * (q[k - 1] - b[k - 1]) / tau_s
        current[k] = gain_pA * max(q[k] - alpha * b[k], 0.0)
    return b, current
