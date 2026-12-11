include("worm_muscle.jl")
function probe(id,out)
    id in ("VB01","VD01") || error("probe must be VB01 or VD01")
    ispath(out) && error("output exists: $out")
    reg="output/worm_registry"; names,_,indices,paths=load_selection(reg); n=length(names); i=only(findall(==(id),names))
    cfg=JSON3.read(read("configs/worm_coupling.json",String)); dt=Float64(cfg.dt_s); ns=steps(cfg.duration_s,dt,"duration"); stride=steps(cfg.record_dt_s,dt,"record interval")
    C=fill(Float64(cfg.defaults.capacitance_nF),n);g=fill(Float64(cfg.defaults.leak_conductance_nS),n);EL=fill(Float64(cfg.defaults.leak_reversal_mV),n)
    ar=fill(Float64(cfg.coupling.rise_rate_per_s),n);ad=fill(Float64(cfg.coupling.decay_rate_per_s),n);beta=fill(Float64(cfg.coupling.sigmoid_slope_per_mV),n)
    W=zeros(n,n);H=zeros(n,n);E=zeros(n,n);v,s=reference_state(C,g,EL,ar,ad,W,H,E)
    stim=[(index=i,start=steps(1.,dt,"start"),stop=steps(1.5,dt,"end"),amplitude=.1)]
    z=simulate_coupled(C,g,EL,ar,ad,beta,v,v,s,W,H,E,dt,ns,stride,stim)
    parent=dirname(abspath(out));mkpath(parent);stage=mktempdir(parent;prefix=".probe-")
    try
        for (f,a) in [("voltage_mV.csv",z.V),("synaptic_activity.csv",z.S),("external_current_pA.csv",z.I),("leak_current_pA.csv",z.leak),("chemical_current_pA.csv",z.chem),("gap_current_pA.csv",z.gap)]
            p=joinpath(stage,f);write_series(p,names,z.time,a);verify_series(p,names,z.time,a)
        end
        CSV.write(joinpath(stage,"parameters.csv"),[(baseline_index=j-1,cell_id=names[j],registry_index=indices[j],C_nF=C[j],g_L_nS=g[j],E_L_mV=EL[j],V0_mV=v[j],tau_s=C[j]/g[j],a_r_per_s=ar[j],a_d_per_s=ad[j],beta_per_mV=beta[j],V_theta_mV=v[j],V_star_mV=v[j],s_star=s[j]) for j in 1:n])
        meta=Dict("model_id"=>"worm_conductance_coupling_v0","mode"=>"none","condition"=>"probe_"*id,"initial_state_policy"=>"constructed reference; fixed V_theta=V_star","cell_order"=>names,"stimulus"=>Dict("cell_ids"=>[id],"start_s"=>1.,"end_s"=>1.5,"amplitude_pA"=>.1),"dt_s"=>dt,"record_dt_s"=>cfg.record_dt_s,"duration_s"=>cfg.duration_s,"input_sha256"=>Dict(p=>sha_file(p) for p in paths),"chemical_coupling_enabled"=>false,"gap_coupling_enabled"=>false,"sensory_transduction_enabled"=>false,"julia_version"=>string(VERSION))
        open(joinpath(stage,"run_manifest.json"),"w") do io;JSON3.pretty(io,meta);println(io);end
        mv(stage,out);println("probe $id saved $out")
    finally;isdir(stage) && rm(stage;recursive=true);end
end
length(ARGS)==2 || error("usage: julia --project=. scripts/run_muscle_probe.jl VB01|VD01 OUT")
probe(ARGS[1],ARGS[2])
