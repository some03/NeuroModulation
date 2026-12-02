<!-- Committed HEAD version only; this is not the pre-task uncommitted worktree version. -->

# Cook 2019 / modWorm 279細胞の抽出

Cook 2019 Supplementary Information 5の原表から、modWormの固定commitにある細胞名とindexの順序で化学・ギャップ行列を抽出します。値はEM連続断面数に基づく接続量です。行が送り手、列が受け手であり、シナプス個数やコンダクタンスではありません。補正、対称化、正規化、対角成分の削除は行いません。

## 実行

Julia 1.13.1で検証しました。初回のみ依存を導入します。

```sh
julia --project=. -e 'using Pkg; Pkg.instantiate()'
julia --project=. test/runtests.jl
julia --project=. scripts/import_cook279.jl \
  --cook data/41586_2019_1352_MOESM9_ESM.xlsx \
  --neurons data/neurons.json \
  --out output/cook279
```

入力の取得と変換は分離されています。`data/`の原本は以下から取得しています。

- [Cook 2019 Supplementary Information 5](https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-019-1352-7/MediaObjects/41586_2019_1352_MOESM9_ESM.xlsx)（SHA-256: `86d3f24c77752b1f7df4b26cdf9583461fe7e8fc76f86d2d81b3879cdaa0e389`）
- [modWorm neurons.json、固定commit](https://github.com/shlizee/modWorm/blob/10912b4e09c72ba3430573f0b93a48c6e86b5614/modWorm/neurons.json)（SHA-256: `980aedeae31efd1b43ad452676929a33496335c34f69bfc74cf4dd8507687887`）

`--out`には存在しないディレクトリを指定してください。既存の結果を上書きせず、一時ディレクトリで5ファイルを書き、CSVの値と順序を再読込みで確認してから公開します。失敗時はエラーを標準エラーに出し、出力ディレクトリを作りません。成功した結果の`audit.json`には検査結果と警告、`provenance.json`には出典と変換規則を記録します。値領域の空欄は0にしますが、対象ラベルの不足や重複、不正値はエラーです。

同梱データでの結果は、化学の非ゼロ要素3,557、ギャップの非ゼロ要素2,115、ギャップの最大非対称差2です。化学の最大非対称差は75で、非ゼロ対角成分は化学37、ギャップ12です。各対角値は`audit.json`を参照してください。これらは279×279行列の要素の集計です。NSML/Rはこの細胞集合に含まれません。

## コードの可視化

Codexを再起動した後、このディレクトリで `$understand --language ja` を依頼すると、Understand-Anythingの知識グラフを生成できます。再実行時は変更箇所を中心に更新します。ダッシュボードは `$understand-dashboard` で開きます。この環境のNode.jsとpnpmが見つからない場合は、実行前に `export PATH="$HOME/.local/bin:$PATH"` を設定してください。スキルはローカルに導入済みです。
