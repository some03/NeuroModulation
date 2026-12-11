using Test, CSV, JSON3, SHA
const OUTPUT_ROOT=joinpath(@__DIR__, "../../fundamental/output")
@testset "08A baseline and 08B component outputs" begin
    root=joinpath(OUTPUT_ROOT,"food08");report=JSON3.read(read(joinpath(root,"08a_summary.json"),String))
    @test report.status=="success" && report.all_straight_conditions_complete
    @test !report.food08C_gate_open && isnothing(report.selected_condition)
    @test report.initial_perturbation_conditions_complete && report.initial_perturbation_candidate_count==0 && report.food08D_status=="not_evaluated_baseline_gate_closed"
    @test length(report.results)==16
    for x in report.results
        dir=joinpath(root,String(x.condition));m=JSON3.read(read(joinpath(dir,"08a_manifest.json"),String));a=JSON3.read(read(joinpath(dir,"audit.json"),String))
        @test m.task=="08A" && !m.drive_is_physiological && !m.force_physically_calibrated
        @test a.status=="success" && a.states_finite && a.csv_roundtrip
        @test length(collect(CSV.File(joinpath(dir,"body_state.csv"))))==1001
        @test length(collect(CSV.File(joinpath(dir,"curvature_diagnostic_1ms.csv"))))==20001
        @test length(collect(CSV.File(joinpath(dir,"com_kinematics.csv"))))==1001
        @test length(collect(CSV.File(joinpath(dir,"voltage_mV.csv"))))==1001
    end
    c=JSON3.read(read(joinpath(root,"components.json"),String))
    @test c.status=="success" && c.input_unchanged && c.modeled_biological_cells==281
    @test !c.NSM_membrane_voltage_created && !c.Cook_279_matrices_expanded && !c.food_directly_injected_to_AIA
    @test c.food_diagnostics.q_ing_low≈1/6 && c.food_diagnostics.q_ing_high≈2/3
    @test c.food_diagnostics.steady_n_low_aAIA_aQ_zero≈.19834264 atol=1e-8
    @test c.food_diagnostics.steady_n_high_aAIA_aQ_zero≈.41718010 atol=1e-8
end
