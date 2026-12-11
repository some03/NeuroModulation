using Test
include("../scripts/worm_coupling.jl")
@testset "coupling conversion and currents" begin
 A=[0. 2 0;0 0 0;0 1 0]; B=[5. 2 0;4 6 0;0 0 0]; mask=zeros(3,3)
 W,H,E=convert_coupling(A,B,mask,1.,0.5)
 @test W[1,2]≈2/3 && W[3,2]≈1/3 && sum(W[:,2])≈1
 @test all(iszero,W[:,1]) && H[1,1]==0 && H[2,2]==0 && H[1,2]≈0.5 && H==H'
 ce,ge=edges_for(W,H,E); l=zeros(3); c=zeros(3); gap=zeros(3)
 currents!(l,c,gap,[-35.,-35.,-35.],[0.2,0.,0.],fill(0.01,3),fill(-35.,3),ce,ge)
 @test c[1]==0 && c[2]<0
 @test abs(sum(gap))<1e-14
 currents!(l,c,gap,[-25.,-35.,-40.],[0.2,0.,0.],fill(0.01,3),fill(-35.,3),ce,ge)
 @test abs(sum(gap))<1e-14 && dot([-25.,-35.,-40.],gap)>=0
 W=zeros(3,3); W[1,2]=0.01; E=zeros(3,3); ce,_=edges_for(W,zeros(3,3),E)
 currents!(l,c,gap,fill(-35.,3),[0.2,0.,0.],fill(0.01,3),fill(-35.,3),ce,NamedTuple[])
 @test c[2]≈-0.07 && c[1]==0
 E[1,2]=-48; ce,_=edges_for(W,zeros(3,3),E); currents!(l,c,gap,fill(-35.,3),[0.2,0.,0.],fill(0.01,3),fill(-35.,3),ce,NamedTuple[])
 @test c[2]≈0.026
 W[1,3]=0.01; E[1,3]=0; W[1,1]=0.01; ce,_=edges_for(W,zeros(3,3),E); currents!(l,c,gap,fill(-35.,3),[0.2,0.,0.],fill(0.01,3),fill(-35.,3),ce,NamedTuple[])
 @test c[1]≈-0.07 && c[2]≈0.026 && c[3]≈-0.07
end
@testset "integration and baseline" begin
 n=2; C=fill(0.0015,n); g=fill(0.01,n); EL=fill(-35.,n); ar=fill(1/1.5,n); ad=fill(5/1.5,n); beta=fill(.125,n)
 W=zeros(n,n); E=zeros(n,n); H=[0. 0.01;0.01 0.]; vs,ss=reference_state(C,g,EL,ar,ad,W,H,E)
 @test maximum(abs.(vs.-EL))<1e-12 && maximum(abs.(ss.-1/11))<1e-15
 res=simulate_coupled(C,g,EL,ar,ad,beta,vs,[-25.,-35.],ss,W,H,E,0.0001,10000,100,NamedTuple[])
 err=maximum(abs(res.V[k,i]-(-35+5*exp(-t/0.15)+(i==1 ? 5 : -5)*exp(-20*t))) for (k,t) in enumerate(res.time),i in 1:2)
 @test err<1e-6
 gate=simulate_coupled(C,g,EL,ar,ad,beta,EL,EL,[0.4,0.3],W,zeros(n,n),E,0.0001,10000,100,NamedTuple[])
 gateerr=maximum(abs(gate.S[k,i]-(1/11+([0.4,0.3][i]-1/11)*exp(-(ar[i]/2+ad[i])*t))) for (k,t) in enumerate(gate.time),i in 1:2)
 @test gateerr<1e-8
 println("gap analytic max error: $err, gate analytic max error: $gateerr")
end
@testset "fixed gate chemical analytical and uncoupled reduction" begin
 C=fill(.0015,2); g=fill(.01,2); EL=fill(-35.,2); ar=fill(1/1.5,2); ad=fill(5/1.5,2); beta=fill(.125,2)
 W=[0. .01;0. 0.]; H=zeros(2,2); E=zeros(2,2); theta=fill(-35.,2); s=fill(1/11,2); V0=fill(-35.,2)
 # Presynaptic V is clamped by choosing zero incoming chemical and initial equilibrium; s stays at 1/11.
 r=simulate_coupled(C,g,EL,ar,ad,beta,theta,V0,s,W,H,E,.0001,10000,100,NamedTuple[])
 geff=.01+.01/11; eff=(-.35)/geff
 err=maximum(abs(r.V[k,2]-(eff+(-35-eff)*exp(-geff*t/.0015))) for (k,t) in enumerate(r.time))
 @test err<1e-6
 @test maximum(abs.(r.S[:,1].-1/11))<1e-12
 zeroW,zeroH,_=convert_coupling(ones(2,2),ones(2,2),zeros(2,2),0.,0.)
 @test all(iszero,zeroW) && all(iszero,zeroH)
 stim=[(index=1,start=10000,stop=15000,amplitude=.1)]
 coupled=simulate_coupled(C,g,EL,ar,ad,beta,EL,V0,s,zeroW,zeroH,E,.0001,30000,100,stim)
 old=simulate(C,g,EL,V0,.001,3000,10,[(index=1,start=1000,stop=1500,amplitude=.1)])
 diff=maximum(abs.(coupled.V.-old.voltage)); @test diff<1e-6
 @test maximum(abs.(coupled.I.-old.current))==0
 @test maximum(abs.(coupled.leak.-old.leak))<1e-6
 @test maximum(abs.(coupled.chem))==0 && maximum(abs.(coupled.gap))==0
 println("fixed-gate chemical analytic max error: $err; uncoupled reduction max error: $diff")
end
@testset "saved output integrity" begin
    using CSV, JSON3
    root="output/worm_coupling_verified"
    a=JSON3.read(read(joinpath(root,"experiment_audit.json"),String))
    @test a.status=="success" && a.inputs_unchanged
    @test (a.raw_chemical_nonzero,a.raw_chemical_diagonal_nonzero,a.raw_gap_nonzero,a.raw_gap_diagonal_nonzero,a.gap_edges)==(3557,37,2115,12,1052)
    for mode in ("none","gap_only","chemical_only","both"), condition in ("rest","pulse")
        d=joinpath(root,mode,condition); p=JSON3.read(read(joinpath(d,"run_manifest.json"),String)); audit=JSON3.read(read(joinpath(d,"audit.json"),String))
        @test length(p.cell_order)==279 && audit.status=="success" && audit.input_unchanged
        @test length(collect(CSV.File(joinpath(d,"voltage_mV.csv"))))==301
    end
end
