# O_FLP_ADE_BDU_SDQR

目的: 公式強い前方接触presetの応答確認

刺激対象: FLPL/FLPR/ADEL/ADER/BDUL/BDUR/SDQR.

比較する条件:
- `stimulus`: 公開preset配列を無変更で適用。
- `control`: 同seed・同初期化のno-input。

比較と判定: 公式harsh anterior touch presetを無変更で使用。対照は同じrun dataset内のno_input。

最小達成の観点: 後退方向の運動が確認できるか、同一解析で評価する。

モデル構成: 公式modWorm notebook 1.4のCook/PPC。追加生理モジュールは実行結果に記載されたON/OFFを参照し、刺激入力の由来区分O/Hには混ぜない。

既存結果:
- `results/08-12_official_notebook_cook_gpu_20261204/`
- `results/08-11_official_notebook_cook_20261204/`

再計算はこの整理では行っていない。過去結果は元の保存先で保持し、この実験から参照する。
