# PPC拡張の接続ブリッジ

`src/configure.py` はCookの細胞台帳・既存辺に基づく任意moduleの指定を組み立て、`src/ppc_configure.py` はPPCが使う配列と状態を準備する。生理機構そのものの根拠・実装は各module側にある。

PPC基盤にはmoduleの呼び出し口、神経・筋・身体・帰還の共通計算、および記録が残る。実験条件は `experiments/worm/` で管理する。
