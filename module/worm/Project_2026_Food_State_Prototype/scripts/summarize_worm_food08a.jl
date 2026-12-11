using Printf, CSV, JSON3, Statistics
const CASES=[@sprintf("%s_drive_%g_feedback_%g",prefix,d,f) for prefix in ("baseline","perturbed") for d in (0.,.2,2.,5.) for f in (0.,.1)]
function crossings(t,x)
    [t[i]+(0-x[i])*(t[i+1]-t[i])/(x[i+1]-x[i]) for i in 1:length(x)-1 if x[i]<=0 && x[i+1]>0]
end
function osc_metrics(file,lo,hi,col)
    rows=collect(CSV.File(file));idx=findall(r->lo<=r.time_s<=hi,rows);t=Float64[rows[i].time_s for i in idx];x=Float64[rows[i][col] for i in idx]
    isempty(x) && return Dict("peak_to_peak"=>0.,"complete_cycles"=>0,"frequency_hz"=>nothing)
    pp=maximum(x)-minimum(x);cs=crossings(t,x.-mean(x));n=max(length(cs)-1,0);freq=n>=1 ? n/(cs[end]-cs[1]) : nothing
    Dict("peak_to_peak"=>pp,"complete_cycles"=>n,"frequency_hz"=>freq)
end
function one_case(case)
    dir=joinpath("output/food08",case);kin=collect(CSV.File(joinpath(dir,"com_kinematics.csv")));curvfile=joinpath(dir,"curvature_diagnostic_1ms.csv");win=Dict{String,Any}()
    for (lo,hi) in ((5.,10.),(10.,15.),(15.,20.))
        ix=findall(r->lo<=r.time_s<=hi,kin);x=Float64[kin[i].com_x for i in ix];y=Float64[kin[i].com_y for i in ix];valid=all(kin[i].axis_valid for i in ix);vax=Float64[kin[i].v_ax for i in ix if kin[i].axis_valid]
        path=sum(hypot(x[i+1]-x[i],y[i+1]-y[i]) for i in 1:length(x)-1);net=length(x)>1 ? hypot(x[end]-x[1],y[end]-y[1]) : 0.;meanv=isempty(vax) ? nothing : mean(vax)
        win["$(lo)-$(hi)s"]=Dict("path_native"=>path,"net_native"=>net,"mean_v_ax_native_s"=>meanv,"all_axis_valid"=>valid,"criterion_pass"=>valid && path>=2.4 && net>=.48 && meanv!==nothing && meanv>=.24)
    end
    km=osc_metrics(curvfile,5.,20.,:K_mid);kh=osc_metrics(curvfile,5.,20.,:K_head);lastm=osc_metrics(curvfile,15.,20.,:K_mid);lasth=osc_metrics(curvfile,15.,20.,:K_head)
    function oscok(a,b)
        a["peak_to_peak"]>=.1 && a["complete_cycles"]>=3 && b["peak_to_peak"]>=.1 && b["complete_cycles"]>=1 && a["frequency_hz"]!==nothing && .1<=a["frequency_hz"]<=5 && b["frequency_hz"]!==nothing && .1<=b["frequency_hz"]<=5
    end
    windows=all(v["criterion_pass"] for v in values(win));osc=(oscok(km,lastm)||oscok(kh,lasth));man=JSON3.read(read(joinpath(dir,"08a_manifest.json"),String))
    vfile=CSV.File(joinpath(dir,"voltage_mV.csv"));vv=collect(vfile);vnames=propertynames(vfile);sfile=CSV.File(joinpath(dir,"synaptic_activity.csv"));ss=collect(sfile);snames=propertynames(sfile);ffile=CSV.File(joinpath(dir,"muscle_force_native.csv"));ff=collect(ffile);fnames=propertynames(ffile);en=collect(CSV.File(joinpath(dir,"native_energy.csv")));bfile=CSV.File(joinpath(dir,"body_state.csv"));bs=collect(bfile)
    neural_span=maximum(maximum(Float64(r[j]) for r in vv)-minimum(Float64(r[j]) for r in vv) for j in 2:length(vnames))
    gate_span=maximum(maximum(Float64(r[j]) for r in ss)-minimum(Float64(r[j]) for r in ss) for j in 2:length(snames))
    saturation=count(x->Float64(x)>=.99*6000, (getproperty(r,n) for r in ff for n in fnames[2:end]))/(length(ff)*48)
    diagnostic=Dict("max_voltage_span_mV"=>neural_span,"max_gate_span"=>gate_span,"muscle_force_max_native"=>maximum(Float64(r[j]) for r in ff for j in 2:length(fnames)),"muscle_force_saturation_fraction_at_0.99"=>saturation,"native_energy_peak"=>maximum(Float64(r.kinetic_and_bending) for r in en),"native_energy_final"=>Float64(last(en).kinetic_and_bending),"max_abs_body_angle_rad"=>maximum(abs(Float64(r[Symbol("phi_"*lpad(i,2,'0'))])) for r in bs for i in 1:24),"classification_scope"=>"numeric diagnostics only; no food or behavior-state inference")
    (;condition=case,drive=man.drive_each_pA,feedback=man.feedback_Imax_pA,initial_bend=get(man,:initial_bend_externally_specified,false),windows,oscillation=Dict("head_5to20s"=>kh,"mid_5to20s"=>km,"head_15to20s"=>lasth,"mid_15to20s"=>lastm),baseline_forward_locomotion_valid=windows&&osc,window_metrics=win,diagnostics=diagnostic)
end
function summarize(root="output/food08")
    cases=[c for c in CASES if isfile(joinpath(root,c,"08a_manifest.json"))];results=[one_case(c) for c in cases]
    straight=[x for x in results if !x.initial_bend];valid=[x for x in straight if x.baseline_forward_locomotion_valid]
    sort!(valid;by=x->(x.drive,x.feedback==.1 ? 0 : 1));selected=isempty(valid) ? nothing : first(valid).condition
    perturbed=[x for x in results if x.initial_bend];pvalid=[x for x in perturbed if x.baseline_forward_locomotion_valid]
    note=!isnothing(selected) ? "Selected by ascending drive, with feedback ON preferred at equal drive." : length(perturbed)==8 ? "All straight and initial-perturbation conditions failed; do not run 08C or infer biological inability. Diagnose the movement foundation." : "No passing straight-start baseline; only the permitted initial perturbation screen remains, and 08C is gated."
    report=Dict("status"=>"success","task"=>"08A","criteria_frozen_before_runs"=>true,"body_length_native"=>24.,"selected_condition"=>selected,"straight_candidate_count"=>length(valid),"all_straight_conditions_complete"=>length(straight)==8,"initial_perturbation_conditions_complete"=>length(perturbed)==8,"initial_perturbation_candidate_count"=>length(pvalid),"results"=>results,"food08C_gate_open"=>!isnothing(selected),"food08D_status"=>isnothing(selected) ? "not_evaluated_baseline_gate_closed" : "eligible_for_separate_implementation","note"=>note)
    open(joinpath(root,"08a_summary.json"),"w") do io;JSON3.pretty(io,report);println(io);end
    println(JSON3.write(report))
end
length(ARGS)<=1 || error("usage: julia --project=. scripts/summarize_worm_food08a.jl [ROOT]")
summarize(isempty(ARGS) ? "output/food08" : ARGS[1])
