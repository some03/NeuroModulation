# 実験条件レシピ（Worm）

## 分類

- `O_`: 実際に投入した刺激配列を公式コード・notebook・同梱presetから確定でき、その配列を変更せず使う入力。
- `H_`: 強度、時刻、波形、左右、開始入力との組合せなど、入力の一部に仮定を含む条件。
- O/Hは入力の由来だけを示す。Cookでの運動の成否・生理学的妥当性や、追加moduleのON/OFFとは独立。

## 共通基盤

`worm_modworm_1_0_42_ppc_v1`: 公式modWorm notebook 1.4の初期化・PPC経路にCook接続を使用。snapshot `10912b4e09c72ba3430573f0b93a48c6e86b5614`。GPU条件は神経CUDA Tsit5、身体CPU Tsit5、PPC結合CPU。条件固有のseed・許容差・実行時間・構成は各`conditions/*.json`と実行manifestに記録。

## 実験一覧

| Directory | 入力由来 | 刺激対象 | 主要結果 |
|---|---|---|---|
| [`O_PLM`](O_PLM/README.md) | 公式配列 | PLML/PLMR | `results/08-11_official_notebook_cook_20261204/` |
| [`O_ALM_AVM`](O_ALM_AVM/README.md) | 公式配列 | ALML/ALMR/AVM | `results/08-11_official_notebook_cook_20261204/` |
| [`O_PVD_PDE`](O_PVD_PDE/README.md) | 公式配列 | PVDL/PVDR/PDEL/PDER | `results/08-11_official_notebook_cook_20261204/` |
| [`O_FLP_ADE_BDU_SDQR`](O_FLP_ADE_BDU_SDQR/README.md) | 公式配列 | FLPL/FLPR/ADEL/ADER/BDUL/BDUR/SDQR | `results/08-11_official_notebook_cook_20261204/` |
| [`H_PLM_AVB`](H_PLM_AVB/README.md) | 仮定を含む | PLML/PLMR/AVBL/AVBR | `results/official_stimulus_table_20261204/` |
| [`H_ALM_AVA_AVD_AVE`](H_ALM_AVA_AVD_AVE/README.md) | 仮定を含む | ALML/ALMR/AVAL/AVAR/AVDL/AVDR/AVEL/AVER | `results/official_stimulus_table_20261204/` |
| [`H_ALM_AVM`](H_ALM_AVM/README.md) | 仮定を含む | ALML/ALMR/AVM | `results/08-13_user_assumed_direct_stimuli_20261204/` |
| [`H_RIV`](H_RIV/README.md) | 仮定を含む | RIVL/RIVR | `results/08-13_user_assumed_direct_stimuli_20261204/` |
| [`H_ASK_AWC_AIB`](H_ASK_AWC_AIB/README.md) | 仮定を含む | ASKL/R/AWCL/R/AIBL/R | `results/official_stimulus_table_20261204/` |

## 条件と共通処理の責務

`experiments/worm/`には目的・由来・具体的な刺激条件と比較条件を保存し、`module/worm/`には生理機構と条件非依存の入力構築処理を置く。`ModWorm_Official_Neural_Stimuli`は条件JSONのprofile IDを読み、細胞名をcell ledgerのindexへ解決し、pA単位の入力配列を構築する共通loaderである。実験固有の振幅・時刻・波形は条件JSON側で管理する。

既存runnerは条件JSONの`runner.profile_id`とscenario/condition IDを介して再利用できる。たとえば`H_RIV/conditions/riv_user_assumed_gentle_posterior_8s_pulses.json`は`--scenario derived_turning`の`riv_user_assumed_gentle_posterior_start` recipeを参照する。保存済み出力は動かさず、下記対応表から参照する。

追加moduleを実験でONにする場合、O/H分類は入力由来のままとし、module ID・version・ON/OFF・接続先・置換/加算方法を同じcondition JSONに記録する。出典・モデル仮定の詳細はmodule側に置く。

## 保存済みrunとの対応

詳細は[既存結果対応表](result-correspondence.md)。この整理によるシミュレーション再実行はない。各結果は元の`results/`に残す。

## 生理機構moduleとの対応

この直接刺激実験群では追加の生理機構moduleはOFF（`add_on_modules: {}`）とし、刺激入力の比較に分離している。使用可能な生理機構と根拠は[`module/worm/README.md`](../../module/worm/README.md)および各moduleの登録情報を参照する。条件にmoduleを接続する場合、入力のO/H分類は維持し、condition JSONにmodule ID・version・ON/OFF・接続先・作用式・仮定・対照を追加する。共通の刺激配列構築だけは[`ModWorm_Official_Neural_Stimuli`](../../module/worm/ModWorm_Official_Neural_Stimuli/README.md)が担う。
