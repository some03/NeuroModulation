# H01: CARFACによる雑音中の純音検出

## 実施内容

採用基盤はGoogle CARFAC NumPy版 commit `80765d9732ba2752bdc1774bd4fe996523a47ad0`。全体テストの `test_whole_carfac_two_cap` を含む公式テスト群を、固定版のassertで実行した。課題runnerはCARFACの `run_segment` を呼び、mono 48 kHz、300 msの各trialで新しい `carfac_init` 状態を作る。IHC基準は `two_cap`。

刺激は1 kHz、100–200 ms、ピーク振幅0.1 CARFAC入力単位、両端5 ms raised-cosine ramp。入力値はPa・dB SPLに校正していない。雑音は零平均Gaussian白色雑音で、各trialの100–200 ms内の実現RMSからSNRを+10, 0, −10, −20 dBに設定した。同一seed・同一SNRのtone-present/absentは背景を共有し、混合波形は再正規化しない。条件にはtone-only、4種のnoise-only、無入力を含む。

基盤単独のOFFはCARFAC `two_cap`。ONは公式実装にある `two_cap_with_syn`（`IhcSynParams(do_syn=True)`）で、IHC–聴神経シナプス状態を有効化する。別のAGC・OHC調節・NAP雑音は加えていない。これは基盤に含まれる任意経路をH01へ接続した追加機構の比較であり、独自方程式の追加ではない。

各チャネルの特徴は、1 ms block-mean NAPの100–200 ms平均から50–100 ms平均を引いた量。0 dBのtemplate用32背景ペアでtoneあり/なし平均特徴の差を作りL2正規化。独立した0 dB閾値用32ペアでbalanced accuracy最大の閾値を一度選び、固定。評価は未使用64背景seed/SNRあたり（各背景でtoneあり/なし1試行）。信頼区間は背景seedを単位に10,000回bootstrap。読み出しは計算用yes/no観測者で、人間の意思決定回路ではない。

## 基盤単独・ON/OFF結果

| SNR | OFF hit | OFF false alarm | OFF BA (95% seed bootstrap CI) | OFF AUC | ON hit | ON false alarm | ON BA (95% seed bootstrap CI) | ON AUC | ON−OFF BA (paired 95% CI) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| +10 dB | 1.000 | 0.000 | 1.000 [1.000, 1.000] | 1.000 | 1.000 | 0.000 | 1.000 [1.000, 1.000] | 1.000 | 0.000 [0.000, 0.000] |
| 0 dB | 1.000 | 0.000 | 1.000 [1.000, 1.000] | 1.000 | 1.000 | 0.000 | 1.000 [1.000, 1.000] | 1.000 | 0.000 [0.000, 0.000] |
| −10 dB | 0.219 | 0.000 | 0.609 [0.563, 0.664] | 1.000 | 0.250 | 0.000 | 0.625 [0.570, 0.680] | 1.000 | +0.016 [−0.016, +0.047] |
| −20 dB | 0.000 | 0.000 | 0.500 [0.500, 0.500] | 0.848 | 0.000 | 0.000 | 0.500 [0.500, 0.500] | 0.841 | 0.000 [0.000, 0.000] |

Each evaluation cell has 64 matched background pairs. Input audit found 640 OFF/ON input records with identical SHA-256 hashes. At −10 dB synapse ON increases BA by 1.6 percentage points, but the paired CI spans zero. At −20 dB BA is chance for both, although AUC remains above 0.5. The tone-only and no-input controls give, respectively, nonzero and numerically near-zero NAP feature; noise-only outputs and all per-channel control summaries are in `condition_controls.json`.

![Fixed-observer detection by SNR](detection_by_snr.png)

## 経路・作用量の診断

CARFAC returns BM, NAP, OHC state proxy (`seg_ohc`) and AGC feedback proxy (`seg_agc`). For matched 0 dB evaluation seed 30000, tone-absent trials, enabling the synapse changes mean absolute BM by 0.0159 (relative L2 difference 0.191), NAP by 0.1906 (relative L2 0.375), OHC state by 0.884 (relative L2 0.218), AGC feedback by 0.00855 (relative L2 0.119), and final AGC memory by 0.0210 (relative L2 0.159). The corresponding tone-present NAP relative L2 difference is 0.374. This shows the optional synapse output reaches NAP and, through CARFAC's existing closed AGC loop, changes later cochlear state; it is not an isolated NAP-only readout perturbation. The meaning/units of these CARFAC internal proxies are model-specific, not direct human neural measurements.

At −10 dB the output reaches the score: held-out hit rate changes 0.219→0.250 with no false alarms in either arm. That small difference is uncertain. At −20 dB the fixed 0 dB threshold produces all misses despite AUC 0.84, so the fixed-threshold task output loses usable ranking information. The score ranking retains some separation, while threshold transfer from 0 dB is insufficient. This supports a readout/threshold-generalization diagnosis at −20 dB; it does not establish that the cochlear representation is biologically adequate. The evaluation scores must not be used to retune the primary threshold.

## 選定した機構と重複確認

Primary sources describe rapid/short-term adaptation at the IHC–auditory-nerve synapse, with sensitivity depending on stimulus level, duration and prior activity ([Zhang & Carney 2005](https://www.urmc.rochester.edu/MediaLibraries/URMCMedia/labs/carney-lab/documents/articles/ZhangCarney-JASA-2005.pdf)). The CARFAC release provides an optional IHC-synapse path and uses it here rather than adding another free-running gain or adaptation filter ([CARFAC NumPy source, pinned commit](https://github.com/google/carfac/blob/80765d9732ba2752bdc1774bd4fe996523a47ad0/python/src/carfac/np/carfac.py)). Existing OHC compression and four-stage AGC remain active and identical by configuration; no second AGC or presumed MOC efferent loop was introduced. Synapse parameters are those of the upstream implementation and are not listener-calibrated. Detailed provenance and assumptions: `module.json` and `module/human/CARFAC_IHC_AN_Synapse/README.md`.

## 次の検証

1. Keep the held-out score data sealed from tuning; create a new training/calibration seed set spanning multiple SNRs, choose one global threshold there, then evaluate on fresh seeds. This directly tests the threshold-transfer failure without adding physiology.
2. If a physiologic extension is still warranted, compare source-supported low-/high-spontaneous-rate auditory-nerve populations or explicit synapse variants as separate mechanisms. First audit the exact CARFAC `IhcSynParams` classes and do not infer distinct human fiber populations from channel count alone. Require matched OFF/ON inputs and report NAP and decision metrics separately.
3. Do not add another generic adaptation/AGC layer until its state and timescale are distinguished from CARFAC's existing OHC/AGC and enabled synapse dynamics.

## 再実行

```sh
CARFAC_SRC=/tmp/h01/carfac/python/src /tmp/h01/venv/bin/python \
  module/human/CARFAC_IHC_AN_Synapse/src/run_h01.py
/tmp/h01/venv/bin/python module/human/CARFAC_IHC_AN_Synapse/src/summarize_h01.py
```

Full per-trial scores and feature vectors: `trial_scores.csv`, `observer_off.npz`, `observer_on.npz`. Full 1 kHz block-mean responses for four matched input cases: `paired_stage_traces.npz`. Input hashes and per-run assignment: `run_inputs.csv`, `input_pair_audit.json`. Baseline controls: `condition_controls.json`. Run settings and dependency versions: `manifest.json`.

## 状態と限界

- Official CARFAC test coverage: `test_whole_carfac_two_cap` and the full NumPy test module were run; no failing test was observed.
- Baseline tone-in-noise and matched synapse OFF/ON evaluation: complete for the specified synthetic conditions.
- Human psychophysical reproduction, physical sound-level calibration, individual variability, multiple auditory-nerve fiber populations, central decision circuitry and reaction time: not evaluated.
- ISETBio/visual processing: deferred and untouched by this auditory task.
