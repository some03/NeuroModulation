# Hironaka & Sumi 2025 — ASER to AIY decoding

[論文 DOI](https://doi.org/10.7554/eLife.104456)

Extension proxy: replaces the Cook ASER→AIYR edge with a signed current based on the relative ASER release proxy. Current scale and cross-model integration are assumptions.

GUI/実行では Cook 2019 の全身ネットワークへ外部電流または状態proxyとして接続しています。公式の接続表・他の細胞ダイナミクスは維持します。

- 条件: `condition/worm/H_ASER/conditions/all_modules/`
- 比較結果: `results/塩経験多階層機構の入力倍率比較/`
- 実装: `module/worm/Project_2026_Odor_Sensory_Adapter/src/ppc_sensory_step.jl`
- 比較は実装proxyの診断です。論文の生理量を再現またはフィットしたものではありません。
