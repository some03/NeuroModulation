# 結果ごとの刺激条件とmodule

詳細は各結果内の `condition_modules.json` と元のreport・run_manifestを参照。名称は保存された実行時の名前を使用する。`condition/worm/` は現在のディレクトリ名。

| 結果 | seed | 刺激の条件 | module・注記 |
|---|---:|---|---|
| [08-12_official_notebook_cook_gpu_20261204](../../results/公式刺激の運動確認/condition_modules.json) | 8202027 | 無入力、Fig.3前進0–10秒／後退15–25秒、gentle後方・前方、harsh後方・前方の各公式preset | Cook/PPC、GPU solver。追加生理機構OFF。Fig.3切替は仮定 |
| [08-13_user_assumed_direct_stimuli_20261204](../../results/仮定刺激の運動確認/condition_modules.json) | 8202027 | PLM preset＋ALM/AVM 6–8秒、PLM preset＋RIV 8–11/14–17/20–23秒、PLM/AVB＋ASK/AWC/AIB 0–10秒。各対照あり | GPU、直接刺激条件はユーザー指定を含む派生条件 |
| [reversal_module_candidates_20261204](../../results/後退候補機構比較_旧GPU条件/condition_modules.json) | 8202027 | gentle posterior開始＋場→ASH。5 pA×500、幅2、22秒 | M1共通、A〜Fで4機構OFF／単独／全ON。Vth=legacy GPU Vth: internal correction as external input |
| [reversal_candidates_gain5_scale500_frozen_20261207](../../results/感覚入力後退機構比較_500倍/condition_modules.json) | 8202027 | gentle posterior開始＋場→ASH。5 pA×500、幅2、22秒 | M1共通、A〜Fで4機構OFF／単独／全ON。Vth=frozen |
| [reversal_candidates_gain5_scale200_seed8202028](../../results/感覚入力後退機構比較_200倍/condition_modules.json) | 8202028 | gentle posterior開始＋場→ASH。5 pA×200、幅2、22秒 | M1共通、A〜Fで4機構OFF／単独／全ON。Vth=frozen |
| [reversal_candidates_gain5_scale100_seed8202028](../../results/感覚入力後退機構比較_100倍/condition_modules.json) | 8202028 | gentle posterior開始＋場→ASH。5 pA×100、幅2、22秒 | M1共通、A〜Fで4機構OFF／単独／全ON。Vth=frozen |
| [sensory_c_3x_20261205](../../results/感覚入力3倍の後退候補比較/condition_modules.json) | 8202027 | gentle posterior開始＋場→ASH。5 pA×3、幅2、22秒 | M1共通、CPUの4機構OFF/ONとGPUのOFF。CPU ONは膜入力接続に制約 |
| [module_refactor_smoke_4](../../results/モジュール分離の短時間確認/condition_modules.json) | 8202028 | gentle posterior開始0.1秒。感覚OFFまたは場→ASH 5 pA×1 | GPU：追加OFF／感覚／感覚＋M1／感覚＋M1＋4機構 |

## A〜Fの対応

| 条件名 | 追加module |
|---|---|
| A_control | なし |
| B_avr14 | AVR-14 |
| C_twk40 | TWK-40様 |
| D_nmr1 | NMR-1様 |
| E_rim_state | RIM状態依存 |
| F_all | 上記4機構すべて |

共通感覚入力では濃度 `q` と適応 `b` から `I_ASH = gain × max(q − 0.5b, 0) × multiplier` を左右ASHへ加える。閉ループなので、同じ生成規則でも条件別の実効波形は一致しない。
