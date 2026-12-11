# 感覚係数5 pA・倍率200：6条件のGPU比較

seed 8202028、22秒、dt=10 ms、濃度幅2、境界0、q=1/(1+exp(x/2))、ASH係数5 pA、倍率200、適応tau=2秒・alpha=0.5、M1 ON、公式gentle posterior開始入力、GPU Tsit5、身体/PPC CPU、frozen Vth。4機構の電流は10 ms区間で固定した差分。未校正の仮定を含む。

| index | 条件 | 平均体軸速度 BL/s | 後退割合 | ASHピーク pA | 最大絶対V mV | 平均q |
|---:|---|---:|---:|---:|---:|---:|
| 0 | A_control | 0.0165 | 44.040% | 560.079 | 5796.43 | 0.0483 |
| 1 | B_avr14 | -0.1551 | 82.512% | 560.079 | 5796.65 | 0.0000 |
| 2 | C_twk40 | -0.0171 | 51.249% | 621.687 | 5792.75 | 0.0162 |
| 3 | D_nmr1 | 0.0052 | 43.398% | 601.435 | 5798.68 | 0.0000 |
| 4 | E_rim_state | -0.0617 | 68.451% | 560.079 | 5796.43 | 0.0004 |
| 5 | F_all | -0.0747 | 64.811% | 560.079 | 5795.16 | 0.0000 |

速度とqの集計は8–22秒、1 seed。対照と異なる運動を観察しても、生理学的妥当性の証明ではない。

## CSVの読み方

各行は条件indexと10 ms時刻。細胞IDは列名、身体node0が頭部・node23が尾部。headのqはライブ未平滑化座標で取得。全身体点のqは同じ場の式から計算。筋はモデル配列のindexで記録（筋名への確実な対応は未記録）。

全細胞の生V・Vth・V−Vth・ゲート・身体帰還電位・preset入力・4機構電流を記録。化学・gapの各接続は送信元→受信先を列名に記載し、正は受信側への内向き電流pA。実効電位 V+feedback と記録されたゲートから連成時点の電流を再構成した。chem_nativeは置換前のCook辺で、M1置換後はm1_effective列を使用。AVR-14とNMR-1は別のcorrection列を加える。終端サンプルは次の神経ステップがなく、帰還・再構成電流は未記録（nan）。

M1 GLR-1/5・AVR-14・NMR-1状態と補正、RIM代理状態を対象辺ごとに保存。OFF条件の受容体状態はnan。固定パラメータ・対象・出典は下記manifestに記録。4機構の平均ではなく細胞別合計を保存。

明示的な発火イベント、分子の放出量・拡散・粒子履歴、刺激源の点位置はこのモデルに存在しない。qは静的解析場で、分子放出や粒子追跡の観測ではない。筋Caはモデルのproxyで実測濃度ではない。

## 条件別実行設定と出典

一次資料・仮定: ../../condition/worm/H_ASH/sources.md。各manifestを以下に保存。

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
    "sensory_current_scale_diagnostic_only": 200.0,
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
    "current_scale": 200.0,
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
  "muscle_force_replay_max_abs_error": 1.0095391189679503e-10,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 0.8047732492042604,
      "net_displacement_over_L": 0.20305182543903824,
      "forward_axis_mean_velocity_over_L_s": -0.034339928255416076,
      "com_path_length_native": 16.41737428376691,
      "com_net_displacement_native": 3.792955266229137
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 1.8336097816856154,
      "net_displacement_over_L": 0.2888140297517371,
      "forward_axis_mean_velocity_over_L_s": 0.022151945393974706,
      "com_path_length_native": 37.40563954638655,
      "com_net_displacement_native": 5.516718998273791
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.99999999999907,
    5796.427546884776
  ],
  "muscle_force_range_native": [
    0.0,
    5999.999999781566
  ],
  "curvature_range_native_inverse_length": [
    -15.906841959851944,
    14.914786155965926
  ],
  "cwd_restored": true,
  "wall_s": 227.85570788383484,
  "timeseries_sha256": "7d9f335eb1f829bdb3390d24a91669a4d7cbb41f4fca70f4d6900547752a68b8"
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
    "sensory_current_scale_diagnostic_only": 200.0,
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
    "current_scale": 200.0,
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
  "muscle_force_replay_max_abs_error": 1.007265382213518e-10,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 1.5426114713537482,
      "net_displacement_over_L": 1.4562068601680378,
      "forward_axis_mean_velocity_over_L_s": -0.2733212403411413,
      "com_path_length_native": 31.469274015616463,
      "com_net_displacement_native": 29.461222551116645
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 2.374042132556895,
      "net_displacement_over_L": 1.9152331858671234,
      "forward_axis_mean_velocity_over_L_s": -0.15105943704433508,
      "com_path_length_native": 48.43045950416066,
      "com_net_displacement_native": 39.207990201137385
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.999999999999055,
    5796.64950678705
  ],
  "muscle_force_range_native": [
    0.0,
    5999.999999782277
  ],
  "curvature_range_native_inverse_length": [
    -15.273724062232445,
    12.840646011324917
  ],
  "cwd_restored": true,
  "wall_s": 231.68704533576965,
  "timeseries_sha256": "849415b92cd9374087cf5abc9ef63597e1f2442c8987a3d52de61e65470c617d"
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
    "sensory_current_scale_diagnostic_only": 200.0,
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
    "current_scale": 200.0,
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
  "muscle_force_replay_max_abs_error": 2.0190782379359007e-10,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 0.9657737099475338,
      "net_displacement_over_L": 0.6635532866111901,
      "forward_axis_mean_velocity_over_L_s": -0.12471828314879353,
      "com_path_length_native": 19.701783682929687,
      "com_net_displacement_native": 13.407068461646166
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 1.5509217741628394,
      "net_displacement_over_L": 0.23317098220977356,
      "forward_axis_mean_velocity_over_L_s": 0.010708310698909118,
      "com_path_length_native": 31.63880419292192,
      "com_net_displacement_native": 3.3051920796314773
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.999999999999076,
    5792.747596763575
  ],
  "muscle_force_range_native": [
    0.0,
    5999.9999997719215
  ],
  "curvature_range_native_inverse_length": [
    -13.023080881749669,
    14.283282718579873
  ],
  "cwd_restored": true,
  "wall_s": 227.85408234596252,
  "timeseries_sha256": "691c72343d9280e89512d924c9274d9262dd3fb4b507562ef3de070fdb8f74a6"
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
    "sensory_current_scale_diagnostic_only": 200.0,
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
    "current_scale": 200.0,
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
  "muscle_force_replay_max_abs_error": 1.0345502232667059e-10,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 1.5082534865967783,
      "net_displacement_over_L": 1.4251706427051332,
      "forward_axis_mean_velocity_over_L_s": -0.26971725010193603,
      "com_path_length_native": 30.768371126574273,
      "com_net_displacement_native": 28.59701762399608
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 1.6028716464653643,
      "net_displacement_over_L": 0.4905439240286156,
      "forward_axis_mean_velocity_over_L_s": 0.032565946550427105,
      "com_path_length_native": 32.69858158789343,
      "com_net_displacement_native": 8.701864124791294
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.999999999999076,
    5798.681511663131
  ],
  "muscle_force_range_native": [
    0.0,
    5999.999999783653
  ],
  "curvature_range_native_inverse_length": [
    -15.577166780559752,
    14.245029336743881
  ],
  "cwd_restored": true,
  "wall_s": 227.31686353683472,
  "timeseries_sha256": "c78c33e31e561fe2d03458f448f823dbbf5ef6bba7e206b130e3417af76906da"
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
    "sensory_current_scale_diagnostic_only": 200.0,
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
    "current_scale": 200.0,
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
  "muscle_force_replay_max_abs_error": 1.0390976967755705e-10,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 0.8871848583274881,
      "net_displacement_over_L": 0.5868951262236594,
      "forward_axis_mean_velocity_over_L_s": -0.11202678569853687,
      "com_path_length_native": 18.098571109880755,
      "com_net_displacement_native": 11.89432430013478
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 1.4493839718274188,
      "net_displacement_over_L": 0.7841443532543726,
      "forward_axis_mean_velocity_over_L_s": -0.0609360368266871,
      "com_path_length_native": 29.567433025279342,
      "com_net_displacement_native": 16.03617732060198
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.999999999999076,
    5796.427487910341
  ],
  "muscle_force_range_native": [
    0.0,
    5999.999999781566
  ],
  "curvature_range_native_inverse_length": [
    -14.772735579621072,
    11.182513853994562
  ],
  "cwd_restored": true,
  "wall_s": 226.82823634147644,
  "timeseries_sha256": "a4b4f092b05cda7a843bd6f6e334b872c1e89870c213ec85d78e512582591d55"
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
    "sensory_current_scale_diagnostic_only": 200.0,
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
    "current_scale": 200.0,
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
  "muscle_force_replay_max_abs_error": 5.184119800105691e-11,
  "muscle_force_final_saved_row": "zero by upstream loop; not applied after final body step",
  "windows_after_5s": [
    {
      "window_s": [
        5,
        10.0
      ],
      "path_length_over_L": 1.3509725118725167,
      "net_displacement_over_L": 1.0870922829735497,
      "forward_axis_mean_velocity_over_L_s": -0.2098447232389801,
      "com_path_length_native": 27.559839242199338,
      "com_net_displacement_native": 22.18078781456657
    },
    {
      "window_s": [
        10,
        22.0
      ],
      "path_length_over_L": 1.5713390677245287,
      "net_displacement_over_L": 0.6647734360542995,
      "forward_axis_mean_velocity_over_L_s": -0.05260380536541454,
      "com_path_length_native": 32.05531698158038,
      "com_net_displacement_native": 13.491632628988022
    }
  ],
  "motion_projection": "signed COM velocity projected onto the instantaneous head-to-tail body axis at each 10 ms interval; x/y are unsmoothed live body coordinates",
  "voltage_range_mV": [
    -34.99999999999907,
    5795.16114249134
  ],
  "muscle_force_range_native": [
    0.0,
    5999.999999774791
  ],
  "curvature_range_native_inverse_length": [
    -12.126368440196046,
    13.84412431395159
  ],
  "cwd_restored": true,
  "wall_s": 228.3244149684906,
  "timeseries_sha256": "45dc5b3a7e148d8b534d59ba0476a25fff1f784d7b391dc3cc0d897df97e7dbe"
}
```
