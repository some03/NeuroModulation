# 感覚係数5 pA・倍率100：6条件のGPU比較

seed 8202028、22秒、dt=10 ms、濃度幅2、境界0、q=1/(1+exp(x/2))、ASH係数5 pA、倍率100、適応tau=2秒・alpha=0.5、M1 ON、公式gentle posterior開始入力、GPU Tsit5、身体/PPC CPU、frozen Vth。4機構の電流は10 ms区間で固定した差分。未校正の仮定を含む。

| index | 条件 | 平均体軸速度 BL/s | 後退割合 | ASHピーク pA | 最大絶対V mV | 平均q |
|---:|---|---:|---:|---:|---:|---:|
| 0 | A_control | 0.1962 | 0.214% | 355.547 | 5777.65 | 1.0000 |
| 1 | B_avr14 | 0.2269 | 1.142% | 341.779 | 5777.85 | 0.9879 |
| 2 | C_twk40 | 0.2045 | 0.642% | 336.135 | 5774.11 | 0.9998 |
| 3 | D_nmr1 | 0.1639 | 3.283% | 313.627 | 5779.86 | 0.9988 |
| 4 | E_rim_state | 0.1800 | 7.780% | 316.559 | 5777.65 | 0.9782 |
| 5 | F_all | 0.0176 | 45.824% | 335.067 | 5776.46 | 0.5420 |

速度とqの集計は8–22秒、1 seed。対照と異なる運動を観察しても、生理学的妥当性の証明ではない。

## CSVの読み方

各行は条件indexと10 ms時刻。細胞IDは列名、身体node0が頭部・node23が尾部。headのqはライブ未平滑化座標で取得。全身体点のqは同じ場の式から計算。筋はモデル配列のindexで記録（筋名への確実な対応は未記録）。

全細胞の生V・Vth・V−Vth・ゲート・身体帰還電位・preset入力・4機構電流を記録。化学・gapの各接続は送信元→受信先を列名に記載し、正は受信側への内向き電流pA。実効電位 V+feedback と記録されたゲートから連成時点の電流を再構成した。chem_nativeは置換前のCook辺で、M1置換後はm1_effective列を使用。AVR-14とNMR-1は別のcorrection列を加える。終端サンプルは次の神経ステップがなく、帰還・再構成電流は未記録（nan）。

M1 GLR-1/5・AVR-14・NMR-1状態と補正、RIM代理状態を対象辺ごとに保存。OFF条件の受容体状態はnan。固定パラメータ・対象・出典は下記manifestに記録。4機構の平均ではなく細胞別合計を保存。

明示的な発火イベント、分子の放出量・拡散・粒子履歴、刺激源の点位置はこのモデルに存在しない。qは静的解析場で、分子放出や粒子追跡の観測ではない。筋Caはモデルのproxyで実測濃度ではない。

## 条件別実行設定と出典

一次資料・仮定: ../../experiments/worm/H_ASH/sources.md。各manifestを以下に保存。

### A_control

```json
{
  "status": "completed",
  "baseline_id": "worm_modworm_cook_1_0_42_ppc_v1",
  "profile_class": "official_components_composed_profile",
  "source_commit": "10912b4e09c72ba3430573f0b93a48c6e86b5614",
  "condition": "gentle_posterior_touch",
  "input_preset": "modWorm/presets_input/input_mat_gentle_post_touch.npy",
  "protocol": "none",
  "input_preset_truncated": false,
  "input_last_exact_nonzero_s": 6.75,
  "input_last_material_nonzero_gt_1e-9_pA_s": 5.39,
  "sensory_adapter": "odor_module",
  "sensory_threshold_mode": "include",
  "direct_behavior_controller": "disabled; no reversal/turn sequence is applied",
  "official_condition_modified": true,
  "condition_derivation": {
    "preset_prefix_only": false,
    "sensory_current_excluded_from_Vth": false,
    "sensory_current_scale_diagnostic_only": 100.0,
    "live_sensory_scale_diagnostic": true,
    "tanimoto_awb_current_scale_diagnostic_only": null,
    "pathway_current_recording": true,
    "derived_temporal_odor_module": false,
    "derived_cheng_awb_intensity_module": false,
    "derived_m1_glr_adapter": true,
    "derived_mellem_ash_ava_adapter": false,
    "derived_reversal_modules": [],
    "saved_sensory_current_offline_replay": false,
    "direct_stimulus_profile": null,
    "official_full_condition_reproduction": false
  },
  "runner_source_sha256": "4cc5c586e2ce4b9ce0be6a618cb4effc64800d7a0949908fde596753b418a937",
  "julia_runtime": {
    "executable": "/work/a-uchida/.juliaup/bin/julialauncher",
    "version": "julia version 1.13.1",
    "project": "/work/a-uchida/research/NeuroModulation/fundamental/worm/vendor/julia",
    "resolution": "JULIA_EXECUTABLE > PATH > ~/.juliaup/bin/julia"
  },
  "ppc_source_sha256": "29b35d95df5e10bd4aa657e27a20a5e38455f34ca98c629d7c0d7fdbd86c41fa",
  "network_interactions_source_sha256": "c4768116f441a9830d00d853cbd892b7d9b011b97d813d12aec5731f9a4bb4c7",
  "predefined_classes_nv_source_sha256": "d570640233efb3415b828351bb57172ae9021f36f2576eaf1f4fc9aaa5b4fc52",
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
  "sensory_pathway_current_diagnostic": {
    "cells": [
      "ASHL",
      "ASHR",
      "AWBL",
      "AWBR",
      "AIBL",
      "AIBR",
      "RIAL",
      "RIAR",
      "RIVL",
      "RIVR",
      "AVAL",
      "AVAR",
      "AVBL",
      "AVBR",
      "VB01",
      "VD01"
    ],
    "cell_indices_zero_based": [
      76,
      80,
      65,
      74,
      79,
      93,
      48,
      56,
      84,
      92,
      47,
      55,
      96,
      105,
      150,
      166
    ],
    "chemical_edge_source_target": [
      [
        "ASHL",
        "RIAL"
      ],
      [
        "ASHR",
        "AIBR"
      ],
      [
        "ASHR",
        "RIAR"
      ],
      [
        "AWBL",
        "RIAL"
      ],
      [
        "AWBR",
        "RIAR"
      ],
      [
        "AIBR",
        "RIAL"
      ],
      [
        "RIAL",
        "RIVL"
      ],
      [
        "RIAL",
        "RIVR"
      ],
      [
        "RIAR",
        "RIVL"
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
        "ASHR",
        "AVAL"
      ],
      [
        "ASHR",
        "AVAR"
      ]
    ],
    "chemical_edge_indices_zero_based_source_target": [
      [
        76,
        48
      ],
      [
        80,
        93
      ],
      [
        80,
        56
      ],
      [
        65,
        48
      ],
      [
        74,
        56
      ],
      [
        93,
        48
      ],
      [
        48,
        84
      ],
      [
        48,
        92
      ],
      [
        56,
        84
      ],
      [
        76,
        47
      ],
      [
        76,
        55
      ],
      [
        80,
        47
      ],
      [
        80,
        55
      ]
    ],
    "chem_current_sign": "positive is effective inward/depolarizing current in Cook dv equation",
    "gap_current_sign": "positive is effective inward/depolarizing current in Cook dv equation",
    "edge_current_sign": "positive is effective inward/depolarizing current at the receiving cell",
    "last_sample_recorded": "nsteps-1 neural coupling evaluations; final saved state has no following neural step"
  },
  "effective_input_sha256": "2ff56ce18dd8582d2cc0e9248f6e0b1e7274e920155b6c66a5d51a1378c5fb30",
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
    "current_scale": 100.0,
    "include_sensory_in_threshold": true,
    "normal_x": -1.0,
    "normal_y": 0.0,
    "boundary_native": 0.0,
    "width_native": 2.0,
    "coordinate_units": "Cook/PPC native body coordinates",
    "q_definition": "logistic((normal dot head_position - boundary_native)/width_native)",
    "adapter_module_path": "/work/a-uchida/research/NeuroModulation/module/worm/Project_2026_Odor_Sensory_Adapter/src/odor_sensory_components.jl",
    "adapter_equation": "Project odor_field/native_field + odor_sense + adaptation_step; field width converted to preserve W-N03 q",
    "record_pathway_currents": true,
    "pathway_cells": [
      "ASHL",
      "ASHR",
      "AWBL",
      "AWBR",
      "AIBL",
      "AIBR",
      "RIAL",
      "RIAR",
      "RIVL",
      "RIVR",
      "AVAL",
      "AVAR",
      "AVBL",
      "AVBR",
      "VB01",
      "VD01"
    ],
    "pathway_cell_indices": [
      76,
      80,
      65,
      74,
      79,
      93,
      48,
      56,
      84,
      92,
      47,
      55,
      96,
      105,
      150,
      166
    ],
    "pathway_chemical_edges": [
      [
        "ASHL",
        "RIAL"
      ],
      [
        "ASHR",
        "AIBR"
      ],
      [
        "ASHR",
        "RIAR"
      ],
      [
        "AWBL",
        "RIAL"
      ],
      [
        "AWBR",
        "RIAR"
      ],
      [
        "AIBR",
        "RIAL"
      ],
      [
        "RIAL",
        "RIVL"
      ],
      [
        "RIAL",
        "RIVR"
      ],
      [
        "RIAR",
        "RIVL"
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
        "ASHR",
        "AVAL"
      ],
      [
        "ASHR",
        "AVAR"
      ]
    ],
    "pathway_edge_indices": [
      [
        76,
        48
      ],
      [
        80,
        93
      ],
      [
        80,
        56
      ],
      [
        65,
        48
      ],
      [
        74,
        56
      ],
      [
        93,
        48
      ],
      [
        48,
        84
      ],
      [
        48,
        92
      ],
      [
        56,
        84
      ],
      [
        76,
        47
      ],
      [
        76,
        55
      ],
      [
        80,
        47
      ],
      [
        80,
        55
      ]
    ]
  },
  "environment_sampling_position": "head position solved from live unsmoothed PPC body coordinates at every coupling time; the final t=tf field/current sample is recorded for observation but is not fed to a subsequent neural step",
  "input_preset_sha256": "62c1d5200d494d3ccc0cdc8312517cf96694c3f1ec55028e2c9a7f454425d443",
  "input_original_duration_s": 13.99,
  "duration_s": 22.0,
  "zero_padded_after_preset": true,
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
      2201,
      279
    ],
    "muscle_input": [
      2201,
      96
    ],
    "calcium_proxy": [
      2201,
      48
    ],
    "activity": [
      2201,
      48
    ],
    "force": [
      2201,
      48
    ],
    "curvature": [
      2201,
      23
    ],
    "body_xy": [
      2201,
      24
    ]
  },
  "muscle_force_replay_max_abs_error": 9.686118573881686e-11,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 0.7648954155679776,
      "net_displacement_over_L": 0.7161325131708833,
      "forward_axis_mean_velocity_over_L_s": 0.12730053038242853,
      "com_path_length_native": 15.603866477586742,
      "com_net_displacement_native": 14.769989469184683
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 3.0271111397366455,
      "net_displacement_over_L": 2.6351882723690054,
      "forward_axis_mean_velocity_over_L_s": 0.20698636591400096,
      "com_path_length_native": 61.753067250627566,
      "com_net_displacement_native": 53.59644891831785
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.99999999999914,
    5777.647936493093
  ],
  "muscle_force_range_native": [
    0.0,
    5999.99999975676
  ],
  "curvature_range_native_inverse_length": [
    -12.333583482011022,
    11.111882816609745
  ],
  "cwd_restored": true,
  "wall_s": 238.14269638061523,
  "timeseries_sha256": "8976f01b72077313634745018ccad7ed9c0dda623c42e92b2b8368952b16ffbb"
}
```

### B_avr14

```json
{
  "status": "completed",
  "baseline_id": "worm_modworm_cook_1_0_42_ppc_v1",
  "profile_class": "official_components_composed_profile",
  "source_commit": "10912b4e09c72ba3430573f0b93a48c6e86b5614",
  "condition": "gentle_posterior_touch",
  "input_preset": "modWorm/presets_input/input_mat_gentle_post_touch.npy",
  "protocol": "none",
  "input_preset_truncated": false,
  "input_last_exact_nonzero_s": 6.75,
  "input_last_material_nonzero_gt_1e-9_pA_s": 5.39,
  "sensory_adapter": "odor_module",
  "sensory_threshold_mode": "include",
  "direct_behavior_controller": "disabled; no reversal/turn sequence is applied",
  "official_condition_modified": true,
  "condition_derivation": {
    "preset_prefix_only": false,
    "sensory_current_excluded_from_Vth": false,
    "sensory_current_scale_diagnostic_only": 100.0,
    "live_sensory_scale_diagnostic": true,
    "tanimoto_awb_current_scale_diagnostic_only": null,
    "pathway_current_recording": true,
    "derived_temporal_odor_module": false,
    "derived_cheng_awb_intensity_module": false,
    "derived_m1_glr_adapter": true,
    "derived_mellem_ash_ava_adapter": false,
    "derived_reversal_modules": [
      "avr14"
    ],
    "saved_sensory_current_offline_replay": false,
    "direct_stimulus_profile": null,
    "official_full_condition_reproduction": false
  },
  "runner_source_sha256": "4cc5c586e2ce4b9ce0be6a618cb4effc64800d7a0949908fde596753b418a937",
  "julia_runtime": {
    "executable": "/work/a-uchida/.juliaup/bin/julialauncher",
    "version": "julia version 1.13.1",
    "project": "/work/a-uchida/research/NeuroModulation/fundamental/worm/vendor/julia",
    "resolution": "JULIA_EXECUTABLE > PATH > ~/.juliaup/bin/julia"
  },
  "ppc_source_sha256": "29b35d95df5e10bd4aa657e27a20a5e38455f34ca98c629d7c0d7fdbd86c41fa",
  "network_interactions_source_sha256": "c4768116f441a9830d00d853cbd892b7d9b011b97d813d12aec5731f9a4bb4c7",
  "predefined_classes_nv_source_sha256": "d570640233efb3415b828351bb57172ae9021f36f2576eaf1f4fc9aaa5b4fc52",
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
      "avr14"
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
      "edges": [],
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
  "sensory_pathway_current_diagnostic": {
    "cells": [
      "ASHL",
      "ASHR",
      "AWBL",
      "AWBR",
      "AIBL",
      "AIBR",
      "RIAL",
      "RIAR",
      "RIVL",
      "RIVR",
      "AVAL",
      "AVAR",
      "AVBL",
      "AVBR",
      "VB01",
      "VD01"
    ],
    "cell_indices_zero_based": [
      76,
      80,
      65,
      74,
      79,
      93,
      48,
      56,
      84,
      92,
      47,
      55,
      96,
      105,
      150,
      166
    ],
    "chemical_edge_source_target": [
      [
        "ASHL",
        "RIAL"
      ],
      [
        "ASHR",
        "AIBR"
      ],
      [
        "ASHR",
        "RIAR"
      ],
      [
        "AWBL",
        "RIAL"
      ],
      [
        "AWBR",
        "RIAR"
      ],
      [
        "AIBR",
        "RIAL"
      ],
      [
        "RIAL",
        "RIVL"
      ],
      [
        "RIAL",
        "RIVR"
      ],
      [
        "RIAR",
        "RIVL"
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
        "ASHR",
        "AVAL"
      ],
      [
        "ASHR",
        "AVAR"
      ]
    ],
    "chemical_edge_indices_zero_based_source_target": [
      [
        76,
        48
      ],
      [
        80,
        93
      ],
      [
        80,
        56
      ],
      [
        65,
        48
      ],
      [
        74,
        56
      ],
      [
        93,
        48
      ],
      [
        48,
        84
      ],
      [
        48,
        92
      ],
      [
        56,
        84
      ],
      [
        76,
        47
      ],
      [
        76,
        55
      ],
      [
        80,
        47
      ],
      [
        80,
        55
      ]
    ],
    "chem_current_sign": "positive is effective inward/depolarizing current in Cook dv equation",
    "gap_current_sign": "positive is effective inward/depolarizing current in Cook dv equation",
    "edge_current_sign": "positive is effective inward/depolarizing current at the receiving cell",
    "last_sample_recorded": "nsteps-1 neural coupling evaluations; final saved state has no following neural step"
  },
  "effective_input_sha256": "2ff56ce18dd8582d2cc0e9248f6e0b1e7274e920155b6c66a5d51a1378c5fb30",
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
    "current_scale": 100.0,
    "include_sensory_in_threshold": true,
    "normal_x": -1.0,
    "normal_y": 0.0,
    "boundary_native": 0.0,
    "width_native": 2.0,
    "coordinate_units": "Cook/PPC native body coordinates",
    "q_definition": "logistic((normal dot head_position - boundary_native)/width_native)",
    "adapter_module_path": "/work/a-uchida/research/NeuroModulation/module/worm/Project_2026_Odor_Sensory_Adapter/src/odor_sensory_components.jl",
    "adapter_equation": "Project odor_field/native_field + odor_sense + adaptation_step; field width converted to preserve W-N03 q",
    "record_pathway_currents": true,
    "pathway_cells": [
      "ASHL",
      "ASHR",
      "AWBL",
      "AWBR",
      "AIBL",
      "AIBR",
      "RIAL",
      "RIAR",
      "RIVL",
      "RIVR",
      "AVAL",
      "AVAR",
      "AVBL",
      "AVBR",
      "VB01",
      "VD01"
    ],
    "pathway_cell_indices": [
      76,
      80,
      65,
      74,
      79,
      93,
      48,
      56,
      84,
      92,
      47,
      55,
      96,
      105,
      150,
      166
    ],
    "pathway_chemical_edges": [
      [
        "ASHL",
        "RIAL"
      ],
      [
        "ASHR",
        "AIBR"
      ],
      [
        "ASHR",
        "RIAR"
      ],
      [
        "AWBL",
        "RIAL"
      ],
      [
        "AWBR",
        "RIAR"
      ],
      [
        "AIBR",
        "RIAL"
      ],
      [
        "RIAL",
        "RIVL"
      ],
      [
        "RIAL",
        "RIVR"
      ],
      [
        "RIAR",
        "RIVL"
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
        "ASHR",
        "AVAL"
      ],
      [
        "ASHR",
        "AVAR"
      ]
    ],
    "pathway_edge_indices": [
      [
        76,
        48
      ],
      [
        80,
        93
      ],
      [
        80,
        56
      ],
      [
        65,
        48
      ],
      [
        74,
        56
      ],
      [
        93,
        48
      ],
      [
        48,
        84
      ],
      [
        48,
        92
      ],
      [
        56,
        84
      ],
      [
        76,
        47
      ],
      [
        76,
        55
      ],
      [
        80,
        47
      ],
      [
        80,
        55
      ]
    ]
  },
  "environment_sampling_position": "head position solved from live unsmoothed PPC body coordinates at every coupling time; the final t=tf field/current sample is recorded for observation but is not fed to a subsequent neural step",
  "input_preset_sha256": "62c1d5200d494d3ccc0cdc8312517cf96694c3f1ec55028e2c9a7f454425d443",
  "input_original_duration_s": 13.99,
  "duration_s": 22.0,
  "zero_padded_after_preset": true,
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
      2201,
      279
    ],
    "muscle_input": [
      2201,
      96
    ],
    "calcium_proxy": [
      2201,
      48
    ],
    "activity": [
      2201,
      48
    ],
    "force": [
      2201,
      48
    ],
    "curvature": [
      2201,
      23
    ],
    "body_xy": [
      2201,
      24
    ]
  },
  "muscle_force_replay_max_abs_error": 1.0254552762489766e-10,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 0.9727607597840554,
      "net_displacement_over_L": 0.9217426046151023,
      "forward_axis_mean_velocity_over_L_s": 0.15912331130670038,
      "com_path_length_native": 19.84431949959473,
      "com_net_displacement_native": 18.966796459368172
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 3.740910245621831,
      "net_displacement_over_L": 2.866836777057469,
      "forward_axis_mean_velocity_over_L_s": 0.24267324859654546,
      "com_path_length_native": 76.31456901068535,
      "com_net_displacement_native": 56.91462585443857
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.99999999999913,
    5777.845694680078
  ],
  "muscle_force_range_native": [
    0.0,
    5999.999999757509
  ],
  "curvature_range_native_inverse_length": [
    -12.34475136301759,
    13.734809187822146
  ],
  "cwd_restored": true,
  "wall_s": 219.89203596115112,
  "timeseries_sha256": "70b16bb390df6435c5b13e21dd62674008b95e8d3f8435e23a93d3fab79356e9"
}
```

### C_twk40

```json
{
  "status": "completed",
  "baseline_id": "worm_modworm_cook_1_0_42_ppc_v1",
  "profile_class": "official_components_composed_profile",
  "source_commit": "10912b4e09c72ba3430573f0b93a48c6e86b5614",
  "condition": "gentle_posterior_touch",
  "input_preset": "modWorm/presets_input/input_mat_gentle_post_touch.npy",
  "protocol": "none",
  "input_preset_truncated": false,
  "input_last_exact_nonzero_s": 6.75,
  "input_last_material_nonzero_gt_1e-9_pA_s": 5.39,
  "sensory_adapter": "odor_module",
  "sensory_threshold_mode": "include",
  "direct_behavior_controller": "disabled; no reversal/turn sequence is applied",
  "official_condition_modified": true,
  "condition_derivation": {
    "preset_prefix_only": false,
    "sensory_current_excluded_from_Vth": false,
    "sensory_current_scale_diagnostic_only": 100.0,
    "live_sensory_scale_diagnostic": true,
    "tanimoto_awb_current_scale_diagnostic_only": null,
    "pathway_current_recording": true,
    "derived_temporal_odor_module": false,
    "derived_cheng_awb_intensity_module": false,
    "derived_m1_glr_adapter": true,
    "derived_mellem_ash_ava_adapter": false,
    "derived_reversal_modules": [
      "twk40"
    ],
    "saved_sensory_current_offline_replay": false,
    "direct_stimulus_profile": null,
    "official_full_condition_reproduction": false
  },
  "runner_source_sha256": "4cc5c586e2ce4b9ce0be6a618cb4effc64800d7a0949908fde596753b418a937",
  "julia_runtime": {
    "executable": "/work/a-uchida/.juliaup/bin/julialauncher",
    "version": "julia version 1.13.1",
    "project": "/work/a-uchida/research/NeuroModulation/fundamental/worm/vendor/julia",
    "resolution": "JULIA_EXECUTABLE > PATH > ~/.juliaup/bin/julia"
  },
  "ppc_source_sha256": "29b35d95df5e10bd4aa657e27a20a5e38455f34ca98c629d7c0d7fdbd86c41fa",
  "network_interactions_source_sha256": "c4768116f441a9830d00d853cbd892b7d9b011b97d813d12aec5731f9a4bb4c7",
  "predefined_classes_nv_source_sha256": "d570640233efb3415b828351bb57172ae9021f36f2576eaf1f4fc9aaa5b4fc52",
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
      "twk40"
    ],
    "avr14": {
      "source_edges": [],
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
      "edges": [],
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
  "sensory_pathway_current_diagnostic": {
    "cells": [
      "ASHL",
      "ASHR",
      "AWBL",
      "AWBR",
      "AIBL",
      "AIBR",
      "RIAL",
      "RIAR",
      "RIVL",
      "RIVR",
      "AVAL",
      "AVAR",
      "AVBL",
      "AVBR",
      "VB01",
      "VD01"
    ],
    "cell_indices_zero_based": [
      76,
      80,
      65,
      74,
      79,
      93,
      48,
      56,
      84,
      92,
      47,
      55,
      96,
      105,
      150,
      166
    ],
    "chemical_edge_source_target": [
      [
        "ASHL",
        "RIAL"
      ],
      [
        "ASHR",
        "AIBR"
      ],
      [
        "ASHR",
        "RIAR"
      ],
      [
        "AWBL",
        "RIAL"
      ],
      [
        "AWBR",
        "RIAR"
      ],
      [
        "AIBR",
        "RIAL"
      ],
      [
        "RIAL",
        "RIVL"
      ],
      [
        "RIAL",
        "RIVR"
      ],
      [
        "RIAR",
        "RIVL"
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
        "ASHR",
        "AVAL"
      ],
      [
        "ASHR",
        "AVAR"
      ]
    ],
    "chemical_edge_indices_zero_based_source_target": [
      [
        76,
        48
      ],
      [
        80,
        93
      ],
      [
        80,
        56
      ],
      [
        65,
        48
      ],
      [
        74,
        56
      ],
      [
        93,
        48
      ],
      [
        48,
        84
      ],
      [
        48,
        92
      ],
      [
        56,
        84
      ],
      [
        76,
        47
      ],
      [
        76,
        55
      ],
      [
        80,
        47
      ],
      [
        80,
        55
      ]
    ],
    "chem_current_sign": "positive is effective inward/depolarizing current in Cook dv equation",
    "gap_current_sign": "positive is effective inward/depolarizing current in Cook dv equation",
    "edge_current_sign": "positive is effective inward/depolarizing current at the receiving cell",
    "last_sample_recorded": "nsteps-1 neural coupling evaluations; final saved state has no following neural step"
  },
  "effective_input_sha256": "2ff56ce18dd8582d2cc0e9248f6e0b1e7274e920155b6c66a5d51a1378c5fb30",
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
    "current_scale": 100.0,
    "include_sensory_in_threshold": true,
    "normal_x": -1.0,
    "normal_y": 0.0,
    "boundary_native": 0.0,
    "width_native": 2.0,
    "coordinate_units": "Cook/PPC native body coordinates",
    "q_definition": "logistic((normal dot head_position - boundary_native)/width_native)",
    "adapter_module_path": "/work/a-uchida/research/NeuroModulation/module/worm/Project_2026_Odor_Sensory_Adapter/src/odor_sensory_components.jl",
    "adapter_equation": "Project odor_field/native_field + odor_sense + adaptation_step; field width converted to preserve W-N03 q",
    "record_pathway_currents": true,
    "pathway_cells": [
      "ASHL",
      "ASHR",
      "AWBL",
      "AWBR",
      "AIBL",
      "AIBR",
      "RIAL",
      "RIAR",
      "RIVL",
      "RIVR",
      "AVAL",
      "AVAR",
      "AVBL",
      "AVBR",
      "VB01",
      "VD01"
    ],
    "pathway_cell_indices": [
      76,
      80,
      65,
      74,
      79,
      93,
      48,
      56,
      84,
      92,
      47,
      55,
      96,
      105,
      150,
      166
    ],
    "pathway_chemical_edges": [
      [
        "ASHL",
        "RIAL"
      ],
      [
        "ASHR",
        "AIBR"
      ],
      [
        "ASHR",
        "RIAR"
      ],
      [
        "AWBL",
        "RIAL"
      ],
      [
        "AWBR",
        "RIAR"
      ],
      [
        "AIBR",
        "RIAL"
      ],
      [
        "RIAL",
        "RIVL"
      ],
      [
        "RIAL",
        "RIVR"
      ],
      [
        "RIAR",
        "RIVL"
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
        "ASHR",
        "AVAL"
      ],
      [
        "ASHR",
        "AVAR"
      ]
    ],
    "pathway_edge_indices": [
      [
        76,
        48
      ],
      [
        80,
        93
      ],
      [
        80,
        56
      ],
      [
        65,
        48
      ],
      [
        74,
        56
      ],
      [
        93,
        48
      ],
      [
        48,
        84
      ],
      [
        48,
        92
      ],
      [
        56,
        84
      ],
      [
        76,
        47
      ],
      [
        76,
        55
      ],
      [
        80,
        47
      ],
      [
        80,
        55
      ]
    ]
  },
  "environment_sampling_position": "head position solved from live unsmoothed PPC body coordinates at every coupling time; the final t=tf field/current sample is recorded for observation but is not fed to a subsequent neural step",
  "input_preset_sha256": "62c1d5200d494d3ccc0cdc8312517cf96694c3f1ec55028e2c9a7f454425d443",
  "input_original_duration_s": 13.99,
  "duration_s": 22.0,
  "zero_padded_after_preset": true,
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
      2201,
      279
    ],
    "muscle_input": [
      2201,
      96
    ],
    "calcium_proxy": [
      2201,
      48
    ],
    "activity": [
      2201,
      48
    ],
    "force": [
      2201,
      48
    ],
    "curvature": [
      2201,
      23
    ],
    "body_xy": [
      2201,
      24
    ]
  },
  "muscle_force_replay_max_abs_error": 1.5154455468291417e-10,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 0.8388026941659598,
      "net_displacement_over_L": 0.7673643975270725,
      "forward_axis_mean_velocity_over_L_s": 0.12933467271158378,
      "com_path_length_native": 17.11157496098558,
      "com_net_displacement_native": 15.693923315684897
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 3.116576878732281,
      "net_displacement_over_L": 2.6923267559317194,
      "forward_axis_mean_velocity_over_L_s": 0.20976664458876887,
      "com_path_length_native": 63.578168326138524,
      "com_net_displacement_native": 51.36808193326819
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.99999999999908,
    5774.105025812853
  ],
  "muscle_force_range_native": [
    0.0,
    5999.999999745909
  ],
  "curvature_range_native_inverse_length": [
    -11.19798752805199,
    10.241190804041658
  ],
  "cwd_restored": true,
  "wall_s": 224.27760887145996,
  "timeseries_sha256": "ae1b0a65b51705eb02d328ac622fd68099ece057ffb187e53c437ea1b4f83209"
}
```

### D_nmr1

```json
{
  "status": "completed",
  "baseline_id": "worm_modworm_cook_1_0_42_ppc_v1",
  "profile_class": "official_components_composed_profile",
  "source_commit": "10912b4e09c72ba3430573f0b93a48c6e86b5614",
  "condition": "gentle_posterior_touch",
  "input_preset": "modWorm/presets_input/input_mat_gentle_post_touch.npy",
  "protocol": "none",
  "input_preset_truncated": false,
  "input_last_exact_nonzero_s": 6.75,
  "input_last_material_nonzero_gt_1e-9_pA_s": 5.39,
  "sensory_adapter": "odor_module",
  "sensory_threshold_mode": "include",
  "direct_behavior_controller": "disabled; no reversal/turn sequence is applied",
  "official_condition_modified": true,
  "condition_derivation": {
    "preset_prefix_only": false,
    "sensory_current_excluded_from_Vth": false,
    "sensory_current_scale_diagnostic_only": 100.0,
    "live_sensory_scale_diagnostic": true,
    "tanimoto_awb_current_scale_diagnostic_only": null,
    "pathway_current_recording": true,
    "derived_temporal_odor_module": false,
    "derived_cheng_awb_intensity_module": false,
    "derived_m1_glr_adapter": true,
    "derived_mellem_ash_ava_adapter": false,
    "derived_reversal_modules": [
      "nmr1"
    ],
    "saved_sensory_current_offline_replay": false,
    "direct_stimulus_profile": null,
    "official_full_condition_reproduction": false
  },
  "runner_source_sha256": "4cc5c586e2ce4b9ce0be6a618cb4effc64800d7a0949908fde596753b418a937",
  "julia_runtime": {
    "executable": "/work/a-uchida/.juliaup/bin/julialauncher",
    "version": "julia version 1.13.1",
    "project": "/work/a-uchida/research/NeuroModulation/fundamental/worm/vendor/julia",
    "resolution": "JULIA_EXECUTABLE > PATH > ~/.juliaup/bin/julia"
  },
  "ppc_source_sha256": "29b35d95df5e10bd4aa657e27a20a5e38455f34ca98c629d7c0d7fdbd86c41fa",
  "network_interactions_source_sha256": "c4768116f441a9830d00d853cbd892b7d9b011b97d813d12aec5731f9a4bb4c7",
  "predefined_classes_nv_source_sha256": "d570640233efb3415b828351bb57172ae9021f36f2576eaf1f4fc9aaa5b4fc52",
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
      "nmr1"
    ],
    "avr14": {
      "source_edges": [],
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
  "sensory_pathway_current_diagnostic": {
    "cells": [
      "ASHL",
      "ASHR",
      "AWBL",
      "AWBR",
      "AIBL",
      "AIBR",
      "RIAL",
      "RIAR",
      "RIVL",
      "RIVR",
      "AVAL",
      "AVAR",
      "AVBL",
      "AVBR",
      "VB01",
      "VD01"
    ],
    "cell_indices_zero_based": [
      76,
      80,
      65,
      74,
      79,
      93,
      48,
      56,
      84,
      92,
      47,
      55,
      96,
      105,
      150,
      166
    ],
    "chemical_edge_source_target": [
      [
        "ASHL",
        "RIAL"
      ],
      [
        "ASHR",
        "AIBR"
      ],
      [
        "ASHR",
        "RIAR"
      ],
      [
        "AWBL",
        "RIAL"
      ],
      [
        "AWBR",
        "RIAR"
      ],
      [
        "AIBR",
        "RIAL"
      ],
      [
        "RIAL",
        "RIVL"
      ],
      [
        "RIAL",
        "RIVR"
      ],
      [
        "RIAR",
        "RIVL"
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
        "ASHR",
        "AVAL"
      ],
      [
        "ASHR",
        "AVAR"
      ]
    ],
    "chemical_edge_indices_zero_based_source_target": [
      [
        76,
        48
      ],
      [
        80,
        93
      ],
      [
        80,
        56
      ],
      [
        65,
        48
      ],
      [
        74,
        56
      ],
      [
        93,
        48
      ],
      [
        48,
        84
      ],
      [
        48,
        92
      ],
      [
        56,
        84
      ],
      [
        76,
        47
      ],
      [
        76,
        55
      ],
      [
        80,
        47
      ],
      [
        80,
        55
      ]
    ],
    "chem_current_sign": "positive is effective inward/depolarizing current in Cook dv equation",
    "gap_current_sign": "positive is effective inward/depolarizing current in Cook dv equation",
    "edge_current_sign": "positive is effective inward/depolarizing current at the receiving cell",
    "last_sample_recorded": "nsteps-1 neural coupling evaluations; final saved state has no following neural step"
  },
  "effective_input_sha256": "2ff56ce18dd8582d2cc0e9248f6e0b1e7274e920155b6c66a5d51a1378c5fb30",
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
    "current_scale": 100.0,
    "include_sensory_in_threshold": true,
    "normal_x": -1.0,
    "normal_y": 0.0,
    "boundary_native": 0.0,
    "width_native": 2.0,
    "coordinate_units": "Cook/PPC native body coordinates",
    "q_definition": "logistic((normal dot head_position - boundary_native)/width_native)",
    "adapter_module_path": "/work/a-uchida/research/NeuroModulation/module/worm/Project_2026_Odor_Sensory_Adapter/src/odor_sensory_components.jl",
    "adapter_equation": "Project odor_field/native_field + odor_sense + adaptation_step; field width converted to preserve W-N03 q",
    "record_pathway_currents": true,
    "pathway_cells": [
      "ASHL",
      "ASHR",
      "AWBL",
      "AWBR",
      "AIBL",
      "AIBR",
      "RIAL",
      "RIAR",
      "RIVL",
      "RIVR",
      "AVAL",
      "AVAR",
      "AVBL",
      "AVBR",
      "VB01",
      "VD01"
    ],
    "pathway_cell_indices": [
      76,
      80,
      65,
      74,
      79,
      93,
      48,
      56,
      84,
      92,
      47,
      55,
      96,
      105,
      150,
      166
    ],
    "pathway_chemical_edges": [
      [
        "ASHL",
        "RIAL"
      ],
      [
        "ASHR",
        "AIBR"
      ],
      [
        "ASHR",
        "RIAR"
      ],
      [
        "AWBL",
        "RIAL"
      ],
      [
        "AWBR",
        "RIAR"
      ],
      [
        "AIBR",
        "RIAL"
      ],
      [
        "RIAL",
        "RIVL"
      ],
      [
        "RIAL",
        "RIVR"
      ],
      [
        "RIAR",
        "RIVL"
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
        "ASHR",
        "AVAL"
      ],
      [
        "ASHR",
        "AVAR"
      ]
    ],
    "pathway_edge_indices": [
      [
        76,
        48
      ],
      [
        80,
        93
      ],
      [
        80,
        56
      ],
      [
        65,
        48
      ],
      [
        74,
        56
      ],
      [
        93,
        48
      ],
      [
        48,
        84
      ],
      [
        48,
        92
      ],
      [
        56,
        84
      ],
      [
        76,
        47
      ],
      [
        76,
        55
      ],
      [
        80,
        47
      ],
      [
        80,
        55
      ]
    ]
  },
  "environment_sampling_position": "head position solved from live unsmoothed PPC body coordinates at every coupling time; the final t=tf field/current sample is recorded for observation but is not fed to a subsequent neural step",
  "input_preset_sha256": "62c1d5200d494d3ccc0cdc8312517cf96694c3f1ec55028e2c9a7f454425d443",
  "input_original_duration_s": 13.99,
  "duration_s": 22.0,
  "zero_padded_after_preset": true,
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
      2201,
      279
    ],
    "muscle_input": [
      2201,
      96
    ],
    "calcium_proxy": [
      2201,
      48
    ],
    "activity": [
      2201,
      48
    ],
    "force": [
      2201,
      48
    ],
    "curvature": [
      2201,
      23
    ],
    "body_xy": [
      2201,
      24
    ]
  },
  "muscle_force_replay_max_abs_error": 2.071374183287844e-10,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 0.6988861539016574,
      "net_displacement_over_L": 0.5522940934269727,
      "forward_axis_mean_velocity_over_L_s": 0.09468460742325771,
      "com_path_length_native": 14.257277539593812,
      "com_net_displacement_native": 11.32959223511452
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 2.5006076761999125,
      "net_displacement_over_L": 2.268542527959888,
      "forward_axis_mean_velocity_over_L_s": 0.16742381823870067,
      "com_path_length_native": 51.01239659447821,
      "com_net_displacement_native": 45.80387300001183
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.99999999999909,
    5779.862538957253
  ],
  "muscle_force_range_native": [
    0.0,
    5999.999999759083
  ],
  "curvature_range_native_inverse_length": [
    -12.112624065494066,
    10.8806563965206
  ],
  "cwd_restored": true,
  "wall_s": 220.9561882019043,
  "timeseries_sha256": "d0e627c3c6d98bb114877cbb456d4f4e76e2d7231aa1436b1f93be1dbaa13fe6"
}
```

### E_rim_state

```json
{
  "status": "completed",
  "baseline_id": "worm_modworm_cook_1_0_42_ppc_v1",
  "profile_class": "official_components_composed_profile",
  "source_commit": "10912b4e09c72ba3430573f0b93a48c6e86b5614",
  "condition": "gentle_posterior_touch",
  "input_preset": "modWorm/presets_input/input_mat_gentle_post_touch.npy",
  "protocol": "none",
  "input_preset_truncated": false,
  "input_last_exact_nonzero_s": 6.75,
  "input_last_material_nonzero_gt_1e-9_pA_s": 5.39,
  "sensory_adapter": "odor_module",
  "sensory_threshold_mode": "include",
  "direct_behavior_controller": "disabled; no reversal/turn sequence is applied",
  "official_condition_modified": true,
  "condition_derivation": {
    "preset_prefix_only": false,
    "sensory_current_excluded_from_Vth": false,
    "sensory_current_scale_diagnostic_only": 100.0,
    "live_sensory_scale_diagnostic": true,
    "tanimoto_awb_current_scale_diagnostic_only": null,
    "pathway_current_recording": true,
    "derived_temporal_odor_module": false,
    "derived_cheng_awb_intensity_module": false,
    "derived_m1_glr_adapter": true,
    "derived_mellem_ash_ava_adapter": false,
    "derived_reversal_modules": [
      "rim_state"
    ],
    "saved_sensory_current_offline_replay": false,
    "direct_stimulus_profile": null,
    "official_full_condition_reproduction": false
  },
  "runner_source_sha256": "4cc5c586e2ce4b9ce0be6a618cb4effc64800d7a0949908fde596753b418a937",
  "julia_runtime": {
    "executable": "/work/a-uchida/.juliaup/bin/julialauncher",
    "version": "julia version 1.13.1",
    "project": "/work/a-uchida/research/NeuroModulation/fundamental/worm/vendor/julia",
    "resolution": "JULIA_EXECUTABLE > PATH > ~/.juliaup/bin/julia"
  },
  "ppc_source_sha256": "29b35d95df5e10bd4aa657e27a20a5e38455f34ca98c629d7c0d7fdbd86c41fa",
  "network_interactions_source_sha256": "c4768116f441a9830d00d853cbd892b7d9b011b97d813d12aec5731f9a4bb4c7",
  "predefined_classes_nv_source_sha256": "d570640233efb3415b828351bb57172ae9021f36f2576eaf1f4fc9aaa5b4fc52",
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
      "rim_state"
    ],
    "avr14": {
      "source_edges": [],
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
      "edges": [],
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
  "sensory_pathway_current_diagnostic": {
    "cells": [
      "ASHL",
      "ASHR",
      "AWBL",
      "AWBR",
      "AIBL",
      "AIBR",
      "RIAL",
      "RIAR",
      "RIVL",
      "RIVR",
      "AVAL",
      "AVAR",
      "AVBL",
      "AVBR",
      "VB01",
      "VD01"
    ],
    "cell_indices_zero_based": [
      76,
      80,
      65,
      74,
      79,
      93,
      48,
      56,
      84,
      92,
      47,
      55,
      96,
      105,
      150,
      166
    ],
    "chemical_edge_source_target": [
      [
        "ASHL",
        "RIAL"
      ],
      [
        "ASHR",
        "AIBR"
      ],
      [
        "ASHR",
        "RIAR"
      ],
      [
        "AWBL",
        "RIAL"
      ],
      [
        "AWBR",
        "RIAR"
      ],
      [
        "AIBR",
        "RIAL"
      ],
      [
        "RIAL",
        "RIVL"
      ],
      [
        "RIAL",
        "RIVR"
      ],
      [
        "RIAR",
        "RIVL"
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
        "ASHR",
        "AVAL"
      ],
      [
        "ASHR",
        "AVAR"
      ]
    ],
    "chemical_edge_indices_zero_based_source_target": [
      [
        76,
        48
      ],
      [
        80,
        93
      ],
      [
        80,
        56
      ],
      [
        65,
        48
      ],
      [
        74,
        56
      ],
      [
        93,
        48
      ],
      [
        48,
        84
      ],
      [
        48,
        92
      ],
      [
        56,
        84
      ],
      [
        76,
        47
      ],
      [
        76,
        55
      ],
      [
        80,
        47
      ],
      [
        80,
        55
      ]
    ],
    "chem_current_sign": "positive is effective inward/depolarizing current in Cook dv equation",
    "gap_current_sign": "positive is effective inward/depolarizing current in Cook dv equation",
    "edge_current_sign": "positive is effective inward/depolarizing current at the receiving cell",
    "last_sample_recorded": "nsteps-1 neural coupling evaluations; final saved state has no following neural step"
  },
  "effective_input_sha256": "2ff56ce18dd8582d2cc0e9248f6e0b1e7274e920155b6c66a5d51a1378c5fb30",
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
    "current_scale": 100.0,
    "include_sensory_in_threshold": true,
    "normal_x": -1.0,
    "normal_y": 0.0,
    "boundary_native": 0.0,
    "width_native": 2.0,
    "coordinate_units": "Cook/PPC native body coordinates",
    "q_definition": "logistic((normal dot head_position - boundary_native)/width_native)",
    "adapter_module_path": "/work/a-uchida/research/NeuroModulation/module/worm/Project_2026_Odor_Sensory_Adapter/src/odor_sensory_components.jl",
    "adapter_equation": "Project odor_field/native_field + odor_sense + adaptation_step; field width converted to preserve W-N03 q",
    "record_pathway_currents": true,
    "pathway_cells": [
      "ASHL",
      "ASHR",
      "AWBL",
      "AWBR",
      "AIBL",
      "AIBR",
      "RIAL",
      "RIAR",
      "RIVL",
      "RIVR",
      "AVAL",
      "AVAR",
      "AVBL",
      "AVBR",
      "VB01",
      "VD01"
    ],
    "pathway_cell_indices": [
      76,
      80,
      65,
      74,
      79,
      93,
      48,
      56,
      84,
      92,
      47,
      55,
      96,
      105,
      150,
      166
    ],
    "pathway_chemical_edges": [
      [
        "ASHL",
        "RIAL"
      ],
      [
        "ASHR",
        "AIBR"
      ],
      [
        "ASHR",
        "RIAR"
      ],
      [
        "AWBL",
        "RIAL"
      ],
      [
        "AWBR",
        "RIAR"
      ],
      [
        "AIBR",
        "RIAL"
      ],
      [
        "RIAL",
        "RIVL"
      ],
      [
        "RIAL",
        "RIVR"
      ],
      [
        "RIAR",
        "RIVL"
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
        "ASHR",
        "AVAL"
      ],
      [
        "ASHR",
        "AVAR"
      ]
    ],
    "pathway_edge_indices": [
      [
        76,
        48
      ],
      [
        80,
        93
      ],
      [
        80,
        56
      ],
      [
        65,
        48
      ],
      [
        74,
        56
      ],
      [
        93,
        48
      ],
      [
        48,
        84
      ],
      [
        48,
        92
      ],
      [
        56,
        84
      ],
      [
        76,
        47
      ],
      [
        76,
        55
      ],
      [
        80,
        47
      ],
      [
        80,
        55
      ]
    ]
  },
  "environment_sampling_position": "head position solved from live unsmoothed PPC body coordinates at every coupling time; the final t=tf field/current sample is recorded for observation but is not fed to a subsequent neural step",
  "input_preset_sha256": "62c1d5200d494d3ccc0cdc8312517cf96694c3f1ec55028e2c9a7f454425d443",
  "input_original_duration_s": 13.99,
  "duration_s": 22.0,
  "zero_padded_after_preset": true,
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
      2201,
      279
    ],
    "muscle_input": [
      2201,
      96
    ],
    "calcium_proxy": [
      2201,
      48
    ],
    "activity": [
      2201,
      48
    ],
    "force": [
      2201,
      48
    ],
    "curvature": [
      2201,
      23
    ],
    "body_xy": [
      2201,
      24
    ]
  },
  "muscle_force_replay_max_abs_error": 3.10592440655455e-10,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 0.7799115813688628,
      "net_displacement_over_L": 0.4153413249129402,
      "forward_axis_mean_velocity_over_L_s": 0.069184650978038,
      "com_path_length_native": 15.9101962599248,
      "com_net_displacement_native": 8.387440950372305
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 2.8722572535567865,
      "net_displacement_over_L": 2.407027803324971,
      "forward_axis_mean_velocity_over_L_s": 0.18498302211047687,
      "com_path_length_native": 58.59404797255844,
      "com_net_displacement_native": 50.05502290819552
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.99999999999906,
    5777.647879098389
  ],
  "muscle_force_range_native": [
    0.0,
    5999.99999975676
  ],
  "curvature_range_native_inverse_length": [
    -10.974060187255494,
    9.396317093509618
  ],
  "cwd_restored": true,
  "wall_s": 224.2019181251526,
  "timeseries_sha256": "34769572d129fb2db961139a22e3e0f182ddb131be29cddbe8339cbd10e9f29f"
}
```

### F_all

```json
{
  "status": "completed",
  "baseline_id": "worm_modworm_cook_1_0_42_ppc_v1",
  "profile_class": "official_components_composed_profile",
  "source_commit": "10912b4e09c72ba3430573f0b93a48c6e86b5614",
  "condition": "gentle_posterior_touch",
  "input_preset": "modWorm/presets_input/input_mat_gentle_post_touch.npy",
  "protocol": "none",
  "input_preset_truncated": false,
  "input_last_exact_nonzero_s": 6.75,
  "input_last_material_nonzero_gt_1e-9_pA_s": 5.39,
  "sensory_adapter": "odor_module",
  "sensory_threshold_mode": "include",
  "direct_behavior_controller": "disabled; no reversal/turn sequence is applied",
  "official_condition_modified": true,
  "condition_derivation": {
    "preset_prefix_only": false,
    "sensory_current_excluded_from_Vth": false,
    "sensory_current_scale_diagnostic_only": 100.0,
    "live_sensory_scale_diagnostic": true,
    "tanimoto_awb_current_scale_diagnostic_only": null,
    "pathway_current_recording": true,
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
  "runner_source_sha256": "4cc5c586e2ce4b9ce0be6a618cb4effc64800d7a0949908fde596753b418a937",
  "julia_runtime": {
    "executable": "/work/a-uchida/.juliaup/bin/julialauncher",
    "version": "julia version 1.13.1",
    "project": "/work/a-uchida/research/NeuroModulation/fundamental/worm/vendor/julia",
    "resolution": "JULIA_EXECUTABLE > PATH > ~/.juliaup/bin/julia"
  },
  "ppc_source_sha256": "29b35d95df5e10bd4aa657e27a20a5e38455f34ca98c629d7c0d7fdbd86c41fa",
  "network_interactions_source_sha256": "c4768116f441a9830d00d853cbd892b7d9b011b97d813d12aec5731f9a4bb4c7",
  "predefined_classes_nv_source_sha256": "d570640233efb3415b828351bb57172ae9021f36f2576eaf1f4fc9aaa5b4fc52",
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
  "sensory_pathway_current_diagnostic": {
    "cells": [
      "ASHL",
      "ASHR",
      "AWBL",
      "AWBR",
      "AIBL",
      "AIBR",
      "RIAL",
      "RIAR",
      "RIVL",
      "RIVR",
      "AVAL",
      "AVAR",
      "AVBL",
      "AVBR",
      "VB01",
      "VD01"
    ],
    "cell_indices_zero_based": [
      76,
      80,
      65,
      74,
      79,
      93,
      48,
      56,
      84,
      92,
      47,
      55,
      96,
      105,
      150,
      166
    ],
    "chemical_edge_source_target": [
      [
        "ASHL",
        "RIAL"
      ],
      [
        "ASHR",
        "AIBR"
      ],
      [
        "ASHR",
        "RIAR"
      ],
      [
        "AWBL",
        "RIAL"
      ],
      [
        "AWBR",
        "RIAR"
      ],
      [
        "AIBR",
        "RIAL"
      ],
      [
        "RIAL",
        "RIVL"
      ],
      [
        "RIAL",
        "RIVR"
      ],
      [
        "RIAR",
        "RIVL"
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
        "ASHR",
        "AVAL"
      ],
      [
        "ASHR",
        "AVAR"
      ]
    ],
    "chemical_edge_indices_zero_based_source_target": [
      [
        76,
        48
      ],
      [
        80,
        93
      ],
      [
        80,
        56
      ],
      [
        65,
        48
      ],
      [
        74,
        56
      ],
      [
        93,
        48
      ],
      [
        48,
        84
      ],
      [
        48,
        92
      ],
      [
        56,
        84
      ],
      [
        76,
        47
      ],
      [
        76,
        55
      ],
      [
        80,
        47
      ],
      [
        80,
        55
      ]
    ],
    "chem_current_sign": "positive is effective inward/depolarizing current in Cook dv equation",
    "gap_current_sign": "positive is effective inward/depolarizing current in Cook dv equation",
    "edge_current_sign": "positive is effective inward/depolarizing current at the receiving cell",
    "last_sample_recorded": "nsteps-1 neural coupling evaluations; final saved state has no following neural step"
  },
  "effective_input_sha256": "2ff56ce18dd8582d2cc0e9248f6e0b1e7274e920155b6c66a5d51a1378c5fb30",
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
    "current_scale": 100.0,
    "include_sensory_in_threshold": true,
    "normal_x": -1.0,
    "normal_y": 0.0,
    "boundary_native": 0.0,
    "width_native": 2.0,
    "coordinate_units": "Cook/PPC native body coordinates",
    "q_definition": "logistic((normal dot head_position - boundary_native)/width_native)",
    "adapter_module_path": "/work/a-uchida/research/NeuroModulation/module/worm/Project_2026_Odor_Sensory_Adapter/src/odor_sensory_components.jl",
    "adapter_equation": "Project odor_field/native_field + odor_sense + adaptation_step; field width converted to preserve W-N03 q",
    "record_pathway_currents": true,
    "pathway_cells": [
      "ASHL",
      "ASHR",
      "AWBL",
      "AWBR",
      "AIBL",
      "AIBR",
      "RIAL",
      "RIAR",
      "RIVL",
      "RIVR",
      "AVAL",
      "AVAR",
      "AVBL",
      "AVBR",
      "VB01",
      "VD01"
    ],
    "pathway_cell_indices": [
      76,
      80,
      65,
      74,
      79,
      93,
      48,
      56,
      84,
      92,
      47,
      55,
      96,
      105,
      150,
      166
    ],
    "pathway_chemical_edges": [
      [
        "ASHL",
        "RIAL"
      ],
      [
        "ASHR",
        "AIBR"
      ],
      [
        "ASHR",
        "RIAR"
      ],
      [
        "AWBL",
        "RIAL"
      ],
      [
        "AWBR",
        "RIAR"
      ],
      [
        "AIBR",
        "RIAL"
      ],
      [
        "RIAL",
        "RIVL"
      ],
      [
        "RIAL",
        "RIVR"
      ],
      [
        "RIAR",
        "RIVL"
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
        "ASHR",
        "AVAL"
      ],
      [
        "ASHR",
        "AVAR"
      ]
    ],
    "pathway_edge_indices": [
      [
        76,
        48
      ],
      [
        80,
        93
      ],
      [
        80,
        56
      ],
      [
        65,
        48
      ],
      [
        74,
        56
      ],
      [
        93,
        48
      ],
      [
        48,
        84
      ],
      [
        48,
        92
      ],
      [
        56,
        84
      ],
      [
        76,
        47
      ],
      [
        76,
        55
      ],
      [
        80,
        47
      ],
      [
        80,
        55
      ]
    ]
  },
  "environment_sampling_position": "head position solved from live unsmoothed PPC body coordinates at every coupling time; the final t=tf field/current sample is recorded for observation but is not fed to a subsequent neural step",
  "input_preset_sha256": "62c1d5200d494d3ccc0cdc8312517cf96694c3f1ec55028e2c9a7f454425d443",
  "input_original_duration_s": 13.99,
  "duration_s": 22.0,
  "zero_padded_after_preset": true,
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
      2201,
      279
    ],
    "muscle_input": [
      2201,
      96
    ],
    "calcium_proxy": [
      2201,
      48
    ],
    "activity": [
      2201,
      48
    ],
    "force": [
      2201,
      48
    ],
    "curvature": [
      2201,
      23
    ],
    "body_xy": [
      2201,
      24
    ]
  },
  "muscle_force_replay_max_abs_error": 1.425632945029065e-10,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 0.5627960862254177,
      "net_displacement_over_L": 0.1829470852615465,
      "forward_axis_mean_velocity_over_L_s": 0.02600862270900799,
      "com_path_length_native": 11.48104015899852,
      "com_net_displacement_native": 3.5986904096297416
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 2.266682064691602,
      "net_displacement_over_L": 0.49016315667948157,
      "forward_axis_mean_velocity_over_L_s": 0.023932170483850865,
      "com_path_length_native": 46.24031411970868,
      "com_net_displacement_native": 7.76210708136432
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.99999999999907,
    5776.456333492252
  ],
  "muscle_force_range_native": [
    0.0,
    5999.999999749058
  ],
  "curvature_range_native_inverse_length": [
    -12.28468190532058,
    12.743464224162041
  ],
  "cwd_restored": true,
  "wall_s": 223.25522565841675,
  "timeseries_sha256": "7e1fb61f7f05036fae150ac21a13d9aa85d0f1f15d560fe1e165de9b9b253629"
}
```
