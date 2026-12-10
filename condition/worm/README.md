# Worm conditions

実験ディレクトリは入力由来と、直接刺激または環境感覚入力を受ける細胞群で分類する。下流の伝達先やONにするmodule名は親ディレクトリ名に含めない。

- `O_<cell group>`: 公式コード・presetで入力を確定できる条件。
- `H_<cell group>`: 入力写像、時刻、波形、倍率などに仮定を含む条件。
- 強度・倍率・seed・module構成の違いは各ディレクトリ内の`conditions/`または比較実験サブディレクトリに置く。

| Directory | Direct input target(s) |
|---|---|
| `O_PLM` | PLM |
| `O_ALM_AVM` | ALM, AVM |
| `O_PVD_PDE` | PVD, PDE |
| `O_FLP_ADE_BDU_SDQR` | FLP, ADE, BDU, SDQR |
| `H_ASER` | ASER (salt stimulus) |
| `H_ASH` | ASHL/ASHR (environmental sensory input); comparison conditions are below `condition/worm/H_ASH/conditions/` |
| `H_ALM_AVM` | ALM, AVM |
| `H_ALM_AVA_AVD_AVE` | ALM, AVA, AVD, AVE |
| `H_PLM_AVB` | PLM, AVB |
| `H_RIV` | RIV |
| `H_ASK_AWC_AIB` | ASK, AWC, AIB |
