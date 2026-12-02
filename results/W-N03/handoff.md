# W-N03 handoff — environment-dependent avoidance

**Not achieved; closed-loop execution not run.** Added a smooth 0–1 boundary field function to the Project-derived odor sensory module. W-N02's q→I_sens→ASH→Cook-input path is available and separately verified.

The current official `run_network_julia` interface receives a fixed input matrix before integration. It does not expose a per-step callback for reading current body state and updating q. The existing odor controller is a separately authored Julia prototype with timer/state transitions and direct control currents. Reusing that controller would violate the required controller-free main condition and would falsely attribute assisted behavior to the Cook circuit. No saved smoothed trajectory or future q values were fed online, and no controller-assisted result is claimed.

The field helper was not run as a closed-loop behavioral trial. W-N03's connection and avoidance conditions remain unverified. Next implementation step is a Cook/PPC integration hook that samples the current unsmoothed body state at each 0.01 s coupling step and supplies only field-derived ASH current through the standard input/threshold path, followed by matched G=0 comparison.
