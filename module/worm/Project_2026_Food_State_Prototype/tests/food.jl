using Test, SHA, JSON3
include(joinpath(@__DIR__, "../src/worm_food.jl"))
const OUTPUT_ROOT=joinpath(@__DIR__, "../../fundamental/output")
const DATA_ROOT=joinpath(@__DIR__, "../../fundamental/data")
@testset "food, NSM, and neuromodulator components (08B)" begin
    @test ingestion_proxy(.1) ≈ 1/6 atol=1e-15
    @test ingestion_proxy(1.) ≈ 2/3 atol=1e-15
    @test ingestion_proxy(1.;p_eat=0.) == 0
    @test ingestion_proxy(0.) == 0
    @test_throws ErrorException ingestion_proxy(-.1)
    @test_throws ErrorException ingestion_proxy(NaN)
    @test_throws ErrorException ingestion_proxy(1.;p_eat=1.1)
    @test_throws ErrorException ingestion_proxy(1.;K_f=0.)
    ar=[1/1.5,2.,.8];ad=[5/1.5,.7,3.]
    ss=ar./(ar.+2 .*ad);sm=ar./(ar.+ad)
    @test neural_activity_proxy(ss,ar,ad)==zeros(3)
    @test neural_activity_proxy(sm,ar,ad)==ones(3)
    @test neural_activity_proxy((ss.+sm)./2,ar,ad)≈fill(.5,3)
    @test_throws ErrorException neural_activity_proxy(ss,ar,zeros(3))

    names,registry,_,paths=load_selection(joinpath(OUTPUT_ROOT,"worm_registry"))
    target=vcat(FOOD_AIA,FOOD_PDF,FOOD_Q,FOOD_MOD1)
    @test length(unique(target))==18
    @test length(unique(FOOD_Q))==8 && length(unique(FOOD_MOD1))==6 && length(unique(FOOD_PDFR))==8
    @test intersect(FOOD_Q,FOOD_MOD1)==["AIYL","AIYR"]
    @test all(id->id in names,target)
    @test "NSML" in registry && "NSMR" in registry
    @test !("NSML" in names) && !("NSMR" in names)
    basehash=Dict(p=>bytes2hex(open(sha256,p)) for p in paths)
    sys=setup_closed(joinpath(OUTPUT_ROOT,"worm_registry"),joinpath(OUTPUT_ROOT,"cook279"),joinpath(DATA_ROOT,"neurons.json"),joinpath(DATA_ROOT,"emask_mat_v1.npy"),joinpath(OUTPUT_ROOT,"worm_nmj"))
    @test size(sys.W)==(279,279) && size(sys.H)==(279,279) && size(sys.P)==(95,279)
    @test length(FOOD_NSM_STATE_NAMES)==10
    @test basehash==Dict(p=>bytes2hex(open(sha256,p)) for p in paths)

    ql=ingestion_proxy(.1);qh=ingestion_proxy(1.)
    fixed(q)=begin n=.5;for _ in 1:2000;n=food_sigmoid(-1.5+3q-2n);end;n end
    @test fixed(ql) ≈ .19834264 atol=1e-8
    @test fixed(qh) ≈ .41718010 atol=1e-8
    y=zeros(10); f=food_rhs(y,ql,0.,0.,0.)
    @test f[1]==f[2] && f[1]>0
    @test f[3:4]==[0.,0.]
    @test f[5:10]==zeros(6)
    y2=zeros(10); y2[2]=.3; f2=food_rhs(y2,ql,0.,0.,0.)
    @test f2[1]!=f2[2]
    @test f2[4]≈.3/120
    yobs=zeros(10);yobs[1]=1.;@test food_rhs(yobs,ql,0.,0.,0.)[9]≈2.

    # RK4 against closed form for fixed release/drive filters.
    dt=.01;T=10.;N=round(Int,T/dt)
    h=0.;for _ in 1:N;k1=food_release_rhs(h,1.,10.);k2=food_release_rhs(h+dt*k1/2,1.,10.);k3=food_release_rhs(h+dt*k2/2,1.,10.);k4=food_release_rhs(h+dt*k3,1.,10.);h+=dt*(k1+2k2+2k3+k4)/6;end
    @test abs(h-(1-exp(-T/10)))<1e-10
    pd=0.;for _ in 1:N;k1=food_release_rhs(pd,.8,30.);k2=food_release_rhs(pd+dt*k1/2,.8,30.);k3=food_release_rhs(pd+dt*k2/2,.8,30.);k4=food_release_rhs(pd+dt*k3,.8,30.);pd+=dt*(k1+2k2+2k3+k4)/6;end
    @test abs(pd-.8*(1-exp(-T/30)))<1e-10
    targetrho=1/(.5+1);rho=0.;for _ in 1:N;k1=food_rho_rhs(rho,1.);k2=food_rho_rhs(rho+dt*k1/2,1.);k3=food_rho_rhs(rho+dt*k2/2,1.);k4=food_rho_rhs(rho+dt*k3,1.);rho+=dt*(k1+2k2+2k3+k4)/6;end
    @test abs(rho-targetrho*(1-exp(-T/5)))<1e-10
    state=zeros(10);for _ in 1:12000;k1=food_rhs(state,qh,.2,.8,.1);k2=food_rhs(state+dt*k1/2,qh,.2,.8,.1);k3=food_rhs(state+dt*k2/2,qh,.2,.8,.1);k4=food_rhs(state+dt*k3,qh,.2,.8,.1);state+=dt*(k1+2k2+2k3+k4)/6;end
    @test all(x->-1e-10<=x<=1+1e-10,state)

    v=fill(-35.,279); ih,ip=food_currents(names,v,.5,.5)
    @test all(ih[i]==-.325 for i in [only(findall(==(id),names)) for id in FOOD_MOD1])
    @test all(ip[i]==1. for i in [only(findall(==(id),names)) for id in FOOD_PDFR])
    @test count(!iszero,ih)==6 && count(!iszero,ip)==8
    @test all(ih[only(findall(==(id),names))]==0 for id in setdiff(names,FOOD_MOD1))
    @test all(ip[only(findall(==(id),names))]==0 for id in setdiff(names,FOOD_PDFR))
    @test all(iszero,first(food_currents(names,v,.5,.5;gH=0.)))
    @test all(iszero,last(food_currents(names,v,.5,.5;AP=0.)))
    @test FOOD_MOD1∩FOOD_PDFR==["AIYL","AIYR"]
    diag=food_diagnostics()
    @test diag["current_5HT_at_minus35_rho_half"]==-.325
    @test diag["current_PDF_at_rho_half"]==1.
end
