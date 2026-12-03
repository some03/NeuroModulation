"""Build and call the local CUDA kinematics backend without Python GPU packages."""
from __future__ import annotations

import ctypes
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np

SOURCE = Path(__file__).with_suffix(".cu")


def compile_backend(cache_dir: Path | None = None) -> tuple[ctypes.CDLL, str]:
    cache_dir = cache_dir or Path(tempfile.mkdtemp(prefix="cuda-body-metrics-"))
    cache_dir.mkdir(parents=True, exist_ok=True)
    library = cache_dir / "libbody_axis_metrics.so"
    nvcc = os.environ.get("NVCC_EXECUTABLE", "/opt/nvidia/cuda-13.1/bin/nvcc")
    command = [nvcc, "-O3", "-shared", "-Xcompiler", "-fPIC", "-arch=sm_90",
               str(SOURCE), "-o", str(library)]
    subprocess.run(command, check=True, capture_output=True, text=True)
    lib = ctypes.CDLL(str(library))
    lib.cuda_body_axis_metrics.argtypes = [ctypes.POINTER(ctypes.c_double),
        ctypes.POINTER(ctypes.c_double), ctypes.c_int, ctypes.c_int, ctypes.c_double,
        ctypes.c_double, ctypes.POINTER(ctypes.c_double)]
    lib.cuda_body_axis_metrics.restype = ctypes.c_int
    lib.cuda_body_axis_device_name.argtypes = [ctypes.POINTER(ctypes.c_char), ctypes.c_int]
    lib.cuda_body_axis_device_name.restype = ctypes.c_int
    return lib, str(library)


def compute(x_body_native, y_body_native, body_length_native: float, dt_s: float,
            *, library: ctypes.CDLL):
    x = np.ascontiguousarray(x_body_native, dtype=np.float64)
    y = np.ascontiguousarray(y_body_native, dtype=np.float64)
    if x.ndim != 2 or x.shape != y.shape or x.shape[1] < 2:
        raise ValueError("expected matching time x segment coordinate arrays")
    nt, ns = map(int, x.shape)
    packed = np.empty((nt, 3), dtype=np.float64)
    rc = library.cuda_body_axis_metrics(
        x.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
        y.ctypes.data_as(ctypes.POINTER(ctypes.c_double)), nt, ns, float(dt_s),
        float(body_length_native),
        packed.ctypes.data_as(ctypes.POINTER(ctypes.c_double)))
    if rc != 0:
        raise RuntimeError(f"CUDA body kinematics failed with cuda error code {rc}")
    device_buf = ctypes.create_string_buffer(256)
    device_rc = library.cuda_body_axis_device_name(device_buf, len(device_buf))
    if device_rc != 0:
        raise RuntimeError(f"CUDA device query failed with cuda error code {device_rc}")
    return {"velocity_body_lengths_per_s": packed[:-1, 0],
            "center_of_mass_native": packed[:, 1:3],
            "device": device_buf.value.decode("utf-8"),
            "samples": nt, "segments": ns}
