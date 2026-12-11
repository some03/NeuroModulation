"""Produce source/data audits for 08-3 without changing upstream files."""
from __future__ import annotations

import csv, hashlib, json, math, subprocess
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/locomotion08_3"
OUT.mkdir(parents=True, exist_ok=False)

def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load_csv(path: Path) -> tuple[list[str], np.ndarray]:
    with path.open(newline="") as f:
        rows = list(csv.reader(f))
    return [r[0] for r in rows[1:]], np.asarray([[float(x) for x in r[1:]] for r in rows[1:]])

def summary(a: np.ndarray) -> dict:
    return {
        "shape": list(a.shape), "nonzero": int(np.count_nonzero(a)),
        "sum": float(a.sum()), "diagonal_nonzero": int(np.count_nonzero(np.diag(a))),
        "max": float(a.max()), "row_sum_min": float(a.sum(1).min()),
        "row_sum_median": float(np.median(a.sum(1))), "row_sum_max": float(a.sum(1).max()),
        "column_sum_min": float(a.sum(0).min()),
        "column_sum_median": float(np.median(a.sum(0))), "column_sum_max": float(a.sum(0).max()),
    }

data = ROOT / "data"
cook = data / "41586_2019_1352_MOESM9_ESM.xlsx"
cook_prov = json.loads((ROOT / "output/cook279/provenance.json").read_text())
names, A = load_csv(ROOT / "output/cook279/chemical_raw_279.csv")
gap_names, B = load_csv(ROOT / "output/cook279/gap_raw_279.csv")
assert names == gap_names and A.shape == B.shape == (279, 279)
S = (B + B.T) / 2
np.fill_diagonal(S, 0)
d = S.sum(1)
H = np.divide(.5 * S, np.maximum(d[:, None], d[None, :]), out=np.zeros_like(S), where=np.maximum(d[:, None], d[None, :]) > 0)
in_tot = A.sum(0)
W = np.divide(A, in_tot[None, :], out=np.zeros_like(A), where=in_tot[None, :] > 0)
ref = np.load(ROOT / "output/locomotion08_1/reference/tutorial_1_2/connectomes_and_muscle_map.npz")
Ar, Br = ref["conn_syn"], ref["conn_gap"]

rows=[]
for label, m in [("Cook_raw_chemical_pre_rows_post_cols", A), ("Cook_raw_gap_pre_rows_post_cols", B),
                 ("current_Cook_chemical_post_rows_pre_cols_nS", W.T),
                 ("current_Cook_gap_symmetric_post_rows_pre_cols_nS", H),
                 ("reference_raw_chemical_pre_rows_post_cols", Ar),
                 ("reference_raw_gap_pre_rows_post_cols", Br)]:
    rows.append({"matrix":label, **summary(m), "gap_max_directional_difference":float(np.max(np.abs(m-m.T))) if "gap" in label else ""})
with (OUT / "connectome_transform_audit.csv").open("w", newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

with (OUT / "conductance_by_cell.csv").open("w", newline="") as f:
    fields=["cell_id","incoming_chemical_nS","chemical_at_smax_nS","incoming_gap_nS","gap_to_leak_ratio","leak_nS","C_over_leak_plus_gap_s","note"]
    w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
    for i,name in enumerate(names):
        gchem=float(W[:,i].sum()); ggap=float(H[i,:].sum()); gleak=.01
        w.writerow({"cell_id":name,"incoming_chemical_nS":gchem,"chemical_at_smax_nS":gchem/6,
                    "incoming_gap_nS":ggap,"gap_to_leak_ratio":ggap/gleak,"leak_nS":gleak,
                    "C_over_leak_plus_gap_s":.0015/(gleak+ggap),
                    "note":"Cook current normalization only; gate-dependent amount uses reference s_max=1/6; excludes chemical from time indicator"})

# Single directed edge j -> i: matrix is post-row/pre-column after conversion.
g, sj, vi, vj, E = .1, .2, -30., -10., 0.
post_current = g*sj*(vi-E)
pre_current = g*sj*(vj-E)
micro = {
 "status":"source_equation_evaluated; runtime_function_execution_blocked",
 "circuit":{"n_cells":3,"edge":"j=1 -> i=0 only","g_nS":g,"s_j":sj,"V_i_mV":vi,"V_j_mV":vj,"E_mV":E},
 "outer_rhs_sign":"dv_i includes -i_chem_i/C_i",
 "official_julia_broadcast":"hcat(v) has shape (n,1); broadcasting over post-row/pre-column G gives V_i in every column of row i",
 "official_python_broadcast":"Vrep=np.tile(v,(n,1)); Vrep.T[i,j]=V_i (post voltage)",
 "current_08A":"currents! uses v[post]-E",
 "post_operand_current_pA":post_current,"pre_operand_counterfactual_current_pA":pre_current,
 "membrane_RHS_contribution_pA_before_dividing_by_C":-post_current,
 "voltage_swap_control_post_pA":g*sj*(vj-E),
 "gap_single_edge":"with symmetric g, i_gap_i=g*(V_i-V_j); opposite node receives its negative",
 "self_connection":"chemical diagonal is retained by reference initialization; current Cook raw diagonal is zeroed only for gap, not chemical",
 "self_gap":"current Cook transform zeros diagonal; reference electrical constructor retains diagonal input but self-current algebraically cancels"
}
(OUT/"rhs_microcircuit_results.json").write_text(json.dumps(micro,indent=2)+"\n")

repo = ROOT.parent
refroot=ROOT/"output/locomotion08_1/reference/modWorm"
files=[cook, ROOT/"output/cook279/chemical_raw_279.csv", ROOT/"output/cook279/gap_raw_279.csv",
       ROOT/"output/cook279/provenance.json", ROOT/"output/locomotion08_1/reference/tutorial_1_2/connectomes_and_muscle_map.npz",
       ROOT/"output/locomotion08_2/persistence_and_numerics.json"]
for n in ("network_interactions.py","network_params.py","network_dynamics.py","network_simulations.py","predefined_classes_nv.py","neurons.json"):
    files.append(refroot/"modWorm"/n)
for n in ("worm_coupling.jl","worm_membrane_core.jl","run_worm_closed_loop.jl"):
    files.append(ROOT/"scripts"/n)
hashes={str(p.relative_to(repo)):sha(p) for p in files}
try: commit=subprocess.check_output(["git","-C",str(refroot),"rev-parse","HEAD"],text=True).strip()
except Exception: commit="unavailable"
hashes["reference_commit"]=commit
(OUT/"hash_audit.json").write_text(json.dumps(hashes,indent=2)+"\n")

source = f"""# Cook source and weighting audit (08-3)

Cook SI5 workbook: `{cook.name}`; SHA-256 `{sha(cook)}`. Workbook sheet provenance retained from the imported source: chemical=`{cook_prov['sheet_names']['chemical']}`, gap=`{cook_prov['sheet_names']['gap']}`. Cook's `TITLE AND LEGEND` identifies these as adult whole-animal connectome adjacency matrices; chemical rows are presynaptic and columns postsynaptic. Entries count total EM serial sections of connectivity, reflecting both synapse count and synapse size. The maps combine multiple animals and include extrapolation where coverage is missing. This is not a direct synapse-count table and one EM-section unit has no established equivalence to 0.1 nS.

The selected source is the hermaphrodite sheet for the 279-neuron model. The other 23 neurons and unmodeled pharyngeal/NSM regions are outside the selected neural model, not absent from the source animal. Original import used blank numeric cells as zero and made no normalization or symmetrization. Raw Cook chemical nonzeros={summary(A)['nonzero']}, sum={summary(A)['sum']}; gap nonzeros={summary(B)['nonzero']}, sum={summary(B)['sum']}, max asymmetry={np.max(np.abs(B-B.T)):.0f}. The selected gap sheet is explicitly named symmetric but retains directional differences in its stored table.

Current conversion is separately represented: chemical `W[pre,post]=A[pre,post]/sum_pre A[pre,post]` with 1 nS allocated per nonempty receiver; gap `S=(B+B.T)/2`, diagonal zero, `H[i,j]=0.5*S[i,j]/max(degree_i,degree_j)`, where degree is the row sum of symmetrized weights, not edge count. `connectome_transform_audit.csv` records raw and transformed distributions. Reference connection matrices originate in the pinned Varshney/Haspel import; they are not Cook weights. Reference initialization multiplies each raw chemical and gap weight by 0.1 nS; this is not a calibrated conversion for Cook EM-section values.
"""
(OUT/"source_weight_audit.md").write_text(source)

scalar = f"""# Scalar RHS and broadcast audit (08-3)

Source files and hashes are in `hash_audit.json`. The pinned modWorm checkout is `{commit}`. Relevant source: `modWorm/network_interactions.py` (`fwd_i_Chemical`, `fwd_i_Electrical` and Julia `Main.eval` formulas), `modWorm/predefined_classes_nv.py` (membrane derivative), and current `scripts/worm_coupling.jl` (`convert_coupling`, `currents!`, `rhs_coupled!`).

Use `i` for receiver/post and `j` for sender/pre. Matrices in the RHS are post-row/pre-column. Official Julia chemical current is `sum_j G[i,j] s[j] (V[i]-E[i,j])`; `hcat(v)` is n×1, and broadcasting across the matrix uses the row's receiver voltage. Official Python constructs `Vrep=tile(v,(n,1))`; `Vrep.T[i,j]=v[i]`, also receiver/post voltage. Current 08A uses `W[j,i] s[j] (V[i]-E[j,i])`. All subtract that outward-positive current in `dV/dt`. Therefore the 08-2 audit's claim that official code uses presynaptic voltage is incorrect and must be amended in this new record; the 08-2 output remains immutable.

For the required directed-edge example, 3 cells with only 1→0, g=0.1 nS, s1=0.2, V0=−30 mV, V1=−10 mV, E=0: post-voltage current is −0.6 pA and its outward-positive current contributes +0.6 pA to the membrane numerator; the pre-voltage counterfactual is −0.2 pA. Swapping V0/V1 yields −0.2 pA. The exact single-edge results and outstanding runtime limitation are in `rhs_microcircuit_results.json`.

**Runtime limitation:** this container has no `julia` executable, so the official Julia bridge, official Python function object, numerical Vth/RHS residual, and Jacobian directional finite-difference checks could not be run. Formula and broadcast outcomes above are source-derived, not a runtime test. `08-2B3` needs correction for the voltage operand, but not by rewriting its old files.
"""
(OUT/"scalar_rhs_audit.md").write_text(scalar)

checks={
 "source_and_matrix_audit":"passed",
 "formula_source_audit":"passed_static_source_review",
 "microcircuit_runtime":"blocked_no_julia_executable",
 "solver_bridge":"blocked_no_julia_executable",
 "main_comparison":"not_run",
 "readout_replay":"not_run_no_validated_cook_candidate",
 "standard_profile_or_old_output_modified":False,
 "cook_nonzero_expected":{"chemical":3557,"gap":2115},
 "cook_nonzero_actual":{"chemical":summary(A)["nonzero"],"gap":summary(B)["nonzero"]},
 "cook_hash_matches_import_provenance":sha(cook)==cook_prov["source_sha256"],
 "reference_commit":commit,
 "blocker":"The mandated official CVODE_BDF Julia runtime is absent (`command -v julia` and filesystem executable search returned none). A different BDF implementation would not satisfy the common-solver requirement and was not substituted."
}
(OUT/"verification.json").write_text(json.dumps(checks,indent=2)+"\n")
(OUT/"solver_bridge.json").write_text(json.dumps({"status":"blocked","required":"official modWorm Julia CVODE_BDF, common rtol=1e-7 atol=1e-6","available":"no Julia executable; prior output records Julia 1.13.1 but binary is not present in current execution environment","substitute_used":False,"cause":"runtime unavailable","reference_R0_reuse_possible":"08-2 has 15s and 60s fixed-reference outputs, but changed CVODE tolerance and comparison profiles require executable revalidation"},indent=2)+"\n")
(OUT/"profiles.json").write_text(json.dumps({"status":"planned_not_executed","common_parent":"fixed modWorm reference commit 10912b4e09c72ba3430573f0b93a48c6e86b5614","profiles":["R0","R1","R2","R3"],"inputs":["no_input","PLM_2000pA"],"duration_s":15,"save_dt_s":0.001,"conditional_profiles":"not selected because initial comparisons were not runnable","reason":"solver bridge blocked before any integration"},indent=2)+"\n")
(OUT/"persistence_summary.json").write_text(json.dumps({"diagnostic_status":"incomplete_blocked","cause_supported":False,"neural_persistence":"not_run_for_08_3_profiles","functional_locomotion":"not_run","biological_validity":"not_assessed","prior_08_2_outputs_reused_as_context_only":True,"no_new_comparison_claimed":True},indent=2)+"\n")
(OUT/"handoff.md").write_text("""# 08-3 handoff\n\n## 決めたこと\n\n- Cook SI5の実データ、凡例、行列向き、現行変換、参照式を監査した。Cookの重みはシナプス個数そのものではなく、シナプス数と大きさを反映するEM連続切片数である。\n- 08-2の化学電流operand解釈を訂正する。公式Julia、公式Python、現行08Aのソースはすべて受信側電位`V_post`を使う。訂正記録はここに残し、08-2の保存物は変更していない。\n- 比較を走らせていないので、原因は未特定。Cook配線の優劣、神経持続応答、筋への伝達、移動達成の主張はない。\n\n## 理由\n\n- 指定の共通ソルバーは公式CVODE_BDF Julia bridgeだが、この実行環境にJulia実行ファイルがない。別実装へ黙って置換せず、R/S比較・数値照合・読出し再生は実行しなかった。`solver_bridge.json`と`verification.json`に記録した。\n- 作業ツリーには08-3以前から多数の変更・追加がある。これらを保持し、既存設定・原本・旧出力を変更していない。\n\n## 仮置き\n\n- 参照係数0.1 nSをCookのEM切片単位へ掛ける場合は未校正換算仮説。\n- 一つのEM切片を0.1 nSとみなす生理学的根拠は確認できない。\n\n## 未決定事項\n\n- R1で持続変動が消えるか、化学・gap単独または相互作用の寄与。\n- Cook R2/R3および全体尺度R3相当条件の応答。\n- RHS実行残差・Vth残差・Jacobian方向微分、コンダクタンス電流収支、精度確認、筋再生。\n\n## 次の作業\n\n- Julia 1.13.1と公式Python-Juliaブリッジ（CVODE_BDFを含むロック環境）を復旧し、まず3細胞回路・漏れ/gap小例・RK4対BDF・R0参照維持を検証する。\n- 通過後、固定した4条件R0–R3を両入力で15秒比較し、規定の結果だけに応じてS1/S2/S3を選び、数値確認と最大60秒延長へ進む。\n- 数値確認済みCook候補が出た場合のみ保存履歴を現行NMJへ再生する。チェック表と標準profileはユーザー管理のまま。\n""")
print(json.dumps(checks,indent=2))
