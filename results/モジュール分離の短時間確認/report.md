# module移行後の4条件・短時間実行

GPU神経Tsit5、CPU身体/PPC、seed 8202028、0.1秒、dt 0.01秒、gentle posterior開始入力。4条件内の初期状態・開始入力hashは一致。行動の成否は評価しない。

| 条件 | 実行 | 主な状態の有限性 | 最大絶対電位 mV | 最大筋力（native） |
|---|---|---|---:|---:|
| 基本：追加OFF | completed | 有限 | 5759.59 | 6000.00 |
| 感覚入力 | completed | 有限 | 5759.77 | 6000.00 |
| 感覚＋M1 | completed | 有限 | 5759.78 | 6000.00 |
| 感覚＋M1＋4機構 | completed | 有限 | 5758.58 | 6000.00 |

## 移行前後の照合

最終のadapter設定・AWB整理の直前と直後の同じ4条件を比較。電位・ゲート・Vth・筋力・x/y座標の保存全時刻で最大絶対差は以下。これより前の4機構の初回抽出前との比較ではない。

```json
{
  "base": {
    "voltage_mV": 0.0,
    "synaptic_gate": 0.0,
    "threshold_mV": 0.0,
    "muscle_force_native": 0.0,
    "x_body_native": 0.0,
    "y_body_native": 0.0
  },
  "sensory": {
    "voltage_mV": 0.0,
    "synaptic_gate": 0.0,
    "threshold_mV": 0.0,
    "muscle_force_native": 0.0,
    "x_body_native": 0.0,
    "y_body_native": 0.0
  },
  "sensory_m1": {
    "voltage_mV": 0.0,
    "synaptic_gate": 0.0,
    "threshold_mV": 0.0,
    "muscle_force_native": 0.0,
    "x_body_native": 0.0,
    "y_body_native": 0.0
  },
  "sensory_m1_four": {
    "voltage_mV": 0.0,
    "synaptic_gate": 0.0,
    "threshold_mV": 0.0,
    "muscle_force_native": 0.0,
    "x_body_native": 0.0,
    "y_body_native": 0.0
  }
}
```

Julia MainIncludeの名前衝突警告とpandasのExcelエンジン将来変更警告が出たが、4条件とも完走。最大電位と筋力上限付近の値は既存モデルの解釈上の制約。M3・Florman・Tanimoto・Chengの個別ONはこの4条件では実行していない。

初期状態hash: `56ad3bd1ff916ec8bfb0f58d3681330623cd0018ee17478b37353f22c1e90ed1`。開始入力hash: `8de59f4cdf162c952a4141716cedf6dbaf1fa6f12dd4b0bab3cb81f5494795fe`。条件: `experiments/worm/H_ASH/conditions/refactor_smoke_4.json`。追加OFF条件ではASH入力の記録は未有効のためnanとする。

## 実行設定

```json
[
  {
    "status": "completed",
    "baseline_id": "worm_modworm_cook_1_0_42_ppc_v1",
    "profile_class": "official_components_composed_profile",
    "source_commit": "10912b4e09c72ba3430573f0b93a48c6e86b5614",
    "condition": "gentle_posterior_touch",
    "input_preset": "modWorm/presets_input/input_mat_gentle_post_touch.npy",
    "protocol": "none",
    "input_preset_truncated": true,
    "input_last_exact_nonzero_s": 0.1,
    "input_last_material_nonzero_gt_1e-9_pA_s": 0.1,
    "sensory_adapter": null,
    "sensory_threshold_mode": null,
    "direct_behavior_controller": "disabled; no reversal/turn sequence is applied",
    "official_condition_modified": true,
    "condition_derivation": {
      "preset_prefix_only": true,
      "sensory_current_excluded_from_Vth": false,
      "sensory_current_scale_diagnostic_only": 1.0,
      "live_sensory_scale_diagnostic": false,
      "tanimoto_awb_current_scale_diagnostic_only": null,
      "pathway_current_recording": false,
      "derived_temporal_odor_module": false,
      "derived_cheng_awb_intensity_module": false,
      "derived_m1_glr_adapter": false,
      "derived_mellem_ash_ava_adapter": false,
      "derived_reversal_modules": [],
      "saved_sensory_current_offline_replay": false,
      "direct_stimulus_profile": null,
      "official_full_condition_reproduction": false
    },
    "runner_source_sha256": "8e5c4013d7d80d359175a015044cdc2529abc54f10acb22df793d6e7918c02b7",
    "julia_runtime": {
      "executable": "/work/a-uchida/.juliaup/bin/julialauncher",
      "version": "julia version 1.13.1",
      "project": "/work/a-uchida/research/NeuroModulation/fundamental/worm/vendor/julia",
      "resolution": "JULIA_EXECUTABLE > PATH > ~/.juliaup/bin/julia"
    },
    "ppc_source_sha256": "bc429d4e2ddb322dcba3728ca92a93c984be560a9c625deaacee2fde855642a8",
    "network_interactions_source_sha256": "95e427033ffc71f5e571359c40e085c00f9e7f2db8890df59a3f96498abb91b3",
    "predefined_classes_nv_source_sha256": "23f98c3a2bc523273eef9099b2ac9b1c692a826758dca09160dd544dbebc5ad5",
    "odor_sensory_component_sha256": null,
    "tanimoto_temporal_odor_adapter": {
      "enabled": false,
      "component_source_sha256": "772628608a23fa8ed51f035adadb82119d32ae9ffef2194b26e47af72de92996",
      "source": "Tanimoto et al. 2017, eLife 6:e21629, doi:10.7554/eLife.21629",
      "targets": [],
      "target_indices_zero_based": [],
      "tau_s": null,
      "gain_pA_per_cell": null,
      "diagnostic_current_scale": null,
      "q_span": null,
      "action": "bounded leaky integral of negative live q derivative becomes bilateral AWB external current; existing Cook edges determine downstream effects; no behavioral command",
      "assumptions": [],
      "invalid_when": [
        "q is not an aversive-odor proxy",
        "source odor identity is assumed without evidence",
        "a calibrated receptor/current conversion is required"
      ]
    },
    "cheng_awb_intensity_adapter": {
      "enabled": false,
      "source": "Cheng et al. 2021, Frontiers in Molecular Neuroscience 14:748214, doi:10.3389/fnmol.2021.748214",
      "component_source_sha256": "efa5f0f300d7ff44454b5da0df21c9e686dad2dcb600a0dc81aa56c43fd39fa9",
      "targets": [],
      "target_indices_zero_based": [],
      "input": "live unsmoothed head q from the W-N01/W-N02 field front end",
      "outputs": "opposing low-q inward and high-q outward current proxies summed into Cook external current at AWBL/AWBR",
      "gain_pA_per_cell": null,
      "q_midpoint": null,
      "slope_per_q": null,
      "action": "per-step AWB external current; downstream Cook connectome and body determine movement; no directional controller",
      "assumptions": [],
      "invalid_when": [
        "q is not a monotonic concentration proxy",
        "W-N03 material is assumed identical to IAA without evidence",
        "calibrated concentration-to-pA mapping is required"
      ]
    },
    "protocol_window": null,
    "direct_stimulus_profile": null,
    "mellem_ash_ava_adapter": {
      "enabled": false,
      "source": "Mellem et al. 2002 / Piggott et al. 2011, ASH-AVA glutamatergic transmission and GLR-1/GLR-2-dependent AVA currents",
      "targets": [],
      "edge_current_column_order": [],
      "action": "replace each existing ASH->AVA Cook edge once with a first-order fast receptor-open state that follows the ASH gate linearly; retained Cook conductance; 0 mV reversal",
      "assumptions": [
        "ASH gate is a glutamate-release proxy",
        "linear receptor occupancy and 0.15 s receptor-state tau are not specified by the cited experiments",
        "GLR-1/2 receptor state is represented by one normalized proxy",
        "not calibrated to W-N03 material"
      ],
      "source_scope": "nose touch / optogenetic ASH activation, not the current W-N03 material"
    },
    "m1_glr_adapter": {
      "enabled": false,
      "component_source_sha256": "0ce2e8b9ec25fe6b28358e0bddaea0feff5076eddb30e2d70eff8da5da9d410b",
      "source_targets": [],
      "edge_current_column_order": [],
      "mechanism": "ASH synaptic gate proxy drives low-threshold/fast GLR-1 and high-threshold/slow GLR-5 states; present ASH->AIB chemical edge is replaced, not added twice",
      "glr1_tau_s": 0.15,
      "glr5_tau_s": 1.5,
      "glr1_weight": 0.7,
      "glr5_weight": 0.3,
      "reversal_mV": 0.0,
      "derived_assumptions": [
        "normalized activation curves",
        "time constants",
        "channel mixture weights"
      ],
      "source_scope": "Zou et al. 2018 quinine input in ASH and GLR-1/GLR-5 in AIB; not calibrated to W-N03 odor"
    },
    "receptor_edge_models": [],
    "reversal_module_adapter": null,
    "m3_saa_smd_adapter": {
      "enabled": false,
      "component_source_sha256": "223fd806ac4c70b74fdf39f785254872481e8463ac895ee5ccec785a588ae70d",
      "input_cells": [
        "SAADL",
        "SAADR",
        "SAAVL",
        "SAAVR"
      ],
      "target_cells": [
        "SMDDL",
        "SMDDR",
        "SMDVL",
        "SMDVR"
      ],
      "gain_pA": 5.0,
      "action": "instantaneous dorsal-minus-ventral SAA activity biases bilateral SMD external currents; added direct hypothesis, not a reported monosynaptic input or timed sequence controller",
      "source_scope": "Kramer et al. 2026 report SAA sensory/turn-angle-related activity and SMD turn execution/kinematics; gain and local mapping are derived assumptions"
    },
    "florman_escape_adapter": {
      "enabled": false,
      "component_source_sha256": "d8f7ed9708c1c63f5a34cde993eb1ec498d31ac345c429b9097887846706c123",
      "release_sources": [
        "RIML",
        "RIMR",
        "AVAL",
        "AVAR"
      ],
      "tyramine_targets": [
        "AVBL",
        "AVBR"
      ],
      "flp18_targets": "body muscle-force output",
      "mechanism": "RIM gate drives tyramine state and an AVB hyperpolarizing current proxy; RIM/AVA gates drive FLP-18 state and scale bilateral muscle force",
      "tyramine_tau_s": 0.5,
      "flp18_tau_s": 2.0,
      "avb_current_gain_pA": 5.0,
      "muscle_force_gain": 0.2,
      "units": {
        "current": "pA per AVB cell",
        "force_gain": "dimensionless multiplier"
      },
      "assumptions": [
        "RIM/AVA synaptic gates are normalized release proxies",
        "state kinetics and magnitudes",
        "AVB current substitutes for LGC-55 conductance",
        "FLP-18 scales all muscle force, without tissue-specific NPR-5 kinetics"
      ],
      "source_scope": "Florman & Alkema 2022: escape-associated tyramine and FLP-18, LGC-55 targets, NPR-5 muscle action; mechanosensory escape only, not odor avoidance"
    },
    "sensory_replay": null,
    "sensory_pathway_current_diagnostic": null,
    "effective_input_sha256": "8de59f4cdf162c952a4141716cedf6dbaf1fa6f12dd4b0bab3cb81f5494795fe",
    "initial_state_sha256": "56ad3bd1ff916ec8bfb0f58d3681330623cd0018ee17478b37353f22c1e90ed1",
    "environment_field": null,
    "environment_sampling_position": null,
    "input_preset_sha256": "62c1d5200d494d3ccc0cdc8312517cf96694c3f1ec55028e2c9a7f454425d443",
    "input_original_duration_s": 13.99,
    "duration_s": 0.1,
    "zero_padded_after_preset": false,
    "dt_s": 0.01,
    "seed": 8202028,
    "solver": "GPU CUDA Tsit5 neural + CPU Tsit5 body with PPC loop",
    "solver_backend_requested": "gpu",
    "gpu_vth_policy": "frozen",
    "solver_backend_scope": "neural ODE on CUDA; body ODE and 10 ms PPC coupling remain CPU",
    "solver_metadata": {
      "device": "CuDevice(0)",
      "backend": "CUDA.jl GPU neural Tsit5 + CPU body Tsit5",
      "cuda_jl_version": "6.5.1"
    },
    "rtol_nv": 5e-06,
    "atol_nv": 0.001,
    "rtol_body": 2.5e-06,
    "atol_body": 0.001,
    "official_notebook_settings": {
      "Cook_adjustments": true,
      "chemical_and_gap_nS_per_weight": 0.1,
      "official_polarity_map": true,
      "recomputed_Vth": true,
      "all_neurons_active": true,
      "sensory_current_in_input_dependent_Vth": null,
      "proprioceptive_feedback": true,
      "fluid_viscosity": 0.001,
      "initial_body": "official sine-wave constructor; zero offset; zero degrees"
    },
    "sheet_adapter": [
      {
        "requested": "hermaphrodite gap jn symmetric",
        "resolved": "herm gap jn symmetric"
      }
    ],
    "body_length_native": 20.4,
    "body_segment_count": 24,
    "body_segment_lengths_native": [
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      0.1,
      0.1,
      0.1,
      0.1
    ],
    "shapes": {
      "voltage": [
        11,
        279
      ],
      "muscle_input": [
        11,
        96
      ],
      "calcium_proxy": [
        11,
        48
      ],
      "activity": [
        11,
        48
      ],
      "force": [
        11,
        48
      ],
      "curvature": [
        11,
        23
      ],
      "body_xy": [
        11,
        24
      ]
    },
    "muscle_force_replay_max_abs_error": 0.0,
    "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
    "windows_after_5s": [],
    "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
    "voltage_range_mV": [
      -17.03046963924645,
      5759.590969907008
    ],
    "muscle_force_range_native": [
      0.0,
      5999.99999972961
    ],
    "curvature_range_native_inverse_length": [
      -0.9631876355375809,
      1.4042555007534052
    ],
    "cwd_restored": true,
    "wall_s": 34.528867959976196,
    "timeseries_sha256": "5743d7a25d40165ef52bff29808177bf02a2da260493d46ae81873adc7286cff"
  },
  {
    "status": "completed",
    "baseline_id": "worm_modworm_cook_1_0_42_ppc_v1",
    "profile_class": "official_components_composed_profile",
    "source_commit": "10912b4e09c72ba3430573f0b93a48c6e86b5614",
    "condition": "gentle_posterior_touch",
    "input_preset": "modWorm/presets_input/input_mat_gentle_post_touch.npy",
    "protocol": "none",
    "input_preset_truncated": true,
    "input_last_exact_nonzero_s": 0.1,
    "input_last_material_nonzero_gt_1e-9_pA_s": 0.1,
    "sensory_adapter": "odor_module",
    "sensory_threshold_mode": "include",
    "direct_behavior_controller": "disabled; no reversal/turn sequence is applied",
    "official_condition_modified": true,
    "condition_derivation": {
      "preset_prefix_only": true,
      "sensory_current_excluded_from_Vth": false,
      "sensory_current_scale_diagnostic_only": 1.0,
      "live_sensory_scale_diagnostic": false,
      "tanimoto_awb_current_scale_diagnostic_only": null,
      "pathway_current_recording": false,
      "derived_temporal_odor_module": false,
      "derived_cheng_awb_intensity_module": false,
      "derived_m1_glr_adapter": false,
      "derived_mellem_ash_ava_adapter": false,
      "derived_reversal_modules": [],
      "saved_sensory_current_offline_replay": false,
      "direct_stimulus_profile": null,
      "official_full_condition_reproduction": false
    },
    "runner_source_sha256": "8e5c4013d7d80d359175a015044cdc2529abc54f10acb22df793d6e7918c02b7",
    "julia_runtime": {
      "executable": "/work/a-uchida/.juliaup/bin/julialauncher",
      "version": "julia version 1.13.1",
      "project": "/work/a-uchida/research/NeuroModulation/fundamental/worm/vendor/julia",
      "resolution": "JULIA_EXECUTABLE > PATH > ~/.juliaup/bin/julia"
    },
    "ppc_source_sha256": "bc429d4e2ddb322dcba3728ca92a93c984be560a9c625deaacee2fde855642a8",
    "network_interactions_source_sha256": "95e427033ffc71f5e571359c40e085c00f9e7f2db8890df59a3f96498abb91b3",
    "predefined_classes_nv_source_sha256": "23f98c3a2bc523273eef9099b2ac9b1c692a826758dca09160dd544dbebc5ad5",
    "odor_sensory_component_sha256": "8db788eaac11c57bd74da8b45adc1827fc4a43d7bd14771dd01efa5443f5253c",
    "tanimoto_temporal_odor_adapter": {
      "enabled": false,
      "component_source_sha256": "772628608a23fa8ed51f035adadb82119d32ae9ffef2194b26e47af72de92996",
      "source": "Tanimoto et al. 2017, eLife 6:e21629, doi:10.7554/eLife.21629",
      "targets": [],
      "target_indices_zero_based": [],
      "tau_s": null,
      "gain_pA_per_cell": null,
      "diagnostic_current_scale": null,
      "q_span": null,
      "action": "bounded leaky integral of negative live q derivative becomes bilateral AWB external current; existing Cook edges determine downstream effects; no behavioral command",
      "assumptions": [],
      "invalid_when": [
        "q is not an aversive-odor proxy",
        "source odor identity is assumed without evidence",
        "a calibrated receptor/current conversion is required"
      ]
    },
    "cheng_awb_intensity_adapter": {
      "enabled": false,
      "source": "Cheng et al. 2021, Frontiers in Molecular Neuroscience 14:748214, doi:10.3389/fnmol.2021.748214",
      "component_source_sha256": "efa5f0f300d7ff44454b5da0df21c9e686dad2dcb600a0dc81aa56c43fd39fa9",
      "targets": [],
      "target_indices_zero_based": [],
      "input": "live unsmoothed head q from the W-N01/W-N02 field front end",
      "outputs": "opposing low-q inward and high-q outward current proxies summed into Cook external current at AWBL/AWBR",
      "gain_pA_per_cell": null,
      "q_midpoint": null,
      "slope_per_q": null,
      "action": "per-step AWB external current; downstream Cook connectome and body determine movement; no directional controller",
      "assumptions": [],
      "invalid_when": [
        "q is not a monotonic concentration proxy",
        "W-N03 material is assumed identical to IAA without evidence",
        "calibrated concentration-to-pA mapping is required"
      ]
    },
    "protocol_window": null,
    "direct_stimulus_profile": null,
    "mellem_ash_ava_adapter": {
      "enabled": false,
      "source": "Mellem et al. 2002 / Piggott et al. 2011, ASH-AVA glutamatergic transmission and GLR-1/GLR-2-dependent AVA currents",
      "targets": [],
      "edge_current_column_order": [],
      "action": "replace each existing ASH->AVA Cook edge once with a first-order fast receptor-open state that follows the ASH gate linearly; retained Cook conductance; 0 mV reversal",
      "assumptions": [
        "ASH gate is a glutamate-release proxy",
        "linear receptor occupancy and 0.15 s receptor-state tau are not specified by the cited experiments",
        "GLR-1/2 receptor state is represented by one normalized proxy",
        "not calibrated to W-N03 material"
      ],
      "source_scope": "nose touch / optogenetic ASH activation, not the current W-N03 material"
    },
    "m1_glr_adapter": {
      "enabled": false,
      "component_source_sha256": "0ce2e8b9ec25fe6b28358e0bddaea0feff5076eddb30e2d70eff8da5da9d410b",
      "source_targets": [],
      "edge_current_column_order": [],
      "mechanism": "ASH synaptic gate proxy drives low-threshold/fast GLR-1 and high-threshold/slow GLR-5 states; present ASH->AIB chemical edge is replaced, not added twice",
      "glr1_tau_s": 0.15,
      "glr5_tau_s": 1.5,
      "glr1_weight": 0.7,
      "glr5_weight": 0.3,
      "reversal_mV": 0.0,
      "derived_assumptions": [
        "normalized activation curves",
        "time constants",
        "channel mixture weights"
      ],
      "source_scope": "Zou et al. 2018 quinine input in ASH and GLR-1/GLR-5 in AIB; not calibrated to W-N03 odor"
    },
    "receptor_edge_models": [],
    "reversal_module_adapter": null,
    "m3_saa_smd_adapter": {
      "enabled": false,
      "component_source_sha256": "223fd806ac4c70b74fdf39f785254872481e8463ac895ee5ccec785a588ae70d",
      "input_cells": [
        "SAADL",
        "SAADR",
        "SAAVL",
        "SAAVR"
      ],
      "target_cells": [
        "SMDDL",
        "SMDDR",
        "SMDVL",
        "SMDVR"
      ],
      "gain_pA": 5.0,
      "action": "instantaneous dorsal-minus-ventral SAA activity biases bilateral SMD external currents; added direct hypothesis, not a reported monosynaptic input or timed sequence controller",
      "source_scope": "Kramer et al. 2026 report SAA sensory/turn-angle-related activity and SMD turn execution/kinematics; gain and local mapping are derived assumptions"
    },
    "florman_escape_adapter": {
      "enabled": false,
      "component_source_sha256": "d8f7ed9708c1c63f5a34cde993eb1ec498d31ac345c429b9097887846706c123",
      "release_sources": [
        "RIML",
        "RIMR",
        "AVAL",
        "AVAR"
      ],
      "tyramine_targets": [
        "AVBL",
        "AVBR"
      ],
      "flp18_targets": "body muscle-force output",
      "mechanism": "RIM gate drives tyramine state and an AVB hyperpolarizing current proxy; RIM/AVA gates drive FLP-18 state and scale bilateral muscle force",
      "tyramine_tau_s": 0.5,
      "flp18_tau_s": 2.0,
      "avb_current_gain_pA": 5.0,
      "muscle_force_gain": 0.2,
      "units": {
        "current": "pA per AVB cell",
        "force_gain": "dimensionless multiplier"
      },
      "assumptions": [
        "RIM/AVA synaptic gates are normalized release proxies",
        "state kinetics and magnitudes",
        "AVB current substitutes for LGC-55 conductance",
        "FLP-18 scales all muscle force, without tissue-specific NPR-5 kinetics"
      ],
      "source_scope": "Florman & Alkema 2022: escape-associated tyramine and FLP-18, LGC-55 targets, NPR-5 muscle action; mechanosensory escape only, not odor avoidance"
    },
    "sensory_replay": null,
    "sensory_pathway_current_diagnostic": null,
    "effective_input_sha256": "8de59f4cdf162c952a4141716cedf6dbaf1fa6f12dd4b0bab3cb81f5494795fe",
    "initial_state_sha256": "56ad3bd1ff916ec8bfb0f58d3681330623cd0018ee17478b37353f22c1e90ed1",
    "environment_field": {
      "enabled": true,
      "indices": [
        76,
        80
      ],
      "gain_pA": 5.0,
      "tau_s": 2.0,
      "alpha": 0.5,
      "current_scale": 1.0,
      "include_sensory_in_threshold": true,
      "normal_x": -1.0,
      "normal_y": 0.0,
      "boundary_native": 0.0,
      "width_native": 2.0,
      "coordinate_units": "Cook/PPC native body coordinates",
      "q_definition": "logistic((normal dot head_position - boundary_native)/width_native)",
      "adapter_module_path": "/work/a-uchida/research/NeuroModulation/module/worm/Project_2026_Odor_Sensory_Adapter/src/odor_sensory_components.jl",
      "adapter_equation": "Project odor_field/native_field + odor_sense + adaptation_step; field width converted to preserve W-N03 q"
    },
    "environment_sampling_position": "head position solved from live unsmoothed PPC body coordinates at every coupling time; the final t=tf field/current sample is recorded for observation but is not fed to a subsequent neural step",
    "input_preset_sha256": "62c1d5200d494d3ccc0cdc8312517cf96694c3f1ec55028e2c9a7f454425d443",
    "input_original_duration_s": 13.99,
    "duration_s": 0.1,
    "zero_padded_after_preset": false,
    "dt_s": 0.01,
    "seed": 8202028,
    "solver": "GPU CUDA Tsit5 neural + CPU Tsit5 body with PPC loop",
    "solver_backend_requested": "gpu",
    "gpu_vth_policy": "frozen",
    "solver_backend_scope": "neural ODE on CUDA; body ODE and 10 ms PPC coupling remain CPU",
    "solver_metadata": {
      "device": "CuDevice(0)",
      "backend": "CUDA.jl GPU neural Tsit5 + CPU body Tsit5",
      "cuda_jl_version": "6.5.1"
    },
    "rtol_nv": 5e-06,
    "atol_nv": 0.001,
    "rtol_body": 2.5e-06,
    "atol_body": 0.001,
    "official_notebook_settings": {
      "Cook_adjustments": true,
      "chemical_and_gap_nS_per_weight": 0.1,
      "official_polarity_map": true,
      "recomputed_Vth": true,
      "all_neurons_active": true,
      "sensory_current_in_input_dependent_Vth": true,
      "proprioceptive_feedback": true,
      "fluid_viscosity": 0.001,
      "initial_body": "official sine-wave constructor; zero offset; zero degrees"
    },
    "sheet_adapter": [
      {
        "requested": "hermaphrodite gap jn symmetric",
        "resolved": "herm gap jn symmetric"
      }
    ],
    "body_length_native": 20.4,
    "body_segment_count": 24,
    "body_segment_lengths_native": [
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      0.1,
      0.1,
      0.1,
      0.1
    ],
    "shapes": {
      "voltage": [
        11,
        279
      ],
      "muscle_input": [
        11,
        96
      ],
      "calcium_proxy": [
        11,
        48
      ],
      "activity": [
        11,
        48
      ],
      "force": [
        11,
        48
      ],
      "curvature": [
        11,
        23
      ],
      "body_xy": [
        11,
        24
      ]
    },
    "muscle_force_replay_max_abs_error": 0.0,
    "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
    "windows_after_5s": [],
    "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
    "voltage_range_mV": [
      -17.030469639246473,
      5759.765763945765
    ],
    "muscle_force_range_native": [
      0.0,
      5999.999999729884
    ],
    "curvature_range_native_inverse_length": [
      -0.9631876261185948,
      1.4042555216096986
    ],
    "cwd_restored": true,
    "wall_s": 35.2731614112854,
    "timeseries_sha256": "0660a09bf5209264e38e16d30c7a5a54df65eecc03e830c1006b32dcd0dc02bb"
  },
  {
    "status": "completed",
    "baseline_id": "worm_modworm_cook_1_0_42_ppc_v1",
    "profile_class": "official_components_composed_profile",
    "source_commit": "10912b4e09c72ba3430573f0b93a48c6e86b5614",
    "condition": "gentle_posterior_touch",
    "input_preset": "modWorm/presets_input/input_mat_gentle_post_touch.npy",
    "protocol": "none",
    "input_preset_truncated": true,
    "input_last_exact_nonzero_s": 0.1,
    "input_last_material_nonzero_gt_1e-9_pA_s": 0.1,
    "sensory_adapter": "odor_module",
    "sensory_threshold_mode": "include",
    "direct_behavior_controller": "disabled; no reversal/turn sequence is applied",
    "official_condition_modified": true,
    "condition_derivation": {
      "preset_prefix_only": true,
      "sensory_current_excluded_from_Vth": false,
      "sensory_current_scale_diagnostic_only": 1.0,
      "live_sensory_scale_diagnostic": false,
      "tanimoto_awb_current_scale_diagnostic_only": null,
      "pathway_current_recording": false,
      "derived_temporal_odor_module": false,
      "derived_cheng_awb_intensity_module": false,
      "derived_m1_glr_adapter": true,
      "derived_mellem_ash_ava_adapter": false,
      "derived_reversal_modules": [],
      "saved_sensory_current_offline_replay": false,
      "direct_stimulus_profile": null,
      "official_full_condition_reproduction": false
    },
    "runner_source_sha256": "8e5c4013d7d80d359175a015044cdc2529abc54f10acb22df793d6e7918c02b7",
    "julia_runtime": {
      "executable": "/work/a-uchida/.juliaup/bin/julialauncher",
      "version": "julia version 1.13.1",
      "project": "/work/a-uchida/research/NeuroModulation/fundamental/worm/vendor/julia",
      "resolution": "JULIA_EXECUTABLE > PATH > ~/.juliaup/bin/julia"
    },
    "ppc_source_sha256": "bc429d4e2ddb322dcba3728ca92a93c984be560a9c625deaacee2fde855642a8",
    "network_interactions_source_sha256": "95e427033ffc71f5e571359c40e085c00f9e7f2db8890df59a3f96498abb91b3",
    "predefined_classes_nv_source_sha256": "23f98c3a2bc523273eef9099b2ac9b1c692a826758dca09160dd544dbebc5ad5",
    "odor_sensory_component_sha256": "8db788eaac11c57bd74da8b45adc1827fc4a43d7bd14771dd01efa5443f5253c",
    "tanimoto_temporal_odor_adapter": {
      "enabled": false,
      "component_source_sha256": "772628608a23fa8ed51f035adadb82119d32ae9ffef2194b26e47af72de92996",
      "source": "Tanimoto et al. 2017, eLife 6:e21629, doi:10.7554/eLife.21629",
      "targets": [],
      "target_indices_zero_based": [],
      "tau_s": null,
      "gain_pA_per_cell": null,
      "diagnostic_current_scale": null,
      "q_span": null,
      "action": "bounded leaky integral of negative live q derivative becomes bilateral AWB external current; existing Cook edges determine downstream effects; no behavioral command",
      "assumptions": [],
      "invalid_when": [
        "q is not an aversive-odor proxy",
        "source odor identity is assumed without evidence",
        "a calibrated receptor/current conversion is required"
      ]
    },
    "cheng_awb_intensity_adapter": {
      "enabled": false,
      "source": "Cheng et al. 2021, Frontiers in Molecular Neuroscience 14:748214, doi:10.3389/fnmol.2021.748214",
      "component_source_sha256": "efa5f0f300d7ff44454b5da0df21c9e686dad2dcb600a0dc81aa56c43fd39fa9",
      "targets": [],
      "target_indices_zero_based": [],
      "input": "live unsmoothed head q from the W-N01/W-N02 field front end",
      "outputs": "opposing low-q inward and high-q outward current proxies summed into Cook external current at AWBL/AWBR",
      "gain_pA_per_cell": null,
      "q_midpoint": null,
      "slope_per_q": null,
      "action": "per-step AWB external current; downstream Cook connectome and body determine movement; no directional controller",
      "assumptions": [],
      "invalid_when": [
        "q is not a monotonic concentration proxy",
        "W-N03 material is assumed identical to IAA without evidence",
        "calibrated concentration-to-pA mapping is required"
      ]
    },
    "protocol_window": null,
    "direct_stimulus_profile": null,
    "mellem_ash_ava_adapter": {
      "enabled": false,
      "source": "Mellem et al. 2002 / Piggott et al. 2011, ASH-AVA glutamatergic transmission and GLR-1/GLR-2-dependent AVA currents",
      "targets": [],
      "edge_current_column_order": [],
      "action": "replace each existing ASH->AVA Cook edge once with a first-order fast receptor-open state that follows the ASH gate linearly; retained Cook conductance; 0 mV reversal",
      "assumptions": [
        "ASH gate is a glutamate-release proxy",
        "linear receptor occupancy and 0.15 s receptor-state tau are not specified by the cited experiments",
        "GLR-1/2 receptor state is represented by one normalized proxy",
        "not calibrated to W-N03 material"
      ],
      "source_scope": "nose touch / optogenetic ASH activation, not the current W-N03 material"
    },
    "m1_glr_adapter": {
      "enabled": true,
      "component_source_sha256": "0ce2e8b9ec25fe6b28358e0bddaea0feff5076eddb30e2d70eff8da5da9d410b",
      "source_targets": [
        [
          "ASHL",
          "AIBL"
        ],
        [
          "ASHR",
          "AIBR"
        ]
      ],
      "edge_current_column_order": [
        [
          "ASHL",
          "AIBL"
        ],
        [
          "ASHR",
          "AIBR"
        ]
      ],
      "mechanism": "ASH synaptic gate proxy drives low-threshold/fast GLR-1 and high-threshold/slow GLR-5 states; present ASH->AIB chemical edge is replaced, not added twice",
      "glr1_tau_s": 0.15,
      "glr5_tau_s": 1.5,
      "glr1_weight": 0.7,
      "glr5_weight": 0.3,
      "reversal_mV": 0.0,
      "derived_assumptions": [
        "normalized activation curves",
        "time constants",
        "channel mixture weights"
      ],
      "source_scope": "Zou et al. 2018 quinine input in ASH and GLR-1/GLR-5 in AIB; not calibrated to W-N03 odor"
    },
    "receptor_edge_models": [
      {
        "source": "ASHL",
        "target": "AIBL",
        "model": "m1_glr1_glr5",
        "glr1_tau_s": 0.15,
        "glr5_tau_s": 1.5,
        "glr1_weight": 0.7,
        "glr5_weight": 0.3,
        "glr1_mode_code": 0
      },
      {
        "source": "ASHR",
        "target": "AIBR",
        "model": "m1_glr1_glr5",
        "glr1_tau_s": 0.15,
        "glr5_tau_s": 1.5,
        "glr1_weight": 0.7,
        "glr5_weight": 0.3,
        "glr1_mode_code": 0
      }
    ],
    "reversal_module_adapter": null,
    "m3_saa_smd_adapter": {
      "enabled": false,
      "component_source_sha256": "223fd806ac4c70b74fdf39f785254872481e8463ac895ee5ccec785a588ae70d",
      "input_cells": [
        "SAADL",
        "SAADR",
        "SAAVL",
        "SAAVR"
      ],
      "target_cells": [
        "SMDDL",
        "SMDDR",
        "SMDVL",
        "SMDVR"
      ],
      "gain_pA": 5.0,
      "action": "instantaneous dorsal-minus-ventral SAA activity biases bilateral SMD external currents; added direct hypothesis, not a reported monosynaptic input or timed sequence controller",
      "source_scope": "Kramer et al. 2026 report SAA sensory/turn-angle-related activity and SMD turn execution/kinematics; gain and local mapping are derived assumptions"
    },
    "florman_escape_adapter": {
      "enabled": false,
      "component_source_sha256": "d8f7ed9708c1c63f5a34cde993eb1ec498d31ac345c429b9097887846706c123",
      "release_sources": [
        "RIML",
        "RIMR",
        "AVAL",
        "AVAR"
      ],
      "tyramine_targets": [
        "AVBL",
        "AVBR"
      ],
      "flp18_targets": "body muscle-force output",
      "mechanism": "RIM gate drives tyramine state and an AVB hyperpolarizing current proxy; RIM/AVA gates drive FLP-18 state and scale bilateral muscle force",
      "tyramine_tau_s": 0.5,
      "flp18_tau_s": 2.0,
      "avb_current_gain_pA": 5.0,
      "muscle_force_gain": 0.2,
      "units": {
        "current": "pA per AVB cell",
        "force_gain": "dimensionless multiplier"
      },
      "assumptions": [
        "RIM/AVA synaptic gates are normalized release proxies",
        "state kinetics and magnitudes",
        "AVB current substitutes for LGC-55 conductance",
        "FLP-18 scales all muscle force, without tissue-specific NPR-5 kinetics"
      ],
      "source_scope": "Florman & Alkema 2022: escape-associated tyramine and FLP-18, LGC-55 targets, NPR-5 muscle action; mechanosensory escape only, not odor avoidance"
    },
    "sensory_replay": null,
    "sensory_pathway_current_diagnostic": null,
    "effective_input_sha256": "8de59f4cdf162c952a4141716cedf6dbaf1fa6f12dd4b0bab3cb81f5494795fe",
    "initial_state_sha256": "56ad3bd1ff916ec8bfb0f58d3681330623cd0018ee17478b37353f22c1e90ed1",
    "environment_field": {
      "enabled": true,
      "indices": [
        76,
        80
      ],
      "gain_pA": 5.0,
      "tau_s": 2.0,
      "alpha": 0.5,
      "current_scale": 1.0,
      "include_sensory_in_threshold": true,
      "normal_x": -1.0,
      "normal_y": 0.0,
      "boundary_native": 0.0,
      "width_native": 2.0,
      "coordinate_units": "Cook/PPC native body coordinates",
      "q_definition": "logistic((normal dot head_position - boundary_native)/width_native)",
      "adapter_module_path": "/work/a-uchida/research/NeuroModulation/module/worm/Project_2026_Odor_Sensory_Adapter/src/odor_sensory_components.jl",
      "adapter_equation": "Project odor_field/native_field + odor_sense + adaptation_step; field width converted to preserve W-N03 q"
    },
    "environment_sampling_position": "head position solved from live unsmoothed PPC body coordinates at every coupling time; the final t=tf field/current sample is recorded for observation but is not fed to a subsequent neural step",
    "input_preset_sha256": "62c1d5200d494d3ccc0cdc8312517cf96694c3f1ec55028e2c9a7f454425d443",
    "input_original_duration_s": 13.99,
    "duration_s": 0.1,
    "zero_padded_after_preset": false,
    "dt_s": 0.01,
    "seed": 8202028,
    "solver": "GPU CUDA Tsit5 neural + CPU Tsit5 body with PPC loop",
    "solver_backend_requested": "gpu",
    "gpu_vth_policy": "frozen",
    "solver_backend_scope": "neural ODE on CUDA; body ODE and 10 ms PPC coupling remain CPU",
    "solver_metadata": {
      "device": "CuDevice(0)",
      "backend": "CUDA.jl GPU neural Tsit5 + CPU body Tsit5",
      "cuda_jl_version": "6.5.1"
    },
    "rtol_nv": 5e-06,
    "atol_nv": 0.001,
    "rtol_body": 2.5e-06,
    "atol_body": 0.001,
    "official_notebook_settings": {
      "Cook_adjustments": true,
      "chemical_and_gap_nS_per_weight": 0.1,
      "official_polarity_map": true,
      "recomputed_Vth": true,
      "all_neurons_active": true,
      "sensory_current_in_input_dependent_Vth": true,
      "proprioceptive_feedback": true,
      "fluid_viscosity": 0.001,
      "initial_body": "official sine-wave constructor; zero offset; zero degrees"
    },
    "sheet_adapter": [
      {
        "requested": "hermaphrodite gap jn symmetric",
        "resolved": "herm gap jn symmetric"
      }
    ],
    "body_length_native": 20.4,
    "body_segment_count": 24,
    "body_segment_lengths_native": [
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      0.1,
      0.1,
      0.1,
      0.1
    ],
    "shapes": {
      "voltage": [
        11,
        279
      ],
      "muscle_input": [
        11,
        96
      ],
      "calcium_proxy": [
        11,
        48
      ],
      "activity": [
        11,
        48
      ],
      "force": [
        11,
        48
      ],
      "curvature": [
        11,
        23
      ],
      "body_xy": [
        11,
        24
      ]
    },
    "muscle_force_replay_max_abs_error": 0.0,
    "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
    "windows_after_5s": [],
    "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
    "voltage_range_mV": [
      -17.03046963924647,
      5759.779718444285
    ],
    "muscle_force_range_native": [
      0.0,
      5999.9999997299565
    ],
    "curvature_range_native_inverse_length": [
      -0.9631876261177136,
      1.4042555216363128
    ],
    "cwd_restored": true,
    "wall_s": 39.24593544006348,
    "timeseries_sha256": "1c143b70b8e98ed57378ace2091486d4265ae49915c529e7802ab04bb4d97448"
  },
  {
    "status": "completed",
    "baseline_id": "worm_modworm_cook_1_0_42_ppc_v1",
    "profile_class": "official_components_composed_profile",
    "source_commit": "10912b4e09c72ba3430573f0b93a48c6e86b5614",
    "condition": "gentle_posterior_touch",
    "input_preset": "modWorm/presets_input/input_mat_gentle_post_touch.npy",
    "protocol": "none",
    "input_preset_truncated": true,
    "input_last_exact_nonzero_s": 0.1,
    "input_last_material_nonzero_gt_1e-9_pA_s": 0.1,
    "sensory_adapter": "odor_module",
    "sensory_threshold_mode": "include",
    "direct_behavior_controller": "disabled; no reversal/turn sequence is applied",
    "official_condition_modified": true,
    "condition_derivation": {
      "preset_prefix_only": true,
      "sensory_current_excluded_from_Vth": false,
      "sensory_current_scale_diagnostic_only": 1.0,
      "live_sensory_scale_diagnostic": false,
      "tanimoto_awb_current_scale_diagnostic_only": null,
      "pathway_current_recording": false,
      "derived_temporal_odor_module": false,
      "derived_cheng_awb_intensity_module": false,
      "derived_m1_glr_adapter": true,
      "derived_mellem_ash_ava_adapter": false,
      "derived_reversal_modules": [
        "avr14",
        "nmr1",
        "rim_state",
        "twk40"
      ],
      "saved_sensory_current_offline_replay": false,
      "direct_stimulus_profile": null,
      "official_full_condition_reproduction": false
    },
    "runner_source_sha256": "8e5c4013d7d80d359175a015044cdc2529abc54f10acb22df793d6e7918c02b7",
    "julia_runtime": {
      "executable": "/work/a-uchida/.juliaup/bin/julialauncher",
      "version": "julia version 1.13.1",
      "project": "/work/a-uchida/research/NeuroModulation/fundamental/worm/vendor/julia",
      "resolution": "JULIA_EXECUTABLE > PATH > ~/.juliaup/bin/julia"
    },
    "ppc_source_sha256": "bc429d4e2ddb322dcba3728ca92a93c984be560a9c625deaacee2fde855642a8",
    "network_interactions_source_sha256": "95e427033ffc71f5e571359c40e085c00f9e7f2db8890df59a3f96498abb91b3",
    "predefined_classes_nv_source_sha256": "23f98c3a2bc523273eef9099b2ac9b1c692a826758dca09160dd544dbebc5ad5",
    "odor_sensory_component_sha256": "8db788eaac11c57bd74da8b45adc1827fc4a43d7bd14771dd01efa5443f5253c",
    "tanimoto_temporal_odor_adapter": {
      "enabled": false,
      "component_source_sha256": "772628608a23fa8ed51f035adadb82119d32ae9ffef2194b26e47af72de92996",
      "source": "Tanimoto et al. 2017, eLife 6:e21629, doi:10.7554/eLife.21629",
      "targets": [],
      "target_indices_zero_based": [],
      "tau_s": null,
      "gain_pA_per_cell": null,
      "diagnostic_current_scale": null,
      "q_span": null,
      "action": "bounded leaky integral of negative live q derivative becomes bilateral AWB external current; existing Cook edges determine downstream effects; no behavioral command",
      "assumptions": [],
      "invalid_when": [
        "q is not an aversive-odor proxy",
        "source odor identity is assumed without evidence",
        "a calibrated receptor/current conversion is required"
      ]
    },
    "cheng_awb_intensity_adapter": {
      "enabled": false,
      "source": "Cheng et al. 2021, Frontiers in Molecular Neuroscience 14:748214, doi:10.3389/fnmol.2021.748214",
      "component_source_sha256": "efa5f0f300d7ff44454b5da0df21c9e686dad2dcb600a0dc81aa56c43fd39fa9",
      "targets": [],
      "target_indices_zero_based": [],
      "input": "live unsmoothed head q from the W-N01/W-N02 field front end",
      "outputs": "opposing low-q inward and high-q outward current proxies summed into Cook external current at AWBL/AWBR",
      "gain_pA_per_cell": null,
      "q_midpoint": null,
      "slope_per_q": null,
      "action": "per-step AWB external current; downstream Cook connectome and body determine movement; no directional controller",
      "assumptions": [],
      "invalid_when": [
        "q is not a monotonic concentration proxy",
        "W-N03 material is assumed identical to IAA without evidence",
        "calibrated concentration-to-pA mapping is required"
      ]
    },
    "protocol_window": null,
    "direct_stimulus_profile": null,
    "mellem_ash_ava_adapter": {
      "enabled": false,
      "source": "Mellem et al. 2002 / Piggott et al. 2011, ASH-AVA glutamatergic transmission and GLR-1/GLR-2-dependent AVA currents",
      "targets": [],
      "edge_current_column_order": [],
      "action": "replace each existing ASH->AVA Cook edge once with a first-order fast receptor-open state that follows the ASH gate linearly; retained Cook conductance; 0 mV reversal",
      "assumptions": [
        "ASH gate is a glutamate-release proxy",
        "linear receptor occupancy and 0.15 s receptor-state tau are not specified by the cited experiments",
        "GLR-1/2 receptor state is represented by one normalized proxy",
        "not calibrated to W-N03 material"
      ],
      "source_scope": "nose touch / optogenetic ASH activation, not the current W-N03 material"
    },
    "m1_glr_adapter": {
      "enabled": true,
      "component_source_sha256": "0ce2e8b9ec25fe6b28358e0bddaea0feff5076eddb30e2d70eff8da5da9d410b",
      "source_targets": [
        [
          "ASHL",
          "AIBL"
        ],
        [
          "ASHR",
          "AIBR"
        ]
      ],
      "edge_current_column_order": [
        [
          "ASHL",
          "AIBL"
        ],
        [
          "ASHR",
          "AIBR"
        ]
      ],
      "mechanism": "ASH synaptic gate proxy drives low-threshold/fast GLR-1 and high-threshold/slow GLR-5 states; present ASH->AIB chemical edge is replaced, not added twice",
      "glr1_tau_s": 0.15,
      "glr5_tau_s": 1.5,
      "glr1_weight": 0.7,
      "glr5_weight": 0.3,
      "reversal_mV": 0.0,
      "derived_assumptions": [
        "normalized activation curves",
        "time constants",
        "channel mixture weights"
      ],
      "source_scope": "Zou et al. 2018 quinine input in ASH and GLR-1/GLR-5 in AIB; not calibrated to W-N03 odor"
    },
    "receptor_edge_models": [
      {
        "source": "ASHL",
        "target": "AIBL",
        "model": "m1_glr1_glr5",
        "glr1_tau_s": 0.15,
        "glr5_tau_s": 1.5,
        "glr1_weight": 0.7,
        "glr5_weight": 0.3,
        "glr1_mode_code": 0
      },
      {
        "source": "ASHR",
        "target": "AIBR",
        "model": "m1_glr1_glr5",
        "glr1_tau_s": 0.15,
        "glr5_tau_s": 1.5,
        "glr1_weight": 0.7,
        "glr5_weight": 0.3,
        "glr1_mode_code": 0
      }
    ],
    "reversal_module_adapter": {
      "enabled_modules": [
        "avr14",
        "nmr1",
        "rim_state",
        "twk40"
      ],
      "avr14": {
        "source_edges": [
          [
            "AIBL",
            "RIML"
          ],
          [
            "AIBL",
            "RIMR"
          ],
          [
            "AIBR",
            "RIML"
          ],
          [
            "AIBR",
            "RIMR"
          ]
        ],
        "action": "replace native Cook AIB->RIM chemical current with first-order AVR-14-like inhibitory current",
        "tau_s": 0.15,
        "chloride_reversal_mV": -60.0,
        "assumption": "ECl and receptor kinetics are implementation hypotheses; nose-touch AIB/RIM evidence is not W-N03 validation"
      },
      "twk40": {
        "targets": [
          "AVAL",
          "AVAR"
        ],
        "added_leak_nS": 0.1,
        "E_K_mV": -70.0,
        "assumption": "Cook leak increment and E_K are illustrative, not measured TWK-40 parameters"
      },
      "nmr1": {
        "replaced_edge_fraction": 0.25,
        "edges": [
          [
            "IL2VR",
            "AVAL"
          ],
          [
            "OLQVL",
            "AVAL"
          ],
          [
            "URYVR",
            "AVAL"
          ],
          [
            "BAGL",
            "AVAR"
          ],
          [
            "BAGR",
            "AVAL"
          ],
          [
            "SAAVL",
            "AVAL"
          ],
          [
            "URXL",
            "AVAL"
          ],
          [
            "RMDVR",
            "AVAR"
          ],
          [
            "AVAL",
            "AVAR"
          ],
          [
            "RIAL",
            "AVAL"
          ],
          [
            "SAAVR",
            "AVAR"
          ],
          [
            "URXR",
            "AVAR"
          ],
          [
            "SMDVR",
            "AVAR"
          ],
          [
            "AVAR",
            "AVAL"
          ],
          [
            "RIAR",
            "AVAR"
          ],
          [
            "AVEL",
            "AVAL"
          ],
          [
            "AVEL",
            "AVAR"
          ],
          [
            "ADLL",
            "AVAL"
          ],
          [
            "ADLL",
            "AVAR"
          ],
          [
            "AVER",
            "AVAL"
          ],
          [
            "AVER",
            "AVAR"
          ],
          [
            "AWCL",
            "AVAL"
          ],
          [
            "SAADL",
            "AVAL"
          ],
          [
            "ADLR",
            "AVAR"
          ],
          [
            "ASHL",
            "AVAL"
          ],
          [
            "ASHL",
            "AVAR"
          ],
          [
            "AIBL",
            "AVAL"
          ],
          [
            "ASHR",
            "AVAR"
          ],
          [
            "SAADR",
            "AVAL"
          ],
          [
            "SAADR",
            "AVAR"
          ],
          [
            "RMHL",
            "AVAR"
          ],
          [
            "AVHL",
            "AVAR"
          ],
          [
            "AVHR",
            "AVAL"
          ],
          [
            "AIBR",
            "AVAR"
          ],
          [
            "RIBL",
            "AVAL"
          ],
          [
            "AVBL",
            "AVAL"
          ],
          [
            "AVBL",
            "AVAR"
          ],
          [
            "AVJR",
            "AVAL"
          ],
          [
            "AVJR",
            "AVAR"
          ],
          [
            "AUAL",
            "AVAL"
          ],
          [
            "AVJL",
            "AVAR"
          ],
          [
            "AVBR",
            "AVAL"
          ],
          [
            "AVBR",
            "AVAR"
          ],
          [
            "RIBR",
            "AVAR"
          ],
          [
            "RIML",
            "AVAL"
          ],
          [
            "RIML",
            "AVAR"
          ],
          [
            "RIMR",
            "AVAL"
          ],
          [
            "AUAR",
            "AVAR"
          ],
          [
            "AVDR",
            "AVAL"
          ],
          [
            "AVDR",
            "AVAR"
          ],
          [
            "AVDL",
            "AVAL"
          ],
          [
            "AVDL",
            "AVAR"
          ],
          [
            "SIADR",
            "AVAL"
          ],
          [
            "RICL",
            "AVAL"
          ],
          [
            "RICL",
            "AVAR"
          ],
          [
            "SMBDR",
            "AVAL"
          ],
          [
            "RICR",
            "AVAL"
          ],
          [
            "RICR",
            "AVAR"
          ],
          [
            "AIMR",
            "AVAR"
          ],
          [
            "AVFR",
            "AVAL"
          ],
          [
            "FLPL",
            "AVAL"
          ],
          [
            "FLPL",
            "AVAR"
          ],
          [
            "FLPR",
            "AVAL"
          ],
          [
            "FLPR",
            "AVAR"
          ],
          [
            "AQR",
            "AVAL"
          ],
          [
            "AQR",
            "AVAR"
          ],
          [
            "ADEL",
            "AVAL"
          ],
          [
            "ADEL",
            "AVAR"
          ],
          [
            "ADER",
            "AVAL"
          ],
          [
            "ADER",
            "AVAR"
          ],
          [
            "ADAR",
            "AVAR"
          ],
          [
            "ADAL",
            "AVAL"
          ],
          [
            "ADAL",
            "AVAR"
          ],
          [
            "RMGL",
            "AVAL"
          ],
          [
            "RMGR",
            "AVAL"
          ],
          [
            "AVG",
            "AVAL"
          ],
          [
            "AVG",
            "AVAR"
          ],
          [
            "VA02",
            "AVAL"
          ],
          [
            "BDUR",
            "AVAL"
          ],
          [
            "SDQR",
            "AVAL"
          ],
          [
            "VA04",
            "AVAR"
          ],
          [
            "VA06",
            "AVAR"
          ],
          [
            "SDQL",
            "AVAL"
          ],
          [
            "SDQL",
            "AVAR"
          ],
          [
            "PVPR",
            "AVAL"
          ],
          [
            "PVPR",
            "AVAR"
          ],
          [
            "VA12",
            "AVAL"
          ],
          [
            "PVPL",
            "AVAL"
          ],
          [
            "PVPL",
            "AVAR"
          ],
          [
            "DVA",
            "AVAL"
          ],
          [
            "DVA",
            "AVAR"
          ],
          [
            "DVC",
            "AVAL"
          ],
          [
            "DVC",
            "AVAR"
          ],
          [
            "LUAL",
            "AVAL"
          ],
          [
            "LUAL",
            "AVAR"
          ],
          [
            "PVCL",
            "AVAL"
          ],
          [
            "PVCL",
            "AVAR"
          ],
          [
            "PHBR",
            "AVAL"
          ],
          [
            "PHBR",
            "AVAR"
          ],
          [
            "PHBL",
            "AVAL"
          ],
          [
            "PHBL",
            "AVAR"
          ],
          [
            "LUAR",
            "AVAL"
          ],
          [
            "LUAR",
            "AVAR"
          ],
          [
            "ALNR",
            "AVAL"
          ],
          [
            "PVCR",
            "AVAL"
          ],
          [
            "PVCR",
            "AVAR"
          ],
          [
            "PQR",
            "AVAL"
          ],
          [
            "PQR",
            "AVAR"
          ],
          [
            "PVWR",
            "AVAR"
          ],
          [
            "PHCL",
            "AVAL"
          ],
          [
            "PVNR",
            "AVAL"
          ],
          [
            "PVNL",
            "AVAL"
          ]
        ],
        "tau_on_s": 0.15,
        "tau_off_s": 2.0,
        "assumption": "slow component fraction and kinetics are illustrative; replaces part of native AVA excitation, not a fitted NMR-1 current"
      },
      "rim_state": {
        "targets": [
          "AVBL",
          "AVBR"
        ],
        "state_tau_s": 0.5,
        "hyperpolarizing_current_pA": 5.0,
        "assumption": "RIM gate-to-tyramine proxy and current scale are illustrative; Cook gap coupling remains intact"
      }
    },
    "m3_saa_smd_adapter": {
      "enabled": false,
      "component_source_sha256": "223fd806ac4c70b74fdf39f785254872481e8463ac895ee5ccec785a588ae70d",
      "input_cells": [
        "SAADL",
        "SAADR",
        "SAAVL",
        "SAAVR"
      ],
      "target_cells": [
        "SMDDL",
        "SMDDR",
        "SMDVL",
        "SMDVR"
      ],
      "gain_pA": 5.0,
      "action": "instantaneous dorsal-minus-ventral SAA activity biases bilateral SMD external currents; added direct hypothesis, not a reported monosynaptic input or timed sequence controller",
      "source_scope": "Kramer et al. 2026 report SAA sensory/turn-angle-related activity and SMD turn execution/kinematics; gain and local mapping are derived assumptions"
    },
    "florman_escape_adapter": {
      "enabled": false,
      "component_source_sha256": "d8f7ed9708c1c63f5a34cde993eb1ec498d31ac345c429b9097887846706c123",
      "release_sources": [
        "RIML",
        "RIMR",
        "AVAL",
        "AVAR"
      ],
      "tyramine_targets": [
        "AVBL",
        "AVBR"
      ],
      "flp18_targets": "body muscle-force output",
      "mechanism": "RIM gate drives tyramine state and an AVB hyperpolarizing current proxy; RIM/AVA gates drive FLP-18 state and scale bilateral muscle force",
      "tyramine_tau_s": 0.5,
      "flp18_tau_s": 2.0,
      "avb_current_gain_pA": 5.0,
      "muscle_force_gain": 0.2,
      "units": {
        "current": "pA per AVB cell",
        "force_gain": "dimensionless multiplier"
      },
      "assumptions": [
        "RIM/AVA synaptic gates are normalized release proxies",
        "state kinetics and magnitudes",
        "AVB current substitutes for LGC-55 conductance",
        "FLP-18 scales all muscle force, without tissue-specific NPR-5 kinetics"
      ],
      "source_scope": "Florman & Alkema 2022: escape-associated tyramine and FLP-18, LGC-55 targets, NPR-5 muscle action; mechanosensory escape only, not odor avoidance"
    },
    "sensory_replay": null,
    "sensory_pathway_current_diagnostic": null,
    "effective_input_sha256": "8de59f4cdf162c952a4141716cedf6dbaf1fa6f12dd4b0bab3cb81f5494795fe",
    "initial_state_sha256": "56ad3bd1ff916ec8bfb0f58d3681330623cd0018ee17478b37353f22c1e90ed1",
    "environment_field": {
      "enabled": true,
      "indices": [
        76,
        80
      ],
      "gain_pA": 5.0,
      "tau_s": 2.0,
      "alpha": 0.5,
      "current_scale": 1.0,
      "include_sensory_in_threshold": true,
      "normal_x": -1.0,
      "normal_y": 0.0,
      "boundary_native": 0.0,
      "width_native": 2.0,
      "coordinate_units": "Cook/PPC native body coordinates",
      "q_definition": "logistic((normal dot head_position - boundary_native)/width_native)",
      "adapter_module_path": "/work/a-uchida/research/NeuroModulation/module/worm/Project_2026_Odor_Sensory_Adapter/src/odor_sensory_components.jl",
      "adapter_equation": "Project odor_field/native_field + odor_sense + adaptation_step; field width converted to preserve W-N03 q"
    },
    "environment_sampling_position": "head position solved from live unsmoothed PPC body coordinates at every coupling time; the final t=tf field/current sample is recorded for observation but is not fed to a subsequent neural step",
    "input_preset_sha256": "62c1d5200d494d3ccc0cdc8312517cf96694c3f1ec55028e2c9a7f454425d443",
    "input_original_duration_s": 13.99,
    "duration_s": 0.1,
    "zero_padded_after_preset": false,
    "dt_s": 0.01,
    "seed": 8202028,
    "solver": "GPU CUDA Tsit5 neural + CPU Tsit5 body with PPC loop",
    "solver_backend_requested": "gpu",
    "gpu_vth_policy": "frozen",
    "solver_backend_scope": "neural ODE on CUDA; body ODE and 10 ms PPC coupling remain CPU",
    "solver_metadata": {
      "device": "CuDevice(0)",
      "backend": "CUDA.jl GPU neural Tsit5 + CPU body Tsit5",
      "cuda_jl_version": "6.5.1"
    },
    "rtol_nv": 5e-06,
    "atol_nv": 0.001,
    "rtol_body": 2.5e-06,
    "atol_body": 0.001,
    "official_notebook_settings": {
      "Cook_adjustments": true,
      "chemical_and_gap_nS_per_weight": 0.1,
      "official_polarity_map": true,
      "recomputed_Vth": true,
      "all_neurons_active": true,
      "sensory_current_in_input_dependent_Vth": true,
      "proprioceptive_feedback": true,
      "fluid_viscosity": 0.001,
      "initial_body": "official sine-wave constructor; zero offset; zero degrees"
    },
    "sheet_adapter": [
      {
        "requested": "hermaphrodite gap jn symmetric",
        "resolved": "herm gap jn symmetric"
      }
    ],
    "body_length_native": 20.4,
    "body_segment_count": 24,
    "body_segment_lengths_native": [
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      1.0,
      0.1,
      0.1,
      0.1,
      0.1
    ],
    "shapes": {
      "voltage": [
        11,
        279
      ],
      "muscle_input": [
        11,
        96
      ],
      "calcium_proxy": [
        11,
        48
      ],
      "activity": [
        11,
        48
      ],
      "force": [
        11,
        48
      ],
      "curvature": [
        11,
        23
      ],
      "body_xy": [
        11,
        24
      ]
    },
    "muscle_force_replay_max_abs_error": 3.637978807091713e-12,
    "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
    "windows_after_5s": [],
    "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
    "voltage_range_mV": [
      -17.03046963924646,
      5758.576518719081
    ],
    "muscle_force_range_native": [
      0.0,
      5999.9999997209625
    ],
    "curvature_range_native_inverse_length": [
      -0.9681059339866854,
      1.3960499719714758
    ],
    "cwd_restored": true,
    "wall_s": 39.2047119140625,
    "timeseries_sha256": "9039c85c915fb4d7f1a402cfd9e8a832a7c1e9a1890dbca2261e19537c6f1b14"
  }
]
```
