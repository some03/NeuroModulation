# 線虫モデルの基盤・条件・モジュール

更新日: 2026-12-04  
目的: 採用基盤、資料で確定できた刺激条件、今後入力する仮定条件、追加モジュールを一か所で参照する。

## 1. 基盤

| 項目 | 採用内容 | 状態・注意 | 主な参照 |
|---|---|---|---|
| 神経・筋・身体・PPC | 公式modWormのCook/PPC構成。公式参照snapshot commit `10912b4e09c72ba3430573f0b93a48c6e86b5614` | 接続データはCook。公式notebook 1.4の初期化・接続更新経路を採用。Varshney構成との比較は対象外 | `fundamental/output/locomotion08_1/reference/modWorm/` |
| 接続・細胞 | Cook接続行列を279細胞台帳へ対応づける。化学・電気conductanceは0.1、極性は公式map、閾値はlinear初期化 | 接続の採用と生物学的な単位校正は別。conductanceの実測校正は未確認 | `experiments/worm/_historical/run_official_notebook_cook.py` |
| 筋・身体 | 48筋スロット、24体節。公式muscle mapとPPC身体方程式 | 身体座標・力はnative scale。実測単位への完全な校正を主張しない | `results/公式刺激の運動確認/report.md` |
| 現在のGPU経路 | CUDA.jl Tsit5で神経ODEをGPU積分。身体Tsit5とPPC結合更新はCPU | 08-12でH100実行済み。GPU経路は公式CPU CVODE_BDFと異なるsolver variant。CPU経路も残す。今後の実行はGPUを基本とし、CPUとの比較計算は追加しない | `module/worm/CUDA_Neural_ODE_Solver/`; 08-12結果 |
| solver設定の注意 | GPU側: Julia 1.13.1、CUDA runtime 13.1、標準許容差。GPU adapterで数値配列のみdeviceへ転送 | 実行済み条件ではCPU/GPU solver差が出た。特にharsh posteriorの現在体軸速度は符号反転。GPU結果を公式solver完全再現とはしない | `results/公式刺激の運動確認/` |
| GPU既定値 | runner CLIの既定backendはGPU。CPU solverは明示指定時に使用 | 今後の実行はGPUを基本とし、CPUとの比較計算は追加しない | `experiments/worm/_historical/run_official_notebook_cook.py` |
| 追加機構 | 既定の基盤比較では追加生理機構・匂い場・FSM・直接操舵をOFF | 追加モジュールは個別のON/OFF比較で評価し、基盤結果と拡張結果を区別する | 各moduleの登録情報 |

## 2. 公開資料から確定できた刺激条件と手元の確認

「刺激条件が確定」は公開資料・公開presetの入力内容についての判定。「運動確認」は採用Cook/PPC GPU条件での観測で、公式modWormの全条件再現や生物学的妥当性を意味しない。

| 行動 | 確定している公式刺激 | 手元の実施・結果 | 公式資料から残る不明点 |
|---|---|---|---|
| 前進開始 | PLML/R各0.7 nA + AVBL/R各1.3 nAのステップ。Fig. 3Eで0–10 s | GPU Cook/PPCで実行。現在体軸速度 −0.10802 BL/sで後退方向、前進開始は未再現 | シグモイドで切り替える場合の傾き・正確な滑らかさ。本文/図の開始例の厳密な波形配置 |
| 後退開始 | ALML/R各2.8 nA + AVAL/R各1 nA + AVDL/R・AVEL/R各0.5 nA。Fig. 3Eで15–25 s | GPU Cook/PPCで実行。平均 +0.00052 BL/sでほぼ静止、後退開始は未再現 | ALM振幅は本文/図注2.8 nAと補足2.9 nAに差。滑らかな切替の数値設定 |
| 弱い後方接触相当 | 公式gentle posterior preset配列。公開配列をそのまま使用 | GPU Cook/PPCで実行。平均 +0.10950 BL/s、方向のみ部分確認 | Fig. 5個別試行と配列の完全な対応 |
| 弱い前方接触相当 | 公式gentle anterior preset配列。公開配列をそのまま使用 | GPU Cook/PPCで実行。平均 +0.05033 BL/s、後退方向を再現せず | Fig. 5個別試行と配列の完全な対応 |
| 強い後方接触相当 | 公式harsh posterior preset配列。公開配列をそのまま使用 | GPU Cook/PPCで実行。平均 +0.13270 BL/s。方向は前進だがCPU結果とは符号が異なり、solver感度が強い | Fig. 5個別試行と配列の完全な対応 |
| 強い前方接触相当 | 公式harsh anterior preset配列。公開配列をそのまま使用 | GPU Cook/PPCで実行。平均 −0.04305 BL/s、方向のみ部分確認 | Fig. 5個別試行と配列の完全な対応 |
| 前進中の回避反応（Fig. 6A） | 前進開始6秒後、ALM+AVMを2秒刺激 | 公式条件として未実行 | 対象別振幅・波形・左右割当、公式の前進開始入力配列 |
| 前進中のRIV旋回（Fig. 6B） | RIVへ2.7 nA、3秒、6秒間隔 | 公式条件として未実行。別の派生RIV直接刺激では後退応答があり、旋回は未確認 | 初回刺激時刻、左右配列、滑らかな切替設定、公式の前進開始入力配列 |
| ASK/AWC/AIBを含む旋回 | 前進入力にASKL/R各0.3 nA + AWCL/R各0.6 nA + AIBL/R各0.5 nAを追加。両側へのステップ | 公式条件として未実行。派生群刺激の結果は公式旋回再現と区別 | 開始・終了時刻、滑らかな切替の数値設定 |

出典は[原著 Kim et al.](https://arxiv.org/abs/2504.18073)、[公式modWorm](https://github.com/shlizee/modWorm)、[公式scenario説明](https://shlizee.github.io/modWorm/)。各公開presetは参照commit `10912b4e09c72ba3430573f0b93a48c6e86b5614` の配列を用いる。出力・判定の詳細は[`08-12 GPU結果`](../../results/公式刺激の運動確認/)、[`公式刺激表`](../../results/official_stimulus_table_20261204/report.md)を参照。

## 3. 仮定条件

| ID | 条件名 | 仮定する対象・波形・振幅・時刻 | 根拠／未確定点 | 適用する比較 | 状態 |
|---|---|---|---|---|---|
| A-01 | Fig. 6A派生回避 | ALML/R各6.8 nA + AVM 3 nAの矩形波を6–8 sに加算。前進開始は公式gentle posterior preset | 6 s開始・2 s長は原著。振幅・矩形波・左右割当は今回の仮定。presetは6.75 sまで非ゼロなので0.75 s間は時間が重なるが、preset対象PLML/Rと刺激対象は別列 | preset-only対照と同一seed・初期状態。刺激前速度 +0.1284、刺激中は対照+0.1677から刺激−0.0200 BL/sへ低下。刺激側後退率0.610（対照0.035）。最小の停止/短い反転応答を確認。刺激後は前進へ戻る | 実行済み・派生条件で最小応答あり |
| A-02 | Fig. 6B派生RIV旋回 | RIVL/R各2.7 nAを8–11、14–17、20–23 sに加算。前進開始は公式gentle posterior preset | 振幅・3 s・6 s周期は原著。初回位相と開始presetは今回の仮定。開始presetとは時間重複なし | preset-only対照と同一seed・初期状態。3 pulse中は平均前進速度が+0.1095/+0.0240/+0.1317 BL/sで、対応対照+0.1809/+0.2033/+0.1766より低下。1回目後の11–14 sは短い後退（−0.0405 vs +0.2065 BL/s）。頭部向きは対照と異なるが、90°旋回・一貫した腹側屈曲は未確認 | 実行済み・速度応答あり、旋回は部分/未確認 |
| A-03 | ASK/AWC/AIB派生旋回 | PLML/R各0.7 nA + AVBL/R各1.3 nA、およびASKL/R各0.3 nA + AWCL/R各0.6 nA + AIBL/R各0.5 nAを0–10 sのステップで同時入力 | 対象・振幅・両側刺激は補足資料。追加群の0–10 sステップは今回の仮定 | forward-only対照と同一seed・初期状態。入力中平均速度は対照−0.1080から刺激+0.2028 BL/sへ変化し、頭部前方軸変化は−66.3°から+88.0°。旋回様の進路差は見えるが、身体屈曲の符号・伝播による旋回完了とは分ける | 実行済み・進路応答あり、旋回は部分確認 |

この表はユーザーから条件を受け取ってから記入する。

## 4. worm module一覧

| module | 出典・由来 | 役割・接続先 | 現在の確認範囲 |
|---|---|---|---|
| `ModWorm_Official_Neural_Stimuli` | Kim et al. 2025 / 公式刺激と明示的派生入力 | 細胞名をledger indexへ解決し、刺激電流をCook入力へ合成 | Fig. 3入力・4 presetに加え、A-01〜03のユーザー指定派生条件を実行。公式条件の完全再現とは区別。条件manifest・結果: `results/仮定刺激の運動確認/` |
| `CUDA_Neural_ODE_Solver` | GPU solver adapter | 279細胞のCook神経ODEをCUDA Tsit5で積分 | H100の6条件を完走。現行実装はGPU神経＋CPU身体/PPCの混合経路 |
| `CUDA_Body_Axis_Kinematics` | 解析用GPU module | raw body座標からCOM proxy・現在体軸速度を計算 | 運動解析器。身体ODEやPPCをGPU化するmoduleではない |
| `Project_2026_Odor_Sensory_Adapter` | プロジェクト実装 | W-N01場のlive qと適応stateからASHL/R感覚電流を作りCook/PPC入力へ接続 | W-N02の入力接続、W-N03の閉ループ接続を確認。回避行動は未達 |
| `Mellem_2002_ASH_AVA_Glutamatergic` | Mellem 2002; Piggott 2011 | ASH→AVAの既存Cook edgeを受容体stateで任意置換 | OFF/ON統合比較済み。W-N03 1×で曝露減少を示さず。W-N03物質への適用は仮説 |
| `Zou_2018_Decoding_Sensory_Input_by_Two_Glutamate_Receptors` | Zou et al. 2018、キニーネ条件 | ASH→AIBの既存edgeをGLR-1/GLR-5 proxyで置換 | 部品・短いCook/PPC比較済み。匂い場への一般化は未確認 |
| `Tanimoto_2017_Temporal_Odor_Avoidance` | Tanimoto et al. 2017、2-nonanone | q減少履歴をAWBL/Rの電流proxyへ接続 | W-N03へ接続・短時間比較済み。q/物質/電流尺度は未校正、忌避未達 |
| `Cheng_2021_AWB_Intensity_Transduction` | Cheng et al. 2021、IAA濃度応答 | q強度からAWBL/Rへの符号付き電流proxy | OFF/ON比較済み。W-N03物質への適用と電流尺度は仮説、忌避未達 |
| `Kramer_2026_Neural_Sequences_Directed_Olfactory_Turning` | Kramer et al. 2026 | 系列observer、およびSAA左右差からSMDへの仮定電流adapter | Cook/PPC短いOFF/ON比較済み。SAA→SMD写像・gainは論文で確定した接続ではなく、旋回未確認 |
| `Florman_2022_Escape_Cotransmission` | Florman & Alkema 2022、機械逃避 | RIM/AVA由来proxyからAVB電流・筋力へ作用する任意経路 | 経路の短時間接続を確認。飽和を含み行動効果は未確立。匂い回避機構とは扱わない |
| `Ghosh_2016_Hunger_Dependent_Multisensory_Decisions` | Ghosh et al. 2016、食物臭+高浸透圧 | deprivation proxyとRIM→TYRA-2→ASH状態の独立component | 部品確認のみ。Cook/W-N03には未接続 |
| `Project_2026_Odor_Avoidance_Prototype` | プロジェクト独自prototype | field/ASH proxyとFSM・外部電流による直接制御 | Cook公式基盤から分離。公式経路としては未接続・未採用 |
| `Project_2026_Food_State_Prototype` | プロジェクト独自prototype | food・NSM・5-HT/PDF等のproxy | 歴史的部品確認あり。公式Cook基盤への統合・行動評価は未実施 |
| `Project_2026_Legacy_Cook279_Dynamics` | 旧Cook279 project substrate | 上記prototypeが参照した旧Julia動力学 | 公式modWorm Cook/PPCの採用基盤とは別。現行baseline runnerから独立 |

module登録の一覧・定義は[`module/worm/README.md`](../../module/worm/README.md)と各moduleの`module.json`を参照。sourceで報告された事実、ローカル接続、仮定を同一視しない。

## 5. 運用・更新ルール

| 項目 | 方針 |
|---|---|
| 実行backend | GPU経路を基本にし、CPUとの重複比較は行わない。CPU backend自体は残す |
| 評価 | 実行成功、経路への作用、運動の変化、低濃度側への移動、曝露低下を別々に記録 |
| 公式条件 | 公開された入力列を使う。必要情報が不足する場合は公式再現と表示せず、仮定条件表へ分ける |
| 運動方向 | 各時点の頭部前方軸へ投影した現在体軸速度で前進・後退を判定 |
| 結果保存 | 実験ごとにreport・data・gifの3成果物を基本とし、manifestには入力・初期状態・solver・GPU情報を記録 |
