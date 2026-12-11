# Matsumoto SMBD 位相接続修正 — seed 100

## 条件

Cook/modWorm GPU neural Tsit5 + CPU body/PPC、seed 100、120秒、dt=10 ms、frozen Vth。共通gentle posterior開始入力（hash 956d0b89d1f5bbccba1e0617d8d7ee0870ebd13fd2f8431c068d28633f487f54）、同一初期状態（hash 3b6b7a26dddfb8cd0dad5f194573e6cc39c489a626c1bb0bcd097700de05955c）、塩場normal=(-1,0), boundary=-1.33, width=2, scale=.3、q初期値 0.563684、NaCl初期値 59.552583 mM。直接操舵/FSM OFF。経験A=25 mM×60秒、B=100 mM×60秒（実効経験値は履歴状態計算の結果を別欄に表示）。A旧方式の既存出力を再利用し、他5条件をGPU実行。

## 修正と根拠

旧コードは世界座標の頭部角sin(phi)と瞬間-dC/dtを使うproxyだった。修正版はライブ未平滑化Cook座標から身体相対首角を算出し、原著Methodsのnose-to-80%-body、12区間、A/B/C幾何をCookの24 segment-centre点へ局所resampleして近似。角は符号付きatan2(cross(CB,BA),dot(CB,BA))、背側正・腹側負。Eq.2/3/11とTables 2/3の首応答、0.25秒遅延NaCl差、SMBD立ち上がり後0.385秒中心の因果Gaussian窓を反映。Cook先頭点を鼻先proxyとする近似、およびSMBD状態超過を0.05 pA/stateでSMBDL/Rへ加算する写像は実装仮定であり、生理電流の実測値ではない。SMBV刺激・操舵なし。

出典：Matsumoto et al., PNAS 2024, [本文・Methods・Figs. 3/5/6/7・Eqs. 2/3/11](https://pmc.ncbi.nlm.nih.gov/articles/PMC10835141/), [DOI](https://doi.org/10.1073/pnas.2310735121)。実験事実、モデル式、Cook移植仮定を分離。

## 統合結果

| 経験 | Matsumoto | 平均q | q<0.5 | 経験実効値 (mM) | 平均NaCl (mM) | 1秒軌跡方向変化累積 (°) | 経路/直線距離 | 体軸速度 (BL/s) | SMBD電流max (pA) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A 25 mM | off | 0.380 | 89.9% | 28.38 | 32.06 | 4452.8 | 33.37 | 0.1229 | 0 |
| A 25 mM | legacy | 0.580 | 23.9% | 28.38 | 62.01 | 3013.7 | 34.63 | 0.3351 | 11.136 |
| A 25 mM | relative_neck_v1 | 0.382 | 89.8% | 28.38 | 32.31 | 4896.1 | 41.80 | 0.1224 | 0.028864 |
| B 100 mM | off | 0.390 | 87.4% | 93.24 | 33.49 | 4378.8 | 36.25 | 0.1234 | 0 |
| B 100 mM | legacy | 0.390 | 87.4% | 93.24 | 33.49 | 4378.8 | 36.25 | 0.1234 | 10.49 |
| B 100 mM | relative_neck_v1 | 0.387 | 88.0% | 93.24 | 33.08 | 5288.8 | 52.97 | 0.1223 | 0.028463 |

修正版はA/BともOFFに近い低い電流（約0.028 pA）で、平均q・低濃度側滞在率・体軸速度もOFFとの差が小さい。今回の比較では塩選択の改善や周回の抑制は確認できない。旧方式はAで大きな電流（約11 pA）と運動差が出たが、Bでは電流が出ても運動指標がOFFと一致した。これは旧方式の効果が経験条件に依存した観測であり、修正版の局所効果を示す結果ではない。SMBDへの0.05 pA/state写像は未校正のため、電流量の生理的妥当性は未判定。

q<0.5は低濃度側の頭部滞在割合。累積方向変化はCOMの1秒中心差分から求めた軌跡接線の角変化、経路/直線距離は周回・蛇行のsummary proxyで、単独では旋回や塩選好を断定しない。NaCl_response_proxyは旧方式ではmM/sの瞬間低下勾配、新方式ではEq.11の無次元遅延応答なので、値の大小を直接比較しない。単一seed・固定場の観測。

剛体平行移動・回転で首角不変、鏡映で符号反転（誤差約1e-16 rad）を確認。2秒GPU PPC実行で修正trace保存・solver完走を確認。data.csvは10 ms時系列（SMBDL/R V/Vth/V−Vth/gate、前方筋・首曲率、field感覚取得位置、身体全24点、頭部q/NaCl、軸速度・方向）を保存。GIFは共通軸・濃度色、10 fps、0.5秒刻みで表示（シミュレーション時刻比5倍速）。Ca応答・原著運動への定量一致や生理的塩選好の実証ではない。

Code SHA256: Matsumoto module d6a689b837501bb89064345dad9b85708433391a0157d5425cb31468ca86eadd; PPC adapter 187967cf02370adaec01f9f449e71f2dc883392ba6f33ef71193dbddfdbd082f.

## 各run参照

- A_low_salt_history_matsumoto_off: /work/a-uchida/research/NeuroModulation/condition/worm/H_ASER/conditions/Matsumoto_phase_revision/A_low_salt_history_matsumoto_off.json; condition SHA f080f61275e6785819dd7b8d9e1875fcefea429e5af9686f39344ced0ab3b42f; runner SHA ee71337a513f10885f892e1e3a5366832e56733590e67a11c8da20cd538d223a; timeseries SHA 711fa5f076bed4dffb0b0e58aac54c794d3ba0c135bdb7849a74638609fb92e1; wall 483.5830204486847s
- A_low_salt_history_matsumoto_legacy: results/gui_created/new_20261211_133540_7c8e24/condition_01 (reuse); condition SHA None; runner SHA 81d7c51fa9eb37d47629d02f0157fe2fd879a86f32a33879733d15db30d58816; timeseries SHA c331bfd8805e984f0c41a2cf641772ca3677fca359e70f0319ca84af6ea551fd; wall 504.86773204803467s
- A_low_salt_history_matsumoto_relative_neck: /work/a-uchida/research/NeuroModulation/condition/worm/H_ASER/conditions/Matsumoto_phase_revision/A_low_salt_history_matsumoto_relative_neck.json; condition SHA 019f683eec385b382adddc0290e205467b95c9e5fa1f359a1232e4c451f2e66d; runner SHA ee71337a513f10885f892e1e3a5366832e56733590e67a11c8da20cd538d223a; timeseries SHA 3c62a8f133d7eeebfba1592d411063ef0ffe5983370519ab929c4d0d22a15792; wall 480.940110206604s
- B_high_salt_history_matsumoto_off: /work/a-uchida/research/NeuroModulation/condition/worm/H_ASER/conditions/Matsumoto_phase_revision/B_high_salt_history_matsumoto_off.json; condition SHA e59dead5fe7213e1de5026ca3f103931cb233bd4aef17346aec000cab2082e2c; runner SHA ee71337a513f10885f892e1e3a5366832e56733590e67a11c8da20cd538d223a; timeseries SHA 36b33054406ff8094e72902005c6afb7dfd70e18d22e85af17a66c9759337cc1; wall 482.07511854171753s
- B_high_salt_history_matsumoto_legacy: /work/a-uchida/research/NeuroModulation/condition/worm/H_ASER/conditions/Matsumoto_phase_revision/B_high_salt_history_matsumoto_legacy.json; condition SHA 5306f4ba04c45b11ba79baf43a75daae6eee1176f93eb4efedba662d071113a3; runner SHA ee71337a513f10885f892e1e3a5366832e56733590e67a11c8da20cd538d223a; timeseries SHA 6146020290067709bf8cd535886d9507ccd4c71555eea088cf85b3f7d702cb47; wall 491.9506061077118s
- B_high_salt_history_matsumoto_relative_neck: /work/a-uchida/research/NeuroModulation/condition/worm/H_ASER/conditions/Matsumoto_phase_revision/B_high_salt_history_matsumoto_relative_neck.json; condition SHA bd4bb4a4174fcd08524bf4279b9c7b671313a41b0f4114ee06e2f50bc63dc446; runner SHA ee71337a513f10885f892e1e3a5366832e56733590e67a11c8da20cd538d223a; timeseries SHA 92f6d6b2c341325843e9e1142fc988ee8fd39322662957e65400699d1f88017e; wall 492.9177830219269s

出力はreport.md、data.csv、result.gif。
