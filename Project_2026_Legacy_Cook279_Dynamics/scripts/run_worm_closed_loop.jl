include("run_worm_body.jl")
using SparseArrays
function setup_closed(regdir,baselinedir,neuronpath,maskpath,mapdir)
    names,registry,indices,paths,A,B,mask=inputs(regdir,baselinedir,neuronpath,maskpath)
    append!(paths,abspath.([joinpath(mapdir,f) for f in NMJ_INPUTS])); rawpath=abspath(joinpath(mapdir,"nmj_raw_selected279.csv"));push!(paths,rawpath)
    P,muscles,slots,channels=read_mapping(mapdir,names); raw=collect(CSV.File(rawpath;normalizenames=false)); length(raw)==279 && [string(x.cell_id) for x in raw]==names || error("NMJ raw order mismatch")
    selected=[@sprintf("DB%02d",i) for i in 1:7];append!(selected,[@sprintf("VB%02d",i) for i in 1:11]); indices_fb=[findfirst(==(id),names) for id in selected]
    any(isnothing,indices_fb) && error("missing B-type feedback target")
    fb_indices=Int.(indices_fb); map=zeros(18,23); records=NamedTuple[]
    for j in 1:18
        weights=[Float64(raw[fb_indices[j]][i+1]) for i in 1:95]; total=sum(weights);total>0 || error("no NMJ outputs for $(selected[j])")
        for (i,m) in enumerate(muscles)
            weights[i]==0 && continue
            segment=clamp(parse(Int,string(m.muscle_id)[end-1:end])-1,1,23); w=weights[i]/total;map[j,segment]+=w
            push!(records,(cell_id=selected[j],baseline_index=fb_indices[j]-1,muscle_id=string(m.muscle_id),raw_amount=weights[i],sample_interval=segment,weight=w,sigma=j<=7 ? 1 : -1,origin="NMJ-based assumed anterior sampling"))
        end
    end
    W,H,E=convert_coupling(A,B,mask,1.,.5); n=279; C=fill(.0015,n);g=fill(.01,n);EL=fill(-35.,n);ar=fill(1/1.5,n);ad=fill(5/1.5,n);beta=fill(.125,n)
    v,s=reference_state(C,g,EL,ar,ad,W,H,E);ce,ge=edges_for(W,H,E)
    rate=max(maximum((g.+vec(sum(W;dims=1)).+2 .*vec(sum(H;dims=2)))./C),maximum(ar.+ad))
    (;names,indices,paths,P=sparse(P),muscles,slots,channels,map,records,fb_indices,W,H,E,C,g,EL,ar,ad,beta,v,s,ce,ge,rate)
end
function feedback(body,z,sys,imax)
    K=24 .*diff(@view body[3:26]);b=sys.map*K;current=zeros(279)
    for j in 1:18;current[sys.fb_indices[j]]=imax*tanh((j<=7 ? 1 : -1)*z[j]);end
    b,current
end
function muscle_activation(v,sys)
    u=sys.P*(v.-sys.v); positive=zeros(96)
    for i in eachindex(sys.muscles);positive[Int(sys.muscles[i].slot_index)+1]=max(u[i]/10,0);end
    a=zeros(48)
    for k in 1:24
        qd=positive[4k-3]+positive[4k-2];qv=positive[4k-1]+positive[4k]
        for (j,q) in ((k,qd),(24+k,qv))
            isfinite(q) || error("nonfinite muscle drive")
            a[j]=q>=1 ? 1/(1+(1/q)^2) : q^2/(1+q^2)
        end
    end
    a
end
function closed_rhs(y,I,sys,p,imax,t)
    length(y)==628 || error("closed loop must have 628 states")
    v=@view y[1:279];s=@view y[280:558];body=@view y[559:610];z=@view y[611:628]
    b,fb=feedback(body,z,sys,imax); a=muscle_activation(v,sys); bd=body_rhs(body,a,p,t)
    dv=zeros(279);ds=zeros(279);leak=zeros(279);chem=zeros(279);gap=zeros(279)
    rhs_coupled!(dv,ds,v,s,I.+fb,sys.C,sys.g,sys.EL,sys.v,sys.ar,sys.ad,sys.beta,sys.ce,sys.ge,leak,chem,gap)
    dy=[dv;ds;bd.rhs;(b.-z)./.05];all(isfinite,dy) || error("nonfinite coupled derivative at $t")
    (;dy,a,b,fb,leak,chem,gap)
end
function simulate_closed(sys,p,initial,stimcell,imax,dt,nsteps,stride)
    isfinite(imax) && imax>=0 || error("invalid feedback amplitude")
    dt*max(sys.rate,20)<=.25 || error("neural/feedback rate limit exceeded")
    y=[sys.v;sys.s;initial;zeros(18)]; length(y)==628 || error("invalid initial state")
    N=div(nsteps,stride)+1; states=zeros(N,628); times=zeros(N); acts=zeros(N,48); bvals=zeros(N,18); fbs=zeros(N,279); leak=zeros(N,279);chem=zeros(N,279);gap=zeros(N,279);ext=zeros(N,279)
    for step in 0:nsteps
        t=step*dt;I=zeros(279); !isnothing(stimcell) && steps(1.,dt,"stimulus start")<=step<steps(1.5,dt,"stimulus end") && (I[stimcell].=0.1)
        c=closed_rhs(y,I,sys,p,imax,t)
        if step%stride==0
            k=div(step,stride)+1;states[k,:]=y;times[k]=t;acts[k,:]=c.a;bvals[k,:]=c.b;fbs[k,:]=c.fb;leak[k,:]=c.leak;chem[k,:]=c.chem;gap[k,:]=c.gap;ext[k,:]=I
        end
        step==nsteps && break
        k1=c.dy;k2=closed_rhs(y.+dt/2 .*k1,I,sys,p,imax,t+dt/2).dy;k3=closed_rhs(y.+dt/2 .*k2,I,sys,p,imax,t+dt/2).dy;k4=closed_rhs(y.+dt.*k3,I,sys,p,imax,t+dt).dy
        y .+= dt/6 .* (k1.+2 .*k2.+2 .*k3.+k4)
        all(isfinite,y) || error("nonfinite coupled state at $t");all(x->-1e-10<=x<=1+1e-10,@view(y[280:558])) || error("gate out of range at $t")
    end
    (;states,times,acts,bvals,fbs,leak,chem,gap,ext)
end
function save_closed(res,sys,p,out,case,imax,dt,hashes)
    ispath(out) && error("output exists: $out")
    parent=dirname(abspath(out));mkpath(parent);stage=mktempdir(parent;prefix=".closed-");temp=joinpath(stage,"run")
    try
        body=(times=res.times,states=res.states[:,559:610],activ=res.acts)
        save_body(body,p,temp;mode="closed_loop",input_hashes=hashes,details=Dict("case"=>case,"feedback_enabled"=>imax>0,"I_max_pA"=>imax,"tau_fb_s"=>.05,"K0"=>1.,"state_count"=>628,"dt_s"=>dt,"record_dt_s"=>.01,"muscle_and_feedback"=>"evaluated at each RK4 stage","initial_curve_externally_specified"=>case=="initial_bend"))
        for (file,a) in [("voltage_mV.csv",res.states[:,1:279]),("synaptic_activity.csv",res.states[:,280:558]),("external_current_pA.csv",res.ext),("feedback_current_pA.csv",res.fbs),("leak_current_pA.csv",res.leak),("chemical_current_pA.csv",res.chem),("gap_current_pA.csv",res.gap)]
            path=joinpath(temp,file);write_series(path,sys.names,res.times,a);verify_series(path,sys.names,res.times,a)
        end
        fnames=["b_"*sys.names[i] for i in sys.fb_indices];append!(fnames,["z_"*sys.names[i] for i in sys.fb_indices]); fvalues=[res.bvals res.states[:,611:628]]
        path=joinpath(temp,"feedback_state.csv");write_series(path,fnames,res.times,fvalues);verify_series(path,fnames,res.times,fvalues)
        muscle=readout(res.states[:,1:279].-reshape(sys.v,1,:),Matrix(sys.P),sys.muscles); slotnames=String[string(x.slot_label) for x in sys.slots];chnames=String[string(x.channel_id) for x in sys.channels]
        for (file,labels,a) in [("muscle_drive_mV.csv",slotnames,muscle.u),("muscle_drive_normalized.csv",slotnames,muscle.z),("rectified_drive.csv",slotnames,muscle.positive),("channel_drive_48.csv",chnames,muscle.q),("channel_activity_48.csv",chnames,muscle.a)]
            path=joinpath(temp,file);write_series(path,labels,res.times,a);verify_series(path,labels,res.times,a)
        end
        maximum(abs.(muscle.a.-res.acts))<1e-14 || error("saved muscle values differ from online activation")
        CSV.write(joinpath(temp,"proprioception_map.csv"),sys.records)
        manifestpath=joinpath(temp,"run_manifest.json");manifest=Dict{String,Any}(string(k)=>v for (k,v) in pairs(JSON3.read(read(manifestpath,String))));manifest["feedback_enabled"]=imax>0;manifest["neural_coupling"]="both";manifest["selected_cell_ids"]=sys.names
        open(manifestpath,"w") do io;JSON3.pretty(io,manifest);println(io);end
        auditpath=joinpath(temp,"audit.json");audit=Dict{String,Any}(string(k)=>v for (k,v) in pairs(JSON3.read(read(auditpath,String))));audit["max_feedback_pA"]=maximum(abs.(res.fbs));audit["gate_range"]=[minimum(res.states[:,280:558]),maximum(res.states[:,280:558])];audit["state_count"]=628;audit["inputs_unchanged"]=all(sha_file(path)==h for (path,h) in hashes)
        audit["inputs_unchanged"] || error("closed loop input changed")
        open(auditpath,"w") do io;JSON3.pretty(io,audit);println(io);end
        mv(temp,out);println("closed loop $case feedback=$imax saved $out; max feedback $(audit["max_feedback_pA"]) pA")
    finally;isdir(stage) && rm(stage;recursive=true);end
end
function closed_cli(args)
    iseven(length(args)) || error("options must be pairs"); opts=Dict{String,String}()
    for i in 1:2:length(args);haskey(opts,args[i]) && error("duplicate option");opts[args[i]]=args[i+1];end
    all(k->k in ("--case","--feedback","--out","--dt"),keys(opts)) && all(k->haskey(opts,k),("--case","--feedback","--out")) || error("usage: --case rest|pulse|initial_bend --feedback 0|0.1 --out DIR [--dt SEC]")
    case=opts["--case"];case in ("rest","pulse","initial_bend") || error("invalid case");imax=parse(Float64,opts["--feedback"]);imax in (0.,.1) || error("feedback must be 0 or .1")
    sys=setup_closed("output/worm_registry","output/cook279","data/neurons.json","data/emask_mat_v1.npy","output/worm_nmj");hashes=Dict(path=>sha_file(path) for path in sys.paths)
    y=zeros(52);case=="initial_bend" && (y[3:26]=[.2*sin(pi*(i-1)/23) for i in 1:24]);stim=case=="pulse" ? [only(findall(==(id),sys.names)) for id in ("PLML","PLMR")] : nothing
    # PLML and PLMR receive identical external currents; the integrator supports both indices.
    dt=parse(Float64,get(opts,"--dt","0.0001"));isfinite(dt) && dt>0 || error("invalid dt");nsteps=steps(3.,dt,"duration");stride=steps(.01,dt,"record interval")
    run=simulate_closed(sys,body_parameters(),y,stim,imax,dt,nsteps,stride)
    save_closed(run,sys,body_parameters(),opts["--out"],case,imax,dt,hashes)
end
if abspath(PROGRAM_FILE)==@__FILE__;closed_cli(ARGS);end
