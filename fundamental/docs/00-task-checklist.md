# 基盤と追加機能のチェックリスト：線虫・人

更新：2026年12月2日／v0.3
配置先：`<PROJECT_ROOT>/docs/00-task-checklist.md`
確認手順：第8節と全ID監査表 [`checks/foundation-module-audit.csv`](checks/foundation-module-audit.csv)
配置・由来：[全体方針](00-project-foundation-policy.md)

**線虫は公式の運動・刺激応答を基盤に、匂い場に応じた回避と、食物・神経修飾による探索↔滞留を追加する。人側は既存聴覚回路の注意応答を基盤に、回答・反応時間、妨害後の回復、修飾機構を追加する。**

本書はCodexがコード・設定・保存出力を照合するための新しいチェック表。旧01〜13の作業番号は末尾に対応を残す。「追加／新規」は今回の採用基盤への追加であり、世界初の発見という意味ではない。

## 1. チェックのルール

- **達成欄の☐は今回のCodex照合前。未実装と断定した印ではない。** 報告済みの成果も、現在の採用profileと証拠を照合してから☑にする。
- ☑はその行の範囲を達成した場合だけ。import、部品、統合、行動達成、実測比較を混同しない。部分達成は☐のまま内訳を書く。
- 公式の報告範囲と、ローカルの採用profileで確認した範囲を分ける。
- 未実装・未評価・検査して不成立・実行障害を分ける。未評価を不成立へ変換しない。
- 機能が未達ならその状態と証拠を残す。部分達成だけで完了扱いにしない。

全42 IDについて`docs/checks/foundation-module-audit.csv`へorigin・実装・検証・根拠・限界・次作業を記録した。照合指示として参照されていた`tasks/00-check-foundations-and-new-modules.md`は現在の作業ツリーに存在しなかったため、本書第8節の手順に沿って記入した。

| 列 | 内容 |
| --- | --- |
| `id` | 本書の安定ID |
| `origin` | 公式コード／独立再実装／独自変更／追加機構。混在なら内訳 |
| `implementation` | 実装あり／一部あり／未実装／所在不明 |
| `verification` | 未評価／部品のみ／統合確認／行動確認／実測比較／検査して不成立／実行障害 |
| `evidence` | ソース・設定・出力・実行コマンド。公式出典とローカル証拠を区別 |
| `limitations` | 外部指定、仮置き、対象条件、単位、未確認事項 |
| `next_action` | 次の最小作業。将来項目なら将来と記載 |

## 2. 照合結果の要約

- 採用基盤はmodWorm Cook/PPC commit `10912b4e09c72ba3430573f0b93a48c6e86b5614` の `official_components_composed_profile`。公式notebookの逐語再現ではない。
- 08-5は3 seedの同一初期条件ペア計6本を標準許容差で60秒完走。touch既存1本を再利用し、新規5本を実行した。touch電流はPLML/Rへの公式gentle posterior-touch presetで0–6.75秒のみ。
- 08-5の従来`paired_metrics.csv`は、初期姿勢から定義した**固定世界軸**への投影だった。40–60秒でtouch −0.0772〜−0.0865、no-input −0.0154〜−0.0452 L/sだが、これは現在の頭尾に沿う進行方向ではない。
- 保存済み3 seedを同じ40–60秒窓で現在の頭尾方向へ再解析した。mean-body-pointのbody-relative velocityはtouch +0.33087／+0.33499／+0.33858、no-input −0.41371／−0.41435／−0.41533 L/s。touch終了後にも身体軸に沿う前進が観測され、刺激なしでは後退方向だった。seed別・固定軸との対照は[`current_axis_reanalysis.csv`](../../results/locomotion08_5/current_axis_reanalysis.csv)。
- 身体軸速度は直進や旋回を区別せず、world-frame正味進捗・旋回分類・刺激後持続の因果機序を証明しない。位置は192再サンプル点の平均であり、質量重みCOMではない。上流body-coordinate postprocessorは時間方向Gaussian smoothingを行う。
- W-N01/N02/N05/N06には別Project内のprototype部品と履歴部品テストがあるが、Cook基盤統合・移設後regression・生物学的検証は未実施。08A食物条件は基準運動の採用判定に失敗し、08C/Dは未評価。探索↔滞留は未実装。
- 人側はAIMコード・AIM再現が未実施。AlKilany/Goodmanのgeneric SNN packageだけが別配置され、AIM・聴覚末梢・人の判断/RTモデルではない。
- Cook補正の単位・校正、初期PLML電位の物理的解釈、生物学的妥当性、長期数値収束は未確立。08-5で厳密許容差60秒や短時間精度比較は実施していない。

## 3. 線虫：公式基盤

候補：modWorm Cook/PPC、upstream commit `10912b4e09c72ba3430573f0b93a48c6e86b5614`、profile `worm_modworm_cook_1_0_42_ppc_v1`。実際の採用IDが異なれば理由と差分を記録する。

| 達成 | ID | 項目 | 照合すること／判定範囲 | 参考情報 |
| --- | --- | --- | --- | --- |
| ☑ | W-B01 | 公式構成の固定 | commit、公式例、補正、adapter、神経・筋・身体・環境・帰還・solverの組合せと差分 | 公式部品の組合せとして配置報告あり |
| ☑ | W-B02 | 接続・細胞対応 | 279細胞の順序、化学・gapの向き、Cook補正、モデル外細胞、筋対応 | 旧取込みと公式補正後を区別 |
| ☑ | W-B03 | 神経応答 | 電位・ゲート・閾値・入力・電流が出力され、式・単位へ追跡できる | 標準実行報告あり。物理的校正は別 |
| ☑ | W-B04 | 神経→筋→身体 | 筋入力・Ca代理・活動・力・姿勢への伝達、身体点と頭尾の定義 | Cook/PPCの保存出力あり |
| ☑ | W-B05 | 身体から神経への帰還 | PPCの実呼出し、状態・作用先・結合周期。ON実行と寄与の因果検証を分ける | PPC ON報告あり。OFF比較での機序分離は別 |
| ☑ | W-B06 | 後方接触関連刺激による前進 | 現在体軸への速度と動画、刺激波形・終了・評価窓を確認 | 3 seedでtouch終了後40–60秒のbody-relative前進を再確認。world-frame直進・生物妥当性とは区別 |
| ☑ | W-B07 | 前方接触関連刺激による後退 | ALM系等の公式条件と採用Cookでの結果 | 重複しない前進開始後8秒にgentle anterior presetの元波形を加算。8–9秒の現在体軸速度は−0.077 L/s、A対照+0.151。Aは同窓で後退せず、最小後退を確認。公式presetの時刻移動条件（`results/W-B07/handoff.md`） |
| ☑ | W-B08 | 指定刺激による回避 | 前進中のALM＋AVM等の刺激で中断・後退へ変化するか | 開始入力後8秒からALML波形をALML/R・AVMへ与える派生条件。8–9秒−0.093 L/s、A対照+0.151で短い後退を確認。AVM写像仮定であり公式mapping reproductionではない（`results/W-B08/handoff.md`） |
| △ | W-B09 | 指定刺激による旋回 | 身体曲率の伝播と左右で異なる重心bearingを伴う旋回 | 08-9の前進開始後RIV 2.7 nA pulseでは12–15秒に対照+0.186から刺激−0.305 BL/sへ後退したが、体軸方向変化は約+0.60°で旋回未確認。以前の片側比較も左右とも後退しbearingは+21/+24度でほぼ同方向（`results/08-9_direct_stimuli_sensory_path_20261203_retry1/`; `results/W-B09/turn_test_20261203/`） |
| ☑ | W-B10 | 刺激終了後の運動維持 | 外部入力ゼロ後の運動を窓別評価。無入力での開始や一定速度直進と区別 | 08-5は6.75秒で刺激終了。3 seedで40–60秒touch body-relative前進/no-input後退。維持の因果機序は別 |

W-B08/W-B09は指定時刻・神経への刺激応答。「回避・旋回自体が今回の新機能」と書かない。公式全体の例を、採用Cookの検証済み能力へ転記しない。

## 4. 線虫：今回追加する機能

中心評価は**食物に応じた探索↔滞留**。環境中の匂い・嫌悪物質に応じた回避も扱う。

| 達成 | ID | 項目 | 達成を判断する範囲 | 参考情報 |
| --- | --- | --- | --- | --- |
| ☑ | W-N01 | 匂い・嫌悪物質の場 | 身体位置に応じた濃度・時間変化の取得 | prototype field componentあり。移設後regression・Cook統合は別 |
| ☑ | W-N02 | 環境場→感覚入力 | 対象物質・細胞、濃度変換・適応・単位・出典 | 無次元q→ASHL/Rの仮置き適応→Cook input接続を3 s ON/G=0で確認。回避・物理校正・空間閉ループは別（`results/W-N02/handoff.md`） |
| ☐ | W-N03 | 環境依存の操舵・回避 | 位置→感覚→回路→筋→移動→位置更新を閉じ、曝露・移動方向で評価 | 閉ループ接続達成を維持。08-7ではfrontend/M1/M3の4条件比較を完了。M1 ONで曝露が増え、M3のSMD追加電流と筋差は小さく、低q移動・回避は未確認（`results/08-7_integrated_avoidance_20261203/`、`results/W-N03/handoff.md`） |
| ☐ | W-N04 | 食物・摂食入力 | 食物分布、接触／摂食の定義、感覚入力との違い | ingestion proxy部品あり。spatial food field/contact定義・Cook integrationは未達 |
| ☐ | W-N05 | 摂食→NSM | NSM活動・適応、基盤にない細胞の追加方法 | 2 NSM proxy stateをCook 279 Vとは別に実装・部品確認。膜電位を持つNSM neuron追加ではない |
| ☐ | W-N06 | 放出・受容体型作用 | 5-HT/MOD-1型・PDF/PDFR-1型の状態、作用先、時間、単位 | release/receptor proxyとtarget-currentは部品確認。係数校正・分子同定なし |
| ☐ | W-N07 | 食物依存の運動変化 | NSM等→神経→筋→身体の効果を同条件OFF/ONで確認 | 08A candidate全条件がbaseline movement判定不成立。08C/D gate closed/not evaluated |
| ☐ | W-N08 | 探索↔滞留 | 速度、前後方向、旋回、探索範囲、滞在時間・再訪と、食物・内部状態との関係 | patch occupancy/revisit/state persistenceは未実装 |
| ☐ | W-N09 | 機構への介入・予測 | 細胞・受容体型作用のOFFが状態の開始／維持／終了へ与える変化。実測比較は別記 | proxy current zero-gain部品確認のみ。integrated intervention predictionなし |
| ☐ | W-N10 | 学習過程〔将来〕 | 経験で調節方策・結合が変化し、未使用条件へ一般化するか | 今回や初期基盤の完了条件ではない |

W-N03では仮置き系列制御器と生理学的回路による選択を分ける。W-N08では基盤単独の刺激履歴依存性も対照にし、追加OFFで既に生じる前後運動差を神経修飾の効果と呼ばない。

## 5. 人の聴覚課題：既存モデルの基盤

候補：Chou & Sen (2021) **AIM: A network model of attention in auditory cortex**、公式`kfchou/AIM_network`。複数種の知見に基づく聴覚皮質回路モデルであり、人の全聴覚系や回答・反応時間まで再現済みとは扱わない。

| 達成 | ID | 項目 | 照合すること／判定範囲 | 参考情報 |
| --- | --- | --- | --- | --- |
| ☐ | H-B01 | 原著・公式実装の固定 | 原著、commit、対象種・刺激・入出力・依存と再現する例 | AIMローカル実装なし。generic AlKilany SNNは別モデル |
| ☐ | H-B02 | 公式例の刺激・入力表現 | 採用例の音刺激・特徴表現・入力生成を再現 | AIM公式音入力のlocal reproductionなし |
| ☐ | H-B03 | 聴覚回路の応答 | 積分発火型細胞、統合・競合、抑制・脱抑制、出力の由来と動作 | AIM auditory neural responseのlocal evidenceなし |
| ☐ | H-B04 | 競合音・注意条件の選択性 | 空間・周波数の選択性や競合音抑制を、採用例の神経出力で確認 | AIM競合音・注意選択性のlocal evaluationなし |
| ☐ | H-B05 | 指定注意入力による対象選択・切り替え | 外部トップダウン入力でのmonitor／select／switch | AIM top-down monitor/select/switchのlocal reproductionなし |
| ☐ | H-B06 | 原著の調節的変種の棚卸し | コリン作動性有効作用等についてコードの所在、採用有無、確認範囲を記録 | paper variantsのAIM code inventoryなし。AlKilany packageは別 |

H-B06の変種は採用を強制せず、対象外ならそう記録する。外部指定した注意入力・切り替え・回復を、回路が自ら生成したとはしない。

## 6. 人の聴覚課題：今回追加する機能

主評価は**妨害後の目標音の聞き分け**。既存回路の再現範囲を固定し、その外側の課題・判断・回復・修飾を分ける。

| 達成 | ID | 項目 | 達成を判断する範囲 | 参考情報 |
| --- | --- | --- | --- | --- |
| ☐ | H-N01 | 課題用音入力・接続adapter | 目標・競合・妨害音、SNR、時間配置、回路への変換。既存末梢モデルは別の既存部品として出典管理 | AIM公式例から追加・変更した部分を特定 |
| ☐ | H-N02 | 神経出力→回答 | 判断蓄積器等の出典・接続・閾値。正解ラベルを直接入力しない | 実装状況未確認 |
| ☐ | H-N03 | 正答率・反応時間 | 回答時刻・未回答・誤答・試行分割を定義して神経出力から評価 | 神経選択性だけで行動成績改善としない |
| ☐ | H-N04 | 妨害の影響の分離 | 音響的マスキング、注意捕捉、判断への干渉を区別 | 基盤の競合音処理と課題の追加条件を分ける |
| ☐ | H-N05 | 妨害後の回復 | 目標表現と成績がどう戻るかを時間軸で評価 | 外部指定回復波形と回路による生成を区別 |
| ☐ | H-N06 | LC–NE／ACh等の機構追加 | 必要な系から活動・放出代理・受容体型作用・作用先・時間変化を接続 | AlKilany generic modulator variantsのみ。LC–NE/ACh機構・AIM接続ではない |
| ☐ | H-N07 | 修飾機構の寄与・介入予測 | OFF/ONで神経表現・正答率・反応時間・回復を比較。実測介入比較は別記 | 雑音耐性や回復改善を評価する研究項目 |
| ☐ | H-N08 | 調節方策を獲得する学習〔将来〕 | 経験で調節のタイミング・対象が変わるか | 今回の棚卸しで新規実装しない |

既存の末梢モデル・判断モデルを採用する場合、モデル自体の発明と独自の接続adapterを分ける。AIMにない判断・回復機構を、AIM公式実装に含まれるように表示しない。

## 7. 共通基盤と検証

| 達成 | ID | 項目 | 確認すること |
| --- | --- | --- | --- |
| ☑ | C-01 | 基盤と論文別モジュールの分離 | 基盤単独で動き、追加の名前・版・作用先が明示される | baseline entryとProject moduleを分離 |
| ☐ | C-02 | OFFとゲイン0 | historical component OFF/gain0 checksあり。relocation regression/integrated OFF equivalenceは未実行 |
| ☑ | C-03 | 独立実行・経路 | 線虫・人が不要な相互依存を持たず、外部CWDから実行できる | worm launcherとAlKilany CLIの外部CWD確認履歴あり。odor/food relocation再実行は未実施 |
| ☑ | C-04 | 保存・再解析・方向定義 | 入力・seed・状態・solver・時計、固定初期軸と現在軸、身体点平均と質量COMを区別 | manifest・paired metrics・current-axis CSVで双方を区別 |
| ☑ | C-05 | 単位・観測・生物学的検証の記録 | native・無次元・物理単位、活動と観測量、校正・実測比較の有無を正しく管理 | proxy・uncalibrated・生物学的未検証・大きなVを明記 |
| ☑ | C-06 | 計算精度の確認範囲 | 確認・未確認・失敗を記録。厳密60秒の完走を一律ゲートにしない | 標準60秒完了、厳密失敗履歴、08-5精度not_runを記録 |
| ☑ | C-07 | 編集前保全・Git | 未コミット内容も実バイト退避。.venv・原本・旧出力・無関係な変更を保持 | チェックリスト・関連文書の事前バイトbackupを照合。過去README喪失制約も保持 |
| ☑ | C-08 | AlKilany等の参照SNN | 独立した比較・教師モデルとして所在と確認範囲を記録。線虫やAIMへの接続なしに統合済みとしない | package provenance、import/CLI/gain-zero境界を記録し、AIMと区別 |

C-05/C-06は記録の監査であり、校正・生物学的妥当性・収束が全て証明済みという印ではない。証拠と限界を`verification`／`limitations`へ明記する。

## 8. 今回Codexに行わせる確認・最小実装

- [x] A-01：全IDのコード・設定・出力を棚卸しし、監査CSVを記入する。
- [x] A-02：W-B06と08-5の方向指標を照合し、第3seedも既存NPZから再解析する。
- [x] A-03：公式の回避・旋回と、追加する環境依存回避を文書上で区分する。
- [x] A-04：人の既存コードをH-B／H-Nへ対応づけ、ないものは未実装と記録する。
- [x] A-05：証拠不足の既存入口だけ、必要最小限の短い確認を行う。
- [x] A-06：本書、能力表、基盤状態、READMEの結論をそろえる。
- [x] A-07：未達・未評価・次の最小作業を報告し、関係する変更をローカルコミットする。
- [x] W-B07：公式gentle anterior presetを採用Cook/PPCで実行。2026-12-03には非重複前進開始A/B/Cを同一初期状態で比較し、時刻移動条件の短い後退を確認。公式タイミング再現とは区別。
- [x] W-B08：2026-12-03に開始入力終了後のALML元波形をALML/R+AVMへ与える派生条件を実行し、短い後退を確認。AVM写像仮定がありofficial full reproductionとは区別。以前の重複2秒平坦pulse結果は履歴として保持。
- [x] W-B09：左右同時RIV刺激の後退を維持し、開始入力後のRIVL-only/RIVR-only派生比較を追加。両片側条件で後退しbearingは同方向、横旋回は未確認。official mappingではない。
- [x] W-N02：q→ASH電流→Cook入力のON/G=0を同seedで短時間実行する。
- [x] W-N03：current unsmoothed body stateを読む0.01 s field hookをCook/PPCへ接続し、G=0/G=5を実行。閉ループ接続は達成、最小回避傾向は未達。

### 08-7：追加知見モジュールの統合比較（2026-12-03）

| 判定 | 条件 | 最小応答・経路差 | 公式条件の再現・限界 |
|---|---|---|---|
| ☑ | A frontend ON / M1 OFF / M3 OFF | 22 s、seed 8202027、同一初期状態・入力・場でB–Dの対照として実行。8–22 sの累積q曝露7.983、頭部q 0.515→0.457 | 派生場配置。公式例の完全再現ではない |
| ☑ | B frontend ON / M1 ON / M3 OFF | ASH→AIB既存辺を1回置換し、受容体状態・置換電流の変化を保存。累積曝露10.965、Aより増加 | GLR写像の忌避物質への適用・パラメーターは仮定。忌避寄与なし |
| ☑ | C frontend ON / M1 OFF / M3 ON | SAA差→SMD電流を接続。評価窓の最大約1.3×10⁻⁵ pA/cell、筋活動はAとほぼ同じ | 瞬時signed mappingとgainは仮定。行動差は小さい |
| ☑ | D frontend ON / M1 ON / M3 ON | 両作用経路を同時接続。累積曝露11.048、低q移動・曝露抑制は見られない | 1 seedの条件内観測。生理学的校正・完全再現ではない |
| △ | 全条件の行動評価 | 現在体軸後退、頭部q、累積曝露、q≥0.5滞在率、体軸角、GIFを比較。すべての条件で短い後退があり刺激誘発とは言えない。回避行動は未達 | 次候補は、匂い誘導性再配向の時間系列（反転後の旋回方向・振幅選択）。M3の根拠なしgain探索はしない |

比較と出力生成: `experiments/worm/_historical/run_08_7_integrated_avoidance.py`。manifest、条件別run、代表神経・筋・身体CSV、等縮尺GIFは`results/08-7_integrated_avoidance_20261203/`。

### 08-8：不足機構候補の追加と行動比較（2026-12-03）

| 判定 | 作業 | 最小応答・経路差 | 条件の再現・限界 |
|---|---|---|---|
| ☑ | 08-7保存出力からM1/M3の作用段階を確認 | M1差はASH→AIB受容体応答/AIB電位から始まり、後段ゲート・筋差は小さい。曝露差は序盤の軸速度差に先行されず、後の軌跡で拡大。M3のSAA左右差と生成電流が小さく、作用先・行動の有効性を十分試せていない | M1曝露増加は当該条件での観測で機構一般の否定ではない。M3も「機構不適切」と判定しない |
| ☑ | Tanimoto 2017のAWB低下応答候補をCook/PPCへ接続 | ライブqの増減とASH電流が更新され、保存式との電流残差0。AWB電流を膜RHSへ渡す実装漏れを修正し、補正後の同一状態比較でAWBのV/Vthは上昇したがV−Vth・gate差は小さい。RIAL/RIVまでの差はさらに縮小。RIVへ直接外部入力なし | connectome上はASH/AWB→RIA→RIV経路あり。辺ごとの化学電流は未保存で、閾値追従と辺ごとの減衰・相殺は未分離。tauは原著範囲、q→Ca状態・pA gain・物質対応は仮定 |
| ☑ | A対Eの統合比較（補正後） | seed 8202027、22秒。Aは08-7保存出力を再利用、EはAWB膜RHS接続を修正して再実行。qの変化、ASH電流式、AWB作用、行動指標を評価。曝露はEで増え、忌避全体は未達 | 旧runs/E・E_seed8202028は膜RHS未接続のため有効比較から除外。補正後は有効な1 seedのみ。GIFは補正後A/E。 |

報告・データ・動画・manifestは`results/08-8_temporal_odor_20261203/`。論文根拠はTanimoto et al. 2017, eLife 6:e21629。補正前のAWB電流は閾値計算には使われたがPPC膜RHSに渡っておらず、そのrunと同じ実装のseed 8202028はAWB接続効果の根拠から除外。補正後runはseed 8202027の1組で、追加seedによる確認は未実施。旧出力・ログはruns内に保持。

#### 08-8 感覚倍率診断とAWB強度応答の追加比較（2026-12-03）

| 判定 | 作業 | 最小応答の確認 | 公式条件の再現・限界 |
|---|---|---|---|
| ☑ | 保存感覚波形の1×/100×/500×診断 | 同一seed・初期状態hash・前進入力・標準solver・閾値includeでASHまたはAWBだけを倍率変更。感覚電流配列は指定倍率に一致。100×/500×でV−Vth・経路電流・運動出力まで差が届く一方、差は各段で小さくなり、筋力は6000上限 | 固定q/ASH波形再生のため行動・曝露比較ではない。倍率は診断条件で生理学的較正ではない |
| ☑ | 閾値include/exclude既存比較の再利用 | 同一保存I_sensを神経RHSへ加えたままVth計算だけを変更。ASHL V−Vth RMS差0.808mV、AIBR 0.0362mV、RIAL 0.0112mV、RIVL 0.0153mV | 08-6の既存2秒診断を再利用。閾値方針の生理学的妥当性は判定しない |
| ☑ | Cheng et al. 2021 AWB逆極性強度応答仮説を追加・接続 | AWBL/Rへqごとの符号付き電流を毎PPC stepで加算し、膜RHS・Vth双方と選定edge/細胞電流を記録。修正版ではAWBLのVとVth変化がほぼ一致してV−Vthが小さく、gate/辺電流・RIV差へ段階的に減衰 | seed8202027・22秒OFF/ONは初期状態/入力hash一致。ONで曝露は低下せず（8–22秒7.987→9.658q·s）、前後速度差も小さい。忌避未達。IAA→W-N03一般化・q閾値・傾き・5pAは仮定。初回RHS未接続runは無効印を付けて保持 |

出力: `results/08-8_sensory_gain_diagnostic_20261203/`と`results/08-8_awb_intensity_module_20261203/`。出典モジュール登録は`module/worm/Cheng_2021_AWB_Intensity_Transduction/`。最初に追加確認する箇所は、固定したAWB電流を膜RHSへ保ったままVth算入だけを変えた比較。結果から閾値追従を分けた上で、AWB→RIA/RIVのCook gate/辺電流写像を次に検討する。忌避行動の完成・公式IAA/W-N03実験の完全再現・生理学的校正は未達。

### 08-9 公式直接刺激と感覚経路統合（2026-12-04）

Kim et al. Fig. 3/5/6の刺激例とpresetを採用Cook/PPC上で確認し、前進・後退・旋回を別々に評価した。細胞名はmodWorm台帳のindexに解決し、論文で明記された数値・時刻とローカル派生仮定を分離した。seed 8202027、標準許容差、14条件完走。GPUはH100 CUDAの軌跡指標計算に使用し、CPU参照値との差は最大2.57e−13。元の神経・身体solverはCPU。

- RIV pulseでは12–15秒に刺激中の後退が対照前進と異なったが、体軸方向変化は約0.60°で旋回・90°転換は未確認。
- timed ALM/AVM条件は刺激中・刺激後とも対照より後退が強まらず、回避反応未達。正確な公式入力写像が公開例から確定しない条件は派生条件として扱う。
- Fig.3系列と4種touch presetを実行したが、期待方向と一致しない条件があり、強い電位・筋力上限到達も解釈を制約する。
- W-N03場OFF/ASH→AVA接続ONの1×累積曝露は7.983から9.244 q·sへ増加。500×では0.3517 q·sだが未校正の感度診断で、生理学的根拠ではない。忌避未達。

3ファイル成果物は`results/08-9_direct_stimuli_sensory_path_20261203_retry1/`。初回の失敗試行は、感覚場のない条件へ場専用経路記録を要求していたrunner不整合による。フラグを感覚条件だけに限定して再実行した14条件を結論に採用。W-N02最小達成は維持し、再実行なし。

### 08-10 公式神経刺激表の10 ms確認（2026-12-04）

08-9で動画用2 fps出力しか残っていなかった直接刺激項目を、既存のraw 10 ms出力で再解析し、不足した9条件をseed 8202027・標準許容差・CPUのCook/PPCで実行した。初回評価の後、全11条件の運動値を同じ式で再計算した。頭尾向きはphi0、前進向きはphi0+180°と明記し、COM差分を前進軸へ投影して前後を評価。接触4条件は入力配列の厳密な非ゼロ終端（gentle anterior 11.53秒、harsh anterior 13.23秒等）まで集計窓を修正した。方向判定はgentle posteriorとharsh anteriorが部分一致、gentle anteriorとharsh posteriorは期待方向を再現せず。Fig. 3の前進・後退開始条件も期待する向きの運動を明確に再現せず。

Fig. 6Aは刺激前5–6秒にすでに後退していたため、前進中回避条件の評価要件を満たさず、公式の誘発反応は確認できない。RIV条件と再利用対照は刺激前にPLM入力と24体節角が完全一致したが、旧保存軸には最大34.846°差があり、phi0由来共通軸へ直した後もCOM変位は最大0.02384 native unit、統一速度差は最大0.1101 BL/s残った。従ってRIVの刺激効果はこの対照から確定しない。Fig. 3のASK/AWC/AIB群は派生した左右・時刻条件で進路差を示したが、公式条件・旋回とは判定しない。PVC単独の数値例は確認できなかった。新規manifest/全NPZは一時領域後処理で保持されなかったため、全判定元となる19,306件の10 ms時系列、対象細胞別入力電流、solver設定をCSV/reportへ残し、欠けたhash制約も報告。

結果は[`08-10 公式刺激表`](../../results/official_stimulus_table_20261204/report.md)、同じ場所の`data.csv`と`result.gif`。GIFは全比較を同一縮尺・10 fpsで表示し、各パネルのタイトルに項目名と刺激対象を記載。08-9の感覚経路/W-N02結果は変更せず再実行もしない。

### 08-11 公式notebook経路でCook/PPC刺激確認（2026-12-04）

- [x] 公式notebook 1.4の実行経路を使い、Cook接続を設定してFig. 3Eの前進・移行・後退位相と4種の公式touch presetをseed 8202027・標準許容差・CPUで実行。追加生理機構・場・外力はOFF。Julia launcher、標準許容差、入力列、初期状態hashをmanifestへ保存。
- [x] 24点の未平滑化身体座標、頭部前方軸（先頭体節角+180°）、COM差分からの現在体軸速度を共通解析として保存。旧runnerにFig. 3同条件の比較系列がないため数値比較はせず、touch既存系列のみ可能な窓で併記。
- [ ] Fig. 3E前進位相は後退方向、後退位相はほぼ静止。前進・後退開始の公式動作は再現せず。Gentle posteriorとharsh anterior touchのみ方向部分確認。他2 touch presetは期待方向を再現せず。
- [ ] Fig. 6 timed avoidance、RIV旋回、ASK/AWC/AIB旋回は、公式入力の波形・時刻・左右写像を確定できず未実行。派生入力で公式再現を装っていない。

結果は[`08-11 公式notebook Cook/PPC`](../../results/08-11_official_notebook_cook_20261204/report.md)、同じ場所の`data.csv`と`result.gif`。GIFは共通座標範囲・10 fpsで、タイトルに項目名と刺激対象を日本語表示。CSVには10 ms時系列と実入力、初期状態・設定を保存。

### 08-12 公式notebook Cook/PPCのGPU solver比較（2026-12-04）

- [x] H100 GPUでFig. 3Eの三位相と公式touch preset 4条件を実行。08-11 CPU出力とseed・初期状態hash・実入力hashを全6条件で一致させた。Julia 1.13.1、CUDA runtime 13.1.0、seed 8202027、標準許容差。
- [x] CUDA adapterの実行不整合を修正：PPC呼出し前にCUDAをロードし、GPU RHSが使用する数値配列だけをdeviceへ転送。元のCook接続・神経/筋/身体/PPC方程式・係数は変更していない。
- [ ] GPU variantでもFig. 3前進位相は後退方向（−0.10802 BL/s）、後退位相はほぼ静止（+0.00052 BL/s）。開始運動は未再現。Gentle posteriorとharsh anteriorは方向のみ部分確認、gentle anteriorは不一致。Harsh posteriorはCPU −0.03006 / GPU +0.13270 BL/sと符号が変わり、積分器/backend依存が大きい。
- [ ] GPU neural Tsit5は公式notebookのCPU CVODE_BDFと異なる派生solver。生理機構・接続・係数の不整合修正は行っていない。強い非生理的電位値・筋活動飽和域もあり、行動妥当性は未確立。Fig. 6A、RIV旋回、ASK/AWC/AIBの公式入力条件は未確定のため未実行。

GPU実行とCPU比較の証拠（10 ms時系列・実入力・初期状態・manifest情報）および日本語タイトル/10 fps GIFは[`08-12 GPU比較`](../../results/公式刺激の運動確認/)に保存。公式刺激表はGPU variantの結果で上書きせず、CPU結果とのsolver比較を追補した。

### 08-13 公式刺激情報を固定したユーザー指定派生条件（2026-12-04）

- [x] ALM/AVM回避、RIV反復刺激、ASK/AWC/AIB刺激を、各matched controlと同一seed 8202027・同一初期状態hashでH100/GPU経路にて実行。全6条件完走。神経ODEはCUDA Tsit5、身体ODEとPPC結合更新はCPU。CPU比較runは追加していない。
- [x] Fig. 6A派生入力：公式gentle posterior presetへALML/R各6.8 nA、AVM 3 nAの矩形6–8 sを加算。刺激前5–6 sは対照/刺激とも+0.1284 BL/s。6–8 sは対照+0.1677、刺激−0.0200 BL/s、後退率0.035→0.610。短い停止/反転応答を確認し、その後は前進へ復帰。Preset非ゼロ終端6.75 sとの時間重複は0.75 sだが対象セル列は異なる。
- [x] RIV派生入力：同presetへRIVL/R各2.7 nAを8–11/14–17/20–23 sに加算。各pulse中の速度は対照+0.1809/+0.2033/+0.1766に対し+0.1095/+0.0240/+0.1317 BL/s。1回目後11–14 sは短い後退−0.0405、対照+0.2065 BL/s。刺激中は平均前進を保ったが、頭部向きは対照と異なり90°旋回・一貫した腹側屈曲は未確認。
- [x] ASK/AWC/AIB派生入力：PLM/AVB前進開始にASK/AWC/AIB両側の指定振幅stepを0–10 s追加。入力中平均速度は−0.1080から+0.2028 BL/sへ、頭部前方軸変化は−66.3°から+88.0°へ変化。移動/進路応答は確認したが、完全な旋回とは判定しない。
- [ ] これらは公式資料から未確定の波形・位相・振幅を補う今回の派生条件であり、公式Fig. 6A/6Bや旋回の完全再現ではない。ALM/AVM条件の最大記録神経|V|は16,585 mV、筋活動はほぼ1・力はnative scale約6,000に達するため生理学的振幅の解釈は制限される。

比較report・10 ms全時系列・日本語タイトル10 fps GIFは[`08-13 派生刺激比較`](../../results/仮定刺激の運動確認/)。入力profileは`module/worm/ModWorm_Official_Neural_Stimuli/`へ記録し、条件は`design/worm/README.md`の仮定条件表へ反映。

### 08-6補足：診断・候補モジュール（2026-12-03）

| 判定 | 作業 | 最小応答の確認 | 公式条件の再現・統合 |
|---|---|---|---|
| △ | V1 刺激と初期過渡の分離 | seed 8202027・初期状態hash一致の4秒pairを現在体軸で比較。touch armはgentle posterior preset先頭4秒の派生条件 | 起動・solver・保存まで完了。ただしtouchで最大電位5760.56 mV、筋力6000 native capに達し、運動の生理学的解釈はできない。公式preset全体の再現ではない |
| ☑ | V2 W-N03伝達診断 | 同一保存I_sensのinclude/excludeを2秒比較。入力配列は完全一致。ASH/AIB等のV/Vth/gate、筋、速度をdata.csvに記録 | Vth計算への算入だけを変える診断比較。閾値への感覚電流反映はモデル診断であり生理学的妥当性の証明ではない |
| ☑ | V3 濃度レベル・変化・履歴 | q一定/増加/低下を分けて感覚adapterの履歴状態と電流を実行。現行状態は低域フィルタ履歴で、符号付きdq/dtは入力されない | 独立部品確認。位置更新・環境閉ループ・回避の再現ではない |
| △ | M1 GLR-1/GLR-5→AIB | ASH→AIB既存edgeを置換するoptional adapterを接続し、同一初期状態・入力で4秒OFF/ON | AIB receptor状態に差は届くが1–3秒体軸速度は−0.31047/−0.31064 L/sでほぼ同じ。受容体写像・閾値・kineticsは仮定、Zouのキニーネ文脈を越えた妥当性未確認 |
| △ | M2 RIM/tyramine/TYRA-2→ASH | Cookの記録済みRIM gateを独立moduleへ入力しdeprivation proxy 0/1を投影 | food odor＋高浸透圧の条件がなく、Cook/W-N03へ接続せず。式・尺度は仮定で論文モデル再現ではない |
| △ | Florman 2022 mechanical escape | RIM/AVA由来状態からAVB入力と筋力係数へoptional作用を追加し、同一touch-prefixでOFF/ON | 経路と状態更新は確認。基準touch runが5760.56 mV・筋力capのため行動効果は評価不能。受容体詳細と作用尺度は未実装/仮定 |
| △ | M3 Kramer由来観測＋局所作用仮説 | observerを保持し、live SAAD−SAAV gate差からSMDD/SMDVへ反対符号の5 pA尺度電流をCook RHS/Vthへ接続。4秒OFF/ON | 実測最大0.00273 pA/cell、運動差小。論文はSAA/SMD役割を支持するがこの直接写像・gainは指定しない派生仮説。旋回・忌避は未確認 |
| △ | 08-6最小統合 | Julia起動を修復し、touch/no-touch、保存感覚電流の閾値include/exclude、M1/M3、Flormanの短時間比較とGhosh独立projectionを記録 | 動作経路の接続確認まで。touch対照は数値異常、M1/M3効果は小さく、仮定の妥当性・公式例完全再現・W-N03忌避は未達 |

詳細は[`08-6統合結果`](../../results/08-6_integration_20261203/report.md)、統合データとGIFも同ディレクトリ。実行時設定は`results/08-6_diagnostics_20261203/manifest.json`。resultディレクトリはreport.md・data.csv・result.gifの3ファイル。runごとのtimeseriesとmanifestはintegration/に保持。

今回の実施結果は各項目の`results/W-*/handoff.md`に保存する。今回の5件以外の未チェック機能は本依頼の対象外とする。

2026-12-03追試では、前進開始preset配列の厳密な最終非ゼロが6.75 s（|I|>1e−9 pAは5.39 sまで）と確認された。A/B/Cを同一seed・同一初期状態hash・22 sで実行し、追加刺激を8 sに置いた。Aに対する追加入力との重複は0 sampleで、厳密なゼロ区間は1.24 s。Bは元のgentle anterior波形、CはALML元波形をALML/R・AVMへ与えた派生条件（AVM写像は仮定）で、両方とも8–9 sに短い現在体軸後退を確認。W-N03は再実行せず既存出力の伝達段階を解析し、回避行動は未確認のまま維持する。証拠は`results/W-B07B08/input_nonoverlap_20261203/`と`results/W-N03/transmission_analysis/`。

## 9. 旧作業番号との対応・履歴

| 旧番号 | 位置付け | 今後の参照先 |
| --- | --- | --- |
| 01〜02 | 旧Cook取込み・細胞台帳の実施履歴 | W-B02。公式補正後profileの証拠は別 |
| 03〜06 | 旧独自Juliaの神経・筋・身体・帰還の検査 | W-B03〜05の比較資料。公式Cookの成功へ転記しない |
| 07 | 匂い・ASH・仮置き操舵 | W-N01〜03 |
| 08 | 食物・NSM・修飾部品と行動案 | W-N04〜09 |
| 08-1〜08-3 | 旧モデル診断・参照比較・接続監査 | 履歴保持。化学電流V_postへの訂正を継承 |
| 08-4 | 基盤分離とCook構成確認 | W-B01〜05、C-01/C-03/C-07。READMEの未コミット内容喪失という制約を保持 |
| 08-5 | 標準条件の刺激対照 | W-B06/W-B10、C-04。現在体軸による再解析を反映 |
| 09 | 人の入力・末梢表現 | H-B02、H-N01 |
| 10 | AIM等の既存聴覚回路 | H-B01〜06 |
| 11 | 回答・反応時間 | H-N02〜03 |
| 12 | 妨害・回復・修飾 | H-N04〜07 |
| 13 | 独立実行・再現性・由来 | C-01〜08 |

全42 IDの既存監査は維持し、この5件の最小実装・実行結果をチェック表、監査CSV、能力表、状態JSON、個別handoffへ反映した。編集前ファイルはSHA-256照合済みで`/tmp/wb07-wb09-wn02-wn03-pre-edit-20261202/`へ退避した。未達項目は各handoffに証拠と次作業を記録した。

参照：[modWormの公式例](https://shlizee.github.io/modWorm/)、[原著](https://arxiv.org/abs/2504.18073)、[AIM原著](https://doi.org/10.1371/journal.pcbi.1009356)、[AIM公式コード](https://github.com/kfchou/AIM_network)。
