include(joinpath(@__DIR__, "../src/worm_food.jl"))
using SHA
function locomotion_sim(sys,p,drive,imax,duration,dt=.00005;initial_bend=false)
    nsteps=steps(duration,dt,"duration"); stride=steps(.02,dt,"record interval"); hstride=steps(.001,dt,"diagnostic interval")
    nsteps%stride==0 && nsteps%hstride==0 || error("incompatible sampling clock")
    y=[sys.v;sys.s;zeros(52);zeros(18)]; length(y)==628 || error("wrong 08A state count")
    initial_bend && (y[561:584]=[.02*sin(pi*(i-1)/23) for i in 1:24])
    targets=[only(findall(==(id),sys.names)) for id in split("AVBL AVBR PVCL PVCR")]; I=zeros(279);I[targets].=drive
    nrec=div(nsteps,stride)+1; nh=div(nsteps,hstride)+1
    states=zeros(nrec,628); acts=zeros(nrec,48); fbs=zeros(nrec,279); ext=zeros(nrec,279); times=zeros(nrec)
    kt=zeros(nh); kh=zeros(nh); km=zeros(nh); ktail=zeros(nh)
    for step in 0:nsteps
        t=step*dt;c=closed_rhs(y,I,sys,p,imax,t)
        if step%stride==0
            row=div(step,stride)+1;times[row]=t;states[row,:]=y;acts[row,:]=c.a;fbs[row,:]=c.fb;ext[row,:]=I
        end
        if step%hstride==0
            row=div(step,hstride)+1;kt[row]=t;curv=body_rhs(@view(y[559:610]),c.a,p,t).curvature
            kh[row]=mean(curv[1:3]);km[row]=mean(curv[11:13]);ktail[row]=mean(curv[21:23])
        end
        step==nsteps && break
        k1=c.dy;k2=closed_rhs(y.+dt/2 .*k1,I,sys,p,imax,t+dt/2).dy;k3=closed_rhs(y.+dt/2 .*k2,I,sys,p,imax,t+dt/2).dy;k4=closed_rhs(y.+dt.*k3,I,sys,p,imax,t+dt).dy
        y .+= dt/6 .* (k1.+2 .*k2.+2 .*k3.+k4)
        all(isfinite,y) || error("nonfinite state at t=$t drive=$drive feedback=$imax")
        all(x->-1e-10<=x<=1+1e-10,@view(y[280:558])) || error("gate out of range t=$t")
    end
    (;times,states,acts,fbs,ext,kt,kh,km,ktail)
end
function store_locomotion(res,sys,p,out,drive,imax,dt,duration,hashes;initial_bend=false,feedback_configured_enabled=imax>0)
    ispath(out) && error("output exists: $out"); mkpath(dirname(abspath(out)))
    save_body((times=res.times,states=res.states[:,559:610],activ=res.acts),p,out;mode="08A_fixed_neural_drive",input_hashes=hashes,
        details=Dict("duration_s"=>duration,"dt_s"=>dt,"record_dt_s"=>.02,"curvature_diagnostic_dt_s"=>.001,"drive_cells"=>split("AVBL AVBR PVCL PVCR"),"drive_each_pA"=>drive,"feedback_Imax_pA"=>imax,"initial_bend_externally_specified"=>initial_bend,"food_input_enabled"=>false,"odor_controller_enabled"=>false))
    for (file,labels,a) in [("voltage_mV.csv",sys.names,res.states[:,1:279]),("synaptic_activity.csv",sys.names,res.states[:,280:558]),("external_current_pA.csv",sys.names,res.ext),("feedback_current_pA.csv",sys.names,res.fbs)]
        write_series(joinpath(out,file),labels,res.times,a);verify_series(joinpath(out,file),labels,res.times,a)
    end
    CSV.write(joinpath(out,"curvature_diagnostic_1ms.csv"),[(time_s=res.kt[i],K_head=res.kh[i],K_mid=res.km[i],K_tail=res.ktail[i]) for i in eachindex(res.kt)])
    # COM kinematics are reconstructed from the body velocities, not differenced coordinates.
    kin=NamedTuple[]
    for i in eachindex(res.times)
        b=@view res.states[i,559:610];g=body_geometry(b,p);dx=g.nx[1]-g.nx[end];dy=g.ny[1]-g.ny[end];norm=hypot(dx,dy)
        vx=sum(p.mass.*g.vx)/sum(p.mass);vy=sum(p.mass.*g.vy)/sum(p.mass);valid=norm>.2*24;axial=valid ? vx*dx/norm+vy*dy/norm : NaN
        push!(kin,(time_s=res.times[i],com_x=sum(p.mass.*g.x)/sum(p.mass),com_y=sum(p.mass.*g.y)/sum(p.mass),com_vx=vx,com_vy=vy,v_ax=axial,axis_valid=valid))
    end
    CSV.write(joinpath(out,"com_kinematics.csv"),kin)
    p_all=body_parameters();energies=zeros(length(res.times));forces=res.acts.*(p.force_scale*p.force_gain)
    for i in eachindex(res.times)
        b=@view res.states[i,559:610];br=body_rhs(b,@view(res.acts[i,:]),p,res.times[i]);g=br.geo;omega=b[29:52]
        energies[i]=sum(p.mass.*(g.vx.^2 .+g.vy.^2)./2)+sum(diag(p.J).*omega.^2 ./2)+sum(p.EI[1:23].*diff(b[3:26]).^2 ./2)
    end
    write_series(joinpath(out,"native_energy.csv"),["kinetic_and_bending"],res.times,reshape(energies,:,1))
    meta=Dict("schema_version"=>"1.0","task"=>"08A","condition"=>basename(out),"drive_cell_ids"=>split("AVBL AVBR PVCL PVCR"),"drive_each_pA"=>drive,"feedback_Imax_pA"=>imax,"initial_bend_externally_specified"=>initial_bend,"dt_s"=>dt,"duration_s"=>duration,"record_dt_s"=>.02,"curvature_diagnostic_dt_s"=>.001,"units"=>Dict("position"=>"native","velocity"=>"native/s","current"=>"pA","curvature"=>"native inverse length"),"reference_reproduction"=>false,"drive_is_physiological"=>false,"force_physically_calibrated"=>false,"input_sha256"=>hashes,"julia_version"=>string(VERSION))
    # Save the configured switch separately from the observed current. A zero cap can
    # be configured ON while still producing exactly zero current.
    max_fb=maximum(abs,res.fbs)
    manifest_path=joinpath(out,"run_manifest.json")
    run_meta=Dict{String,Any}(string(k)=>v for (k,v) in pairs(JSON3.read(read(manifest_path,String))))
    run_meta["feedback_configured_enabled"]=feedback_configured_enabled
    run_meta["feedback_Imax_pA"]=imax
    run_meta["feedback_enabled"]=feedback_configured_enabled
    run_meta["feedback_nonzero_observed"]=max_fb>0
    run_meta["feedback_current_max_abs_pA"]=max_fb
    run_meta["execution_status"]="completed"
    run_meta["verification_status"]="pending_verification"
    run_meta["functional_goal_achieved"]=false
    run_meta["body_traveling_wave_diagnostic_status"]="not_run"
    run_meta["reference_execution_status"]="not_run"
    run_meta["baseline_locomotion_status"]="not_run"
    run_meta["baseline_locomotion_verified"]=nothing
    run_meta["food_body_experiment_status"]="not_run"
    run_meta["biological_validation_passed"]=false
    open(manifest_path,"w") do io;JSON3.pretty(io,run_meta);println(io);end
    meta["feedback_configured_enabled"]=feedback_configured_enabled
    meta["feedback_nonzero_observed"]=max_fb>0
    meta["feedback_current_max_abs_pA"]=max_fb
    open(joinpath(out,"08a_manifest.json"),"w") do io;JSON3.pretty(io,meta);println(io);end
    println("08A complete drive=$drive feedback=$imax duration=$duration output=$out")
end
function cli08a(args)
    length(args)<=2 && iseven(length(args)) || error("usage: julia --project=. scripts/run_worm_food08a.jl [--out-root DIR]")
    opt=Dict{String,String}();for i in 1:2:length(args);args[i]=="--out-root" && !haskey(opt,args[i]) || error("invalid or duplicate option");opt[args[i]]=args[i+1];end
    outroot=get(opt,"--out-root","output/food08");mkpath(outroot)
    sys=setup_closed("output/worm_registry","output/cook279","data/neurons.json","data/emask_mat_v1.npy","output/worm_nmj");hashes=Dict(path=>sha_file(path) for path in sys.paths);p=body_parameters()
    for drive in (0.,.2,2.,5.), imax in (0.,.1)
        out=joinpath(outroot,@sprintf("baseline_drive_%g_feedback_%g",drive,imax));res=locomotion_sim(sys,p,drive,imax,20.);store_locomotion(res,sys,p,out,drive,imax,.00005,20.,hashes)
    end
end
if abspath(PROGRAM_FILE)==@__FILE__;cli08a(ARGS);end
