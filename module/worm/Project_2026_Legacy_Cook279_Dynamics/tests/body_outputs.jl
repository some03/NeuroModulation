using Test, CSV, JSON3, SHA
const ROOT="output/body06"
@testset "body output audit" begin
    dirs=["rest","rotated","dorsal","ventral","coactivation","terminal","relaxation","dorsal_half","replay_both_rest","replay_both_pulse","replay_both_pulse_half","replay_both_pulse_gain0","replay_probe_VB01","closed_rest_off","closed_rest_on","closed_pulse_off","closed_pulse_on","closed_initial_bend_off","closed_initial_bend_on","closed_initial_bend_off_half","closed_initial_bend_on_half","closed_initial_bend_off_quarter","closed_initial_bend_on_quarter"]
    for name in dirs
        d=joinpath(ROOT,name); man=JSON3.read(read(joinpath(d,"run_manifest.json"),String));audit=JSON3.read(read(joinpath(d,"audit.json"),String));p=JSON3.read(read(joinpath(d,"body_parameters.json"),String))
        @test audit.status=="success" && audit.csv_roundtrip && audit.max_segment_length_error_native<1e-10
        @test man.body_backend=="modworm_uniform_rod_research_v0" && !man.reference_reproduction && !man.force_physically_calibrated
        @test length(p.h)==24 && all(==(1),p.h) && size(p.force_transform)==(24,)
        @test length(collect(CSV.File(joinpath(d,"body_state.csv"))))==301
        @test length(collect(CSV.File(joinpath(d,"body_nodes.csv"))))==301*25
        @test length(collect(CSV.File(joinpath(d,"body_centers.csv"))))==301*24
        @test length(collect(CSV.File(joinpath(d,"actuator_map.csv"))))==92
        for (path,h) in pairs(man.input_sha256)
            @test bytes2hex(open(sha256,String(path)))==String(h)
        end
        if startswith(name,"closed_")
            @test length(collect(CSV.File(joinpath(d,"feedback_current_pA.csv"))))==301
            map=collect(CSV.File(joinpath(d,"proprioception_map.csv")));@test length(unique(string(x.cell_id) for x in map))==18
            for id in unique(string(x.cell_id) for x in map);@test abs(sum(x.weight for x in map if x.cell_id==id)-1)<1e-12;end
        end
    end
    z=collect(CSV.File(joinpath(ROOT,"rotated","body_state.csv")));@test maximum(abs(Float64(z[end][j]-z[1][j])) for j in 2:length(z[1]))<=1e-10
    r=collect(CSV.File(joinpath(ROOT,"dorsal","body_curvature.csv")));@test r[12].curvature_07>0 && r[12].curvature_08>0
end
