# Worm modules

Worm-specific modules live under this directory. The official Cook/PPC baseline remains under `fundamental/worm/`; this tree contains separate additions, prior project models, and comparison mechanisms.

## Input adapters

- `ModWorm_Official_Neural_Stimuli/`: shared event expansion and cell-name-to-ledger resolution. Stimulus definitions are registered under `stimulation/worm/`; comparison configurations are under `condition/worm/`. This adapter contains no per-experiment waveform or timing table.

## Integration descriptions

These descriptions identify intended adapters and limitations. Check the runner dispatch and each run manifest to determine whether a module is supported by an execution path and active in a particular run.

- `Project_2026_Odor_Sensory_Adapter/`: active W-N02/W-N03 relative-field sensory adapter and Julia field/adaptation component used by the PPC hook. It contains no direct reversal/turn controller.
- `Zou_2018_Decoding_Sensory_Input_by_Two_Glutamate_Receptors/`: M1 source component and optional Cook/PPC ASH→AIB edge-replacement adapter; quinine context, not calibrated for W-N03.
- `Ghosh_2016_Hunger_Dependent_Multisensory_Decisions/`: independent M2 model of the high-osmolarity/food-odor RIM→TYRA-2→ASH mechanism; its kinetics/gain remain assumptions and it is not coupled to W-N03.
- `Kramer_2026_Neural_Sequences_Directed_Olfactory_Turning/`: M3 read-only sequence observer plus a separate live SAA-imbalance→SMD current hypothesis adapter. The local map/gain is derived, not a verified source connection.
- `Florman_2022_Escape_Cotransmission/`: separate escape-context tyramine and FLP-18 mechanism with optional Cook/PPC AVB-current and muscle-force proxies; not an odor-avoidance model.
- `Tanimoto_2017_Temporal_Odor_Avoidance/`: source-informed AWB decrease-response candidate connected to live W-N03 q and Cook/PPC AWBL/R current. The q-to-current scale is an explicit uncalibrated hypothesis.
- `Cheng_2021_AWB_Intensity_Transduction/`: source-informed low/high-intensity opposing AWB current hypothesis connected to the live W-N03 q hook. Its concentration crossover, sigmoid slope, material identity, and pA scale are uncalibrated; it is compared against the 08-7 A control in `results/08-8_awb_intensity_module_20261203/`.
- `AVR14_AIB_RIM_Disinhibition/`, `AVA_TWK40_Leak_Hypothesis/`, `NMR1_AVA_Slow_Current_Hypothesis/`, `RIM_State_Dependent_Locomotion_Hypothesis/`: optional, uncalibrated Cook/PPC reversal-path hypotheses. Their comparison conditions are stored below `condition/worm/H_ASH/conditions/`. Each mechanism is independently switchable; the adapter preserves/repairs existing Cook currents and records its added or replaced current.

## Separate historical/project models

- `Project_2026_Odor_Avoidance_Prototype/`: project-authored prototype, including its direct controller, separate from the W-N03 online sensory hook.
- `Project_2026_Food_State_Prototype/`: project-authored food/NSM proxy, not connected to the official baseline.
- `Project_2026_Legacy_Cook279_Dynamics/`: prior Julia base shared by the two project prototypes; not loaded by `fundamental/worm/run.sh`.

`Project_2026_Yaminabe_Recurrent_LIF_Prototype` and AlKilany/Goodman remain outside this tree because they are generic SNN/human-comparison projects, not worm organism modules.
