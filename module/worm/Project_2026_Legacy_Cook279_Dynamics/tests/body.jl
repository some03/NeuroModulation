using Test, CSV, JSON3
include("../scripts/run_worm_closed_loop.jl")
@testset "rod equations and geometry" begin
    p=body_parameters(); y=zeros(52); a=zeros(48)
    @test maximum(abs.(body_rhs(y,a,p).rhs))==0
    a[8]=.01;r=body_rhs(y,a,p)
    expected=[0.,-.20889343721388465,-3.955378692807106,-84.13999324750638,.011887069160438144,84.11060369426373,-.009140323725248301]
    @test maximum(abs.(r.rhs[[27,28,29,35,36,37,52]].-expected))<1e-8
    geo=body_geometry(y,p);@test maximum(abs.([hypot(geo.nx[i+1]-geo.nx[i],geo.ny[i+1]-geo.ny[i])-1 for i in 1:24]))<1e-10
    y[1]=2.;y[2]=-3.;y[3:26].=.7;@test maximum(abs.(body_rhs(y,zeros(48),p).rhs))<1e-10
    terminal=zeros(48);terminal[24]=.01; @test body_rhs(zeros(52),terminal,p).target[end]!=0
    co=zeros(48);co[8]=co[32]=.01;@test maximum(abs.(body_rhs(zeros(52),co,p).rhs))==0
    @test_throws ErrorException body_rhs(zeros(52),fill(1.,48),body_parameters(force_gain=100.))
    @test_throws ErrorException body_rhs(zeros(52),fill(NaN,48),p)
end
@testset "feedback signs" begin
    sys=setup_closed("output/worm_registry","output/cook279","data/neurons.json","data/emask_mat_v1.npy","output/worm_nmj")
    body=zeros(52);z=zeros(18);b,I=feedback(body,z,sys,.1);@test all(iszero,b) && all(iszero,I)
    body[3:26].=collect(0:23).*0.001;b,_=feedback(body,z,sys,.1);@test all(>(0),b)
    _,Iplus=feedback(body,fill(.1,18),sys,.1);_,Iminus=feedback(-body,fill(-.1,18),sys,.1)
    @test maximum(abs.(Iplus.+Iminus))<1e-15
    @test all(Iplus[sys.fb_indices[1:7]].>0) && all(Iplus[sys.fb_indices[8:18]].<0)
    @test all(iszero,Iplus[setdiff(1:279,sys.fb_indices)])
end
@testset "saved body experiments" begin
    d=collect(CSV.File("output/body06/dorsal/body_state.csv"));v=collect(CSV.File("output/body06/ventral/body_state.csv"))
    xerr=maximum(abs(d[i].x0-v[i].x0) for i in eachindex(d));yerr=maximum(abs(d[i].y0+v[i].y0) for i in eachindex(d))
    aerr=maximum(abs(d[i][j]+v[i][j]) for i in eachindex(d),j in vcat(4:27,30:53))
    @test xerr<1e-8 && yerr<1e-8 && aerr<1e-8
    println("mirror x=$xerr y=$yerr angles/omega=$aerr")
    for c in ("rest","coactivation","replay_both_rest","replay_both_pulse_gain0")
        a=JSON3.read(read("output/body06/$c/audit.json",String));@test a.max_abs_angle_rad<=1e-10 && a.max_abs_position_native<=1e-10
    end
    relax=JSON3.read(read("output/body06/relaxation/audit.json",String));@test relax.final_energy_native<relax.initial_energy_native && relax.max_energy_native<=relax.initial_energy_native+1e-8
end
