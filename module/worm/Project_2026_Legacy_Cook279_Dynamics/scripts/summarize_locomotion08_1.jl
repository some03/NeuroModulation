include("run_locomotion08_1.jl")
const WAVE_CASES=String[]
for A in (.05,.2,.5), f in (.5,1.), n in (1.,1.5);push!(WAVE_CASES,@sprintf("wave_A%0.2f_f%0.1f_n%0.1f",A,f,n));end
append!(WAVE_CASES,["control_zero","control_equal_dorsal_ventral","control_static_dorsal_bend","control_reverse_wave"])
function kinematics_file(dir,p)
    statefile=CSV.File(joinpath(dir,"body_state.csv");normalizenames=false);rows=collect(statefile);times=Float64[r[1] for r in rows];states=[Float64(r[j]) for r in rows,j in 2:length(propertynames(statefile))];x=zeros(length(times));y=similar(x);vx=similar(x);vy=similar(x);vax=similar(x);valid=falses(length(times))
    for i in eachindex(times)
        s=@view states[i,:];g=body_geometry(s,p);dx=g.nx[1]-g.nx[end];dy=g.ny[1]-g.ny[end];L=hypot(dx,dy);x[i]=sum(p.mass.*g.x)/sum(p.mass);y[i]=sum(p.mass.*g.y)/sum(p.mass);vx[i]=sum(p.mass.*g.vx)/sum(p.mass);vy[i]=sum(p.mass.*g.vy)/sum(p.mass);valid[i]=L>.2*24;vax[i]=valid[i] ? (vx[i]*dx+vy[i]*dy)/L : NaN
    end
    times,states,x,y,vx,vy,vax,valid
end
function window_metrics(t,x,y,vax,valid,lo,hi)
    ix=findall(i->lo<=t[i]<=hi,eachindex(t));length(ix)>=2||error("incomplete locomotion window $lo-$hi")
    path=sum(hypot(x[ix[k+1]]-x[ix[k]],y[ix[k+1]]-y[ix[k]]) for k in 1:length(ix)-1);net=hypot(x[last(ix)]-x[first(ix)],y[last(ix)]-y[first(ix)]);ok=all(valid[ix]);av=ok ? mean(vax[ix]) : nothing
    Dict("start_s"=>lo,"end_s"=>hi,"path_native"=>path,"net_displacement_native"=>net,"mean_v_ax_native_s"=>av,"direction_valid"=>ok,"distance_criteria_pass"=>path>=2.4&&net>=.48,"forward_velocity_criteria_pass"=>ok&&av!==nothing&&av>=.24)
end
function spectrum1(t,x,lo,hi;fmax=5.)
    ix=findall(i->lo<=t[i]<=hi,eachindex(t));ix=ix[1:10:end];tt=t[ix];xx=x[ix];length(xx)<3&&return Dict("frequency_hz"=>nothing,"amplitude_peak"=>0.,"peak_to_peak"=>0.,"complete_cycles"=>0)
    ptp=maximum(xx)-minimum(xx);yy=xx.-mean(xx);dur=tt[end]-tt[1];nf=floor(Int,fmax*dur);nf<1&&return Dict("frequency_hz"=>nothing,"amplitude_peak"=>0.,"peak_to_peak"=>ptp,"complete_cycles"=>0)
    w=[.5-.5*cos(2pi*(i-1)/(length(tt)-1)) for i in eachindex(tt)];sw=sum(w);bestpow=-Inf;bestf=nothing;bestamp=0.
    for k in 1:nf
        f=k/dur;re=0.;im=0.
        for j in eachindex(tt);ang=2pi*f*(tt[j]-tt[1]);re+=w[j]*yy[j]*cos(ang);im-=w[j]*yy[j]*sin(ang);end
        power=re^2+im^2
        if power>bestpow;bestpow=power;bestf=f;bestamp=2sqrt(power)/sw;end
    end
    Dict("frequency_hz"=>bestf,"amplitude_peak"=>bestamp,"peak_to_peak"=>ptp,"complete_cycles"=>isnothing(bestf) ? 0 : floor(Int,bestf*dur))
end
function phasor_phase(t,x,f,lo=5.,hi=20.)
    ix=findall(i->lo<=t[i]<=hi,eachindex(t));tt=t[ix];xx=x[ix].-mean(x[ix]);re=0.;im=0.
    for j in eachindex(tt);ang=2pi*f*(tt[j]-tt[1]);re+=xx[j]*cos(ang);im-=xx[j]*sin(ang);end
    atan(im,re)
end
function condition_metrics(case,p; base="output/locomotion08_1/body_wave")
    dir=joinpath(base,case);t,state,x,y,vx,vy,vax,valid=kinematics_file(dir,p)
    wins=[window_metrics(t,x,y,vax,valid,a,b) for (a,b) in ((5.,10.),(10.,15.),(15.,20.))]
    kf=CSV.File(joinpath(dir,"curvature_diagnostic_1ms.csv");normalizenames=false);kr=collect(kf);kt=Float64[r[1] for r in kr];names=String.(propertynames(kf));K=[Float64(r[j]) for r in kr,j in 2:length(names)]
    osc=Dict("head_5to20"=>spectrum1(kt,vec(mean(K[:,1:3];dims=2)),5.,20.),"mid_5to20"=>spectrum1(kt,vec(mean(K[:,11:13];dims=2)),5.,20.),"tail_5to20"=>spectrum1(kt,vec(mean(K[:,21:23];dims=2)),5.,20.),"head_15to20"=>spectrum1(kt,vec(mean(K[:,1:3];dims=2)),15.,20.),"mid_15to20"=>spectrum1(kt,vec(mean(K[:,11:13];dims=2)),15.,20.))
    headok=osc["head_5to20"]["peak_to_peak"]>=.1&&osc["head_5to20"]["complete_cycles"]>=3&&osc["head_15to20"]["peak_to_peak"]>=.1&&osc["head_15to20"]["complete_cycles"]>=1&&osc["head_5to20"]["frequency_hz"]!==nothing&&.1<=osc["head_5to20"]["frequency_hz"]<=5&&.1<=osc["head_15to20"]["frequency_hz"]<=5
    midok=osc["mid_5to20"]["peak_to_peak"]>=.1&&osc["mid_5to20"]["complete_cycles"]>=3&&osc["mid_15to20"]["peak_to_peak"]>=.1&&osc["mid_15to20"]["complete_cycles"]>=1&&osc["mid_5to20"]["frequency_hz"]!==nothing&&.1<=osc["mid_5to20"]["frequency_hz"]<=5&&.1<=osc["mid_15to20"]["frequency_hz"]<=5
    distance=all(w["distance_criteria_pass"] for w in wins);finite=all(isfinite,state)&&all(isfinite,K)&&all(valid)
    summary=JSON3.read(read(joinpath(dir,"wave_manifest.json"),String));iswave=summary.input_formula["type"]=="traveling_wave"||summary.input_formula["type"]=="reversed_spatial_phase"
    mobility=iswave&&distance&&(headok||midok)&&finite;forward=all(w["forward_velocity_criteria_pass"] for w in wins)
    q=collect(CSV.File(joinpath(dir,"body_wave_input.csv");normalizenames=false));qnames=String.(propertynames(CSV.File(joinpath(dir,"body_wave_input.csv");normalizenames=false)));qa=[Float64(r[j]) for r in q,j in 2:length(qnames)]
    forcefile=CSV.File(joinpath(dir,"muscle_force.csv");normalizenames=false);force=collect(forcefile);fr=maximum(abs(Float64(r[j])) for r in force for j in 2:length(propertynames(forcefile)))
    phase=Any[]
    if summary.input_formula["type"]=="traveling_wave"||summary.input_formula["type"]=="reversed_spatial_phase"
        f=Float64(summary.input_formula["f_Hz"]);n=Float64(summary.input_formula["waves_per_body_length"]);reverse=Int(summary.input_formula["phase_sign"])>0
        for i in 1:24
            drv=qa[:,i].-qa[:,24+i];kp=vec(mean(K[:,i:min(i+2,23)];dims=2));tin=phasor_phase(Float64[r[1] for r in q],drv,f);bodyphase=phasor_phase(kt,kp,f);lag=mod(bodyphase-tin+pi,2pi)-pi
            push!(phase,(channel_index=i-1,xi=(i-.5)/24,input_phase_rad=tin,body_K_phase_rad=bodyphase,body_minus_input_phase_rad=lag,input_amplitude=maximum(drv)-minimum(drv),body_K_peak_to_peak=maximum(kp)-minimum(kp),expected_phase_rad=(reverse ? 1 : -1)*2pi*n*(i-.5)/24))
        end
        CSV.write(joinpath(dir,"body_wave_phase.csv"),phase)
    end
    ppars=summary.input_formula;drive=get(ppars,"A",0.);freq=get(ppars,"f_Hz",0.);nwave=get(ppars,"waves_per_body_length",0.)
    (;case,kind=summary.input_formula["type"],A=drive,f_Hz=freq,n=nwave,windows=wins,oscillation=osc,body_traveling_wave_mobility_observed=mobility,forward_candidate=forward&&mobility,body_forward_velocity_only=forward,all_distance_criteria=distance,finite,force_max_native=fr,phase=phase)
end
function condition_report(x)
    Dict("condition"=>x.case,"kind"=>x.kind,"A"=>x.A,"f_Hz"=>x.f_Hz,"waves_per_body_length"=>x.n,"windows"=>x.windows,"oscillation"=>x.oscillation,"body_traveling_wave_mobility_observed"=>x.body_traveling_wave_mobility_observed,"forward_candidate"=>x.forward_candidate,"body_forward_velocity_only"=>x.body_forward_velocity_only,"all_distance_criteria"=>x.all_distance_criteria,"finite"=>x.finite,"force_max_native"=>x.force_max_native)
end
function summarize_waves(root="output/locomotion08_1")
    p=body_parameters();complete=[case for case in WAVE_CASES if isfile(joinpath(root,"body_wave",case,"wave_manifest.json"))];length(complete)==16||error("body-wave matrix incomplete: $(length(complete))/16")
    metrics=[condition_metrics(case,p;base=joinpath(root,"body_wave")) for case in complete];waves=[x for x in metrics if x.kind=="traveling_wave"];passing=[x for x in waves if x.body_traveling_wave_mobility_observed]
    sort!(passing;by=x->(x.A,x.f_Hz,x.n));selected=isempty(passing) ? nothing : first(passing).case
    table=NamedTuple[]
    for x in metrics,w in x.windows
        push!(table,(condition=x.case,kind=x.kind,A=x.A,f_Hz=x.f_Hz,waves_per_body_length=x.n,start_s=w["start_s"],end_s=w["end_s"],path_native=w["path_native"],net_displacement_native=w["net_displacement_native"],mean_v_ax_native_s=w["mean_v_ax_native_s"],direction_valid=w["direction_valid"],distance_criteria_pass=w["distance_criteria_pass"],forward_velocity_criteria_pass=w["forward_velocity_criteria_pass"],body_traveling_wave_mobility_observed=x.body_traveling_wave_mobility_observed))
    end
    CSV.write(joinpath(root,"body_wave_conditions.csv"),table)
    for x in metrics
        dir=joinpath(root,"body_wave",x.case);mp=joinpath(dir,"wave_manifest.json");m=Dict{String,Any}(string(k)=>v for (k,v) in pairs(JSON3.read(read(mp,String))));m["verification_status"]="passed";m["body_traveling_wave_diagnostic_status"]=x.kind in ("traveling_wave","reversed_spatial_phase") ? (x.body_traveling_wave_mobility_observed ? "passed" : "failed") : "control";m["body_traveling_wave_mobility_observed"]=x.body_traveling_wave_mobility_observed;m["baseline_locomotion_status"]="not_run";m["baseline_locomotion_verified"]=nothing;m["functional_goal_achieved"]=false;savejson(mp,m)
    end
    report=Dict("status"=>"success","task"=>"08-1B","criteria_frozen_before_run"=>true,"conditions_complete"=>length(complete)==16,"wave_condition_count"=>12,"control_condition_count"=>4,"body_traveling_wave_candidate_count"=>length(passing),"selected_condition"=>selected,"selection_rule"=>"smallest A, then f, then n","body_traveling_wave_mobility_observed"=>!isnothing(selected),"baseline_locomotion_verified"=>false,"external_input_may_not_count_as_neural_baseline"=>true,"functional_goal_achieved"=>false,"results"=>[condition_report(x) for x in metrics],"fallback_dt_half_condition"=>isnothing(selected) ? "wave_A0.20_f1.0_n1.0" : selected,"reference_force_scale_verified_from_code"=>6000.,"force_physically_calibrated"=>false)
    savejson(joinpath(root,"body_wave_summary.json"),report);metrics
end
if abspath(PROGRAM_FILE)==@__FILE__
    length(ARGS)<=1||error("usage: julia --project=. scripts/summarize_locomotion08_1.jl [ROOT]")
    summarize_waves(isempty(ARGS) ? "output/locomotion08_1" : ARGS[1])
end
