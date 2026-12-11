# 公式modWorm Cook/PPC刺激確認：GPU solver比較

## 実行構成と出典

実行の基準は公式[modWorm repository](https://github.com/shlizee/modWorm)のnotebook 1.4「Custom start (Full model)」と[原著](https://arxiv.org/abs/2504.18073)（参照snapshot commit `10912b4e09c72ba3430573f0b93a48c6e86b5614`）。notebookのcell 4/6/8/10/11/13/15に従い、PPC classを初期化し、Cook接続へ差し替え、conductance 0.1、公式極性map、linear Vth、viscosity 0.001を適用した。追加生理機構、場、外力、FSM、直接操舵はOFF。

GPU比較はSlurm job `455119`、`cc25gpu00`、NVIDIA H100 NVL、driver 590.48.01、CUDA runtime 13.1.0、Julia 1.13.1で実行。seed 8202027、dt 0.01 s、neural rtol/atol 5e−6/1e−3、body rtol/atol 2.5e−6/1e−3。Julia CUDA runtimeがログインノードでdriverを検出できなかったため、CUDA 13.1 artifact preferenceを用いた。

08-11のCPU基準（neural CVODE_BDF、body Tsit5）と、今回のGPU variant（neural CUDA Tsit5、body CPU Tsit5）を比較した。全6条件で入力SHA256と初期状態SHA256が一致する。Vthは全記録細胞・全時刻でCPU/GPU差が0だった。Cook接続・入力・Vth計算・神経/筋/身体の式は変えていない。したがってGPU variantは公式notebookのsolver完全再現ではなく、積分器を変えた比較条件として扱う。

GPU adapterを実行する際、CUDAをコンパイル済みPPC関数の呼出し前にロードするようrunnerを修正した。また既存adapterが補間器を含む全neuron NamedTupleをdevice配列化して失敗していたため、神経RHSが使う数値配列だけをGPUへ渡すようにした。これはCUDA接続の修正であり、細胞係数や生理機構の調整ではない。

## 窓別の運動

速度は未平滑化24 body-point座標から作ったCOM proxyを、各時点の頭部前方軸（`phi[:,0] + pi`）へ投影し、body lengthで正規化した現在体軸速度。正が前進、負が後退。CPU列は08-11の同一seed・同一入力出力。

| 条件/窓 | GPU variant | CPU CVODE_BDF | 観測 |
|---|---:|---:|---|
| Fig. 3E 前進 [0,10) | −0.10802 BL/s | −0.10479 BL/s | 両方とも後退方向。前進開始を再現せず |
| Fig. 3E 移行 [10,15) | +0.15124 BL/s | +0.15649 BL/s | 両方とも前進方向の移行区間 |
| Fig. 3E 後退 [15,25) | +0.00052 BL/s | −0.00251 BL/s | 両方ほぼ静止。後退開始を確認せず |
| Gentle posterior / PLML/R | +0.10950 BL/s | +0.05857 BL/s | 方向のみ部分確認 |
| Gentle anterior / ALML/R+AVM | +0.05033 BL/s | +0.06439 BL/s | どちらも前進方向で、後退を再現せず |
| Harsh posterior / PVD+PDE | +0.13270 BL/s | −0.03006 BL/s | solver間で速度符号が変化。安定した方向確認ではない |
| Harsh anterior / FLP+ADE+BDU+SDQR | −0.04305 BL/s | −0.06136 BL/s | 方向のみ部分確認 |

両runは初期状態・刺激配列が同一だが、Harsh posteriorでCPU/GPUの体軸速度が逆符号になった。速度差の最大絶対値は0.357 BL/s、24点座標からのCOM位置差は最大47.30 native unit。体軸向きの円周差も最大111.45°に達したため、GPU版の行動を公式CPU結果の再現とはみなせない。

## 差が縮む段階と解釈

入力・初期状態・Vthは一致する一方、神経ODEの積分値に差が蓄積し、筋活動・身体軌跡・現在体軸速度の差へ伝わった。Harsh posteriorでは代表記録神経の最大|V|がCPU 48,623 mV、GPU 48,623 mVに達し、他の刺激条件も数千〜数万mVの|V|を含む。CPU/GPU間でVの最大差は同条件の下流応答が大きく異なる場合がある。これは閾値や外部入力配列の差ではなく、solver方式と強い非線形な下流応答への感度を疑う材料である。原因をsolverだけに確定はできない。

公式の筋式は`activity = (15*calcium)^2/(1+(15*calcium)^2)`、`force = 6000 * activity`。従って6000はスケール係数で、forceの上限値ではない。保存系列では筋活動が1へ近づき、力も6000へ近づく標本が多数ある。高い神経電位と筋活動の飽和域があるため、単一seedの運動方向を生理学的な機能確認とは解釈しない。

現時点で出典に基づく根拠がある修正はGPU adapterのCUDA初期化・配列転送不整合に限られる。係数、符号、閾値式を期待動作へ合わせて変更していない。公式CPU Cook/PPCでもFig. 3E前進開始は未達、後退開始はほぼ静止。公式動作との不一致は残る。

## 条件未確定・保存物

Fig. 6A、RIV旋回、ASK/AWC/AIBの正確な刺激波形・時刻・左右配置は参照notebook/presetから確定できず、実行していない。独自の波形・時刻を公式条件とはしていない。

`data.csv`には全6 runの実入力、10 ms電位・閾値・ゲート、筋入力/活動/力、未平滑化座標、初期状態、設定、Cook接続hashを保存。`result.gif`は同じ座標範囲・10 fpsで、項目と刺激対象を日本語タイトル表示する。出力は本report、`data.csv`、`result.gif`の3ファイル。
