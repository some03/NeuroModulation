include("worm_body.jl")
include("worm_muscle.jl")
function body_series(p,init,dt,nsteps,stride,input)
    length(init)==52 && stride>0 && nsteps>0 && nsteps%stride==0 || error("invalid body simulation settings")
    y=copy(init); N=div(nsteps,stride)+1; states=zeros(N,52); activ=zeros(N,48); times=zeros(N); z=0
    for step in 0:nsteps
        t=step*dt; a=input(step,t)
        if step%stride==0
            z+=1; states[z,:]=y; activ[z,:]=a; times[z]=t
            body_rhs(y,a,p,t)
        end
        step==nsteps && break
        y=body_step(y,a,p,t,dt)
    end
    (times=times,states=states,activ=activ)
end
function save_body(result,p,dir;mode,input_hashes=Dict(),details=Dict())
    ispath(dir) && error("output exists: $dir")
    parent=dirname(abspath(dir));mkpath(parent);stage=mktempdir(parent;prefix=".body-")
    try
        t=result.times; states=result.states; names=vcat(["x0","y0"],["phi_"*lpad(i,2,'0') for i in 1:24],["vx0","vy0"],["omega_"*lpad(i,2,'0') for i in 1:24])
        write_series(joinpath(stage,"body_state.csv"),names,t,states);verify_series(joinpath(stage,"body_state.csv"),names,t,states)
        cnames=["D"*lpad(i,2,'0') for i in 1:24];append!(cnames,["V"*lpad(i,2,'0') for i in 1:24])
        force=result.activ.*(p.force_scale*p.force_gain);write_series(joinpath(stage,"muscle_force_native.csv"),cnames,t,force);verify_series(joinpath(stage,"muscle_force_native.csv"),cnames,t,force)
        n=length(t); targets=zeros(n,23); ratios=zeros(n,23); curvature=zeros(n,46); nodes=NamedTuple[]; centers=NamedTuple[]; energy=zeros(n); maxerr=0.
        for k in 1:n
            b=body_rhs(view(states,k,:),view(result.activ,k,:),p,t[k]);targets[k,:]=b.target;ratios[k,:]=b.denratio;curvature[k,1:23]=b.curvature;curvature[k,24:46]=24 .*b.curvature
            for j in 1:25; push!(nodes,(time_s=t[k],node_index=j-1,x=b.geo.nx[j],y=b.geo.ny[j])); end
            for j in 1:24
                push!(centers,(time_s=t[k],segment_index=j-1,x=b.geo.x[j],y=b.geo.y[j],vx=b.geo.vx[j],vy=b.geo.vy[j]))
                maxerr=max(maxerr,abs(hypot(b.geo.nx[j+1]-b.geo.nx[j],b.geo.ny[j+1]-b.geo.ny[j])-p.h[j]))
            end
            omega=states[k,29:52]; energy[k]=sum(p.mass.*(b.geo.vx.^2 .+ b.geo.vy.^2)./2)+sum(diag(p.J).*omega.^2 ./2)+sum(p.EI[1:23].*diff(states[k,3:26]).^2 ./2)
        end
        maxerr<=1e-10 || error("segment length error: $maxerr")
        CSV.write(joinpath(stage,"body_nodes.csv"),nodes);CSV.write(joinpath(stage,"body_centers.csv"),centers)
        qnames=["target_"*lpad(i,2,'0') for i in 1:23];rnames=["denominator_ratio_"*lpad(i,2,'0') for i in 1:23]
        write_series(joinpath(stage,"bending_target.csv"),[qnames;rnames],t,[targets ratios]);verify_series(joinpath(stage,"bending_target.csv"),[qnames;rnames],t,[targets ratios])
        knames=["curvature_"*lpad(i,2,'0') for i in 1:23];append!(knames,["K_"*lpad(i,2,'0') for i in 1:23])
        write_series(joinpath(stage,"body_curvature.csv"),knames,t,curvature);verify_series(joinpath(stage,"body_curvature.csv"),knames,t,curvature)
        nrows=collect(CSV.File(joinpath(stage,"body_nodes.csv")));crows=collect(CSV.File(joinpath(stage,"body_centers.csv")));length(nrows)==25n && length(crows)==24n || error("geometry CSV count mismatch")
        for (a,b) in zip(nrows,nodes); (a.time_s,a.node_index,a.x,a.y)==Tuple(b) || error("node CSV mismatch"); end
        for (a,b) in zip(crows,centers); (a.time_s,a.segment_index,a.x,a.y,a.vx,a.vy)==Tuple(b) || error("center CSV mismatch"); end
        segmentmap=[(bend_index=i-1,channel_id=(side=="D" ? "D" : "V")*lpad(k,2,'0'),weight=.5,role=side=="D" ? "fR_dorsal" : "fL_ventral") for i in 1:23 for side in ["D","V"] for k in [i,i+1]];CSV.write(joinpath(stage,"actuator_map.csv"),segmentmap)
        params=Dict("N"=>p.n,"h"=>p.h,"a"=>p.a,"b"=>p.b,"body_alpha"=>p.alpha,"E"=>p.E,"body_rho"=>p.rho,"fluid_rho"=>p.rho_f,"viscosity"=>p.mu,"damping"=>p.damping,"C_N"=>p.cn,"area"=>p.area,"mass"=>p.mass,"I"=>p.inertia,"J_diagonal"=>diag(p.J),"EI"=>p.EI,"v_bar"=>p.vbar,"v"=>p.stiff,"force_transform"=>[collect(p.trans[i,:]) for i in 1:24],"force_scale_native"=>p.force_scale,"force_gain"=>p.force_gain,"native_units"=>true,"reference_commit"=>"10912b4e09c72ba3430573f0b93a48c6e86b5614")
        manifest=Dict("mode"=>mode,"body_backend"=>"modworm_uniform_rod_research_v0","reference_reproduction"=>false,"body_length_mm_assumed"=>1,"force_physically_calibrated"=>false,"feedback_model"=>"curvature_to_B_effective_v0","feedback_enabled"=>false,"details"=>details,"input_sha256"=>input_hashes,"time_s"=>"simulation time","julia_version"=>string(VERSION),"unmodeled_vc06_channels"=>["V17","V20"])
        audit=Dict("status"=>"success","max_segment_length_error_native"=>maxerr,"states_finite"=>true,"csv_roundtrip"=>true,"min_bending_denominator_ratio"=>minimum(ratios),"initial_energy_native"=>first(energy),"final_energy_native"=>last(energy),"max_energy_native"=>maximum(energy),"max_abs_angle_rad"=>maximum(abs.(states[:,3:26])),"max_abs_position_native"=>maximum(abs.(states[:,1:2])),"max_abs_force_native"=>maximum(abs.(force)),"max_abs_curvature"=>maximum(abs.(curvature[:,1:23])))
        CSV.write(joinpath(stage,"body_summary.csv"),[(max_segment_length_error_native=maxerr,max_abs_angle_rad=audit["max_abs_angle_rad"],max_abs_position_native=audit["max_abs_position_native"],max_force_native=audit["max_abs_force_native"],initial_energy=first(energy),final_energy=last(energy),max_energy=maximum(energy))])
        for (file,obj) in [("body_parameters.json",params),("run_manifest.json",manifest),("audit.json",audit)];open(joinpath(stage,file),"w") do io;JSON3.pretty(io,obj);println(io);end;JSON3.read(read(joinpath(stage,file),String));end
        mv(stage,dir);println("$mode saved $dir: $audit")
    finally;isdir(stage) && rm(stage;recursive=true);end
end
function replay_input(path,dt,nsteps)
    f=CSV.File(path;normalizenames=false); names=String.(propertynames(f)); expected=["time_s";["D"*lpad(i,2,'0') for i in 1:24];["V"*lpad(i,2,'0') for i in 1:24]]
    length(names)==49 && length(unique(names))==49 && names==expected || error("invalid activity channel order")
    rows=collect(f); length(rows)>=2 || error("insufficient activity samples"); ts=Float64[x[1] for x in rows]
    all(isfinite,ts) && first(ts)==0 && all(diff(ts).>0) && last(ts)>=nsteps*dt || error("invalid activity time range")
    ticks=[steps(x,dt,"activity time") for x in ts]; length(unique(ticks))==length(ticks) || error("duplicate activity ticks")
    values=[Float64(x[j]) for x in rows,j in 2:49];all(isfinite,values) && all(x->0<=x<=1,values) || error("invalid activity values")
    (step,t)->@view values[searchsortedlast(ticks,step),:]
end
function run_body_cli(args)
    length(args)>=1 && iseven(length(args)-1) || error("usage: body_test --case NAME --out DIR or replay --activity CSV --out DIR [--gain NUMBER]")
    opts=Dict{String,String}();for i in 2:2:length(args);haskey(opts,args[i]) && error("duplicate option");opts[args[i]]=args[i+1];end
    dt=parse(Float64,get(opts,"--dt","0.0001"));isfinite(dt) && dt>0 || error("invalid dt");nsteps=steps(3.,dt,"duration");stride=steps(.01,dt,"record interval"); gain=parse(Float64,get(opts,"--gain","1"));p=body_parameters(;force_gain=gain);y=zeros(52)
    if args[1]=="body_test"
        all(k->k in ("--case","--out","--gain","--dt"),keys(opts)) && haskey(opts,"--case") && haskey(opts,"--out") || error("invalid body_test options")
        case=opts["--case"]; case in ("rest","dorsal","ventral","coactivation","terminal","relaxation","rotated") || error("unknown body test")
        case=="relaxation" && (y[3:26]=[.2*sin(pi*(i-1)/23) for i in 1:24])
        case=="rotated" && (y[1]=2.;y[2]=-3.;y[3:26].=.7)
        function input(step,t)
            a=zeros(48)
            if steps(.1,dt,"pulse start")<=step<steps(.3,dt,"pulse end")
                case in ("dorsal","coactivation") && (a[8]=.01)
                case in ("ventral","coactivation") && (a[32]=.01)
                case=="terminal" && (a[24]=.01)
            end
            a
        end
        res=body_series(p,y,dt,nsteps,stride,input);save_body(res,p,opts["--out"];mode="body_test",details=Dict("case"=>case,"external_muscle_test_input"=>true,"dt_s"=>dt,"duration_s"=>3.,"record_dt_s"=>.01))
    elseif args[1]=="replay"
        all(k->k in ("--activity","--out","--gain","--dt"),keys(opts)) && haskey(opts,"--activity") && haskey(opts,"--out") || error("invalid replay options")
        file=abspath(opts["--activity"]); before=sha_file(file); input=replay_input(file,dt,nsteps)
        res=body_series(p,y,dt,nsteps,stride,input);sha_file(file)==before || error("activity input changed")
        save_body(res,p,opts["--out"];mode="replay",input_hashes=Dict(file=>before),details=Dict("input_rule"=>"left-hold [t_k,t_k+1)","dt_s"=>dt,"duration_s"=>3.,"record_dt_s"=>.01))
    else;error("unsupported body mode");end
end
if abspath(PROGRAM_FILE)==@__FILE__;run_body_cli(ARGS);end
