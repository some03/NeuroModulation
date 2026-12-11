# H_ASH: ASHへの環境感覚入力

## 目的

W-N02/N03感覚フロントエンドと既存ASH→AIB M1を固定し、AVR-14、AVAのTWK-40様リーク、AVAのNMR-1様遅い電流、RIM状態依存出力の候補を個別および組合せで接続し、後退の有無を比較する。

## 入力・比較

直接の環境感覚入力対象はASHL/ASHR。下流のAIB・AVA・RIM候補は入力対象ではなく、比較する作用先・追加moduleとして条件JSONに記録する。入力倍率や場の式に仮定を含むため`H_`条件。公式gentle posterior presetを前進開始入力として使用し、seed 8202027、22秒、GPU neural solver、身体/PPC設定は共通とする。M1は全条件ON。追加候補機構のみOFF/個別ON/全ONで切替える。閾値方針は感覚電流を含める。

## 評価

8–22秒の現在体軸速度を使い、正を前進、負を後退として比較する。速度はその時刻の頭部体軸とCOM差分から算出する。回避成立や生理学的妥当性は主張しない。

結果は`results/後退候補機構比較_旧GPU条件/`を参照。各runは10 ms時系列へ集約し、保存成果物をreport/data/GIFの3ファイルに限定する。

## 比較ランナー

A〜Fの比較ランナーは `run_comparison.py`。条件は `conditions/` のJSONに置き、実験入口が基本の `fundamental/worm/run.sh` を呼び出す。


## 200倍・seed 8202028の既存実行

A〜Fは入力由来と刺激対象に沿った個別ディレクトリに分離しました。条件と元manifestは各ディレクトリの `conditions/condition.json` を参照してください。

- [A_control](../H_ASH/experiments/A_control/)
- [B_avr14](../H_ASH/experiments/B_avr14/)
- [C_twk40](../H_ASH/experiments/C_twk40/)
- [D_nmr1](../H_ASH/experiments/D_nmr1/)
- [E_rim_state](../H_ASH/experiments/E_rim_state/)
- [F_all](../H_ASH/experiments/F_all/)

既存結果: `results/感覚入力後退機構比較_200倍/`。倍率・seedなどの実効設定は各条件ファイル内に記録しています。
