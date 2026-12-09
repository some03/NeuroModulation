# Hiroki et al. 2022 — salt-context decoding in ASER and AIB

[論文 DOI](https://doi.org/10.1038/s41467-022-30279-7)

Base hypothesis: experience-dependent ASER release proxy and AIB decoding. The running model uses a dimensionless context state, a relative release value, and signed AIB current; these scales are integration assumptions.

GUI/実行では Cook 2019 の全身ネットワークへ外部電流または状態proxyとして接続しています。公式の接続表・他の細胞ダイナミクスは維持します。

- 条件: `condition/worm/H_ASER/conditions/all_modules/`
- 比較結果: `results/塩経験多階層機構の入力倍率比較/`
- 実装: `module/worm/Project_2026_Odor_Sensory_Adapter/src/ppc_sensory_step.jl`
- 比較は実装proxyの診断です。論文の生理量を再現またはフィットしたものではありません。
