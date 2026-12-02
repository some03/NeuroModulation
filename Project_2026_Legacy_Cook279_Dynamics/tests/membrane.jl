using Test, CSV, JSON3
include("../scripts/worm_membrane_core.jl")
analytic(t,E,V0,I,g,C)=E+I/g+(V0-E-I/g)*exp(-t/(C/g))
@testset "passive membrane and event timing" begin
    C=[0.0015,0.003]; g=[0.01,0.01]; E=[-35.0,-35.0]; V0=copy(E)
    rest=simulate(C,g,E,V0,0.001,3000,10,NamedTuple[])
    @test maximum(abs.(rest.voltage .+35)) <= 1e-12
    constant=simulate(C,g,E,V0,0.001,3000,10,[(index=1,start=0,stop=3000,amplitude=0.1),(index=2,start=0,stop=3000,amplitude=0.1)])
    err=maximum(abs(constant.voltage[i,j]-analytic(t,E[j],V0[j],0.1,g[j],C[j])) for (i,t) in enumerate(constant.times),j in 1:2)
    @test err < 1e-6
    @test abs(constant.voltage[16,1]-(-28.6787944117))<1e-6
    pulse=simulate(C,g,E,V0,0.001,3000,10,[(index=1,start=1000,stop=1500,amplitude=0.1)])
    vp=analytic(0.5,-35.0,-35.0,0.1,0.01,0.0015)
    exact(t)=t<1 ? -35.0 : t<1.5 ? analytic(t-1,-35.0,-35.0,0.1,0.01,0.0015) : analytic(t-1.5,-35.0,vp,0.0,0.01,0.0015)
    perr=maximum(abs(pulse.voltage[i,1]-exact(t)) for (i,t) in enumerate(pulse.times))
    @test perr < 1e-6
    @test all(pulse.current[i,1]==(1<=t<1.5 ? 0.1 : 0.0) for (i,t) in enumerate(pulse.times))
    @test pulse.voltage[151,1]>-35 && pulse.current[151,1]==0
    neg=simulate(C,g,E,[-30.0,-35.0],0.001,1000,10,[(index=2,start=0,stop=1000,amplitude=-0.1)])
    @test maximum(abs(neg.voltage[i,1]-analytic(t,-35,-30,0,0.01,0.0015)) for (i,t) in enumerate(neg.times))<1e-6
    @test maximum(abs(neg.voltage[i,2]-analytic(t,-35,-35,-0.1,0.01,0.003)) for (i,t) in enumerate(neg.times))<1e-6
    @test neg.voltage[end,2] < -35
    half=simulate(C,g,E,V0,0.0005,6000,20,[(index=1,start=2000,stop=3000,amplitude=0.1)])
    @test maximum(abs.(half.voltage.-pulse.voltage))<1e-6
    @test_throws ErrorException simulate([0.0],g[1:1],E[1:1],V0[1:1],0.001,1000,10,NamedTuple[])
    @test_throws ErrorException simulate(C,[0.0,0.01],E,V0,0.001,1000,10,NamedTuple[])
    @test_throws ErrorException simulate(C,g,[NaN,-35],V0,0.001,1000,10,NamedTuple[])
    @test_throws ErrorException simulate(C,g,E,V0,0.1,1000,10,NamedTuple[])
    @test_throws ErrorException simulate(C,g,E,V0,0.001,1001,10,NamedTuple[])
    @test_throws ErrorException steps(0.0004,0.001,"time")
    @test_throws ErrorException steps(-0.001,0.001,"time")
    names=["A","B"]; registry=["A","B","C"]
    @test_throws ErrorException resolve_stimuli([(cell_ids=["C"],start_s=0.0,end_s=1.0,amplitude_pA=1.0)],names,registry,0.001,3000)
    @test_throws ErrorException resolve_stimuli([(cell_ids=["D"],start_s=0.0,end_s=1.0,amplitude_pA=1.0)],names,registry,0.001,3000)
    @test_throws ErrorException resolve_stimuli([(cell_ids=["A","A"],start_s=0.0,end_s=1.0,amplitude_pA=1.0)],names,registry,0.001,3000)
    @test_throws ErrorException resolve_stimuli([(cell_ids=["A"],start_s=2.0,end_s=4.0,amplitude_pA=1.0)],names,registry,0.001,3000)
    @test_throws ErrorException resolve_stimuli([(cell_ids=["A"],start_s=0.0,end_s=1.0,amplitude_pA=Inf)],names,registry,0.001,3000)
    @test_throws ErrorException resolve_stimuli([(cell_ids=["A"],start_s=0.0,end_s=1.0,amplitude_pA=1.0),(cell_ids=["A"],start_s=0.5,end_s=1.5,amplitude_pA=1.0)],names,registry,0.001,3000)
    println("constant analytic max error: $err; pulse analytic max error: $perr; half-step max error: $(maximum(abs.(half.voltage.-pulse.voltage)))")
end
@testset "saved 279-cell experiments" begin
    names,reg,_,_=load_selection("output/worm_registry")
    for condition in ("rest","pulse")
        dir="output/membrane_"*condition; f=CSV.File(joinpath(dir,"voltage_mV.csv");normalizenames=false); rows=collect(f)
        @test propertynames(f)==[Symbol("time_s"); Symbol.(names)]
        @test length(rows)==301
        @test all(isfinite(r[j]) for r in rows for j in 1:280)
        pulseinds=findall(in(["PLML","PLMR"]),names)
        targets=[maximum(abs(r[i+1]+35) for r in rows) for i in pulseinds]
        other=maximum(abs(r[i+1]+35) for r in rows for i in eachindex(names) if !(i in pulseinds))
        @test other<=1e-12
        @test condition=="pulse" ? all(>(0),targets) : all(<=(1e-12),targets)
        println("$condition target maximum change: $targets mV; other maximum change: $other mV")
    end
end
@testset "saved pulse against analytic solution and half-step" begin
    names,reg,_,_=load_selection("output/worm_registry")
    v=collect(CSV.File("output/membrane_pulse/voltage_mV.csv"; normalizenames=false))
    currents=collect(CSV.File("output/membrane_pulse/external_current_pA.csv"; normalizenames=false))
    cfg=JSON3.read(read("configs/worm_membrane_pulse.json",String)); par=params(cfg,length(names))
    events=resolve_stimuli(cfg.stimuli,names,reg,0.0005,6000)
    half=simulate(par.C,par.g,par.E,par.V0,0.0005,6000,20,events)
    vp=analytic(0.5,-35.0,-35.0,0.1,0.01,0.0015)
    exact(t)=t<1 ? -35.0 : t<1.5 ? analytic(t-1,-35.0,-35.0,0.1,0.01,0.0015) : analytic(t-1.5,-35.0,vp,0.0,0.01,0.0015)
    target=findall(in(["PLML","PLMR"]),names)
    erroranalytic=maximum(abs(v[i][j+1]-exact(v[i].time_s)) for i in eachindex(v),j in target)
    errorhalf=maximum(abs(v[i][j+1]-half.voltage[i,j]) for i in eachindex(v),j in eachindex(names))
    @test erroranalytic<1e-6
    @test errorhalf<1e-6
    @test all(currents[i][j+1]==(1<=v[i].time_s<1.5 ? 0.1 : 0.0) for i in eachindex(v),j in target)
    @test all(currents[i][j+1]==0 for i in eachindex(v),j in eachindex(names) if !(j in target))
    println("saved pulse analytic max error: $erroranalytic; all-cell half-step max error: $errorhalf")
end
