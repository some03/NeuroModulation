# 感覚入力から後退回路への候補機構比較

## 目的

W-N02/N03感覚フロントエンドと既存ASH→AIB M1を固定し、AVR-14、AVAのTWK-40様リーク、AVAのNMR-1様遅い電流、RIM状態依存出力の候補を個別および組合せで接続し、後退の有無を比較する。

## 入力・比較

入力全体は感覚電流500倍という診断的な仮定を含むため`H_`条件。公式gentle posterior presetを前進開始入力として使用し、seed 8202027、22秒、GPU neural solver、身体/PPC設定は共通とする。M1は全条件ON。追加候補機構のみOFF/個別ON/全ONで切替える。閾値方針は感覚電流を含める。

## 評価

8–22秒の現在体軸速度を使い、正を前進、負を後退として比較する。速度はその時刻の頭部体軸とCOM差分から算出する。回避成立や生理学的妥当性は主張しない。

結果は`results/reversal_module_candidates_20261204/`を参照。各runは10 ms時系列へ集約し、保存成果物をreport/data/GIFの3ファイルに限定する。

## 比較ランナー

A〜Fの比較ランナーは `run_comparison.py`。条件は `conditions/` のJSONに置き、実験入口が基本の `fundamental/worm/run.sh` を呼び出す。


## 200倍・seed 8202028の既存実行

感覚入力の由来をHとし、同一実験内でA〜Fの追加機構のON/OFFを分ける。共通の前進開始入力は公式gentle posterior preset。閉ループのため実際のASH電流は各条件の身体位置に依存する。GPUのVthはfrozen。以下は元のmanifestを含む条件記録であり、再実行は行っていない。

- [A_control](conditions/gain5_scale200_seed8202028_A_control.json)
- [B_avr14](conditions/gain5_scale200_seed8202028_B_avr14.json)
- [C_twk40](conditions/gain5_scale200_seed8202028_C_twk40.json)
- [D_nmr1](conditions/gain5_scale200_seed8202028_D_nmr1.json)
- [E_rim_state](conditions/gain5_scale200_seed8202028_E_rim_state.json)
- [F_all](conditions/gain5_scale200_seed8202028_F_all.json)

既存結果: `results/reversal_candidates_gain5_scale200_seed8202028/`。各条件はA_controlと比較する。設定の由来・機構の出典は [sources.md](sources.md) と各ファイル内の元manifestを参照。


## 500倍・seed 8202027の既存実行

入力・モデル条件およびA〜Fの追加機構の組合せは各条件の元manifestを参照。閉ループのため実際のASH電流は各条件の身体位置に依存する。GPUのVthはfrozen。

- [A_control](conditions/gain5_scale500_seed8202027_A_control.json)
- [B_avr14](conditions/gain5_scale500_seed8202027_B_avr14.json)
- [C_twk40](conditions/gain5_scale500_seed8202027_C_twk40.json)
- [D_nmr1](conditions/gain5_scale500_seed8202027_D_nmr1.json)
- [E_rim_state](conditions/gain5_scale500_seed8202027_E_rim_state.json)
- [F_all](conditions/gain5_scale500_seed8202027_F_all.json)

既存結果: `results/reversal_candidates_gain5_scale500_frozen_20261207/`。対照はA_control。


## 100倍・seed 8202028の既存実行

入力・モデル条件およびA〜Fの追加機構の組合せは各条件の元manifestを参照。閉ループのため実際のASH電流は各条件の身体位置に依存する。GPUのVthはfrozen。

- [A_control](conditions/gain5_scale100_seed8202028_A_control.json)
- [B_avr14](conditions/gain5_scale100_seed8202028_B_avr14.json)
- [C_twk40](conditions/gain5_scale100_seed8202028_C_twk40.json)
- [D_nmr1](conditions/gain5_scale100_seed8202028_D_nmr1.json)
- [E_rim_state](conditions/gain5_scale100_seed8202028_E_rim_state.json)
- [F_all](conditions/gain5_scale100_seed8202028_F_all.json)

既存結果: `results/reversal_candidates_gain5_scale100_seed8202028/`。対照はA_control。
