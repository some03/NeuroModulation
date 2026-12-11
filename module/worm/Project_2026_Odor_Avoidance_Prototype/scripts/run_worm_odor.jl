include(joinpath(@__DIR__, "../src/worm_odor.jl"))
function simulate_odor(sys,p;fieldmode="boundary",gain=5.,controller=true,fixed=false,nmj_gain=1.,forced="",seed=1,dt=.00005)
    isfinite(dt) && dt>0 && dt*max(sys.rate,20)<=.25 || error("invalid dt")
    total=steps(5.,dt,"duration"); rec=steps(.01,dt,"record interval"); tickstep=steps(.005,dt,"controller tick")
    all(>(0),(total,rec,tickstep)) && total%rec==0 && total%tickstep==0 || error("invalid timing")
    body=zeros(52);body[1]=.5;initialq=odor_field(0.,0.;mode=fieldmode)
    state=[sys.v;sys.s;body;zeros(18);initialq;0.;zeros(24)];length(state)==654 || error("incorrect state count")
    ctrl=OdorController(seed;forced_side=forced); ct=zeros(279); ashidx=[only(findall(==(id),sys.names)) for id in ("ASHL","ASHR")]
    nr=div(total,rec)+1; y=zeros(nr,654); times=zeros(nr); acts=zeros(nr,48); sens=zeros(nr,279); control=zeros(nr,279); feedbacks=zeros(nr,279); leak=zeros(nr,279); chem=zeros(nr,279); gap=zeros(nr,279); bvals=zeros(nr,18); odor=zeros(nr,9); steeringvals=zeros(nr,7)
    for step in 0:total
        t=step*dt
        if step%tickstep==0
            aash=clamp(sum(state[ashidx].-sys.v[ashidx])/10,0,1)
            st=steering(@view(state[559:610]),p)
            controller_tick!(ctrl,div(step,tickstep),aash,state[630],st.gamma;enabled=controller)
            ct=controller_current(ctrl,sys.names;enabled=controller)
        end
        x=odor_continuous(state,ct,sys,p;fieldmode=fieldmode,gain=gain,fixed_position=fixed,nmj_gain=nmj_gain,t=t)
        if step%rec==0
            i=div(step,rec)+1;times[i]=t;y[i,:]=state;acts[i,:]=x.a;sens[i,:]=x.sensory;control[i,:]=ct;feedbacks[i,:]=x.fb;leak[i,:]=x.leak;chem[i,:]=x.chem;gap[i,:]=x.gap;bvals[i,:]=sys.map*(24 .*diff(@view(state[561:584])))
            odor[i,:]=[x.steer.head_x,x.steer.head_y,x.steer.head_x/24,x.steer.head_y/24,x.q,x.b,x.khead,x.d,x.sensory[ashidx[1]]]
            steeringvals[i,:]=[x.steer.head,x.steer.whole,x.steer.gamma,x.steer.head_x,x.steer.head_y,x.steer.com_x,x.steer.com_y]
        end
        step==total && break
        k1=x.dy;k2=odor_continuous(state.+dt/2 .*k1,ct,sys,p;fieldmode=fieldmode,gain=gain,fixed_position=fixed,nmj_gain=nmj_gain,t=t+dt/2).dy
        k3=odor_continuous(state.+dt/2 .*k2,ct,sys,p;fieldmode=fieldmode,gain=gain,fixed_position=fixed,nmj_gain=nmj_gain,t=t+dt/2).dy
        k4=odor_continuous(state.+dt.*k3,ct,sys,p;fieldmode=fieldmode,gain=gain,fixed_position=fixed,nmj_gain=nmj_gain,t=t+dt).dy
        state .+= dt/6 .* (k1.+2 .*k2.+2 .*k3.+k4)
        all(isfinite,state) || error("nonfinite state at t=$t, max control=$(maximum(abs,ct)), max sensory=$(maximum(abs,x.sensory)), body=$(state[559:584])")
        all(z->-1e-10<=z<=1+1e-10,@view(state[280:558])) || error("gate outside bounds at t=$t")
    end
    (;y,times,acts,sens,control,feedbacks,leak,chem,gap,bvals,odor,steeringvals,events=ctrl.eventlog)
end
function save_odor(res,sys,p,out;condition,dt,seed,controller,fieldmode,gain,fixed,nmj_gain,forced,hashes)
    ispath(out) && error("output exists: $out");parent=dirname(abspath(out));mkpath(parent);stage=mktempdir(parent;prefix=".odor-");temp=joinpath(stage,"run")
    try
        save_body((times=res.times,states=res.y[:,559:610],activ=res.acts),p,temp;mode="closed_loop",input_hashes=hashes,details=Dict("experiment"=>condition,"dt_s"=>dt,"duration_s"=>5.,"record_dt_s"=>.01,"continuous_state_count"=>654,"feedback_enabled"=>true))
        zeros_user=zeros(length(res.times),279);applied=res.sens.+res.control.+res.feedbacks
        for (file,a) in [("voltage_mV.csv",res.y[:,1:279]),("synaptic_activity.csv",res.y[:,280:558]),("user_current_pA.csv",zeros_user),("sensory_current_pA.csv",res.sens),("controller_current_pA.csv",res.control),("feedback_current_pA.csv",res.feedbacks),("applied_current_pA.csv",applied),("leak_current_pA.csv",res.leak),("chemical_current_pA.csv",res.chem),("gap_current_pA.csv",res.gap)]
            path=joinpath(temp,file);write_series(path,sys.names,res.times,a);verify_series(path,sys.names,res.times,a)
        end
        fnames=["b_"*sys.names[i] for i in sys.fb_indices];append!(fnames,["z_"*sys.names[i] for i in sys.fb_indices]);path=joinpath(temp,"feedback_state.csv");fvalues=[res.bvals res.y[:,611:628]];write_series(path,fnames,res.times,fvalues);verify_series(path,fnames,res.times,fvalues)
        labels=String[string(m.slot_label) for m in sys.slots];cnames=String[string(x.channel_id) for x in sys.channels]
        raw=readout(res.y[:,1:279].-reshape(sys.v,1,:),Matrix(sys.P).*nmj_gain,sys.muscles)
        maximum(abs.(raw.a.-res.acts))<1e-12 || error("saved muscle activation differs from online")
        for (file,names,a) in [("muscle_drive_mV.csv",labels,raw.u),("muscle_drive_normalized.csv",labels,raw.z),("rectified_drive.csv",labels,raw.positive),("channel_drive_48.csv",cnames,raw.q),("channel_activity_48.csv",cnames,raw.a),("neural_observation_proxy.csv",OBS_CELLS,res.y[:,631:654]),("odor_state.csv",["head_x_native","head_y_native","head_x_mm","head_y_mm","q","b_o","K_head","d","I_sens_ASH_pA"],res.odor),("steering_metrics.csv",["psi_head","psi_body","Gamma_D","head_x_native","head_y_native","com_x_native","com_y_native","head_displacement_native","com_displacement_native"],[res.steeringvals [hypot(res.steeringvals[i,4]-res.steeringvals[1,4],res.steeringvals[i,5]-res.steeringvals[1,5]) for i in eachindex(res.times)] [hypot(res.steeringvals[i,6]-res.steeringvals[1,6],res.steeringvals[i,7]-res.steeringvals[1,7]) for i in eachindex(res.times)]])]
            path=joinpath(temp,file);write_series(path,names,res.times,a);verify_series(path,names,res.times,a)
        end
        CSV.write(joinpath(temp,"proprioception_map.csv"),sys.records)
        if isempty(res.events)
            open(joinpath(temp,"controller_events.csv"),"w") do io;println(io,"tick,time_s,state,cause,a_ASH,above_ticks,d,p_ventral,u,side,forced_side,seed,gamma_D");end
        else;CSV.write(joinpath(temp,"controller_events.csv"),res.events);end
        turn=findfirst(e->e.state=="TURN_DRIVE",res.events);peak=nothing;side="";start=nothing;bodychange=nothing;progress=nothing
        if !isnothing(turn)
            event=res.events[turn];start=event.time_s;side=event.side;idx=findall(t->start<=t<=start+1.,res.times)
            if !isempty(idx) && start+1.0 <= last(res.times)
                changes=[mod(res.steeringvals[i,3]-event.gamma_D+pi,2pi)-pi for i in idx];peak=maximum((side=="D" ? 1 : -1).*changes)
                bodychange=mod(res.steeringvals[last(idx),2]-res.steeringvals[first(idx),2]+pi,2pi)-pi
                if start>=.5 && start+1.5 <= last(res.times)
                    i0=findfirst(t->t>=start-.5,res.times);i1=first(idx);i2=findfirst(t->t>=start+1.,res.times);i3=findfirst(t->t>=start+1.5,res.times)
                    before=hypot(res.steeringvals[i1,6]-res.steeringvals[i0,6],res.steeringvals[i1,7]-res.steeringvals[i0,7]);after=hypot(res.steeringvals[i3,6]-res.steeringvals[i2,6],res.steeringvals[i3,7]-res.steeringvals[i2,7]);
                    if before>=.48 && after>=.48
                        before_angle=atan(res.steeringvals[i1,7]-res.steeringvals[i0,7],res.steeringvals[i1,6]-res.steeringvals[i0,6])
                        after_angle=atan(res.steeringvals[i3,7]-res.steeringvals[i2,7],res.steeringvals[i3,6]-res.steeringvals[i2,6])
                        direction_change=mod(after_angle-before_angle+pi,2pi)-pi
                        q_before=res.odor[i1,5];q_after=res.odor[i3,5]
                        # Boundary relation is evaluated after the trajectory; it is never passed to the controller.
                        signed_distance=(res.odor[i3,1]+res.odor[i3,2])/(24*sqrt(2))
                        progress=Dict("status"=>"evaluated","before_native"=>before,"after_native"=>after,"before_angle_rad"=>before_angle,"after_angle_rad"=>after_angle,"direction_change_rad"=>direction_change,"q_before"=>q_before,"q_after"=>q_after,"q_change"=>q_after-q_before,"signed_boundary_distance_after_mm"=>signed_distance)
                    end
                end
            end
        end
        summary=Dict("condition"=>condition,"event_count"=>count(e->e.state=="REV_DRIVE",res.events),"turn_side"=>side,"turn_start_s"=>start,"selected_side_peak_gamma_change_rad"=>peak,"head_turn_5deg_reached"=>!isnothing(peak) && peak>=.08726646,"whole_body_angle_change_rad"=>bodychange,"progress_direction"=>isnothing(progress) ? Dict("status"=>"not_evaluable","reason"=>"insufficient displacement or evaluation window") : progress,"odor_closed_loop_effectiveness"=>"pending_fixed_position_comparison","biological_validation_passed"=>false)
        manifest=Dict("condition"=>condition,"odor_model"=>"relative_octanol_step_v0","controller_model"=>"externally_specified_sequence_v0","direction_rule"=>"local_history_curvature_D_positive","biological_validation_passed"=>false,"field_mode"=>fieldmode,"field_width_mm"=>.05,"normal"=>[1/sqrt(2),1/sqrt(2)],"boundary_mm"=>0.,"sensor_gain_pA"=>gain,"controller_enabled"=>controller,"fixed_detection_position"=>fixed,"nmj_gain"=>nmj_gain,"forced_side"=>forced,"seed"=>seed,"rng"=>"MersenneTwister","julia_version"=>string(VERSION),"dt_s"=>dt,"duration_s"=>5.,"record_dt_s"=>.01,"controller_tick_s"=>.005,"b_initial_policy"=>"q at initial head position","reference_policy"=>"06 fixed V_star","input_sha256"=>hashes,"odor_concentration"=>"dimensionless relative strength","feedback_enabled"=>true,"reference_reproduction"=>false,"calcium_fit_performed"=>false)
        audit=Dict("status"=>"success","rows"=>length(res.times),"continuous_states"=>654,"finite"=>true,"csv_round_trip"=>true,"input_unchanged"=>all(sha_file(path)==h for (path,h) in hashes),"initial_q"=>res.odor[1,5],"q_range"=>[minimum(res.odor[:,5]),maximum(res.odor[:,5])],"max_abs_gamma"=>maximum(abs.(res.steeringvals[:,3])),"max_abs_sensory_pA"=>maximum(abs.(res.sens)),"max_abs_controller_pA"=>maximum(abs.(res.control)),"max_force_native"=>maximum(res.acts)*p.force_scale,"event_count"=>summary["event_count"],"remaining_validation"=>["biological validation and published-data fitting not performed","progress direction is not evaluable unless both displacement windows reach 0.02 body length"])
        audit["input_unchanged"] || error("input changed")
        for (file,obj) in [("turn_summary.json",summary),("run_manifest.json",manifest),("audit.json",audit)];open(joinpath(temp,file),"w") do io;JSON3.pretty(io,obj);println(io);end;JSON3.read(read(joinpath(temp,file),String));end
        mv(temp,out);println("condition $condition saved: $summary; q range $(audit["q_range"]) max force $(audit["max_force_native"])")
    finally;isdir(stage) && rm(stage;recursive=true);end
end
function cli07(args)
    iseven(length(args)) || error("arguments must be pairs");opt=Dict{String,String}();for i in 1:2:length(args);haskey(opt,args[i]) && error("duplicate option");opt[args[i]]=args[i+1];end
    all(k->k in ("--condition","--out","--dt","--seed"),keys(opt)) && all(k->haskey(opt,k),("--condition","--out")) || error("usage --condition NAME --out DIR [--dt SEC] [--seed INTEGER]")
    cond=opt["--condition"];cond in ("sensory_only","main","no_odor","no_odor_off","uniform","sensory_block","nmj_block","fixed_detection","forced_D","forced_V") || error("invalid condition")
    dt=parse(Float64,get(opt,"--dt","0.00005"));seed=parse(Int,get(opt,"--seed","1"));field=cond in ("no_odor","no_odor_off") ? "zero" : cond=="uniform" ? "uniform" : "boundary";gain=cond=="sensory_block" ? 0. : 5.;ctrl=!(cond in ("sensory_only","no_odor_off"));fixed=cond=="fixed_detection";nmj=cond=="nmj_block" ? 0. : 1.;forced=cond=="forced_D" ? "D" : cond=="forced_V" ? "V" : ""
    sys=setup_closed("output/worm_registry","output/cook279","data/neurons.json","data/emask_mat_v1.npy","output/worm_nmj");hashes=Dict(p=>sha_file(p) for p in sys.paths);sys=merge(sys,(ashindices=[only(findall(==(id),sys.names)) for id in ("ASHL","ASHR")],obsindices=[only(findall(==(id),sys.names)) for id in OBS_CELLS]));p=body_parameters()
    run=simulate_odor(sys,p;fieldmode=field,gain=gain,controller=ctrl,fixed=fixed,nmj_gain=nmj,forced=forced,seed=seed,dt=dt)
    save_odor(run,sys,p,opt["--out"];condition=cond,dt,seed,controller=ctrl,fieldmode=field,gain,fixed,nmj_gain=nmj,forced,hashes)
end
if abspath(PROGRAM_FILE)==@__FILE__;cli07(ARGS);end
