# H_ALM_AVA_AVD_AVE

目的: Fig. 3Eの後退開始側入力を含む複合系列

刺激対象: ALML/ALMR/AVAL/AVAR/AVDL/AVDR/AVEL/AVER.

比較する条件:
- 保存済みの対照と刺激条件を条件ファイルから参照。細かな条件はファイルごとに記載。

比較と判定: 公表振幅・後退位相を用いる。滑らかな切替の数値形状は確定していないため実行波形は派生条件。

最小達成の観点: 後退区間の現在体軸速度が負方向か確認する。

モデル構成: 公式modWorm notebook 1.4のCook/PPC。追加生理モジュールは実行結果に記載されたON/OFFを参照し、刺激入力の由来区分O/Hには混ぜない。

既存結果:
- `results/08-11_official_notebook_cook_20261204/`
- `results/08-12_official_notebook_cook_gpu_20261204/`
- `results/official_stimulus_table_20261204/`

再計算はこの整理では行っていない。過去結果は元の保存先で保持し、この実験から参照する。
