using Test, CSV, JSON3
include("../scripts/worm_muscle.jl")
@testset "NMJ persisted mapping" begin
    names,_,_,_=load_selection("output/worm_registry"); P,m,slots,ch=read_mapping("output/worm_nmj",names)
    r=collect(CSV.File("output/worm_nmj/nmj_raw_selected279.csv";normalizenames=false)); all_edges=collect(CSV.File("output/worm_nmj/nmj_edges_all_available.csv")); eff=collect(CSV.File("output/worm_nmj/nmj_effective_edges.csv"))
    @test length(r)==279 && [string(x.cell_id) for x in r]==names
    @test length(all_edges)==956 && length(eff)==953 && sum(x.raw_amount for x in all_edges)==5515
    @test count(!iszero,P)==953
    lookup=Dict((string(x.pre_cell_id),string(x.muscle_id))=>x for x in eff)
    for (i,muscle) in enumerate(m)
        for (j,name) in enumerate(names)
            raw=r[j][i+1]; p=P[i,j]
            if raw==0
                @test p==0
            else
                edge=lookup[(name,string(muscle.muscle_id))]
                @test edge.raw_amount==raw && edge.denominator==muscle.total_input && edge.weight==edge.epsilon*raw/muscle.total_input
            end
        end
        @test sum(r[j][i+1] for j in eachindex(names))/muscle.total_input≈muscle.selected_coverage
    end
    @test all(x->x.has_unmodeled_input==(string(x.channel_id) in ["V17","V20"]),ch)
end
