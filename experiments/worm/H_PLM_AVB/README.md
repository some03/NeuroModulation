# H_PLM_AVB

目的: PLM/AVB前進開始入力とFig. 3E複合系列

刺激対象: PLML/PLMR/AVBL/AVBR.

比較する条件:
- 保存済みの対照と刺激条件を条件ファイルから参照。細かな条件はファイルごとに記載。

比較と判定: 公表振幅・時間窓を用いるが、実装した矩形境界と遷移の扱いを含む条件は仮定として管理する。

最小達成の観点: 前進区間の現在体軸速度が正方向か確認する。

モデル構成: 公式modWorm notebook 1.4のCook/PPC。追加生理モジュールは実行結果に記載されたON/OFFを参照し、刺激入力の由来区分O/Hには混ぜない。

既存結果:
- `results/08-11_official_notebook_cook_20261204/`
- `results/08-12_official_notebook_cook_gpu_20261204/`
- `results/official_stimulus_table_20261204/`

再計算はこの整理では行っていない。過去結果は元の保存先で保持し、この実験から参照する。
