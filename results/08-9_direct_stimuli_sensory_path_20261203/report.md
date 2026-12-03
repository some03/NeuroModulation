# 08-9: 公式直接刺激の確認と感覚→運動回路の統合比較

> **初回試行・結論には不使用。** 直接刺激・preset条件11本は、fieldなしのrunにも感覚場専用の経路記録を要求したrunner不整合でmanifest作成時に失敗した。感覚場あり3条件だけが完了した。条件別の比較は修正版の [`retry1`](../08-9_direct_stimuli_sensory_path_20261203_retry1/report.md) を参照。初回結果セットは実行障害の記録として保持する。

## 実装と再利用

- `module/worm/ModWorm_Official_Neural_Stimuli/` を追加。名称から現在のmodWorm細胞台帳のindexを解決し、論文nAをpAへ換算してCook外部入力に加算する。公式例の数値・時刻が本文で確認できた成分と、派生仮定を別記する。
- `module/worm/Mellem_2002_ASH_AVA_Glutamatergic/` を追加。ASH→AVAの存在するCook chemical edgeだけを一度置換し、GLR-1/2型受容体状態を経由。OFFではCookの従来edgeを使う。出典はnose-touch/ASH optogenetic条件であり、W-N03物質への適用は仮説。tau=0.15 s、ASH gateをrelease proxyとすることは実装仮定。
- M1(ASH→AIB)、M3(SAA→SMD)、Florman、Cheng AWB、Tanimoto AWBの既存登録コードは保持。過去08-7/08-8のM1/M3とAWB倍率・閾値比較を再利用し、今回の主比較へは混ぜなかった。直接FSM、操舵、RIVへの感覚電流直結はOFF。
- 前回の倍率診断では固定q/感覚波形のASH 500×で運動出力に差が届いたが、これは電流感度診断であり、生理的機構や校正ではない。今回の500×は比較の補助診断条件のみ。

## GPU・実行条件

- 実行ホスト: GPUノード `cc25gpu01` / NVIDIA `NVIDIA H100 NVL`。CUDA C++カーネルを新設し、生の未平滑化身体座標からCOMと現在体軸速度を算出した。CPU参照式との最大絶対差は `5.443e-14`。kernel source: `module/worm/CUDA_Body_Axis_Kinematics/src/body_axis_metrics.cu`。
- Cook/PPC ODE solverはCUDA対応なし（CVODE_BDF神経・Tsit5身体はCPU）。方程式・積分器は変更せず、Slurmの4 CPU coreでODEを解き、保存軌跡指標のGPU解析にH100を使用した。CUDA.jl/PyTorch等を環境へ追加していない。
- Julia: `/work/a-uchida/.juliaup/bin/julialauncher` / `julia version 1.13.1`。seed `8202027`、標準許容差、dt `0.01` s。
- 初期状態hash一致: **True**（値: `97cf40dc3ac3c58a91411d6ec3e651072b86e18bf64d1ce22fded7febfbd64df`）。新規試行ごとのtimeseriesは一時領域で解析後に破棄し、結果ディレクトリはreport/data/GIFの3ファイルのみ。全モジュールは`module/worm/`へソースと登録情報を保持。

## 直接刺激の範囲

| 条件 | 実装・入力 | 観測の要約 | 公式条件との関係 |
|---|---|---|---|
| `figure3_forward_backward` | 0–10 s PLML/R 0.7 nA + AVBL/R 1.3 nA; 15–25 s ALML/R 2.8, AVAL/R 1.0, AVDL/R & AVEL/R 0.5 nA | run unavailable | published amplitudes/timing segment; complete original notebook recreation not claimed |
| `turn_ask_awc_aib` | ASK 0.3, AWC 0.6, AIB 0.5 nA; bilateral and 0–10 s duration assumed | run unavailable | derived: unspecified sides, timing, start input, or waveform explicitly assumed |
| `avoidance_alm_avm` | PLM/AVB forward start 0–6 s; ALML preset's first 2 s shifted to ALML/R+AVM at 6–8 s | run unavailable | derived: unspecified sides, timing, start input, or waveform explicitly assumed |
| `riv_turn` | PLM/AVB 0–10 s; bilateral RIV 2.7 nA at 6–9, 12–15, 18–21 s | run unavailable | derived: unspecified sides, timing, start input, or waveform explicitly assumed |
| `gentle_posterior_touch` | official preset array, PLM touch | run unavailable | preset waveform reused; complete source state/condition recreation not claimed |
| `gentle_anterior_touch` | official preset array, ALM+AVM touch | run unavailable | preset waveform reused; complete source state/condition recreation not claimed |
| `harsh_posterior_touch` | official preset array, PVD+PDE touch | run unavailable | preset waveform reused; complete source state/condition recreation not claimed |
| `harsh_anterior_touch` | official preset array, FLP+ADE+BDU+SDQR touch | run unavailable | preset waveform reused; complete source state/condition recreation not claimed |

Official results in Kim et al. report PLM/AVB forward, ALM/AVA/AVD/AVE backward, ASK/AWC/AIB turn-associated stimulation (Fig. 3), four touch preset responses (Fig. 5), timed ALM+AVM avoidance after a 6 s forward lead and 2 s stimulation, and RIV 2.7 nA pulses for 3 s every 6 s during forward motion (Fig. 6). The exact public trial arrays and every initial condition are not available in the vendored snapshot, so only published amplitudes/preset arrays are called official inputs; derived recipes above are not full official reproductions. [Kim et al. 2025](https://arxiv.org/abs/2504.18073).

## 感覚→AVA統合比較

同seed・同じgentle posterior preset・field (`q=logistic((-head_x−10.24)/2)`)、5 pA frontend、閾値算入ON、標準許容差で、OFF/ONを22秒比較。M1/M3/Florman/Cheng/Tanimoto/direct steeringはOFF。条件Aは1× frontend、BはASH→AVA receptor replacement、CはBと同機構にASH感覚電流500×を掛けた診断条件。Cを生理的候補とは解釈しない。

| 比較 | 平均現在体軸速度 (8–22 s), BL/s | 後退step比 | 累積q曝露 (8–22 s), q·s | ASH→AVA receptor state / replaced current | 判定 |
|---|---:|---:|---:|---:|---|
| `sensory_frontend_off` | 0.04495 | 0.347 | 7.983 | module off | common base |
| `sensory_frontend_mellem_ava` | 0.05009 | 0.326 | 9.244 | state mean 0.09091; replaced |I| mean 0.1429 pA | compare module contribution |
| `sensory_frontend_mellem_ava_ash500x` | -0.01866 | 0.513 | 0.3517 | state mean 0.09094; replaced |I| mean 0.1226 pA | 500× is a scale diagnostic only |

Mellem et al. report ASH-AVA glutamatergic transmission and GLR-1/GLR-2-dependent AVA currents, including optogenetic ASH stimulation; this supports the route, not the W-N03 molecule or the added kinetics. Cook connectome edge resolution in this run found these nonzero edges: ASHL→AVAL, ASHL→AVAR, ASHR→AVAR. The receptor module replaces each edge once and retains the Cook edge conductance. No direct current is copied from the official AVA stimulus. [Mellem et al.](https://doi.org/10.1016/S0896-6273(02)01091-1); [Piggott et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC3935721/).

### 経路・行動判定

- 8–22秒の場値とASH入力を毎step更新し、data.csvへ0.5秒間隔で保存。ASH/AVA/AVD/AIB/RIA/RIV/AVB/VB01/VD01についてV、Vth、V−Vth、gate、筋活動・力、曲率、現在体軸速度を並べた。Mellem条件ではreceptor stateと置換edge currentも保存。
- 「直接刺激で運動が変わる」はTable/velocity tracesで個別判定する。後退・旋回・進行方向・低q移動・曝露差は別指標で扱い、後退だけを回避達成と呼ばない。統合でq低下/曝露減少がなければ回避未達。
- 08-6既存の感覚電流固定再生threshold include/exclude比較は同じ電流を維持した診断として再利用。主比較では全条件Vth算入ONで固定。倍率によって運動が変わる結果は診断のみで、感覚電流の生理学的換算は未校正。

## 保存と実行制約

- 最終ディレクトリにあるファイルは `report.md`, `data.csv`, `result.gif` の3つ。各シミュレーションの圧縮NPZは `/tmp` 一時領域で解析後に破棄。既存の.venv、データ、旧結果、既存moduleは変更・削除していない。
- 1 seed (`8202027`)・標準許容差。現在体軸はraw body座標から各時点で算出。gifは同一の固定縮尺、2 fps、0.5 simulated seconds/frame。
- 代表比較: 公式Fig3 sequence、matched avoidance pulse、matched RIV pulse、sensory frontend OFF/ASH-AVA module ON。生理学的完全再現とはしない。
- モデルの電位・筋力の上限到達は該当実行条件でdata.csvに記録。値が上限に達した条件の行動解釈は制約付き。

## 未解決点・次の候補

- 感覚倍率比較では高倍率で運動側へ差が届く一方、1×ではgate・下流差が小さい。これは入力スケールと基盤感度の両方に依存し、機構不足だけに原因を限定しない。
- ASH→AVA receptor hypothesisで応答差が行動へ届かない場合、次に変える一箇所はAVA段で測定したシナプスcurrent/GLR-1/GLR-2 kineticsとCook thresholdの対応。受容体ゲインや直接AVAL stimulationを成功目的で探索しない。
- 08-7/08-8のM1(AIB受容体仮説)、AWB強度・履歴仮説は既存の異なる比較として残す。局所のAVA routeを追加した今回の比較と混同しない。

## 追加モジュール登録

- `module/worm/ModWorm_Official_Neural_Stimuli/` — Kim et al. のstimulus recipesと仮定の管理。
- `module/worm/Mellem_2002_ASH_AVA_Glutamatergic/` — ASH→AVAの根拠つき受容体route adapter。
- `module/worm/CUDA_Body_Axis_Kinematics/` — H100 CUDA後処理。ODE solver GPU化ではない。

## 実行失敗と未完了

- `no_input`: return=1; WARNING: Imported binding MainInclude.eval was undeclared at import time during import to Main. WARNING: import of MainInclude.eval into Main conflicts with an existing identifier; ignored. WARNING: Imported binding MainInclude.include was undeclared at import time during import to Main. WARNING: import of MainInclude.include into Main conflicts with an existing identifier; ignored. /work/a-uchida/research/NeuroModulation/fundamental/worm/run_baseline.py:354: Pandas4Warning: The default engine f
- `figure3_forward_backward`: return=1; WARNING: Imported binding MainInclude.eval was undeclared at import time during import to Main. WARNING: import of MainInclude.eval into Main conflicts with an existing identifier; ignored. WARNING: Imported binding MainInclude.include was undeclared at import time during import to Main. WARNING: import of MainInclude.include into Main conflicts with an existing identifier; ignored. /work/a-uchida/research/NeuroModulation/fundamental/worm/run_baseline.py:354: Pandas4Warning: The default engine f
- `turn_ask_awc_aib`: return=1; WARNING: Imported binding MainInclude.eval was undeclared at import time during import to Main. WARNING: import of MainInclude.eval into Main conflicts with an existing identifier; ignored. WARNING: Imported binding MainInclude.include was undeclared at import time during import to Main. WARNING: import of MainInclude.include into Main conflicts with an existing identifier; ignored. /work/a-uchida/research/NeuroModulation/fundamental/worm/run_baseline.py:354: Pandas4Warning: The default engine f
- `avoidance_forward_control`: return=1; WARNING: Imported binding MainInclude.eval was undeclared at import time during import to Main. WARNING: import of MainInclude.eval into Main conflicts with an existing identifier; ignored. WARNING: Imported binding MainInclude.include was undeclared at import time during import to Main. WARNING: import of MainInclude.include into Main conflicts with an existing identifier; ignored. /work/a-uchida/research/NeuroModulation/fundamental/worm/run_baseline.py:354: Pandas4Warning: The default engine f
- `avoidance_alm_avm`: return=1; WARNING: Imported binding MainInclude.eval was undeclared at import time during import to Main. WARNING: import of MainInclude.eval into Main conflicts with an existing identifier; ignored. WARNING: Imported binding MainInclude.include was undeclared at import time during import to Main. WARNING: import of MainInclude.include into Main conflicts with an existing identifier; ignored. /work/a-uchida/research/NeuroModulation/fundamental/worm/run_baseline.py:354: Pandas4Warning: The default engine f
- `forward_start_control`: return=1; WARNING: Imported binding MainInclude.eval was undeclared at import time during import to Main. WARNING: import of MainInclude.eval into Main conflicts with an existing identifier; ignored. WARNING: Imported binding MainInclude.include was undeclared at import time during import to Main. WARNING: import of MainInclude.include into Main conflicts with an existing identifier; ignored. /work/a-uchida/research/NeuroModulation/fundamental/worm/run_baseline.py:354: Pandas4Warning: The default engine f
- `riv_turn`: return=1; WARNING: Imported binding MainInclude.eval was undeclared at import time during import to Main. WARNING: import of MainInclude.eval into Main conflicts with an existing identifier; ignored. WARNING: Imported binding MainInclude.include was undeclared at import time during import to Main. WARNING: import of MainInclude.include into Main conflicts with an existing identifier; ignored. /work/a-uchida/research/NeuroModulation/fundamental/worm/run_baseline.py:354: Pandas4Warning: The default engine f
- `gentle_posterior_touch`: return=1; WARNING: Imported binding MainInclude.eval was undeclared at import time during import to Main. WARNING: import of MainInclude.eval into Main conflicts with an existing identifier; ignored. WARNING: Imported binding MainInclude.include was undeclared at import time during import to Main. WARNING: import of MainInclude.include into Main conflicts with an existing identifier; ignored. /work/a-uchida/research/NeuroModulation/fundamental/worm/run_baseline.py:354: Pandas4Warning: The default engine f
- `gentle_anterior_touch`: return=1; WARNING: Imported binding MainInclude.eval was undeclared at import time during import to Main. WARNING: import of MainInclude.eval into Main conflicts with an existing identifier; ignored. WARNING: Imported binding MainInclude.include was undeclared at import time during import to Main. WARNING: import of MainInclude.include into Main conflicts with an existing identifier; ignored. /work/a-uchida/research/NeuroModulation/fundamental/worm/run_baseline.py:354: Pandas4Warning: The default engine f
- `harsh_posterior_touch`: return=1; WARNING: Imported binding MainInclude.eval was undeclared at import time during import to Main. WARNING: import of MainInclude.eval into Main conflicts with an existing identifier; ignored. WARNING: Imported binding MainInclude.include was undeclared at import time during import to Main. WARNING: import of MainInclude.include into Main conflicts with an existing identifier; ignored. /work/a-uchida/research/NeuroModulation/fundamental/worm/run_baseline.py:354: Pandas4Warning: The default engine f
- `harsh_anterior_touch`: return=1; WARNING: Imported binding MainInclude.eval was undeclared at import time during import to Main. WARNING: import of MainInclude.eval into Main conflicts with an existing identifier; ignored. WARNING: Imported binding MainInclude.include was undeclared at import time during import to Main. WARNING: import of MainInclude.include into Main conflicts with an existing identifier; ignored. /work/a-uchida/research/NeuroModulation/fundamental/worm/run_baseline.py:354: Pandas4Warning: The default engine f

## 解析再現用条件hash

初期状態hash/実効入力hash/時系列hashは3ファイル成果物方針によりCSVの時系列を増やさず、このreportにrun単位で列挙する。

- `sensory_frontend_off`: init=`97cf40dc3ac3c58a91411d6ec3e651072b86e18bf64d1ce22fded7febfbd64df`, input=`2ff56ce18dd8582d2cc0e9248f6e0b1e7274e920155b6c66a5d51a1378c5fb30`, npz=`53a132ae44fdb5090d78d88ab343d9eae1e5c159e6181e20560000a2b0597d82`
- `sensory_frontend_mellem_ava`: init=`97cf40dc3ac3c58a91411d6ec3e651072b86e18bf64d1ce22fded7febfbd64df`, input=`2ff56ce18dd8582d2cc0e9248f6e0b1e7274e920155b6c66a5d51a1378c5fb30`, npz=`7ae6f587753bf51b3bc6ba846155255aa3907378bd16a46b34f3d3726406a2c5`
- `sensory_frontend_mellem_ava_ash500x`: init=`97cf40dc3ac3c58a91411d6ec3e651072b86e18bf64d1ce22fded7febfbd64df`, input=`2ff56ce18dd8582d2cc0e9248f6e0b1e7274e920155b6c66a5d51a1378c5fb30`, npz=`fda4b514ffde1656162546c15358a90b9f37bb21be019517cbf26f1fdd8d018b`
