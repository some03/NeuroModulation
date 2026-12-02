# 08-5 引継ぎ：標準許容差でのCook刺激対照

## 決めたこと

- 対象は `worm_modworm_cook_1_0_42_ppc_v1`（upstream modWorm commit `10912b4e09c72ba3430573f0b93a48c6e86b5614`）の `official_components_composed_profile`。
- 公式notebook由来の標準許容差を使った。神経CVODE_BDFはrtol `5e-6` / atol `1e-3`、身体Tsit5はrtol `2.5e-6` / atol `1e-3`、保存・結合刻みは`0.01 s`。Cook補正、神経・筋・身体、PPC、姿勢・環境、solver設定は両条件で共通。
- 同じseedを別プロセスへ与え、条件間の動的初期状態（V、synaptic gate、身体phi、位置）を一致させた。seedは8202026、8202027、8202028。
- 08-4のseed 8202026 touch 60秒出力を再利用し、新規5本（seed 8202026 no-inputと、seed 8202027/8202028の両条件）を標準条件で実行。合計6本すべて60秒完走。厳密許容差60秒・補助精度比較は実施していない。
- touchは既存のgentle posterior-touch入力を維持した。非ゼロは2細胞、時刻0.00–6.75秒、計1,352 cell-time要素で、以後は刺激を延長していない。no-inputの外部電流は全区間ゼロ。

## 理由と結果

全3 seedで初期V、gate、phiと時刻格子が完全一致し、同じソース、許容差、身体、帰還設定を確認した。解析では条件間で共通の前進軸を、未平滑化の公式初期姿勢から一度だけ定義した。

COM相当値は出力形式に合わせ「192個の再サンプル身体点の単純平均」として扱った（質量重み付きCOMではない）。後半の平均身体点体軸速度（L/s）は次の通り。

| 区間 | no-input平均 | touch平均 | touch−no-input平均 | seed範囲（差） |
|---|---:|---:|---:|---:|
| 5–10 s | +0.1604 | +0.1202 | −0.0402 | −0.0447〜−0.0343 |
| 10–15 s | −0.2061 | +0.0500 | +0.2562 | +0.2530〜+0.2598 |
| 40–50 s | −0.0937 | −0.1298 | −0.0361 | −0.0379〜−0.0346 |
| 50–60 s | +0.0326 | −0.0342 | −0.0668 | −0.0879〜−0.0448 |
| 40–60 s | −0.0306 | −0.0820 | −0.0514 | −0.0618〜−0.0413 |

固定初期軸の指標では3 seedすべてでtouch/no-inputとも40–60秒の速度が負だったが、これは初期姿勢が向く世界座標軸への投影であり、現在の頭尾方向に対する前進・後退とは異なる。現在の身体軸を時点ごとに再計算して同じ区間を再解析すると、touchは+0.33087/+0.33499/+0.33858 L/s、no-inputは−0.41371/−0.41435/−0.41533 L/sだった。したがって、touch群では刺激終了後にも身体軸に沿う前進が観測され、no-input群では身体軸に沿う後退が観測された。固定軸投影の負値から前進なしとは結論できない。一方、身体軸に沿った速度は直進・旋回を区別せず、世界座標上の正味進捗や旋回分類、刺激終了後の運動維持の因果機序、生物学的妥当性を確立しない。方法とseed別値は[`current_axis_reanalysis.csv`](current_axis_reanalysis.csv)に保存した。touchは最初のパルス後も神経電位・筋活動指標に差を示す。0–5秒ではtouch群の電位p2p p95が全seedで約577 mV、最大絶対値は約5,760 mVだった。ピークは0.03秒、公式細胞順index 278（PLML）、外部入力約2,999 pAの時点で再現し、筋入力・力も大きい。値の大きさだけでは生理的異常や数値発散と断定しないが、単位・尺度の校正は未確認であり、生物学的妥当性は主張しない。0–5秒以後の神経電位p2p p95は約0.4–1.5 mV。筋活動p2p p95は両群ともほぼ1で飽和域にあり、追加校正が必要。少数seedの記述比較であり、統計的推論は行わない。

初期の保存x/y座標は上流postprocessorが時間軸にGaussian smoothingをかけるため、条件ごとのt=0座標はraw初期条件の比較に使えない。初期姿勢は公式の決定的構成（x0=y0=0、同一phi）と動的状態で確認した。Vth・導出筋入力は外部電流依存なので刺激条件でt=0から異なり得る。これは初期状態の不一致ではなく、刺激条件が変える代数的量である。

## 仮置き・未決定事項

- 「標準許容差」は固定commitにある公式notebook設定との照合に基づく。完全なnotebook実行の再現成功とは扱わない。
- Cook調整配列の単位・校正はupstreamにも明記がなく不明。
- 08-4で別途行った厳密許容差ジョブはCVODEの誤差テストに失敗して中断した。08-5の標準条件比較を止める理由にはせず、厳密60秒は再実行していない。
- 大きな数値を生理学的に妥当と認定していない。生物学的検証、長期数値収束、安定移動の機序は未確認。

## 成果物と再現

- [`manifest.json`](manifest.json)：6 run、入力・source、ハッシュ、再利用区分、実行時間。
- [`paired_metrics.csv`](paired_metrics.csv)：全seed・各5秒窓・後半窓の条件別指標と差。
- [`verification.json`](verification.json)：3 seedの初期条件・実行・結果確認。
- [`stimulus_control_summary.png`](stimulus_control_summary.png)：seed平均と範囲の記述図。
- [`profile_audit.md`](profile_audit.md)：公式構成との照合と不明点。
- [`pre_edit_backup_manifest.json`](pre_edit_backup_manifest.json)：編集前バイト保全のハッシュ一覧。退避実体は作業ホストの`/tmp/NeuroModulation-08-5-pre-edit-backup/`にあり、各SHA-256は一致確認済み。
- `fundamental/worm/analyze_stimulus_controls.py`と`aggregate_stimulus_controls.py`：paired解析・集計。

生のNPZはコミットせず、manifestに絶対パス、SHA-256、byte数を残す。runは`fundamental/worm/run.sh`で同じprofileを起動し、analysisは以下。

```bash
python fundamental/worm/analyze_stimulus_controls.py \
  --no-input <no-input-timeseries.npz> --touch <touch-timeseries.npz> \
  --no-input-manifest <no-input-run-manifest.json> --touch-manifest <touch-run-manifest.json> \
  --out analysis/seed<SEED>
python fundamental/worm/aggregate_stimulus_controls.py
```

各新規60秒runの壁時計時間は約323–648秒。関係する変更のみ`feature/fundamental`へローカルコミットし、pushはしない。


## 短い動作表示

[`paired_motion_seed8202026.gif`](paired_motion_seed8202026.gif) はseed 8202026の既存no-input/touch出力から作った約10秒の並列アニメーション（シミュレーション時刻0–12秒、173フレーム）。両パネルで同じ縮尺を使い、黄色点を頭部として表示する。touchは6.75秒で終了する。表示は保存済み身体座標（上流時間Gaussian smoothing済み）に基づくため、公式の動画例に似た姿勢表示ではあるが、追加の運動検証ではない。画面構成の参考：[modWorm locomotion scenarios](https://shlizee.github.io/modWorm/#locomotion-scenarios)。

再生成コマンド（feature branchのrepo rootから。入力NPZはmanifest記載の実行環境パス）：

```bash
python fundamental/worm/render_paired_motion.py \
  --no-input <no-input-timeseries.npz> --touch <touch-timeseries.npz> \
  --out results/locomotion08_5/paired_motion_seed8202026.gif --end-s 12 --fps 15
```


40–60秒の比較GIF [`paired_motion_seed8202026_40-60s.gif`](paired_motion_seed8202026_40-60s.gif) も作成した（287フレーム、再生約17秒）。この区間ではtouchパルスは終了済みであり、刺激後の身体姿勢とno-input対照の比較である。再生成時は`render_paired_motion.py`に`--start-s 40 --end-s 60`を渡す。
