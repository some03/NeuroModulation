# Stimulation catalog

刺激と強度・倍率の条件定義を、実験結果や生理モジュールから分けて管理する。

- `worm.json`: 条件ディレクトリへのindex。
- `worm/<stimulus_id>/condition.json`: 刺激対象・強度・波形・倍率・単位・由来を記録。
- contact preset、直接神経電流、環境→感覚入力、NaCl経験条件は個別ディレクトリに置く。
- モジュールON/OFFは刺激条件と別にcondition実験で管理する。
