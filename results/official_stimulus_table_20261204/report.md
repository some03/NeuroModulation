# 公式modWorm刺激表の確認

## 条件と出典

Kim et al. Fig. 3Eの0–10秒前進、10–15秒遷移、15–25秒後退の対象・電流を確認した。Fig. 5の4接触方向とFig. 6Aの6秒後2秒ALM+AVM、Fig. 6BのRIV 2.7 nA・3秒・6秒間隔も原著本文/図注と照合した。[原著 §3.3/3.6/3.7](https://arxiv.org/pdf/2504.18073) [公式シナリオ説明](https://shlizee.github.io/modWorm/)

seed=8202027、dt=0.01 s、標準許容差 (neural rtol=5e-6/atol=1e-3; body rtol=2.5e-6/atol=1e-3)、Cook/PPC CPU (CVODE_BDF neural + Tsit5 body)。新規9条件と既存no-input/gentle-posterior raw 10 ms系列2本を使用。Julia `/work/a-uchida/.juliaup/bin/julialauncher`, version 1.13.1。判定は全条件共通でCOM差分をphi0+180°（頭部前方軸）へ投影した速度で再計算。phi0（頭から尾への向き）と頭部前方軸を別々に保存する。GIFの中心線は保存segment angleとbody segment lengthから描画。

RIV刺激前の0–8秒では、PLML/R入力と24体節角は完全一致した。旧保存軸の最大34.846°差はphi0由来の共通軸へ再計算すると解消するが、保存COMの隣接10 ms変位は最大0.02384 native unit（平均差0.00763）異なる。再計算速度も最大差0.1101、絶対差平均0.02378 BL/s（対照平均+0.04832、RIV条件+0.04483 BL/s）残る。角度と入力の一致に対し位置/並進の系列が異なるため、RIV前運動の対照は同一でなく、刺激効果の確定は保留。保存済み座標からはこの位置系列差の由来を分離できず、同一ランナーでの対照/RIV対を追加すれば初めて再現性を判定できる。

Fig. 6の正確な試行波形・初期状態は公開資料/ローカルpresetから確定しない部分が残る。ALM波形の移動、AVMへの複製、RIV位相8秒、posterior-touch始動、ASK/AWC/AIB左右対称・0–10秒窓は派生仮定であり、公式完全再現とは呼ばない。公式ページがPVCも挙げるが、PVC単独の独立した数値刺激例は確認できなかった。細胞名は現行ledgerからindexへ解決し、数値indexを直書きしていない。

## 完了した刺激表

| 項目 | 公式対象・報告 | 実条件・刺激窓の平均現在体軸速度 | 判定/理由 | 保存先 |
|---|---|---|---|---|
| 前進開始 | PLML/R+AVBL/R, 700/1300 pA, 0–10 s | PLML/R+AVBL/R; 0-10秒; v=-0.1048 BL/s, 後退率=0.936, 頭部前方軸角変化=-55.7°; head/mid/tail curvature RMS=0.1924/0.2727/1.522 | **評価したが再現せず** — 期待した前進に対し刺激窓は負方向。Cook/PPCで再現せず。 | `figure3_fwd_bwd` 10 ms rows; target-input SHA256 `733c98a445e37a5d…` |
| 後退開始 | ALML/R 2800 pA + AVAL/R 1000 pA + AVDL/R+AVEL/R 500 pA, 15–25 s | ALML/R+AVAL/R+AVDL/R+AVEL/R; 15-25秒; v=-0.0025 BL/s, 後退率=0.509, 頭部前方軸角変化=+71.6°; head/mid/tail curvature RMS=0.3832/0.2808/1.594 | **評価したが再現せず** — 平均はほぼ0で後退率も約半分、明確な刺激窓の後退を再現せず。 | `figure3_fwd_bwd` 10 ms rows; target-input SHA256 `733c98a445e37a5d…` |
| 弱い後方接触 | PLML/R official gentle-posterior preset | PLML/R; 0-6.76秒; v=+0.0389 BL/s, 後退率=0.428, 頭部前方軸角変化=-33.1°; head/mid/tail curvature RMS=0.3027/0.2715/1.695 | **部分確認** — 無入力の同seed対照より前進寄りだが刺激中後退sampleもあり部分確認。 | `gentle_posterior_touch` 10 ms rows; target-input SHA256 `dffcfc2401871821…` |
| 弱い前方接触 | ALML/R+AVM official gentle-anterior preset | ALML/R+AVM; 0-11.54秒; v=+0.0698 BL/s, 後退率=0.188, 頭部前方軸角変化=-139.4°; head/mid/tail curvature RMS=0.3399/0.1958/1.197 | **評価したが再現せず** — 刺激中も前進寄りで公式の後退方向と不一致。 | `gentle_anterior_touch` 10 ms rows; target-input SHA256 `8cf67da24423fa18…` |
| 強い後方接触 | PVDL/R+PDEL/R official harsh-posterior preset | PVDL/R+PDEL/R; 0-6.77秒; v=-0.0396 BL/s, 後退率=0.804, 頭部前方軸角変化=-74.4°; head/mid/tail curvature RMS=0.2222/0.2553/2.206 | **評価したが再現せず** — 刺激中の体軸速度は負方向で公式の前進方向と不一致。 | `harsh_posterior_touch` 10 ms rows; target-input SHA256 `9fa7bf1cfd8696f8…` |
| 強い前方接触 | FLPL/R+ADEL/R+BDUL/R+SDQR official harsh-anterior preset | FLPL/R+ADEL/R+BDUL/R+SDQR; 0-13.24秒; v=-0.0604 BL/s, 後退率=0.898, 頭部前方軸角変化=+23.5°; head/mid/tail curvature RMS=0.3157/0.2624/2.289 | **部分確認** — 刺激中に後退優勢。方向は公式報告と一致するが完全条件再現ではない。 | `harsh_anterior_touch` 10 ms rows; target-input SHA256 `5e6679861c7e604e…` |
| 前進中の回避反応 | ALML/R preset-derived waveform + AVM, 6–8 s | ALML/R+AVM; 6-8秒; v=-0.0004 BL/s, 後退率=0.575, 頭部前方軸角変化=+71.5°; head/mid/tail curvature RMS=0.4359/0.2508/1.554 | **公式条件を確定できず** — 刺激前5–6 sはv=-0.1067 BL/s, 後退率=0.990, 頭部前方軸角変化=-14.4°。刺激前進条件を満たさず、刺激条件は対照より後退が弱まった。公式の誘発反応を確認できない。 | `avoidance_alm_avm` 10 ms rows; target-input SHA256 `e526b8623ffefb5e…` |
| 前進中の旋回 | RIVL/R 2700 pA, 3 s at 8/14/20 s, derived phase | RIVL/R; 20-23秒; v=+0.1057 BL/s, 後退率=0.143, 頭部前方軸角変化=+68.4°; head/mid/tail curvature RMS=0.33/0.2868/2.037 | **公式条件を確定できず** — 8 s pulse前7–8 sはv=+0.1194 BL/s, 後退率=0.230, 頭部前方軸角変化=-83.7°。20–23 sはv=+0.1057 BL/s, 後退率=0.143, 頭部前方軸角変化=+68.4°; head/mid/tail curvature RMS=0.33/0.2868/2.037。RIV条件は派生位相で、公式写像は未確定。 | `riv_turn_derived` 10 ms rows; target-input SHA256 `d4cec35e3ef87bfc…` |
| 別の旋回刺激 | forward PLM/AVB + bilateral ASK/AWC/AIB; derived timing/side | ASKL/R+AWCL/R+AIBL/R; 0-10秒; v=+0.2010 BL/s, 後退率=0.081, 頭部前方軸角変化=+88.3°; head/mid/tail curvature RMS=0.3162/0.2603/0.9885 | **公式条件を確定できず** — 対照はv=-0.1048 BL/s, 後退率=0.936, 頭部前方軸角変化=-55.7°、派生群刺激はv=+0.2010 BL/s, 後退率=0.081, 頭部前方軸角変化=+88.3°; head/mid/tail curvature RMS=0.3162/0.2603/0.9885。前進開始中の比較ではなく群の正確な時刻・左右も未確定。 | `turn_group_derived` 10 ms rows; target-input SHA256 `c53ccd09a4466848…` |

## 刺激前・中・後の対照比較

| 比較窓 | 対照速度 | 刺激速度 | 身体軸角差(対照/刺激) | 判定 |
|---|---:|---:|---:|---|
| ALM/AVM 5–6 s 前進条件確認 | -0.10673 BL/s | -0.10673 BL/s | -14.42° / -14.42° | 曲率RMS・入力はdata.csv |
| ALM/AVM 6–8 s | -0.03426 BL/s | -0.00035 BL/s | -83.40° / +71.55° | 曲率RMS・入力はdata.csv |
| ALM/AVM 8–12 s | -0.00163 BL/s | +0.06889 BL/s | +16.26° / -120.30° | 曲率RMS・入力はdata.csv |
| ASK/AWC/AIB 0–10 s | -0.10479 BL/s | +0.20101 BL/s | -55.72° / +88.28° | 曲率RMS・入力はdata.csv |
| RIV pre 7–8 s | +0.12245 BL/s | +0.11943 BL/s | -83.68° / -83.68° | 曲率RMS・入力はdata.csv |
| RIV pulse 1: 8–11 s | +0.08652 BL/s | -0.09403 BL/s | +94.18° / +49.23° | 曲率RMS・入力はdata.csv |
| RIV pulse 1 post: 11–14 s | +0.07522 BL/s | -0.05826 BL/s | -107.41° / -96.50° | 曲率RMS・入力はdata.csv |
| RIV pulse 2: 14–17 s | +0.02323 BL/s | -0.02022 BL/s | +170.43° / +101.48° | 曲率RMS・入力はdata.csv |
| RIV pulse 3: 20–23 s | +0.02743 BL/s | +0.10567 BL/s | +133.85° / +68.44° | 曲率RMS・入力はdata.csv |

## 10 ms時系列・入力設定

`data.csv`は全11条件の全保存10 ms行と再計算window_summaryを保持する。旧列`body_axis_velocity_BL_s`/`current_body_axis_heading_deg`は互換用として残し、今回の判定には使わない。新列`head_to_tail_axis_heading_phi0_deg`、`head_forward_axis_heading_phi0_deg`、`COM_velocity_head_forward_BL_s`は全条件へ同じ式を適用。

- Fig. 3: PLML/R 700 pA + AVBL/R 1300 pA [0,10); zero drive [10,15); ALML/R 2800, AVAL/R 1000, AVDL/R+AVEL/R 500 pA [15,25)。
- Fig. 5: official preset arraysを使用。CSVの全非ゼロ最終時刻はgentle posterior 6.75s、gentle anterior 11.53s、harsh posterior 6.76s、harsh anterior 13.23s。各評価窓には波形全体を含む（実効1e-9 pA以上の終端とは区別）。no-input対照もseed 8202027。
- Fig. 6A derived: Fig. 3 PLM/AVB前進入力[0,6); gentle-anterior ALML波形の最初の2 sを6–8 sへ時間移動し、ALMR/AVMへ複製。元preset側の波形を保つ。
- Fig. 6B derived: gentle-posterior touch start input。RIVL/Rそれぞれ2700 pA [8,11), [14,17), [20,23)。刺激前を含む区間別数値は上の統一再計算値を参照。
- ASK/AWC/AIB derived: forward-start profileとbilateral groupを同時に[0,10); ASK 300, AWC 600, AIB 500 pA/cell。符号・laterality・期間の一部は原著表現からの仮定。

全試行は同一seed・初期化経路。新規試行のfull NPZ/runner manifestは一時領域の後処理で破棄されたため、結果の再判定データはdata.csvの全10ms運動・入力列として保持した。新規試行は初期状態hashを保存できなかった点を制約に記録し、入力hashは対象入力列のCSV再計算値。

## まとめ

判定値は全条件を同じ座標/軸式で再集計した窓別表に示す。RIVは対照のCOM変位差が刺激前から残るため、その条件間差をRIVの因果的効果として解釈しない。前進開始中回避の対照条件・前方接触の全波形窓の評価は、それぞれ保存結果の範囲で記載し、公式完全再現とは扱わない。

成果物は report.md / data.csv / result.gif の3ファイル。GIFパネルのタイトルに項目名と対象刺激を入れ、全比較で同一スケール・10 fpsを使用。

## 08-12 GPU solver比較の追補

公式notebook経路のCPU結果はこの表のまま維持する。08-12では同じCook接続・seed・初期状態hash・刺激入力を用い、H100上の既存CUDA neural Tsit5 + CPU body Tsit5 variantを比較実行した。Fig. 3前進開始はGPUでも後退方向、後退開始はほぼ静止で、公式方向を再現しなかった。Gentle posterior/harsh anteriorは方向のみ部分確認。Harsh posteriorはCPU −0.0301、GPU +0.1327 BL/sと符号が反転し、積分器/backend感度がある。このGPU系列を公式notebook solverの再現結果としては扱わない。詳細な設定・全10 ms時系列・動画は[`08-12 GPU比較`](../08-12_official_notebook_cook_gpu_20261204/)を参照。
