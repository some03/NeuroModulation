using Test, CSV, JSON3
include("../scripts/worm_muscle.jl")
@testset "muscle readout" begin
    muscles,slots=muscle_layout(); @test length(muscles)==95 && length(slots)==96
    @test ismissing(slots[95].muscle_id) && slots[95].slot_label=="MVL24" && slots[95].is_placeholder
    @test slots[96].muscle_id=="MVR24" && [slots[i].slot_label for i in 1:4]==["MDL01","MDR01","MVL01","MVR01"]
    one=[(slot_index=0,)]; P=reshape([.75,-.25],1,2)
    x=readout(reshape([10.,0.],1,2),P,one); @test x.u[1,1]≈7.5 && x.z[1,1]≈.75 && x.a[1,1]≈.36
    x=readout(reshape([10.,10.],1,2),P,one); @test x.u[1,1]≈5 && x.a[1,1]≈.2
    both=[(slot_index=0,),(slot_index=1,)]; y=readout(reshape([10.,-10.],1,2),[1. 0.;0. 1.],both)
    @test y.q[1,1]==1 && y.a[1,1]==.5
    y=readout(reshape([10.,10.],1,2),[1. 0.;0. 1.],both); @test y.q[1,1]==2 && y.a[1,1]==.8
    y=readout(reshape([-10.,0.],1,2),[1. 0.;0. 1.],both); @test y.a[1,1]==0
    @test all(iszero,readout(zeros(1,2),P,one).u)
    @test_throws ErrorException readout(ones(1,2),P,one;vscale=0.)
    @test_throws ErrorException readout(ones(1,2),P,one;alpha=Inf)
    @test_throws ErrorException readout(reshape([NaN,0.],1,2),P,one)
    @test_throws ErrorException readout(reshape([1e308,0.],1,2),P,one;alpha=1e308)
end
@testset "real NMJ and probe results" begin
    names,_,_,_=load_selection("output/worm_registry"); P,m,slots,channels=read_mapping("output/worm_nmj",names)
    @test size(P)==(95,279) && count(!iszero,P)==953
    @test [string(x.channel_id) for x in channels]==vcat(["D"*lpad(i,2,'0') for i in 1:24],["V"*lpad(i,2,'0') for i in 1:24])
    @test [string(c.channel_id) for c in channels if c.has_unmodeled_input]==["V17","V20"]
    missing=collect(CSV.File("output/worm_nmj/unmodeled_nmj_inputs.csv")); @test length(missing)==3 && all(x->x.pre_cell_id=="VC06",missing)
    for (id,expected,positive) in [("VB01",Dict("MVL07"=>(2,82),"MVR07"=>(5,94),"MVR09"=>(1,50)),true),("VD01",Dict("MVL07"=>(11,82),"MVL08"=>(3,66)),false)]
        vs=collect(CSV.File("output/neural_probe_$id/voltage_mV.csv";normalizenames=false)); us=collect(CSV.File("output/muscle05/probe_$id/muscle_drive_mV.csv";normalizenames=false)); act=collect(CSV.File("output/muscle05/probe_$id/channel_activity_48.csv";normalizenames=false))
        for (muscle,(raw,denom)) in expected
            error=maximum(abs(getproperty(us[k],Symbol(muscle))-(positive ? 1 : -1)*(raw/denom)*(getproperty(vs[k],Symbol(id))+35)) for k in eachindex(vs))
            @test error<1e-10;println("$id -> $muscle maximum mapping error: $error")
        end
        audit=JSON3.read(read("output/muscle05/probe_$id/audit.json",String)); @test Set(String.(audit.active_slots))==Set(keys(expected))
        positive ? (@test maximum(x.V07 for x in act)>0 && maximum(x.V09 for x in act)>0) : (@test maximum(maximum(Float64[x[j] for j in 2:49]) for x in act)==0)
    end
    for mode in ("none","both"), condition in ("rest","pulse")
        a=JSON3.read(read("output/muscle05/$(mode)_$(condition)/audit.json",String)); @test a.inputs_unchanged && a.csv_round_trip && a.time_count==301
        condition=="rest" && (@test max(abs(a.min_drive_mV),abs(a.max_positive_drive_mV))<=1e-6 && a.max_activity<=1e-10)
        mode=="none" && condition=="pulse" && (@test isempty(a.active_slots))
        mode=="both" && condition=="pulse" && (@test !isempty(a.active_slots))
    end
    plm=findall(in(["PLML","PLMR"]),names); @test all(iszero,P[:,plm])
    perm=reverse(1:length(names)); d=reshape(collect(1.0:length(names)),1,:)
    @test maximum(abs.(readout(d,P,m).u .- readout(d[:,perm],P[:,perm],m).u))<1e-10
end
