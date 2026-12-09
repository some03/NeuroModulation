# 保存結果の接続形式

`format: "yaminabe-replay/1"` のJSONを読み込みます。ここで定義するのはビューアー向けの正規化形式です。既存の計算結果をこの形へ変換し、各系列の元の保存時刻・単位・欠測を保持してください。

```json
{
  "format": "yaminabe-replay/1",
  "title": "実行結果",
  "layoutKind": "schematic",
  "cells": [
    { "id": "ASHL", "kind": "感覚", "position": [0, 0, 0], "positionKind": "schematic" }
  ],
  "edges": [],
  "modules": [
    { "id": "M01", "label": "モジュール名", "targets": ["ASHL"], "quantity": "入力電流", "unit": "pA", "provenance": "実装・論文の参照" }
  ],
  "units": { "voltage": "mV", "inputs": "pA", "muscles": "a.u.", "body": "mm", "concentration": "mM" },
  "voltageRange": [-70, -20],
  "runs": [{
    "id": "on", "label": "M01 ON",
    "times": [0, 0.1],
    "voltage": [[-60], [-58]],
    "inputs": [[0], [2]],
    "effects": { "M01": [[0], [2]] },
    "moduleStates": { "M01": "ON" },
    "controller": { "state": "unrecorded" },
    "evaluation": "未判定"
  }]
}
```

## 配列の対応

| 項目 | 形・意味 |
| --- | --- |
| cells | 対象細胞一覧。IDは一意。配列順がvoltage・inputsの列順 |
| edges | `{id, source, target, kind, weight, weightUnit}`。kindはchemicalまたはgap。化学接続は実線、ギャップ結合は破線で表示し、weightが小さい接続を灰色、大きい接続を白色で表示します |
| muscles | 任意。`[{id: "筋ID"}]`。筋系列の列順 |
| modules | `{id, label, targets, quantity, unit, provenance}`。targetsは対象細胞ID |
| runs[].times | 秒。厳密な昇順で、条件ごとに独立。1～100000点 |
| runs[].voltage / inputs | `[時刻][細胞]`。系列全体、行、各値をnullまたは省略可能 |
| runs[].cellSignals | 任意の疎形式。`{細胞ID:{voltage:[時刻], inputs:[時刻], response:[時刻]}}`。保存されている細胞系列だけを記録し、未保存の神経値を補完しません。`response`は表示用の反応尺度です |
| responseRange | 任意。`cellSignals.response`をネットワークと身体上の色に写す範囲。反応系列が膜電位との差分などの場合に指定します |
| runs[].muscles | `[時刻][筋]`。対象一覧musclesが必要 |
| runs[].body | `[時刻][身体点][座標]`。2Dまたは3D。身体点は尾から頭の順。最終点を頭として表示 |
| runs[].concentration | `[時刻]`。保存された取得濃度。現段階では読み込み・保存対象で、独立した濃度波形は未実装 |
| runs[].effects | `{module_id: [時刻][そのモジュールのtargets順]}`。独立に記録された寄与。接続から生成しない |
| runs[].moduleStates | `{module_id: "ON" / "OFF" / "GAIN 0" 等}`。単なる表示文字列で、結果を再計算しない |
| runs[].controller | `{state: "used" / "unused" / "unrecorded", name?: "名称"}`。省略は未記録 |
| runs[].evaluation | 個別実行の評価文字列。省略は未判定 |

筋の色尺度は0～1。実データで別の尺度を使う場合は描画側の色範囲設定の追加が必要です。電位はvoltageRangeで指定でき、差分は現段階では±20（電位と同じ単位）を使用します。

## 時刻・欠測

1条件内ではtimesに対応した共通の保存点を使います。異なる更新周期の系列をアダプターでまとめる場合は時刻の和集合を取り、未記録点をnullにします。時刻情報を捨てて同じ行番号で合わせないでください。UIは前の有効値を探して欠測を埋めず、選択した記録点に値がなければ未記録とします。条件リストで選んだ記録のtimesが再生範囲になります。

## 座標・分子

layoutKindと各positionKindはschematic、anatomical、必要な場合のみ混在のmixed。解剖学的座標にはcoordinateSourceが必要です。模式配置と実環境の座標は重ねて解釈しません。

分子の模式記号を明示的に表示したい場合のみ、次を指定します。

```json
{"molecularDisplay":{"kind":"schematic","species":"分子種ID","targets":["ASHL"]}}
```

これは細胞に付随する固定の表示記号であり、濃度・放出・拡散・受容体占有率を表しません。省略すると分子レイヤーは未記録です。実際の粒子座標や濃度体積の再生は今後の拡張です。

環境場の初期対応は`field: {source: [x, y, z], spatial: "body"}`。身体小窓に刺激源と模式的な領域を表示します。等濃度線としての数量的意味は持ちません。

目標は`goal: {kind: "away-from-source", label: "刺激源から離れる"}`で設定します。身体小窓の方向指標に使うだけで、入力や保存結果には影響しません。参照動作の読み込みは未実装です。

## 条件比較

同じ初期条件であるとの申告には、runs[].comparisonKey、initialHash、seed、config、controllerを保存します。configには基盤版、接続表、他モジュール、外部刺激、環境、数値条件を入れてください。一致表示はこの申告値の一致であり、ファイル内容から実行履歴の同一性を保証するものではありません。

ONとOFF、ゲイン0はそれぞれ独立したrunを保存してください。同一seedだけでは一致表示にしません。30 MBを超えるJSONはこの試作では扱いません。

## Cook 2019の構造参照拡張

初期表示の`paperReference: true`は論文の構造だけを収めた参照です。`cells`は302細胞、`muscles`は体壁筋95個で、279細胞シミュレーションの保存結果とは独立しています。

| フィールド | 意味 |
| --- | --- |
| provenance | DOI・元データURL・版・SHA-256・座標の意味・範囲 |
| cells[].position | インタラクティブFig.1のノード注釈中心を正規化。z=0の模式配置 |
| muscles[].position | 同図の筋ノードの模式配置。実身体の筋位置とは別 |
| neuromuscularEdges | 神経→体壁筋の有向化学接続。id, source, target, kind, weight, weightUnit |
| muscleGapEdges | 筋間ギャップを1対1辺で保持。現在の画面では未描画 |
| anatomy.nuclei | 主身体図上の左側・中央の核。id, sourceLabel, figurePosition, position |
| anatomy.centerline | 手でなぞった模式外形の制御点[x, y, radius]。図上座標 |

`anatomy.coordinateKind`は`paper-illustration-2d`で、解剖学的3D座標ではありません。主身体の外側にある重複注釈と咽頭の拡大図は除外し、原図で省略された右側相同細胞は生成しません。

SI5のweightUnitは`serial EM sections`です。電気伝導度や作用ログではありません。化学接続は方向を保持し、ギャップは対称表から片側だけを保持します。構造参照のrunはtimes=[0]の1点で、活動・入力・身体運動の系列を省略しています。

論文の平面ネットワークは表示時だけ模式的な奥行きを加えます。元のpositionおよびエクスポートJSONはz=0のままです。実測3D座標や既に奥行きがある座標は変更しません。
