# Vidal-Saez et al. 2024 — multiscale salt sensorimotor model

[論文 DOI](https://doi.org/10.1016/j.bpj.2024.05.008)

Extension proxy: concentration change drives a DAG-like transient, then PKC-like and UNC-64-like states that adjust the ASER release proxy. These reduced states and kinetics are not a reproduction of the published model.

GUI/実行では Cook 2019 の全身ネットワークへ外部電流または状態proxyとして接続しています。公式の接続表・他の細胞ダイナミクスは維持します。

- 条件: `condition/worm/H_ASER/conditions/all_modules/`
- 比較結果: `results/塩経験多階層機構の入力倍率比較/`
- 実装: `module/worm/Project_2026_Odor_Sensory_Adapter/src/ppc_sensory_step.jl`
- 比較は実装proxyの診断です。論文の生理量を再現またはフィットしたものではありません。
