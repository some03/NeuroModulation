# 実験条件と保存済み結果の対応

この表は既存出力を再配置せず参照する。O/H分類は保存された実入力配列と出典に基づく。成否は別項目で、条件分類を変えない。

| Experiment | 条件・比較 | 保存結果 | 入力分類・注意 |
|---|---|---|---|
| O_PLM | gentle posterior preset / no-input | `results/08-11_official_notebook_cook_20261204/`; `results/08-12_official_notebook_cook_gpu_20261204/` | O、preset配列無変更。GPUとCPU出力は異なるsolver backendとして別記録。
| O_ALM_AVM | gentle anterior preset / no-input | `results/08-11_official_notebook_cook_20261204/`; `results/08-12_official_notebook_cook_gpu_20261204/` | O、preset配列無変更。
| O_PVD_PDE | harsh posterior preset / no-input | `results/08-11_official_notebook_cook_20261204/`; `results/08-12_official_notebook_cook_gpu_20261204/` | O、preset配列無変更。
| O_FLP_ADE_BDU_SDQR | harsh anterior preset / no-input | `results/08-11_official_notebook_cook_20261204/`; `results/08-12_official_notebook_cook_gpu_20261204/` | O、preset配列無変更。
| H_PLM_AVB + H_ALM_AVA_AVD_AVE | Fig. 3E forward/transition/backward series | `results/08-11_official_notebook_cook_20261204/`; `results/08-12_official_notebook_cook_gpu_20261204/`; `results/official_stimulus_table_20261204/` | Hとして記録。振幅・区間は文献にあるが、実装した段差境界/切替は仮定を含む。
| H_ALM_AVM | anterior preset, shifted preset, rectangular 6–8 s, matched controls | `results/W-B07/`; `results/W-B08/`; `results/W-B07B08/input_nonoverlap_20261203/`; `results/08-13_user_assumed_direct_stimuli_20261204/` | 仮定条件の履歴を区別。旧CPU runと新GPU runはsolver・条件ごとに条件JSONへ記録。
| H_RIV | 4–7 s pulse、8–11/14–17/20–23 pulse train、unilateral follow-up | `results/W-B09/`; `results/08-13_user_assumed_direct_stimuli_20261204/` | bilateral/laterality、開始位相、開始入力が仮定。RIV後退応答と旋回を分離して報告。
| H_ASK_AWC_AIB | group-only derived profile and forward-start combined condition | `results/08-13_user_assumed_direct_stimuli_20261204/`; `results/official_stimulus_table_20261204/` | amplitudes and bilateral targets documented; timing window/composition assumed.

## 主要な3ファイル出力

最新の直接刺激比較は`results/08-13_user_assumed_direct_stimuli_20261204/`の`report.md`、`data.csv`、`result.gif`。GIFは10 fps・1000×1500 pxで、フレーム右上に時刻と刺激入力状態を表示する。旧結果を削除・移動・上書きしていない。


## 削除した出力

ユーザー指定により`results/08-6*`〜`results/08-9*`の8ディレクトリを削除した。上の条件JSONは当該参照を`removed_results_by_user_request`へ記録し、残存する証拠と入力レシピを区別する。
