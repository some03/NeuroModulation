using CSV, JSON3, SHA, LinearAlgebra
sha_file(p)=bytes2hex(open(sha256,p))
function steps(x,dt,label)
    x isa Real && isfinite(x) && x>=0 || error("$label must be finite and nonnegative")
    q=x/dt; isfinite(q) && q <= typemax(Int) || error("$label exceeds integer step range")
    k=round(Int,q); abs(q-k)<=1e-9 || error("$label must be a multiple of dt (tolerance 1e-9 steps)")
    k
end
function load_selection(dir)
    files=["worm_baseline279.json","baseline279_index_map.csv","neuron_registry_302.csv"]
    paths=[abspath(joinpath(dir,f)) for f in files]
    all(isfile,paths) || error("registry input missing in $dir")
    p=JSON3.read(read(paths[1],String)); m=collect(CSV.File(paths[2])); r=collect(CSV.File(paths[3]))
    p.profile_id=="worm_baseline279" && p.index_base==0 && p.catalog_size==302 && p.selection_count==279 && p.model_dynamics_assigned==false || error("invalid baseline profile")
    names=String.(p.selected_cell_ids); length(names)==279 && length(unique(names))==279 && length(m)==279 && length(r)==302 || error("invalid registry dimensions or duplicate selected names")
    regids=String[string(x.cell_id) for x in r]; length(unique(regids))==302 || error("duplicate registry names")
    for i in eachindex(names)
        k=Int(p.selected_to_registry[i]); 0<=k<302 || error("registry index out of bounds")
        (m[i].baseline_index,string(m[i].cell_id),m[i].registry_index)==(i-1,names[i],k) || error("index map mismatch at $i")
        r[k+1].registry_index==k && regids[k+1]==names[i] && p.registry_to_selected[k+1]==i-1 && p.selection_mask[k+1] || error("registry mapping mismatch for $(names[i])")
    end
    names,regids,Int.(p.selected_to_registry),paths
end
function params(config,n)
    d=config.defaults
    values=[Float64(getproperty(d,k)) for k in (:capacitance_nF,:leak_conductance_nS,:leak_reversal_mV,:initial_voltage_mV)]
    all(isfinite,values) || error("non-finite parameter")
    values[1]>0 && values[2]>0 || error("capacitance and leak conductance must be positive")
    (C=fill(values[1],n),g=fill(values[2],n),E=fill(values[3],n),V0=fill(values[4],n))
end
function resolve_stimuli(stimuli,names,registry,dt,nsteps)
    lookup=Dict(n=>i for (i,n) in enumerate(names)); result=NamedTuple[]; occupied=Dict{Int,Vector{Tuple{Int,Int}}}()
    for s in stimuli
        start=steps(s.start_s,dt,"stimulus start"); stop=steps(s.end_s,dt,"stimulus end")
        0<=start<stop<=nsteps || error("stimulus interval must satisfy 0 <= start < end <= duration")
        amp=Float64(s.amplitude_pA); isfinite(amp) || error("stimulus amplitude must be finite")
        ids=String.(s.cell_ids); length(unique(ids))==length(ids) || error("duplicate stimulus cell")
        isempty(ids) && error("stimulus cell_ids is empty")
        for id in ids
            if !haskey(lookup,id); error(id in registry ? "unselected cell: $id" : "unknown cell: $id"); end
            i=lookup[id]; intervals=get!(occupied,i,Tuple{Int,Int}[])
            any(t->max(t[1],start)<min(t[2],stop),intervals) && error("overlapping stimuli for $id")
            push!(intervals,(start,stop)); push!(result,(index=i,start=start,stop=stop,amplitude=amp))
        end
    end
    result
end
function simulate(C,g,E,V0,dt,nsteps,stride,stimuli)
    n=length(V0); all(length(x)==n for x in (C,g,E)) || error("parameter dimensions mismatch")
    all(isfinite,vcat(C,g,E,V0)) && all(>(0),C) && all(>(0),g) || error("invalid parameters")
    isfinite(dt) && dt>0 && dt<=0.1*minimum(C./g) || error("dt exceeds 0.1 times minimum membrane time constant")
    nsteps>0 && stride>0 && nsteps%stride==0 || error("invalid duration or recording interval")
    nr=div(nsteps,stride)+1; voltage=zeros(nr,n); current=zeros(nr,n); leak=zeros(nr,n); times=zeros(nr); v=copy(V0)
    rhs(vv,I)=(I .- g.*(vv.-E))./C
    for step in 0:nsteps
        I=zeros(n)
        for s in stimuli
            s.start<=step<s.stop && (I[s.index]+=s.amplitude)
        end
        if step%stride==0
            row=div(step,stride)+1; times[row]=step*dt; voltage[row,:]=v; current[row,:]=I; leak[row,:]=g.*(v.-E)
        end
        step==nsteps && break
        k1=rhs(v,I); k2=rhs(v.+(dt/2).*k1,I); k3=rhs(v.+(dt/2).*k2,I); k4=rhs(v.+dt.*k3,I)
        v .+= (dt/6).*(k1.+2 .*k2.+2 .*k3.+k4)
        all(isfinite,v) || error("non-finite voltage at step $step")
    end
    (times=times,voltage=voltage,current=current,leak=leak)
end
function write_series(path,names,t,a)
    CSV.write(path,[(time_s=t[i],(Symbol(names[j])=>a[i,j] for j in eachindex(names))...) for i in eachindex(t)])
end
function verify_series(path,names,t,a)
    f=CSV.File(path;normalizenames=false); propertynames(f)==[Symbol("time_s"); Symbol.(names)] || error("CSV column mismatch: $path")
    rows=collect(f); length(rows)==length(t) || error("CSV row count mismatch: $path")
    for i in eachindex(t)
        rows[i][1]==t[i] || error("CSV time mismatch: $path row $i")
        for j in eachindex(names); rows[i][j+1]==a[i,j] || error("CSV value mismatch: $path row $i cell $(names[j])"); end
    end
end
function run_membrane(regdir,configpath,out,command)
    ispath(out) && error("output exists: $out")
    names,registry,indices,paths=load_selection(regdir); push!(paths,abspath(configpath))
    before=Dict(p=>sha_file(p) for p in paths)
    config=JSON3.read(read(configpath,String)); config.model_id=="worm_membrane_leak_v0" || error("unknown model_id")
    dt=Float64(config.dt_s); isfinite(dt) && dt>0 || error("dt must be finite and positive")
    nsteps=steps(config.duration_s,dt,"duration"); stride=steps(config.record_dt_s,dt,"record interval")
    pars=params(config,length(names)); stim=resolve_stimuli(config.stimuli,names,registry,dt,nsteps)
    result=simulate(pars.C,pars.g,pars.E,pars.V0,dt,nsteps,stride,stim)
    all(isfinite,vcat(result.times,vec(result.voltage),vec(result.current),vec(result.leak))) || error("non-finite results")
    parent=dirname(abspath(out)); mkpath(parent); stage=mktempdir(parent;prefix=".membrane-")
    try
        for (file,a) in [("voltage_mV.csv",result.voltage),("external_current_pA.csv",result.current),("leak_current_pA.csv",result.leak)]
            p=joinpath(stage,file); write_series(p,names,result.times,a); verify_series(p,names,result.times,a)
        end
        CSV.write(joinpath(stage,"parameters.csv"),[(baseline_index=i-1,cell_id=names[i],registry_index=indices[i],C_nF=pars.C[i],g_L_nS=pars.g[i],E_L_mV=pars.E[i],V0_mV=pars.V0[i],tau_s=pars.C[i]/pars.g[i]) for i in eachindex(names)])
        rows=collect(CSV.File(joinpath(stage,"parameters.csv")))
        length(rows)==length(names) && all(i->(rows[i].baseline_index,string(rows[i].cell_id),rows[i].registry_index,rows[i].C_nF,rows[i].g_L_nS,rows[i].E_L_mV,rows[i].V0_mV,rows[i].tau_s)==(i-1,names[i],indices[i],pars.C[i],pars.g[i],pars.E[i],pars.V0[i],pars.C[i]/pars.g[i]),eachindex(names)) || error("parameters round-trip mismatch")
        after=Dict(p=>sha_file(p) for p in paths); before==after || error("input changed during run")
        root=dirname(@__DIR__); codepath=abspath(@__FILE__)
        githead=try readchomp(`git -C $root rev-parse HEAD`) catch; "unavailable" end
        gitstatus=try read(`git -C $root status --short --untracked-files=all -- scripts/worm_membrane_core.jl`,String) catch; "unavailable" end
        manifest=Dict("schema_version"=>"1.0","model_id"=>String(config.model_id),"model_version"=>"0","configuration"=>config,"units"=>Dict("time"=>"s","voltage"=>"mV","capacitance"=>"nF","conductance"=>"nS","current"=>"pA"),"integration"=>"Float64 classical RK4; constant current during all stages of each step","time_rules"=>"integer steps; [start,end); saved current is current for interval starting at recorded time; final current is zero","step_multiple_tolerance"=>"1e-9 steps","dt_constraint"=>"dt_s <= 0.1 * minimum(C_nF / g_L_nS)","selected_cell_ids"=>names,"unmodeled_cell_ids"=>[x for x in registry if !(x in Set(names))],"input_sha256"=>before,"code_path"=>codepath,"code_sha256"=>sha_file(codepath),"git_commit"=>githead,"code_git_status"=>gitstatus,"julia_version"=>string(VERSION),"execution_command"=>command,"parameter_provenance"=>"uniform per-cell arrays; modWorm reference leak settings, initial values and stimulus are modeling assumptions","chemical_coupling_enabled"=>false,"gap_coupling_enabled"=>false,"sensory_transduction_enabled"=>false)
        audit=Dict("status"=>"success","finite"=>true,"dimensions"=>[length(result.times),length(names)],"csv_column_order"=>true,"times_and_values_round_trip"=>true,"parameters_round_trip"=>true,"input_unchanged"=>true,"input_sha256_after"=>after,"chemical_coupling_enabled"=>false,"gap_coupling_enabled"=>false,"stimulus_semantics"=>"half-open interval; fixed during RK4 stages","errors"=>String[],"warnings"=>String[])
        for (file,obj) in [("run_manifest.json",manifest),("audit.json",audit)]
            p=joinpath(stage,file); open(p,"w") do io; JSON3.pretty(io,obj); println(io); end
            JSON3.read(read(p,String))
        end
        mv(stage,out)
        println("saved $(length(result.times)) times × $(length(names)) cells to $out; inputs unchanged")
    finally
        isdir(stage) && rm(stage;recursive=true)
    end
end
function main(args)
    length(args)==6 || error("usage: julia --project=. scripts/worm_membrane_core.jl --registry-dir DIR --config FILE --out DIR")
    opts=Dict{String,String}()
    for i in 1:2:6
        args[i] in ("--registry-dir","--config","--out") || error("unknown option $(args[i])")
        haskey(opts,args[i]) && error("duplicate option $(args[i])"); opts[args[i]]=args[i+1]
    end
    all(k->haskey(opts,k),("--registry-dir","--config","--out")) || error("missing option")
    run_membrane(opts["--registry-dir"],opts["--config"],opts["--out"],join(["julia","--project=.","scripts/worm_membrane_core.jl",args...]," "))
end
if abspath(PROGRAM_FILE)==@__FILE__; main(ARGS); end
