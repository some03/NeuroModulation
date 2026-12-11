# 出典・範囲・仮定

- Piggott et al. 2011, Cell: https://pmc.ncbi.nlm.nih.gov/articles/PMC3233480/ . 鼻接触回路でAIB由来グルタミン酸がRIM上の抑制性AVR-14に作用する。ここではAIB→RIMのCook辺を置換する。ECl=-60 mV、tau=0.15 sは実装仮定。
- Meng et al. 2024, Science Advances: https://pmc.ncbi.nlm.nih.gov/articles/PMC11006214/ . AVAのTWK-40依存性と運動状態に関する膜特性。ここでは追加リーク0.1 nS、EK=-70 mVとするが、いずれもCookへ写すための仮定。
- Brockie et al. 2001, Neuron: https://pubmed.ncbi.nlm.nih.gov/11545720/ . AVAにNMR-1依存の遅いNMDA電流があり、欠損で前進→後退の遷移頻度が低下。ここでは既存の興奮性AVＡ入力辺の25%を低域通過成分へ置換し、tau_on=0.15 s、tau_off=2 sとする仮定。
- Li et al. 2021, Nature Communications: https://pmc.ncbi.nlm.nih.gov/articles/PMC8570696/ . RIMの脱分極状態と伝達物質、過分極状態とgap結合が異なる運動状態を維持する。ネイティブCookの化学/gap電流は維持し、別経路としてRIM状態をtau=0.5 sで平滑化し、AVBへ-5 pA/cellのtyramine様代理電流を加える。状態写像・電流規模は仮定。

感覚電流500倍は過去の感度診断条件の再利用であり、生理的スケールではない。M1はZou et al. 2018のキニーネ文脈由来で、今回の忌避物質への適用も仮説。前進開始の公式presetを保持し、追加制御器は使わない。
