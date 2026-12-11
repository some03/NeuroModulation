# 08-2 neural model audit

## Source and protection scope

The official neural reference is modWorm commit `10912b4e09c72ba3430573f0b93a48c6e86b5614` under `output/locomotion08_1/reference/modWorm/`. The actual input path is `output/locomotion08_2/run_reference_neural_08_2.py`; it constructs `CelegansWorm_NervousSystem_Julia` and calls official `network_simulations.run_network_julia`. Neural equations and the `CVODE_BDF` solver were not edited. The only reference-run adjustment is a 1 ms input/save grid so the requested common 0–15 s observation clock is available.

The current neural equations used by 08A are assembled in `scripts/run_worm_closed_loop.jl` (`setup_closed`, `closed_rhs`) and `scripts/worm_coupling.jl` (`rhs_coupled!`, `simulate_coupled`). The matched neural-only run uses the same current Cook279 matrices, parameter values, fixed point, RK4 equation and `dt=5e-5 s`; the body and sensory feedback state are omitted, with feedback forced OFF. New output is confined to `output/locomotion08_2/`. Existing profiles, raw Cook data, official checkout and output/food08 were not modified.

## Audit table

| item | official modWorm reference | current 08A network | comparison rule |
|---|---|---|---|
| Cell identity/order | `neurons.json` indices 0–278 | `worm_baseline279` selected order 0–278 | `neuron_mapping.csv` maps by cell name; no row-order assumption is used for interpreting PLM indices |
| PLM stimulus indices | PLML/R looked up using official neuron names | PLML/R looked up by exact name in current 279-cell order | both cells exist exactly once; pA values and saved current vectors were asserted |
| Capacitance | 0.0015 nF (=1.5 pF) per cell | 0.0015 nF per cell | same scalar |
| Leak | 0.01 nS, reversal −35 mV | 0.01 nS, reversal −35 mV | same scalar |
| Chemical matrix direction | raw Varshney rows/columns are indexed by source/target names; `init_network_Chemical(...).T` is used; RHS at post i uses gate `s[j]` and the transposed `Vrep.T[i,j]=V[j]` | Cook raw orientation is explicitly `pre_rows_post_cols`; `W[j,i]` is used by post i and gate `s[j]` | both sum presynaptic sources into each postsynaptic target |
| Chemical magnitude | uniform 0.1 nS times raw Varshney count/weight; no incoming-sum normalization in `init_network_Chemical` | total chemical gain 1.0 nS normalized by each post's incoming raw sum | deliberately not treated as matched connectivity magnitude |
| Polarity | `emask_mat_v1.npy * -48 mV` is transposed alongside synaptic matrix; this sets inhibitory/excitatory reversal | same mask is name-reordered; E=−48 mV for masked edges, 0 mV otherwise | mask conveys model sign, not experimentally identified receptor class |
| Gap matrix | Varshney gap map times 0.1 nS and transposed; source map symmetry not rewritten by the neural RHS | Cook raw gap matrix has max directional asymmetry 2; current keeps raw table and converts using `(B+B')/2`, zero diagonal, max-degree normalization to 0.5 nS | raw values are retained; symmetrization is an explicit current conversion, not an upstream data edit |
| Chemical current equation | `i_chem[i]=Σⱼ G[i,j]s[j](V[j]−E[i,j])`: official `network_interactions.fwd_i_Chemical` forms `Vrep.T` and uses the **presynaptic** voltage; the current is subtracted in `dv` | `i_chem[i]=Σⱼ W[j,i]s[j](V[i]−E[j,i])`: 08A uses the **postsynaptic** voltage; the current is also subtracted in `dv` | the outer current sign agrees, but the driving-voltage operand differs; isolated candidate output is in `mechanism_comparisons/chemical_voltage_operand/` |
| Current sign | `dv=(-i_leak-i_gap-i_chem+I_ext)/C` | `dv=(I_ext-i_leak-i_chem-i_gap)/C`; gap current is dissipative pairwise difference | algebraic outer sign is consistent |
| Units | nF, nS, mV, pA; `nS*mV=pA`, `pA/nF=mV/s` | same units in manifests; same dimensional relation | stimulus 2000 pA means 2000 in both model input vectors; not converted to nA twice |
| Gate | `ds = a_r*(1-s)*sigmoid(B*(V−Vth)) − a_d*s`; rates 2/3 and 10/3 s⁻¹; sigmoid slope 0.125 mV⁻¹ | same gate form/rates/slope, but `Vth` policy differs | gate time constants are not changed in baseline comparison |
| Threshold | `compute_Vth(i_ext)` solves a network algebraic rest-state system each time and uses that input vector in gate activation | `V_theta=V_star` is the constructed **unforced** equilibrium and held fixed under stimulation | both are in mV, but represent different policies; cross-model V−Vth amplitude is shown separately and is not treated as a calibrated equivalence |
| Initial state | official `init_Initcond`: random normal voltage and gate perturbations scaled by 1e−4 (same NumPy seed across reference arms) | `setup_closed` constructs a no-input equilibrium; `V0=Vstar`, `s0=s_star` | each native initialization is retained; 0–5 s initial transient is not a matched-initial-state effect |
| External input | exact PLML/R constant 2000 pA; reference run saved through 15 s | exact PLML/R constant 2000 pA over [0,15), endpoint current is zero after the interval | input amplitude, cells, and active interval match; integration ends at 15 s |
| Feedback and other input | tutorial 1.2 network has no body/proprioception feedback or food/modulation inputs | 08A neural run has body/food/odor/feedback disabled | both neural-only |
| Integration and observation | official CVODE_BDF; `rtol=5e−6`, `atol=1e−3`; input/save grid set to 1 ms | explicit coupled RK4; `dt=5e−5`, output sampled exactly each 1 ms (every 20 steps) | output samples are solver save points, not interpolation; internal methods differ by design |

### No silent input edits

The delivered `NeuronConnect.xls`, `NeuronFixedPoints.xls`, Cook matrices, `emask_mat_v1.npy`, registry, SI5 NMJ map and current source hashes are recorded in each run manifest. Reference data hashes match the 08-1 run. Cook gap asymmetry is retained in the raw matrix and reported in its provenance; only the existing explicit current-model conversion uses its symmetric mean.
