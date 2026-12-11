# ASER salt-context / AIB and extension hypotheses

This condition group compares experience at 25 or 100 mM NaCl, with history-dependent state enabled or frozen at zero. The base Hiroki-inspired ASER/AIB proxy is combined with three reduced extension proxies: Vidal-Saez DAG/PKC-1/UNC-64 state, Hironaka-Sumi ASER-to-AIY current, and Matsumoto phase-gated SMBD current.

- `conditions/` contains the four base conditions and the 500x baseline conditions.
- `conditions/all_modules/` contains 1x and 500x all-modules-on configurations.
- Completed all-modules-on GPU results: `results/塩経験多階層統合比較_通常/` and `results/塩経験多階層統合比較_濃度500倍/`.
- The aligned eight-condition summary and GUI playback data are in `results/塩経験多階層機構の入力倍率比較/`.
- Parameter scales are integration assumptions, not fitted biological quantities. See the condition JSONs for sources and assumptions.
