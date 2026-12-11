# 感覚係数5 pA・倍率500：6条件のGPU比較

seed 8202027、22秒、dt=10 ms、濃度幅2、境界0、q=1/(1+exp(x/2))、ASH係数5 pA、倍率500、適応tau=2秒・alpha=0.5、M1 ON、公式gentle posterior開始入力、GPU Tsit5、身体/PPC CPU、frozen Vth。4機構の電流は10 ms区間で固定した差分。未校正の仮定を含む。

| index | 条件 | 平均体軸速度 BL/s | 後退割合 | ASHピーク pA | 最大絶対V mV | 平均q |
|---:|---|---:|---:|---:|---:|---:|
| 0 | A_control | 0.0247 | 40.400% | 1400.197 | 5855.62 | 0.0000 |
| 1 | B_avr14 | 0.0101 | 41.185% | 1400.197 | 5855.90 | 0.0179 |
| 2 | C_twk40 | -0.0179 | 54.176% | 1400.197 | 5851.51 | 0.0000 |
| 3 | D_nmr1 | 0.0286 | 38.829% | 1400.197 | 5858.11 | 0.0190 |
| 4 | E_rim_state | 0.0244 | 34.761% | 1400.197 | 5855.62 | 0.0005 |
| 5 | F_all | 0.0954 | 22.555% | 1400.197 | 5854.23 | 0.0168 |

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
    "sensory_current_scale_diagnostic_only": 500.0,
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
  "initial_state_sha256": "97cf40dc3ac3c58a91411d6ec3e651072b86e18bf64d1ce22fded7febfbd64df",
  "environment_field": {
    "enabled": true,
    "indices": [
      76,
      80
    ],
    "gain_pA": 5.0,
    "tau_s": 2.0,
    "alpha": 0.5,
    "current_scale": 500.0,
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
  "seed": 8202027,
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
  "muscle_force_replay_max_abs_error": 1.9053914002142847e-10,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 1.1577947601315028,
      "net_displacement_over_L": 0.9398994961313426,
      "forward_axis_mean_velocity_over_L_s": -0.18123282799181645,
      "com_path_length_native": 23.619013106682658,
      "com_net_displacement_native": 19.26483113212063
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 1.9039401560054963,
      "net_displacement_over_L": 0.653211594501084,
      "forward_axis_mean_velocity_over_L_s": 0.049341874887568395,
      "com_path_length_native": 38.84037918251212,
      "com_net_displacement_native": 12.746949203270804
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.99999999999905,
    5855.616546773378
  ],
  "muscle_force_range_native": [
    0.0,
    5999.9999998384155
  ],
  "curvature_range_native_inverse_length": [
    -14.255598595569262,
    15.402519096134176
  ],
  "cwd_restored": true,
  "wall_s": 268.15127444267273,
  "timeseries_sha256": "bfc56bfee76d96e289e7728422519b2182f8577774bd1d9668f35adc2f68a6df"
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
    "sensory_current_scale_diagnostic_only": 500.0,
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
  "initial_state_sha256": "97cf40dc3ac3c58a91411d6ec3e651072b86e18bf64d1ce22fded7febfbd64df",
  "environment_field": {
    "enabled": true,
    "indices": [
      76,
      80
    ],
    "gain_pA": 5.0,
    "tau_s": 2.0,
    "alpha": 0.5,
    "current_scale": 500.0,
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
  "seed": 8202027,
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
  "muscle_force_replay_max_abs_error": 9.549694368615746e-11,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 0.6899079257212652,
      "net_displacement_over_L": 0.24884177704131719,
      "forward_axis_mean_velocity_over_L_s": 0.04314683821758083,
      "com_path_length_native": 14.074121684713809,
      "com_net_displacement_native": 4.654331518929154
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 1.7280715553522739,
      "net_displacement_over_L": 0.06485277211168725,
      "forward_axis_mean_velocity_over_L_s": -0.0023533303820679565,
      "com_path_length_native": 35.252659729186384,
      "com_net_displacement_native": 1.1801309942124858
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.99999999999907,
    5855.904105714665
  ],
  "muscle_force_range_native": [
    0.0,
    5999.999999838997
  ],
  "curvature_range_native_inverse_length": [
    -13.537630260071575,
    15.662800837419505
  ],
  "cwd_restored": true,
  "wall_s": 833.7850437164307,
  "timeseries_sha256": "568efbe741a84e3b2410d2b9bfcf40fa0858ed175e44be8967c4c95a83a0da2b"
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
    "sensory_current_scale_diagnostic_only": 500.0,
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
  "initial_state_sha256": "97cf40dc3ac3c58a91411d6ec3e651072b86e18bf64d1ce22fded7febfbd64df",
  "environment_field": {
    "enabled": true,
    "indices": [
      76,
      80
    ],
    "gain_pA": 5.0,
    "tau_s": 2.0,
    "alpha": 0.5,
    "current_scale": 500.0,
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
  "seed": 8202027,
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
  "muscle_force_replay_max_abs_error": 9.731593308970332e-11,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 0.8136184956522492,
      "net_displacement_over_L": 0.5584490598761239,
      "forward_axis_mean_velocity_over_L_s": -0.10498449182806116,
      "com_path_length_native": 16.59781731130588,
      "com_net_displacement_native": 11.191626818402316
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 1.322434010818571,
      "net_displacement_over_L": 0.19264446865124485,
      "forward_axis_mean_velocity_over_L_s": -0.013956072759634482,
      "com_path_length_native": 26.977653820698848,
      "com_net_displacement_native": 3.8948792218480106
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.99999999999906,
    5851.514337540264
  ],
  "muscle_force_range_native": [
    0.0,
    5999.999999831465
  ],
  "curvature_range_native_inverse_length": [
    -14.45563107819277,
    11.863134071722813
  ],
  "cwd_restored": true,
  "wall_s": 249.9282877445221,
  "timeseries_sha256": "c3e0e84902deb26247047e8427b4152f286b2f2ae042020131158dbce4457800"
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
    "sensory_current_scale_diagnostic_only": 500.0,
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
  "initial_state_sha256": "97cf40dc3ac3c58a91411d6ec3e651072b86e18bf64d1ce22fded7febfbd64df",
  "environment_field": {
    "enabled": true,
    "indices": [
      76,
      80
    ],
    "gain_pA": 5.0,
    "tau_s": 2.0,
    "alpha": 0.5,
    "current_scale": 500.0,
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
  "seed": 8202027,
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
  "muscle_force_replay_max_abs_error": 9.629275155020878e-11,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 0.6667508249279932,
      "net_displacement_over_L": 0.3159038619146948,
      "forward_axis_mean_velocity_over_L_s": -0.06281019408501737,
      "com_path_length_native": 13.60171682853106,
      "com_net_displacement_native": 6.767495734503074
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 1.9167211187279738,
      "net_displacement_over_L": 0.4528045532364447,
      "forward_axis_mean_velocity_over_L_s": 0.033509614975240805,
      "com_path_length_native": 39.101110822050664,
      "com_net_displacement_native": 9.069509797413046
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.99999999999907,
    5858.114709206625
  ],
  "muscle_force_range_native": [
    0.0,
    5999.999999840079
  ],
  "curvature_range_native_inverse_length": [
    -12.971473739307173,
    13.859569101525008
  ],
  "cwd_restored": true,
  "wall_s": 229.74186873435974,
  "timeseries_sha256": "152df819f3df30fa4387d93be34b590a73b79fd7340da6c4e5533943aa0aa1dd"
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
    "sensory_current_scale_diagnostic_only": 500.0,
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
  "initial_state_sha256": "97cf40dc3ac3c58a91411d6ec3e651072b86e18bf64d1ce22fded7febfbd64df",
  "environment_field": {
    "enabled": true,
    "indices": [
      76,
      80
    ],
    "gain_pA": 5.0,
    "tau_s": 2.0,
    "alpha": 0.5,
    "current_scale": 500.0,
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
  "seed": 8202027,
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
  "muscle_force_replay_max_abs_error": 1.0686562745831907e-10,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 1.0033563203168407,
      "net_displacement_over_L": 0.3698089429754338,
      "forward_axis_mean_velocity_over_L_s": -0.06958395105883146,
      "com_path_length_native": 20.468468934463548,
      "com_net_displacement_native": 7.59826303748357
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 1.491182374515336,
      "net_displacement_over_L": 0.36354727948617693,
      "forward_axis_mean_velocity_over_L_s": 0.02460329976911715,
      "com_path_length_native": 30.420120440112854,
      "com_net_displacement_native": 6.802373205447845
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.99999999999906,
    5855.616481775056
  ],
  "muscle_force_range_native": [
    0.0,
    5999.9999998384155
  ],
  "curvature_range_native_inverse_length": [
    -12.607701513571776,
    12.855548442977755
  ],
  "cwd_restored": true,
  "wall_s": 235.605731010437,
  "timeseries_sha256": "95743a1dd9ae7000f7aefa44cea78b579583c3bf118a02d27a75596359eaeba4"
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
    "sensory_current_scale_diagnostic_only": 500.0,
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
  "initial_state_sha256": "97cf40dc3ac3c58a91411d6ec3e651072b86e18bf64d1ce22fded7febfbd64df",
  "environment_field": {
    "enabled": true,
    "indices": [
      76,
      80
    ],
    "gain_pA": 5.0,
    "tau_s": 2.0,
    "alpha": 0.5,
    "current_scale": 500.0,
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
  "seed": 8202027,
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
  "muscle_force_replay_max_abs_error": 1.0345502232667059e-10,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 0.7531653052090199,
      "net_displacement_over_L": 0.0888309343411482,
      "forward_axis_mean_velocity_over_L_s": -0.01694664030477959,
      "com_path_length_native": 15.364572226264006,
      "com_net_displacement_native": 1.8554686084024326
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 1.8673046992001356,
      "net_displacement_over_L": 1.3007428785369395,
      "forward_axis_mean_velocity_over_L_s": 0.10523130160213948,
      "com_path_length_native": 38.093015863682766,
      "com_net_displacement_native": 26.602310445412325
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.99999999999907,
    5854.233568692
  ],
  "muscle_force_range_native": [
    0.0,
    5999.999999833764
  ],
  "curvature_range_native_inverse_length": [
    -12.291643806715008,
    13.46184272113831
  ],
  "cwd_restored": true,
  "wall_s": 233.6689269542694,
  "timeseries_sha256": "0ae7e5684d941de81a72a3f0d4308ee49cc13b36c65e9c5d8ebb9823f5f0b6cb"
}
```
