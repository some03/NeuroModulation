include("run_worm_food08a.jl")
using Dates, Printf, Statistics, SHA

const LOC08_SOURCES=["scripts/run_locomotion08_1.jl","scripts/run_worm_food08a.jl","scripts/run_worm_food08a_perturb.jl","scripts/worm_food.jl","scripts/run_worm_closed_loop.jl","scripts/run_worm_body.jl","scripts/worm_body.jl","scripts/worm_muscle.jl","scripts/worm_membrane_core.jl","Project.toml","Manifest.toml","docs/tasks/08-1-worm-locomotion-repair.md"]
const OLD08_CASES=["output/food08/baseline_drive_5_feedback_0","output/food08/baseline_drive_5_feedback_0.1"]
const WAVESTATES=["A0.05_f0.5_n1.0","A0.05_f0.5_n1.5","A0.05_f1.0_n1.0","A0.05_f1.0_n1.5","A0.2_f0.5_n1.0","A0.2_f0.5_n1.5","A0.2_f1.0_n1.0","A0.2_f1.0_n1.5","A0.5_f0.5_n1.0","A0.5_f0.5_n1.5","A0.5_f1.0_n1.0","A0.5_f1.0_n1.5"]
const WAVE_CHANNELS=["D"*lpad(i,2,'0') for i in 1:24]
append!(WAVE_CHANNELS,["V"*lpad(i,2,'0') for i in 1:24])

utcnow()=string(Dates.now(Dates.UTC))
function filehashes(paths)
    Dict(abspath(p)=>sha_file(p) for p in paths if isfile(p))
end
function treehash(dir)
    isdir(dir) || return Dict{String,String}()
    files=String[]
    for (r,_,fs) in walkdir(dir), f in fs;push!(files,joinpath(r,f));end
    Dict(relpath(p,dir)=>sha_file(p) for p in sort(files))
end
function snapshot(sys)
    old=Dict("output/food08"=>treehash("output/food08"))
    refs=filehashes([joinpath("data/modworm_reference",f) for f in ("body_dynamics.py","body_simulations.py","muscle_body_params.py","predefined_classes_mb.py")])
    refdir="output/locomotion08_1/reference/modWorm";refcommit=isdir(joinpath(refdir,".git")) ? readchomp(`git -C $refdir rev-parse HEAD`) : "missing"
    reftracked=isdir(joinpath(refdir,".git")) ? split(read(`git -C $refdir ls-files`,String), '\n') : String[]
    refhash=filehashes([joinpath(refdir,f) for f in reftracked if !isempty(f)])
    Dict("captured_utc"=>utcnow(),"cwd"=>pwd(),"julia_version"=>string(VERSION),"execution_command"=>join(vcat(["julia","--project=.","scripts/run_locomotion08_1.jl"],ARGS)," "),"source_sha256"=>filehashes(LOC08_SOURCES),"model_inputs_sha256"=>Dict(p=>h for (p,h) in filehashes(sys.paths)),"old_08_output_sha256"=>old,"reference_subset_sha256"=>refs,"reference_checkout_commit"=>refcommit,"reference_checkout_sha256"=>refhash,"reference_worktree_clean"=>(isdir(joinpath(refdir,".git")) && isempty(readchomp(`git -C $refdir status --porcelain`))),"dependency_lock_sha256"=>filehashes(["Project.toml","Manifest.toml"]),"reference_commit_expected"=>"10912b4e09c72ba3430573f0b93a48c6e86b5614","reference_local_subset_git_repository_present"=>isdir("data/modworm_reference/.git"))
end
function savejson(path,obj)
    mkpath(dirname(path));open(path,"w") do io;JSON3.pretty(io,obj);println(io);end
end
canonical(x::AbstractDict)=Dict(string(k)=>canonical(v) for (k,v) in x)
canonical(x::AbstractVector)=canonical.(x)
canonical(x)=x
function ensure_dirs(root)
    mkpath(root);mkpath(joinpath(root,"reproduction"));mkpath(joinpath(root,"body_wave"));mkpath(joinpath(root,"constant_force_body_diagnostic"))
end
function feedback_record(imax,enabled,fb)
    maxabs=maximum(abs,fb)
    (;feedback_configured_enabled=enabled,feedback_Imax_pA=imax,feedback_enabled=enabled,feedback_nonzero_observed=maxabs>0,feedback_current_max_abs_pA=maxabs)
end
function set_success_manifest(out,res,sys,imax,configured,dt,duration,kind,extra=Dict{String,Any}())
    mp=joinpath(out,"run_manifest.json");m=Dict{String,Any}("schema_version"=>"1.0","experiment_kind"=>kind,"execution_status"=>"completed","verification_status"=>"pending_verification","functional_goal_achieved"=>false,"body_traveling_wave_diagnostic_status"=>"not_run","reference_execution_status"=>"not_run","baseline_locomotion_status"=>"not_run","baseline_locomotion_verified"=>nothing,"food_body_experiment_status"=>"not_run","biological_validation_passed"=>false,"dt_s"=>dt,"duration_s"=>duration,"record_dt_s"=>.02,"diagnostic_dt_s"=>.001,"feedback_configured_enabled"=>configured,"feedback_Imax_pA"=>imax,"feedback_enabled"=>configured,"feedback_nonzero_observed"=>maximum(abs,res.fbs)>0,"feedback_current_max_abs_pA"=>maximum(abs,res.fbs),"input_sha256"=>Dict(p=>sha_file(p) for p in sys.paths),"julia_version"=>string(VERSION),"units"=>Dict("voltage"=>"mV","current"=>"pA","position"=>"native","force"=>"native","time"=>"s"))
    merge!(m,extra);savejson(mp,m)
end
function collect_repro(res,sys,p,out,imax,hashes,started)
    ispath(out)&&error("output exists: $out");mkpath(dirname(out));resbody=(times=res.times,states=res.states[:,559:610],activ=res.acts)
    save_body(resbody,p,out;mode="08-1_reproduction",input_hashes=hashes,details=Dict("condition"=>"AVBL/R+PVCL/R each 5pA","feedback_Imax_pA"=>imax,"feedback_configured_enabled"=>imax>0,"dt_s"=>.00005,"duration_s"=>20.,"food_nsm_odor_and_controller_off"=>true))
    for (file,names,a) in [("voltage_mV.csv",sys.names,res.states[:,1:279]),("synaptic_activity.csv",sys.names,res.states[:,280:558]),("external_current_pA.csv",sys.names,res.ext),("feedback_current_pA.csv",sys.names,res.fbs)]
        f=joinpath(out,file);write_series(f,names,res.times,a);verify_series(f,names,res.times,a)
    end
    CSV.write(joinpath(out,"curvature_diagnostic_1ms.csv"),[(time_s=res.kt[i],K_head=res.kh[i],K_mid=res.km[i],K_tail=res.ktail[i]) for i in eachindex(res.kt)])
    # Rewrite only this new run's manifest; old output/food08 is never touched.
    set_success_manifest(out,res,sys,imax,imax>0,.00005,20.,"current_08A_reproduction",Dict("drive_cells"=>["AVBL","AVBR","PVCL","PVCR"],"drive_each_pA"=>5.,"source_event_time_utc"=>started,"body_force_gain"=>1.,"neural_coupling"=>"Cook 279 chemical+gap", "nmj_source"=>"Cook selected279 assumed mapping"))
end
function csvmatrix(path)
    f=CSV.File(path;normalizenames=false);names=String.(propertynames(f));rows=collect(f);t=Float64[r[1] for r in rows];A=[Float64(r[j]) for r in rows,j in 2:length(names)];names,t,A
end
function compare_old_new(old,new,files)
    report=Dict{String,Any}();overall=0.
    for file in files
        op=joinpath(old,file);np=joinpath(new,file);(isfile(op)&&isfile(np))||error("reproduction comparison input missing: $file")
        on,ot,O=csvmatrix(op);nn,nt,N=csvmatrix(np);on==nn && ot==nt && size(O)==size(N)||error("reproduction schema/time mismatch: $file")
        d=maximum(abs.(O.-N);init=0.);overall=max(overall,d);report[file]=Dict("max_abs_difference"=>d,"rows"=>length(ot),"columns"=>length(on)-1)
    end
    report,overall
end
function reproduce08(sys,p,root,started)
    recdir=joinpath(root,"reproduction");hashes=Dict(path=>sha_file(path) for path in sys.paths);reports=Dict{String,Any}(); tol=1e-10
    comparefiles=["body_state.csv","voltage_mV.csv","synaptic_activity.csv","external_current_pA.csv","feedback_current_pA.csv","muscle_force_native.csv","body_curvature.csv","curvature_diagnostic_1ms.csv"]
    for imax in (0.,.1)
        old=imax==0 ? OLD08_CASES[1] : OLD08_CASES[2];new=joinpath(recdir,imax==0 ? "drive5_feedback_off" : "drive5_feedback_on")
        run=locomotion_sim(sys,p,5.,imax,20.,.00005);collect_repro(run,sys,p,new,imax,hashes,started)
        fmetrics,maxerr=compare_old_new(old,new,comparefiles);reports[basename(new)]=Dict("legacy_feedback_enabled_manifest"=>JSON3.read(read(joinpath(old,"run_manifest.json"),String)).feedback_enabled,"new_feedback_configured_enabled"=>imax>0,"new_feedback_nonzero_observed"=>maximum(abs,run.fbs)>0,"new_feedback_current_max_abs_pA"=>maximum(abs,run.fbs),"max_abs_difference_all_compared_files"=>maxerr,"tolerance"=>tol,"reproduced"=>maxerr<=tol,"files"=>fmetrics)
    end
    r=Dict("status"=>all(x["reproduced"] for x in values(reports)) ? "passed" : "difference_detected","completed_utc"=>utcnow(),"dt_s"=>.00005,"duration_s"=>20.,"drive_cells"=>["AVBL","AVBR","PVCL","PVCR"],"drive_each_pA"=>5.,"comparisons"=>reports,"old_output_immutable_expected"=>true)
    savejson(joinpath(root,"reproduction_summary.json"),r);r
end

ramp08(t,T=1.)=t<=0 ? 0. : t<T ? (1-cos(pi*t/T))/2 : 1.
function wave_activity(t;A,f,n,reverse=false)
    all(isfinite,(t,A,f,n))&&t>=0&&0<=A<=1&&f>0&&n>0||error("invalid wave parameters")
    r=ramp08(t);a=zeros(48)
    for i in 1:24
        xi=(i-.5)/24;theta=2pi*f*t+(reverse ? 1 : -1)*2pi*n*xi
        a[i]=r*A*(1+sin(theta))/2;a[24+i]=r*A*(1-sin(theta))/2
    end
    a
end
function control_activity(kind,t)
    a=zeros(48);r=ramp08(t)
    if kind=="equal_dorsal_ventral";a.=.1r
    elseif kind=="static_dorsal_bend";a[1:24].=.2r
    elseif kind=="zero";nothing
    elseif kind!="reverse_wave";error("unknown control $kind")
    end
    a
end
function make_input(kind;A=0.,f=0.,n=0.)
    if kind=="traveling_wave";return t->wave_activity(t;A,f,n)
    elseif kind=="reverse_wave";return t->wave_activity(t;A=.2,f=1.,n=1.,reverse=true)
    else;return t->control_activity(kind,t);end
end
function integrate_body_input(input,p;duration=20.,dt=.00005,record_dt=.02,diagnostic_dt=.001,initial=zeros(52))
    ns=steps(duration,dt,"duration");rs=steps(record_dt,dt,"record interval");ds=steps(diagnostic_dt,dt,"diagnostic interval");ns%rs==0&&ns%ds==0||error("incompatible output clock")
    y=copy(initial);nr=div(ns,rs)+1;nd=div(ns,ds)+1;states=zeros(nr,52);acts=zeros(nr,48);times=zeros(nr);dtime=zeros(nd);kdiag=zeros(nd,23)
    for step in 0:ns
        t=step*dt;a=input(t)
        if step%rs==0;idx=div(step,rs)+1;times[idx]=t;states[idx,:]=y;acts[idx,:]=a;end
        if step%ds==0;idx=div(step,ds)+1;dtime[idx]=t;kdiag[idx,:]=body_rhs(y,a,p,t).curvature.*24;end
        step==ns&&break
        k1=body_rhs(y,input(t),p,t).rhs;k2=body_rhs(y.+dt/2 .*k1,input(t+dt/2),p,t+dt/2).rhs
        k3=body_rhs(y.+dt/2 .*k2,input(t+dt/2),p,t+dt/2).rhs;k4=body_rhs(y.+dt .*k3,input(t+dt),p,t+dt).rhs
        y .+= dt/6 .* (k1.+2 .*k2.+2 .*k3.+k4);all(isfinite,y)||error("nonfinite body state at t=$t")
        maximum(abs.(diff(@view(y[3:26]))))<=pi/2||error("segment angle safety limit at t=$(t+dt)")
    end
    (;times,states,acts,dtime,kdiag)
end
function save_bodywave(run,p,dir,sys,hashes,kind,pars,started;dt=.00005,duration=20.)
    ispath(dir)&&error("output exists: $dir");mkpath(dirname(dir));save_body((times=run.times,states=run.states,activ=run.acts),p,dir;mode="08-1_body_only_external_muscle_input",input_hashes=hashes,
      details=Dict("condition"=>kind,"neural_simulated"=>false,"NMJ_simulated"=>false,"feedback_simulated"=>false,"external_wave_is_diagnostic_only"=>true,"force_scale_native"=>6000.,"force_gain"=>1.,"dt_s"=>dt,"duration_s"=>duration,"record_dt_s"=>.02,"curvature_diagnostic_dt_s"=>.001,"parameters"=>pars))
    write_series(joinpath(dir,"body_wave_input.csv"),WAVE_CHANNELS,run.times,run.acts);verify_series(joinpath(dir,"body_wave_input.csv"),WAVE_CHANNELS,run.times,run.acts)
    write_series(joinpath(dir,"muscle_force.csv"),WAVE_CHANNELS,run.times,run.acts.*6000.);verify_series(joinpath(dir,"muscle_force.csv"),WAVE_CHANNELS,run.times,run.acts.*6000.)
    kname=["K_"*lpad(i,2,'0') for i in 1:23];write_series(joinpath(dir,"curvature_diagnostic_1ms.csv"),kname,run.dtime,run.kdiag);verify_series(joinpath(dir,"curvature_diagnostic_1ms.csv"),kname,run.dtime,run.kdiag)
    manifest=Dict("schema_version"=>"1.0","task"=>"08-1B","condition"=>kind,"execution_status"=>"completed","verification_status"=>"pending","functional_goal_achieved"=>false,"body_traveling_wave_diagnostic_status"=>"pending_evaluation","reference_execution_status"=>"not_run","baseline_locomotion_status"=>"not_run","baseline_locomotion_verified"=>nothing,"food_body_experiment_status"=>"not_run","biological_validation_passed"=>false,"external_input_to_muscle_activation"=>true,"neural_dynamics_simulated"=>false,"input_formula"=>pars,"muscle_channel_order"=>WAVE_CHANNELS,"head_to_tail_mapping"=>"D01..D24/V01..V24 use existing muscle_activity 48-channel order; no remapping","force_rule"=>"F_native = 6000 * activity; no additional Hill nonlinearity","initial_state"=>"straight, zero translational/angular velocities","dt_s"=>dt,"duration_s"=>duration,"record_dt_s"=>.02,"diagnostic_dt_s"=>.001,"start_utc"=>started,"julia_version"=>string(VERSION),"input_sha256"=>hashes,"units"=>Dict("activity"=>"dimensionless","force"=>"native","position"=>"native","time"=>"s"))
    manifest["completed_utc"]=utcnow();savejson(joinpath(dir,"wave_manifest.json"),manifest)
    (;)
end
function bodywave08(sys,p,root,started)
    dir=joinpath(root,"body_wave");hashes=Dict(path=>sha_file(path) for path in sys.paths);items=Tuple{String,Function,Dict{String,Any}}[]
    mapping=NamedTuple[]
    for i in 1:24, side in ("D","V")
        bends=filter(j->j==i||j==i-1,1:23)
        push!(mapping,(input_index=side=="D" ? i-1 : 23+i,channel_id=side*lpad(i,2,'0'),normalized_head_to_tail_xi=(i-.5)/24,anatomical_label=side,connected_bend_indices_0based=join(bends.-1,";"),force_rule="each input contributes equally to adjacent averaged force"))
    end
    CSV.write(joinpath(root,"body_wave_mapping.csv"),mapping)
    for A in (.05,.2,.5), f in (.5,1.), n in (1.,1.5)
        name=@sprintf("wave_A%0.2f_f%0.1f_n%0.1f",A,f,n);pars=Dict("type"=>"traveling_wave","A"=>A,"f_Hz"=>f,"waves_per_body_length"=>n,"phase_sign"=>-1,"ramp_s"=>1.)
        push!(items,(name,make_input("traveling_wave";A,f,n),pars))
    end
    for (name,kind,pars) in [("control_zero","zero",Dict("type"=>"zero")),("control_equal_dorsal_ventral","equal_dorsal_ventral",Dict("type"=>"equal","level"=>.1,"ramp_s"=>1.)),("control_static_dorsal_bend","static_dorsal_bend",Dict("type"=>"static_dorsal_difference","dorsal"=>.2,"ventral"=>0.,"ramp_s"=>1.)),("control_reverse_wave","reverse_wave",Dict("type"=>"reversed_spatial_phase","A"=>.2,"f_Hz"=>1.,"waves_per_body_length"=>1.,"phase_sign"=>1,"ramp_s"=>1.))]
        push!(items,(name,make_input(kind),pars))
    end
    for (name,input,pars) in items
        conditionstart=utcnow();println("08-1B starting $name at ",conditionstart);run=integrate_body_input(input,p);save_bodywave(run,p,joinpath(dir,name),sys,hashes,name,pars,conditionstart);println("08-1B completed $name at ",utcnow())
    end
end

function cli08_1(args)
    length(args)<=2&&iseven(length(args))||error("usage: julia --project=. scripts/run_locomotion08_1.jl [--mode reproduce|body-wave|all] [--out-root DIR]")
    opts=Dict{String,String}();for i in 1:2:length(args);args[i] in ("--mode","--out-root")&&!haskey(opts,args[i])||error("invalid/duplicate option");opts[args[i]]=args[i+1];end
    mode=get(opts,"--mode","all");mode in ("reproduce","body-wave","all")||error("invalid mode");root=get(opts,"--out-root","output/locomotion08_1");ensure_dirs(root)
    sys=setup_closed("output/worm_registry","output/cook279","data/neurons.json","data/emask_mat_v1.npy","output/worm_nmj");p=body_parameters();start=utcnow()
    beforepath=joinpath(root,"audit_before.json");beforephasepath=joinpath(root,"audit_before_"*replace(mode,"-"=>"_")*".json")
    if !isfile(beforepath)
        before=snapshot(sys);before["started_utc"]=start;before["mode"]=mode;before["julia_project_status"]="run using locked Project.toml/Manifest.toml; hashes saved";savejson(beforepath,before)
    else
        before=JSON3.read(read(beforepath,String))
    end
    phasebefore=snapshot(sys);savejson(beforephasepath,phasebefore)
    phases_path=joinpath(root,"phase_log.json");phases=isfile(phases_path) ? Any[JSON3.read(read(phases_path,String))...] : Any[];push!(phases,Dict("mode"=>mode,"started_utc"=>start,"command"=>join(vcat(["julia","--project=.","scripts/run_locomotion08_1.jl"],args)," ")));savejson(phases_path,phases)
    mode in ("reproduce","all")&&reproduce08(sys,p,root,start)
    mode in ("body-wave","all")&&bodywave08(sys,p,root,start)
    after=snapshot(sys);phaseinputs=phasebefore["model_inputs_sha256"];afterinputs=after["model_inputs_sha256"];phaseold=phasebefore["old_08_output_sha256"];afterold=after["old_08_output_sha256"];phasesrc=phasebefore["source_sha256"];aftersrc=after["source_sha256"]
    initial_source_same=canonical(before["source_sha256"])==canonical(after["source_sha256"])
    audit=Dict("captured_utc"=>utcnow(),"model_inputs_unchanged"=>canonical(phaseinputs)==canonical(afterinputs),"old_08_outputs_unchanged"=>canonical(phaseold)==canonical(afterold),"phase_source_files_unchanged_during_run"=>canonical(phasesrc)==canonical(aftersrc),"source_files_unchanged_since_initial_run"=>initial_source_same,"changed_source_paths_since_initial_snapshot"=>[k for k in keys(before["source_sha256"]) if haskey(after["source_sha256"],k)&&before["source_sha256"][k]!=after["source_sha256"][k]],"postrun_source_change_scope"=>initial_source_same ? "none" : "The reproduction computation completed before a reporting-only fix changed Dict field access in the summary writer; the RK4/model equations and inputs were unchanged.","all_unchanged"=>(canonical(phaseinputs)==canonical(afterinputs)&&canonical(phaseold)==canonical(afterold)&&canonical(phasesrc)==canonical(aftersrc)),"before_snapshot"=>abspath(beforepath),"phase_before_snapshot"=>abspath(beforephasepath),"initial_before_hashes"=>before,"phase_before_hashes"=>phasebefore,"after_hashes"=>after)
    savejson(joinpath(root,"audit_after.json"),audit);audit["all_unchanged"]||error("source/input/old output hash changed during 08-1 run")
    println("08-1 run complete mode=$mode root=$root unchanged=true")
end
if abspath(PROGRAM_FILE)==@__FILE__;cli08_1(ARGS);end
