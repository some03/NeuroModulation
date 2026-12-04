# 公式modWorm刺激表の確認

## 条件と出典

Kim et al. Fig. 3Eの0–10秒前進、10–15秒遷移、15–25秒後退の対象・電流を確認した。Fig. 5の4接触方向とFig. 6Aの6秒後2秒ALM+AVM、Fig. 6BのRIV 2.7 nA・3秒・6秒間隔も原著本文/図注と照合した。[原著 §3.3/3.6/3.7](https://arxiv.org/pdf/2504.18073) [公式シナリオ説明](https://shlizee.github.io/modWorm/)

seed=8202027、dt=0.01 s、標準許容差 (neural rtol=5e-6/atol=1e-3; body rtol=2.5e-6/atol=1e-3)、Cook/PPC CPU (CVODE_BDF neural + Tsit5 body)。新規9条件と既存no-input/gentle-posterior raw 10 ms系列2本を使用。Julia `/work/a-uchida/.juliaup/bin/julialauncher`, version 1.13.1。前進・後退は各時刻の現在頭尾軸に投影したCOM速度で判定。GIFの中心線は保存した未平滑化segment angleからbody segment lengthを積分して描画し、判断数値はCSVの10ms seriesから計算。

Fig. 6の正確な試行波形・初期状態は公開資料/ローカルpresetから確定しない部分が残る。ALM波形の移動、AVMへの複製、RIV位相8秒、posterior-touch始動、ASK/AWC/AIB左右対称・0–10秒窓は派生仮定であり、公式完全再現とは呼ばない。公式ページがPVCも挙げるが、PVC単独の独立した数値刺激例は確認できなかった。細胞名は現行ledgerからindexへ解決し、数値indexを直書きしていない。

## 完了した刺激表

| 項目 | 公式対象・報告 | 実条件・刺激窓の平均現在体軸速度 | 判定/理由 | 保存先 |
|---|---|---|---|---|
| 前進開始 | PLML/R+AVBL/R, 700/1300 pA, 0–10 s | PLML/R+AVBL/R; 0-10秒; v=-0.1048 BL/s, 後退率=0.936, 体軸角変化=-55.7°; head/mid/tail curvature RMS=0.1924/0.2727/1.522 | **評価したが再現せず** — 期待した前進に対し刺激窓は負方向。Cook/PPCで再現せず。 | `figure3_fwd_bwd` 10 ms rows; target-input SHA256 `733c98a445e37a5d…` |
| 後退開始 | ALML/R 2800 pA + AVAL/R 1000 pA + AVDL/R+AVEL/R 500 pA, 15–25 s | ALML/R+AVAL/R+AVDL/R+AVEL/R; 15-25秒; v=-0.0025 BL/s, 後退率=0.509, 体軸角変化=+71.6°; head/mid/tail curvature RMS=0.3832/0.2808/1.594 | **評価したが再現せず** — 平均はほぼ0で後退率も約半分、明確な刺激窓の後退を再現せず。 | `figure3_fwd_bwd` 10 ms rows; target-input SHA256 `733c98a445e37a5d…` |
| 弱い後方接触 | PLML/R official gentle-posterior preset, 0–6.75 s | PLML/R; 0-6.75秒; v=+0.0404 BL/s, 後退率=0.421, 体軸角変化=-46.7°; head/mid/tail curvature RMS=0.3024/0.2716/1.695 | **部分確認** — 無入力の同seed対照より前進寄りだが刺激中後退sampleもあり部分確認。 | `gentle_posterior_touch` 10 ms rows; target-input SHA256 `dffcfc2401871821…` |
| 弱い前方接触 | ALML/R+AVM official gentle-anterior preset, 0–11.54 s active | ALML/R+AVM; 0-6.75秒; v=+0.0495 BL/s, 後退率=0.274, 体軸角変化=-93.8°; head/mid/tail curvature RMS=0.34/0.1926/1.076 | **評価したが再現せず** — 刺激中も前進寄りで公式の後退方向と不一致。 | `gentle_anterior_touch` 10 ms rows; target-input SHA256 `8cf67da24423fa18…` |
| 強い後方接触 | PVDL/R+PDEL/R official harsh-posterior preset | PVDL/R+PDEL/R; 0-6.75秒; v=-0.0397 BL/s, 後退率=0.803, 体軸角変化=-30.0°; head/mid/tail curvature RMS=0.2217/0.2555/2.208 | **評価したが再現せず** — 刺激中の体軸速度は負方向で公式の前進方向と不一致。 | `harsh_posterior_touch` 10 ms rows; target-input SHA256 `9fa7bf1cfd8696f8…` |
| 強い前方接触 | FLPL/R+ADEL/R+BDUL/R+SDQR official harsh-anterior preset | FLPL/R+ADEL/R+BDUL/R+SDQR; 0-6.75秒; v=-0.0461 BL/s, 後退率=0.822, 体軸角変化=-16.4°; head/mid/tail curvature RMS=0.3075/0.2607/2.257 | **部分確認** — 刺激中に後退優勢。方向は公式報告と一致するが完全条件再現ではない。 | `harsh_anterior_touch` 10 ms rows; target-input SHA256 `5e6679861c7e604e…` |
| 前進中の回避反応 | ALML/R preset-derived waveform + AVM, 6–8 s | ALML/R+AVM; 6-8秒; v=-0.0004 BL/s, 後退率=0.575, 体軸角変化=+71.5°; head/mid/tail curvature RMS=0.4359/0.2508/1.554 | **公式条件を確定できず** — 刺激前5–6 sはv=-0.1067 BL/s, 後退率=0.990, 体軸角変化=-14.4°。刺激前進条件を満たさず、刺激条件は対照より後退が弱まった。公式の誘発反応を確認できない。 | `avoidance_alm_avm` 10 ms rows; target-input SHA256 `e526b8623ffefb5e…` |
| 前進中の旋回 | RIVL/R 2700 pA, 3 s at 8/14/20 s, derived phase | RIVL/R; 20-23秒; v=+0.1057 BL/s, 後退率=0.143, 体軸角変化=+68.4°; head/mid/tail curvature RMS=0.33/0.2868/2.037 | **公式条件を確定できず** — 8 s pulse前7–8 sはv=+0.1194 BL/s, 後退率=0.230, 体軸角変化=-83.7°。20–23 sはv=+0.1057 BL/s, 後退率=0.143, 体軸角変化=+68.4°; head/mid/tail curvature RMS=0.33/0.2868/2.037。RIV条件は派生位相で、公式写像は未確定。 | `riv_turn_derived` 10 ms rows; target-input SHA256 `d4cec35e3ef87bfc…` |
| 別の旋回刺激 | forward PLM/AVB + bilateral ASK/AWC/AIB; derived timing/side | ASKL/R+AWCL/R+AIBL/R; 0-10秒; v=+0.2010 BL/s, 後退率=0.081, 体軸角変化=+88.3°; head/mid/tail curvature RMS=0.3162/0.2603/0.9885 | **公式条件を確定できず** — 対照はv=-0.1048 BL/s, 後退率=0.936, 体軸角変化=-55.7°、派生群刺激はv=+0.2010 BL/s, 後退率=0.081, 体軸角変化=+88.3°; head/mid/tail curvature RMS=0.3162/0.2603/0.9885。前進開始中の比較ではなく群の正確な時刻・左右も未確定。 | `turn_group_derived` 10 ms rows; target-input SHA256 `c53ccd09a4466848…` |

## 刺激前・中・後の対照比較

| 比較窓 | 対照速度 | 刺激速度 | 身体軸角差(対照/刺激) | 判定 |
|---|---:|---:|---:|---|
| ALM/AVM 5–6 s 前進条件確認 | -0.10673 BL/s | -0.10673 BL/s | -14.42° / -14.42° | 曲率RMS・入力はdata.csv |
| ALM/AVM 6–8 s | -0.03426 BL/s | -0.00035 BL/s | -83.40° / +71.55° | 曲率RMS・入力はdata.csv |
| ALM/AVM 8–12 s | -0.00163 BL/s | +0.06889 BL/s | +16.26° / -120.30° | 曲率RMS・入力はdata.csv |
| ASK/AWC/AIB 0–10 s | -0.10479 BL/s | +0.20101 BL/s | -55.72° / +88.28° | 曲率RMS・入力はdata.csv |
| RIV pre 7–8 s | +0.12462 BL/s | +0.11943 BL/s | -89.84° / -83.68° | 曲率RMS・入力はdata.csv |
| RIV pulse 1: 8–11 s | +0.08759 BL/s | -0.09403 BL/s | +70.31° / +49.23° | 曲率RMS・入力はdata.csv |
| RIV pulse 1 post: 11–14 s | +0.07609 BL/s | -0.05826 BL/s | -102.15° / -96.50° | 曲率RMS・入力はdata.csv |
| RIV pulse 2: 14–17 s | +0.02289 BL/s | -0.02022 BL/s | +138.20° / +101.48° | 曲率RMS・入力はdata.csv |
| RIV pulse 3: 20–23 s | +0.02816 BL/s | +0.10567 BL/s | +107.44° / +68.44° | 曲率RMS・入力はdata.csv |

## 10 ms時系列・入力設定

`data.csv`は全11条件の全保存10 ms行（19,306 rows）を保持し、時刻、現在体軸速度、頭部角、頭部とCOM位置、23点曲率、24体節角、背腹筋活動、代表神経のV/Vth/V−Vth/gate、対象細胞ごとの実効入力pAを含む。window_summaryレコードはこの時系列から算出し、平均・前後step比・曲率RMS・体軸角変化を保存。input columnsは試行内の実効配列で、刺激対象・波形・時刻は表と以下の設定値で特定できる。

- Fig. 3: PLML/R 700 pA + AVBL/R 1300 pA [0,10); zero drive [10,15); ALML/R 2800, AVAL/R 1000, AVDL/R+AVEL/R 500 pA [15,25)。
- Fig. 5: official preset arraysを使用。posterior gentle 0–6.75 s material nonzero、anterior gentle/harshは元preset配列の終端を保持。no-input対照もseed 8202027。
- Fig. 6A derived: Fig. 3 PLM/AVB前進入力[0,6); gentle-anterior ALML波形の最初の2 sを6–8 sへ時間移動し、ALMR/AVMへ複製。元preset側の波形を保つ。
- Fig. 6B derived: gentle-posterior touch start input。RIVL/Rそれぞれ2700 pA [8,11), [14,17), [20,23)。初回pulse前7–8秒は平均現在軸速度+0.11943 BL/s。2回目直前は後退、3回目直前は平均+0.02251 BL/s。
- ASK/AWC/AIB derived: forward-start profileとbilateral groupを同時に[0,10); ASK 300, AWC 600, AIB 500 pA/cell。符号・laterality・期間の一部は原著表現からの仮定。

全試行は同一seed・初期化経路。新規試行のfull NPZ/runner manifestは一時領域の後処理で破棄されたため、結果の再判定データはdata.csvの全10ms運動・入力列として保持した。新規試行は初期状態hashを保存できなかった点を制約に記録し、入力hashは対象入力列のCSV再計算値。

## まとめ

前進開始・後退開始のFig. 3直接刺激は採用Cook/PPCで期待方向に達しなかった。前進中回避はALM/AVM刺激前から後退中で、必要な開始状態を作れなかった。RIV派生条件では第1・第2pulse中に対照が前進を保つ一方で後退し、第3pulse中は刺激/対照とも前進したが、体軸角変化は刺激+68°、対照+107°で刺激特異的な旋回差を示さなかった。したがってRIV誘発後退の観測と、公式90°旋回の再現は分け、後者は未確認とする。Touchでは後方gentleと前方harshが方向部分一致、前方gentle/後方harshは不一致。この一seed結果を公式全体の再現とは扱わない。

成果物は report.md / data.csv / result.gif の3ファイル。GIFパネルのタイトルに項目名と対象刺激を入れ、全比較で同一スケール・2 fpsを使用。
