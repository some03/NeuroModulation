# 公式modWorm notebook経路 + Cook/PPC 刺激確認

## 実行経路と公式との差分

ローカル公式参照は[公式repository](https://github.com/shlizee/modWorm)の`fundamental/output/locomotion08_1/reference/modWorm/ipynb_tutorials/1. Getting started/1.4 Custom start (Full model).ipynb`（原著 [arXiv:2504.18073](https://arxiv.org/abs/2504.18073)）（reference commit `10912b4e09c72ba3430573f0b93a48c6e86b5614`）。notebook 1.4のcell 4/6/8/10/11/13/15に従い、Varshney base接続でPPCクラスを初期化し、Cook行列を設定、linear Vth・viscosity 0.001を適用して、公式`p_sim.run_network_julia(celegans_nv, celegans_mb, input_mat)`を使用。Julia `/work/a-uchida/.juliaup/bin/julialauncher` (julia version 1.13.1) CPU、seed=8202027、dt=0.01s、標準許容差neural rtol/atol=5e-06/0.001, body=2.5e-06/0.001。追加生理機構・場・外力はOFF。

Cook採用差分は公式notebook 1.4 cell 8/10と同じ更新接続行列。互換性対応は (1) source workbookに実在するCook gap sheet名への一意な名称mapping、(2) 現行Juliaで公式DP5 solverを解決する`using OrdinaryDiffEqLowOrderRK`、(3) notebookのセルをheadlessバッチ実行へ移したこと。神経・筋・身体・PPCの式、入力preset、閾値・conductance・初期化式は期待結果に合わせて変更していない。個別条件の初期状態SHA256はCSVのmanifest行およびinitial_state行に保存し、全6条件で一致。

接続済み条件はFig. 3Eの明記振幅・位相と公式4 touch preset。Fig. 6 timed avoidanceは波形写像が公式sourceで確定せず未実行。RIVは強度・幅・周期のみ確認でき、公式位相と開始入力を確定できないため未実行。ASK/AWC/AIBも公式notebookの左右・波形配置を確定できず未実行。これらの派生条件を公式完全再現とは呼ばない。

## 前進・後退開始（Fig. 3E）

| 条件/窓 | 公式notebook Cook/PPC平均速度 | 前進率 | 旧runner同一定義 | 判定 |
|---|---:|---:|---:|---|
| 前進[0,10) | -0.10479 BL/s | 0.064 | 比較系列なし | 期待方向を再現せず |
| 移行[10,15) | +0.15649 BL/s | 0.902 | 比較系列なし | 移行区間として評価 |
| 後退[15,25) | -0.00251 BL/s | 0.491 | 比較系列なし | ほぼ静止・確認できず |

同一seed・初期状態・入力配列で、Fig. 3の三位相を一つのrunとして実行。前進位相は後退方向の平均、後退位相はほぼ静止で、開始運動例を期待通り再現していない。入力はPLML/R 700 pA + AVBL/R 1300 pA [0,10)、zero [10,15)、ALML/R 2800 pA + AVAL/R 1000 pA + AVDL/R/AVEL/R 500 pA [15,25)。入力列はCSVへ実配列で保存。

## 公式touch preset

| preset | 平均速度 | 前進率 | 旧runner同一定義 | 方向判定 |
|---|---:|---:|---:|---|
| 公式gentle posterior preset / PLML/R | +0.05857 BL/s | 0.647 | +0.06230 BL/s | 方向部分確認 |
| 公式gentle anterior preset / ALML/R+AVM | +0.06439 BL/s | 0.797 | +0.06439 BL/s | 期待方向を再現せず |
| 公式harsh posterior preset / PVD/PDE | -0.03006 BL/s | 0.287 | -0.03006 BL/s | 期待方向を再現せず |
| 公式harsh anterior preset / FLP/ADE/BDU/SDQR | -0.06136 BL/s | 0.096 | -0.06136 BL/s | 方向部分確認 |

## 保存データ・制約

`data.csv`は実験入力、10 ms判定時系列、未平滑化の全body point座標（24点×x/y）、体節角・曲率、COM/頭部位置、前後軸・速度、筋入力/活動/力、代表刺激/command neuronのV/Vth/V−Vth/gateを収録。全279細胞入力のうち刺激対象列を保存し、他の細胞は0であることをmanifestに明記。各conditionの全279細胞初期電位・gateとbody初期stateをlong-formで保存。Cook接続行列・筋mapはhashで記録。

各実行は1 seedの観測。公式notebookが元来扱うpreset/実行経路の確認であり、Fig. 6の未確定刺激条件は実行していない。08-10の旧touch runner結果は同じ速度定義で再集計した旧比較として併記し、Fig. 3の同条件系列は存在しないため数値比較していない。

成果物: `report.md`, `data.csv`, `result.gif` の3ファイル。GIFは未平滑化raw body座標を共通座標範囲で10 fps表示する。各パネルのタイトルは日本語で項目名と刺激対象を示し、IPAゴシックを使用。
