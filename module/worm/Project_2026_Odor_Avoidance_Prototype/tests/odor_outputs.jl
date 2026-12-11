using Test, CSV, JSON3, SHA
include(joinpath(@__DIR__, "../src/worm_odor.jl"))
const OUTPUT_ROOT=joinpath(@__DIR__, "../../fundamental/output")
@testset "odor experiment outputs" begin
 names,_,_,_=load_selection(joinpath(OUTPUT_ROOT,"worm_registry")); rows=0
 for case in ("sensory_only","main","no_odor","sensory_block","nmj_block","fixed_detection","forced_D","forced_V","main_half","forced_D_half","forced_V_half","main_repeat","no_odor_off","uniform")
    dir=joinpath(OUTPUT_ROOT,"odor07",case);man=JSON3.read(read(joinpath(dir,"run_manifest.json"),String));audit=JSON3.read(read(joinpath(dir,"audit.json"),String))
    @test !man.biological_validation_passed && audit.csv_round_trip && audit.input_unchanged && audit.rows==501
    for (p,h) in pairs(man.input_sha256);@test bytes2hex(open(sha256,String(p)))==String(h);end
    files=["sensory_current_pA.csv","controller_current_pA.csv","feedback_current_pA.csv","user_current_pA.csv","applied_current_pA.csv"]
    data=[collect(CSV.File(joinpath(dir,f);normalizenames=false)) for f in files]
    @test all(x->length(x)==501,data)
    @test String.(propertynames(CSV.File(joinpath(dir,files[1]);normalizenames=false)))[2:end]==names
    for i in 1:501
        @test all(data[k][i][1]==data[1][i][1] for k in 2:5)
        @test all(j->isapprox(data[5][i][j+1],sum(data[k][i][j+1] for k in 1:4);atol=1e-12),1:279)
        @test all(j->names[j] in ("ASHL","ASHR") || data[1][i][j+1]==0,1:279)
    end
    obs=CSV.File(joinpath(dir,"neural_observation_proxy.csv");normalizenames=false);@test String.(propertynames(obs))[2:end]==OBS_CELLS
    odor=collect(CSV.File(joinpath(dir,"odor_state.csv");normalizenames=false));@test "I_sens_ASH_pA" in String.(propertynames(CSV.File(joinpath(dir,"odor_state.csv");normalizenames=false)))
    @test all(isapprox(odor[i].I_sens_ASH_pA,data[1][i].ASHL;atol=1e-12) && data[1][i].ASHL==data[1][i].ASHR for i in 1:501)
    if case in ("no_odor","no_odor_off","sensory_block","sensory_only");@test isempty(collect(CSV.File(joinpath(dir,"controller_events.csv"))));end
 end
end
