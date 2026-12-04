# O_PLM

目的: 公式PLM後方接触presetによる前進方向の運動確認

刺激対象: PLML/PLMR.

比較する条件:
- `stimulus`: 公開preset配列を無変更で適用。
- `control`: 同seed・同初期化のno-input。

比較と判定: 公式gentle posterior touch presetを無変更で使用。対照は同じrun dataset内のno_input。

最小達成の観点: 前方への運動方向が一度確認できること。速度は現在の頭部前方体軸へ投影する。

モデル構成: 公式modWorm notebook 1.4のCook/PPC。追加生理モジュールは実行結果に記載されたON/OFFを参照し、刺激入力の由来区分O/Hには混ぜない。

既存結果:
- `results/08-12_official_notebook_cook_gpu_20261204/`
- `results/08-11_official_notebook_cook_20261204/`

再計算はこの整理では行っていない。過去結果は元の保存先で保持し、この実験から参照する。
