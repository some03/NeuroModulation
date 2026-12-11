# Matsumoto SMBD位相修正の統合比較

seed 100、Cook/PPC GPU、120秒、frozen Vth、公式gentle posterior開始入力、同一初期状態、同一塩場で比較する。

| 経験条件 | Matsumoto | condition JSON | 扱い |
|---|---|---|---|
| A: 25 mM、60秒 | OFF | `A_low_salt_history_matsumoto_off.json` | 今回実行 |
| A: 25 mM、60秒 | 旧世界角proxy | `A_low_salt_history_matsumoto_legacy.json` | 同一設定の既存出力を再利用 |
| A: 25 mM、60秒 | 身体相対首角・位相応答 | `A_low_salt_history_matsumoto_relative_neck.json` | 今回実行 |
| B: 100 mM、60秒 | OFF | `B_high_salt_history_matsumoto_off.json` | 今回実行 |
| B: 100 mM、60秒 | 旧世界角proxy | `B_high_salt_history_matsumoto_legacy.json` | 今回実行 |
| B: 100 mM、60秒 | 身体相対首角・位相応答 | `B_high_salt_history_matsumoto_relative_neck.json` | 今回実行 |

他の塩モジュールはON。field normal=(-1,0)、signed boundary=-1.33、width=2、field scale=0.3。正のx=1.33に境界アンカーを置いた表現に相当する。ASH電流は0、低濃度方向操舵・FSMは使用しない。

旧A結果の再利用元は `results/gui_created/new_20261211_133540_7c8e24/condition_01/`。再利用前にseed、120秒、GPU、frozen Vth、入力hash、初期状態hash、field boundaryを照合する。残りの結果は `results/Matsumoto_SMBD_phase_revision_seed100/` にまとめる。
