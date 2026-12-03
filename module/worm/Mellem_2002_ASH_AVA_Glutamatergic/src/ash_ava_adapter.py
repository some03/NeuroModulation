"""Parameters for the assumption-bearing ASH->AVA receptor-state adapter."""

MODULE_ID = "mellem_2002_ash_ava_glutamatergic"


def cook_adapter_spec(source_indices, target_indices):
    if len(source_indices) != len(target_indices) or not source_indices:
        raise ValueError("ASH->AVA adapter needs paired, registry-resolved edge indices")
    return {
        "enabled": True,
        "source_indices": list(map(int, source_indices)),
        "target_indices": list(map(int, target_indices)),
        "glr1_tau_s": 0.15,
        "glr5_tau_s": 1.5,
        "glr1_weight": 1.0,
        "glr5_weight": 0.0,
        "glr1_mode": "linear_gate",
    }
