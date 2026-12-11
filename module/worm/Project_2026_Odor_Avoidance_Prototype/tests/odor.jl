using Test
include(joinpath(@__DIR__, "../src/worm_odor.jl"))
const OUTPUT_ROOT=joinpath(@__DIR__, "../../fundamental/output")
@testset "odor field and sensory" begin
    n=inv(sqrt(2.)); @test odor_field(0.,0.)≈.5
    @test odor_field(-.025*n,-.025*n)≈.1 && odor_field(.025*n,.025*n)≈.9
    @test odor_field(.01*n,.01*n)≈odor_field(.01,0.;normal=(1.,0.))
    @test odor_sense(0.,.63)==0 && odor_sense(1.,0.)==5
    @test prob_ventral(.1)>.5 && prob_ventral(-.1)<.5 && prob_ventral(0)==.5
    dt=.001;b=0.; maxerr=0.
    for i in 1:2000
        f(x)=(1-x)/2;k1=f(b);k2=f(b+dt*k1/2);k3=f(b+dt*k2/2);k4=f(b+dt*k3);b+=dt*(k1+2k2+2k3+k4)/6
        maxerr=max(maxerr,abs(b-(1-exp(-i*dt/2))))
    end
    @test maxerr<1e-8 && abs(b-(1-exp(-1)))<1e-8 && abs(odor_sense(1.,b)-5*(1-.5*(1-exp(-1))))<1e-7
    d=0.;for _ in 1:2000;d+=dt*((.5-.5)*.3-d)/2;end;@test d==0
    dplus=0.;dminus=0.;for _ in 1:1000;dplus+=dt*(.2*.3-dplus)/2;dminus+=dt*(-.2*.3-dminus)/2;end
    @test dplus>0 && dminus<0 && prob_ventral(dplus)>.5 && prob_ventral(dminus)<.5
end
@testset "controller and observation" begin
    c=OdorController(1);for tick in 0:9;controller_tick!(c,tick,.05,0.,0.);end;@test c.state=="WAIT"
    controller_tick!(c,10,.05,0.,0.);@test c.state=="REV_DRIVE"
    for tick in 11:110;controller_tick!(c,tick,.1,0.,0.);end;@test c.state=="TURN_PREP" && length(c.eventlog)==2
    for tick in 111:150;controller_tick!(c,tick,.1,0.,0.);end;@test c.state=="TURN_DRIVE"
    for tick in 151:300;controller_tick!(c,tick,.1,0.,0.);end;@test c.state=="REFRACTORY"
    for tick in 301:700;controller_tick!(c,tick,.1,0.,0.);end;@test c.state=="WAIT" && c.events==1
    for tick in 701:800;controller_tick!(c,tick,.1,0.,0.);end;@test c.events==1
    c2=OdorController(1);for tick in 0:110;controller_tick!(c2,tick,.1,0.,0.);end;@test c2.eventlog[2].u==c.eventlog[2].u && c2.side==c.side
    off=OdorController(1);for tick in 0:500;controller_tick!(off,tick,1.,1.,0.;enabled=false);end;@test isempty(off.eventlog) && off.events==0
    dt=.001;x=0.;f(x)=(.8-x)/.5; for _ in 1:1000;k1=f(x);k2=f(x+dt*k1/2);k3=f(x+dt*k2/2);k4=f(x+dt*k3);x+=dt*(k1+2k2+2k3+k4)/6;end
    @test abs(x-.8*(1-exp(-2)))<1e-8
end
@testset "controller target names and amplitudes" begin
    names=String[string(x.cell_id) for x in CSV.File(joinpath(OUTPUT_ROOT,"worm_registry/baseline279_index_map.csv"))]
    for (key,expected) in CTRL_CELLS
        @test all(name->name in names,expected)
    end
    c=OdorController(1);c.state="TURN_DRIVE";c.side="V";v=controller_current(c,names)
    @test count(!iszero,v)==4 && all(v[findfirst(==(id),names)]==10 for id in ["SMDVL","SMDVR","RMDVL","RMDVR"])
end
@testset "controller current separation and sensory switch-off" begin
    names=String[string(x.cell_id) for x in CSV.File(joinpath(OUTPUT_ROOT,"worm_registry/baseline279_index_map.csv"))]; c=OdorController(1;forced_side="D")
    c.state="REV_DRIVE"; I=controller_current(c,names);@test count(!iszero,I)==6 && all(I[findfirst(==(id),names)]==10 for id in CTRL_CELLS["REV_DRIVE"])
    c.state="TURN_PREP";c.side="D";I=controller_current(c,names);@test count(!iszero,I)==2 && all(I[findfirst(==(id),names)]==5 for id in CTRL_CELLS["D_PREP"])
    c.state="TURN_DRIVE";I=controller_current(c,names);@test count(!iszero,I)==4 && all(I[findfirst(==(id),names)]==10 for id in CTRL_CELLS["D_TURN"])
    c.state="REFRACTORY";@test all(iszero,controller_current(c,names));@test all(iszero,controller_current(c,names;enabled=false))
    @test odor_sense(0.,1-exp(-1))==0
    below=OdorController(1);for tick in 0:8;controller_tick!(below,tick,.1,0.,0.);end;controller_tick!(below,9,.01,0.,0.);@test below.above_ticks==0 && below.state=="WAIT"
end
