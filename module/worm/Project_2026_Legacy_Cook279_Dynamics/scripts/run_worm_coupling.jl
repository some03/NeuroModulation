include("worm_coupling.jl")
include("register_worm_cells.jl")

function inputs(regdir,baselinedir,neuronpath,maskpath)
    names,registry,indices,rpaths=load_selection(regdir)
    files=[joinpath(baselinedir,n) for n in ("neurons_modworm279.csv","chemical_raw_279.csv","gap_raw_279.csv","provenance.json","audit.json")]
    paths=abspath.(vcat(rpaths,files,[neuronpath,maskpath])); all(isfile,paths) || error("missing input")
    sha_file(neuronpath)=="980aedeae31efd1b43ad452676929a33496335c34f69bfc74cf4dd8507687887" || error("neurons.json hash mismatch")
    sha_file(maskpath)=="89244cc7368811e84c984b036c1594151e8a468ede985bdadf2bc303e649d004" || error("mask hash mismatch")
    neurons=sort(collect(JSON3.read(read(neuronpath,String)).neurons);by=x->x.index)
    [x.index for x in neurons]==collect(0:278) || error("reference neuron indices mismatch")
    ref=String[string(x.name) for x in neurons]; length(unique(ref))==279 || error("duplicate reference neuron")
    base=collect(CSV.File(files[1])); [(r.source_index,string(r.cell_id)) for r in base]==[(i-1,names[i]) for i in eachindex(names)] || error("baseline names or order mismatch")
    p=JSON3.read(read(files[4],String)); p.matrix_orientation=="pre_rows_post_cols" && p.reference_neuron_file_sha256==sha_file(neuronpath) && p.reference_commit=="10912b4e09c72ba3430573f0b93a48c6e86b5614" || error("baseline provenance mismatch")
    A=check_axes(files[2],names); B=check_axes(files[3],names)
    count(!iszero,A)==3557 && count(!iszero,B)==2115 && maximum(abs.(B.-B'))==2 || error("raw matrix metrics differ")
    mask=NPZ.npzread(maskpath); size(mask)==(279,279) && eltype(mask)==Float64 || error("mask dimensions or type mismatch")
    refidx=Dict(id=>i for (i,id) in enumerate(ref)); all(haskey(refidx,id) for id in names) || error("missing cell in reference mask")
    perm=[refidx[id] for id in names]; mask=mask[perm,perm]
    all(x->x==0 || x==1,mask) || error("mask contains non-binary values")
    names,registry,indices,paths,A,B,mask
end
function run_experiments(regdir,baselinedir,neuronpath,maskpath,configpath,out)
    ispath(out) && error("output exists: $out")
    names,registry,indices,paths,A,B,mask=inputs(regdir,baselinedir,neuronpath,maskpath)
    push!(paths,abspath(configpath)); cfg=JSON3.read(read(configpath,String))
    cfg.model_id=="worm_conductance_coupling_v0" && cfg.initial_state_policy=="constructed_reference" || error("invalid model or initial state policy")
    haskey(cfg.defaults,:initial_voltage_mV) && error("initial_voltage_mV conflicts with constructed reference")
    cp=cfg.coupling; cp.reversal_policy=="modworm_emask_reference" && cp.threshold_policy=="fixed_constructed_reference" || error("unsupported coupling policy")
    dt=Float64(cfg.dt_s); isfinite(dt) && dt>0 || error("invalid dt"); nsteps=steps(cfg.duration_s,dt,"duration"); stride=steps(cfg.record_dt_s,dt,"record interval")
    nsteps>0 && stride>0 && nsteps%stride==0 || error("invalid duration or record interval")
    hashes=Dict(p=>sha_file(p) for p in paths); W0,H0,E=convert_coupling(A,B,mask,Float64(cp.total_chemical_conductance_nS),Float64(cp.gap_conductance_scale_nS)); n=length(names)
    count(!iszero,A)==3557 && count(!iszero,B)==2115 || error("raw counts differ")
    maximum(sum(W0;dims=1))<=cp.total_chemical_conductance_nS+1e-12 && maximum(sum(H0;dims=2))<=cp.gap_conductance_scale_nS+1e-12 || error("normalization failure")
    C=fill(Float64(cfg.defaults.capacitance_nF),n); g=fill(Float64(cfg.defaults.leak_conductance_nS),n); EL=fill(Float64(cfg.defaults.leak_reversal_mV),n); ar=fill(Float64(cp.rise_rate_per_s),n); ad=fill(Float64(cp.decay_rate_per_s),n); beta=fill(Float64(cp.sigmoid_slope_per_mV),n)
    parent=dirname(abspath(out)); mkpath(parent); stage=mktempdir(parent;prefix=".coupling-")
    try
        chem_edges=[(pre_index=j-1,pre_cell=names[j],post_index=i-1,post_cell=names[i],raw=A[j,i],g_nS=W0[j,i],E_mV=E[j,i],polarity_source="modWorm emask M") for j in 1:n for i in 1:n if W0[j,i]>0]
        gap_edges=[(cell_a=names[i],index_a=i-1,cell_b=names[j],index_b=j-1,raw_a_to_b=B[i,j],raw_b_to_a=B[j,i],raw_mean=(B[i,j]+B[j,i])/2,g_nS=H0[i,j]) for i in 1:n for j in i+1:n if H0[i,j]>0]
        CSV.write(joinpath(stage,"chemical_edges.csv"),chem_edges); CSV.write(joinpath(stage,"gap_edges.csv"),gap_edges)
        length(collect(CSV.File(joinpath(stage,"chemical_edges.csv"))))==length(chem_edges) && length(collect(CSV.File(joinpath(stage,"gap_edges.csv"))))==length(gap_edges) || error("edge CSV count mismatch")
        gitroot=dirname(@__DIR__); commit=try readchomp(`git -C $gitroot rev-parse HEAD`) catch; "unavailable" end
        gitstate=try read(`git -C $gitroot status --short --untracked-files=all -- scripts/run_worm_coupling.jl scripts/worm_coupling.jl`,String) catch; "unavailable" end
        modes=["none","gap_only","chemical_only","both"]; stats=Dict(); summaries=NamedTuple[]; target=findall(in(String.(cfg.pulse.cell_ids)),names); length(target)==length(cfg.pulse.cell_ids) || error("pulse cells missing or duplicated"); pulse=resolve_stimuli([cfg.pulse],names,registry,dt,nsteps)
        for mode in modes
            W=mode in ("chemical_only","both") ? W0 : zero(W0); H=mode in ("gap_only","both") ? H0 : zero(H0)
            v,s=reference_state(C,g,EL,ar,ad,W,H,E); ce,ge=edges_for(W,H,E); zerosn=zeros(n)
            dv=zeros(n); ds=zeros(n); l=zeros(n); c=zeros(n); h=zeros(n)
            rhs_coupled!(dv,ds,v,s,zerosn,C,g,EL,v,ar,ad,beta,ce,ge,l,c,h)
            residual=maximum(abs.(dv.*C)); gres=maximum(abs.(ds)); residual<=1e-10 && gres<=1e-12 || error("baseline residual $mode: $residual $gres")
            run=Dict{String,Any}(); half=Dict{String,Any}()
            for condition in ("rest","pulse")
                stim=condition=="pulse" ? pulse : NamedTuple[]
                result=simulate_coupled(C,g,EL,ar,ad,beta,v,v,s,W,H,E,dt,nsteps,stride,stim); run[condition]=result
                if mode!="none"
                    fine=condition=="pulse" ? resolve_stimuli([cfg.pulse],names,registry,dt/2,2*nsteps) : NamedTuple[]
                    half[condition]=simulate_coupled(C,g,EL,ar,ad,beta,v,v,s,W,H,E,dt/2,2*nsteps,2*stride,fine)
                end
                dir=joinpath(stage,mode,condition); mkpath(dir)
                for (file,values) in [("voltage_mV.csv",result.V),("synaptic_activity.csv",result.S),("external_current_pA.csv",result.I),("leak_current_pA.csv",result.leak),("chemical_current_pA.csv",result.chem),("gap_current_pA.csv",result.gap)]
                    path=joinpath(dir,file); write_series(path,names,result.time,values); verify_series(path,names,result.time,values)
                end
                CSV.write(joinpath(dir,"parameters.csv"),[(baseline_index=i-1,cell_id=names[i],registry_index=indices[i],C_nF=C[i],g_L_nS=g[i],E_L_mV=EL[i],V0_mV=v[i],tau_s=C[i]/g[i],a_r_per_s=ar[i],a_d_per_s=ad[i],beta_per_mV=beta[i],V_theta_mV=v[i],V_star_mV=v[i],s_star=s[i]) for i in 1:n])
                manifest=Dict("model_id"=>"worm_conductance_coupling_v0","mode"=>mode,"condition"=>condition,"duration_s"=>cfg.duration_s,"dt_s"=>dt,"record_dt_s"=>cfg.record_dt_s,"resolved_configuration"=>cfg,"stimulus"=>condition=="pulse" ? cfg.pulse : nothing,"C_nF"=>C[1],"g_L_nS"=>g[1],"E_L_mV"=>EL[1],"G_chem_nS"=>cp.total_chemical_conductance_nS,"G_gap_nS"=>cp.gap_conductance_scale_nS,"a_r_per_s"=>ar[1],"a_d_per_s"=>ad[1],"beta_per_mV"=>beta[1],"chemical_coupling_enabled"=>mode in ("chemical_only","both"),"gap_coupling_enabled"=>mode in ("gap_only","both"),"sensory_transduction_enabled"=>false,"muscle_body_enabled"=>false,"modulation_enabled"=>false,"initial_state_policy"=>"constructed reference; fixed V_theta=V_star","polarity"=>"modWorm mask; not receptor identification","chemical_rule"=>"pre-row post-column normalized by incoming sum","gap_rule"=>"symmetric mean, diagonal zero, normalized by max degree","units"=>"s mV nF nS pA","input_sha256"=>hashes,"cell_order"=>names,"rk4"=>"simultaneous V and s; fixed current over step","julia_version"=>string(VERSION),"git_commit"=>commit,"code_git_status"=>gitstate,"command"=>["julia","--project=.","scripts/run_worm_coupling.jl","--registry-dir",regdir,"--baseline-dir",baselinedir,"--neurons",neuronpath,"--mask",maskpath,"--config",configpath,"--out",out],"code_sha256"=>sha_file(abspath(@__FILE__)),"core_sha256"=>sha_file(joinpath(@__DIR__,"worm_coupling.jl")))
                audit=Dict("status"=>"success","shape"=>[length(result.time),n],"csv_round_trip"=>true,"baseline_current_residual_pA"=>residual,"baseline_gate_residual_per_s"=>gres,"s_range"=>[minimum(result.S),maximum(result.S)],"rate_dt"=>result.rate*dt,"chemical_edges"=>length(chem_edges),"gap_edges"=>length(gap_edges))
                pr=collect(CSV.File(joinpath(dir,"parameters.csv")))
                length(pr)==n && all(i->(pr[i].baseline_index,string(pr[i].cell_id),pr[i].registry_index,pr[i].V_star_mV,pr[i].s_star)==(i-1,names[i],indices[i],v[i],s[i]),1:n) || error("parameter CSV round-trip mismatch")
                for (f,obj) in [("run_manifest.json",manifest),("audit.json",audit)]
                    open(joinpath(dir,f),"w") do io; JSON3.pretty(io,obj); println(io); end
                    JSON3.read(read(joinpath(dir,f),String))
                end
            end
            dv0=run["pulse"].V.-run["rest"].V; ds0=run["pulse"].S.-run["rest"].S
            reachable=falses(n); reachable[target].=true
            for _ in 1:n
                old=copy(reachable)
                for (j,i) in Tuple.(findall(!iszero,W)); old[j] && (reachable[i]=true); end
                for (i,j) in Tuple.(findall(!iszero,H)); old[j] && (reachable[i]=true); end
                reachable==old && break
            end
            maxv=[maximum(abs.(dv0[:,i])) for i in 1:n]; maxs=[maximum(abs.(ds0[:,i])) for i in 1:n]
            for i in 1:n; push!(summaries,(mode=mode,cell_id=names[i],max_abs_delta_V_mV=maxv[i],max_abs_delta_s=maxs[i],target=i in target,reachable=reachable[i])); end
            for i in 1:n; !reachable[i] && maxv[i]>1e-9 && error("unreachable response: $(names[i]) in $mode"); end
            off=[i for i in 1:n if !(i in target)]; nonmax=maximum(maxv[off]); isempty(ce) && isempty(ge) ? (nonmax<=1e-12 || error("uncoupled response")) : (nonmax>1e-6 || error("no propagated response in $mode"))
            driftv=maximum(abs.(run["rest"].V.-reshape(v,1,:))); drifts=maximum(abs.(run["rest"].S.-reshape(s,1,:)))
            driftv<=1e-6 && drifts<=1e-8 || error("baseline drift $mode: $driftv $drifts")
            differences=Dict{String,Any}()
            for condition in keys(half)
                ev=maximum(abs.(run[condition].V.-half[condition].V)); es=maximum(abs.(run[condition].S.-half[condition].S)); ev<=1e-4 && es<=1e-6 || error("half-step mismatch $mode $condition")
                differences[condition]=Dict("voltage_max_mV"=>ev,"gate_max"=>es)
            end
            for condition in ("rest","pulse")
                path=joinpath(stage,mode,condition,"audit.json"); a=Dict{String,Any}(string(k)=>v for (k,v) in pairs(JSON3.read(read(path,String))))
                a["input_unchanged"]=Dict(p=>sha_file(p) for p in paths)==hashes
                a["parameter_round_trip"]=true; a["half_step_differences"]=get(differences,condition,nothing)
                open(path,"w") do io; JSON3.pretty(io,a); println(io); end
            end
            stats[mode]=Dict("vstar_range_mV"=>[minimum(v),maximum(v)],"baseline_current_residual_pA"=>residual,"baseline_gate_residual_per_s"=>gres,"rest_max_drift_mV"=>driftv,"rest_gate_drift"=>drifts,"target_max_delta_mV"=>maximum(maxv[target]),"nontarget_max_delta_mV"=>nonmax,"nontarget_max_cell"=>names[off[argmax(maxv[off])]],"gate_range"=>[minimum(run["pulse"].S),maximum(run["pulse"].S)],"half_step_differences"=>differences)
            println("$mode: $(stats[mode])"); flush(stdout)
        end
        CSV.write(joinpath(stage,"response_summary.csv"),summaries)
        after=Dict(p=>sha_file(p) for p in paths); hashes==after || error("inputs changed during execution")
        report=Dict("status"=>"success","raw_chemical_nonzero"=>count(!iszero,A),"raw_chemical_diagonal_nonzero"=>count(!iszero,diag(A)),"raw_gap_nonzero"=>count(!iszero,B),"raw_gap_diagonal_nonzero"=>count(!iszero,diag(B)),"raw_gap_max_asymmetry"=>maximum(abs.(B.-B')),"chemical_edges"=>length(chem_edges),"gap_edges"=>length(gap_edges),"inputs_unchanged"=>true,"modes"=>stats)
        open(joinpath(stage,"experiment_audit.json"),"w") do io; JSON3.pretty(io,report); println(io); end
        mv(stage,out); println("output: $out")
    finally
        isdir(stage) && rm(stage;recursive=true)
    end
end
function cli(args)
    length(args)==12 || error("usage: julia --project=. scripts/run_worm_coupling.jl --registry-dir DIR --baseline-dir DIR --neurons FILE --mask FILE --config FILE --out DIR")
    opts=Dict{String,String}()
    for i in 1:2:length(args); haskey(opts,args[i]) && error("duplicate option"); opts[args[i]]=args[i+1]; end
    Set(keys(opts))==Set(["--registry-dir","--baseline-dir","--neurons","--mask","--config","--out"]) || error("invalid options")
    run_experiments(opts["--registry-dir"],opts["--baseline-dir"],opts["--neurons"],opts["--mask"],opts["--config"],opts["--out"])
end
if abspath(PROGRAM_FILE)==@__FILE__; cli(ARGS); end
