include("run_worm_closed_loop.jl")
using OrdinaryDiffEq, Sundials, NPZ, JSON3, LinearAlgebra

function run_current_bdf08_3(out,amp)
    ispath(out) && error("output exists: $out")
    sys=setup_closed("output/worm_registry","output/cook279","data/neurons.json","data/emask_mat_v1.npy","output/worm_nmj")
    hashes=Dict(p=>sha_file(p) for p in sys.paths)
    duration=15.; dt=.001; rtol=parse(Float64,get(ENV,"RTOL","1e-7")); atol=parse(Float64,get(ENV,"ATOL","1e-6")); tgrid=collect(0.:dt:duration); n=length(sys.names)
    targets=[only(findall(==(id),sys.names)) for id in ("PLML","PLMR")]
    u0=[sys.v;sys.s]; dv=zeros(n); ds=zeros(n); leak=zeros(n); chem=zeros(n); gap=zeros(n); I=zeros(n)
    function rhs!(du,u,p,t)
        v=@view u[1:n]; s=@view u[n+1:2n]
        fill!(I,0.); t < duration && amp!=0 && (I[targets].=amp)
        rhs_coupled!(dv,ds,v,s,I,sys.C,sys.g,sys.EL,sys.v,sys.ar,sys.ad,sys.beta,sys.ce,sys.ge,leak,chem,gap)
        du[1:n].=dv; du[n+1:2n].=ds
        nothing
    end
    prob=ODEProblem(rhs!,u0,(0.,duration))
    started=time()
    sol=solve(prob,CVODE_BDF();saveat=tgrid,reltol=rtol,abstol=atol,save_everystep=false)
    occursin("Success",string(sol.retcode)) || error("CVODE_BDF failed: $(sol.retcode)")
    length(sol.u)==length(tgrid) || error("saved time length mismatch")
    V=reduce(vcat,(reshape(u[1:n],1,:) for u in sol.u)); S=reduce(vcat,(reshape(u[n+1:2n],1,:) for u in sol.u))
    all(isfinite,V)&&all(isfinite,S)||error("nonfinite BDF state")
    stage=mktempdir(dirname(abspath(out));prefix=".current-bdf08-3-")
    try
        mkpath(stage)
        Igrid=zeros(length(tgrid),n); amp!=0 && (Igrid[1:end-1,targets].=amp)
        NPZ.npzwrite(joinpath(stage,"current_bdf_timeseries.npz"),Dict("time_s"=>tgrid,"voltage_mV"=>V,"synaptic_gate"=>S,"external_current_pA"=>Igrid))
        json=Dict("status"=>"completed","profile_id"=>"C0_current_08A_neural_only",
          "parent"=>"08-2 current Cook fixed-Vstar baseline","duration_s"=>duration,"saved_dt_s"=>dt,
          "solver"=>"Sundials CVODE_BDF via Julia DifferentialEquations","rtol"=>rtol,"atol"=>atol,
          "initial_state"=>"same constructed Vstar/sstar as 08-2 RK4 C0","input"=>amp==0 ? "no input" : "PLML/R $(amp)pA over [0,15); endpoint is zero",
          "amplitude_pA"=>amp,
          "cell_order"=>sys.names,"n_saved"=>length(tgrid),"retcode"=>string(sol.retcode),
          "duration_wall_s"=>time()-started,"data_hashes"=>hashes,"current_equation"=>"same rhs_coupled! post-voltage equation as C0","julia_version"=>string(VERSION))
        open(joinpath(stage,"run_manifest.json"),"w") do io;JSON3.pretty(io,json);println(io);end
        Dict(p=>sha_file(p) for p in sys.paths)==hashes || error("source data changed during BDF run")
        mkpath(dirname(abspath(out)));mv(stage,out)
        println("current C0 BDF comparison saved to $out; wall=$(json["duration_wall_s"])s")
    finally
        isdir(stage)&&rm(stage;recursive=true)
    end
end

length(ARGS) in (1,2) || error("usage: julia --project=. scripts/run_current_bdf08_3.jl OUTDIR [AMPLITUDE_P_A]")
run_current_bdf08_3(ARGS[1],length(ARGS)==2 ? parse(Float64,ARGS[2]) : 2000.)
