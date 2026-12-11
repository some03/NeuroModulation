include("summarize_locomotion08_1.jl")

function metric_delta(a,b)
    if a === nothing || b === nothing
        return Dict("absolute_difference"=>nothing,"relative_difference"=>nothing,"within_5_percent"=>false)
    end
    aa=Float64(a);bb=Float64(b);d=abs(aa-bb);scale=max(abs(aa),abs(bb))
    Dict("absolute_difference"=>d,"relative_difference"=>scale>1e-10 ? d/scale : nothing,
         "within_5_percent"=>scale>1e-10 ? d/scale<=.05 : d<=1e-8)
end
function convergence08()
    root="output/locomotion08_1"
    summary=JSON3.read(read(joinpath(root,"body_wave_summary.json"),String))
    selected=summary.selected_condition
    case=isnothing(selected) ? String(summary.fallback_dt_half_condition) : String(selected)
    p=body_parameters();normaldir=joinpath(root,"body_wave",case)
    src=JSON3.read(read(joinpath(normaldir,"wave_manifest.json"),String))
    pars=Dict{String,Any}(string(k)=>v for (k,v) in pairs(src.input_formula))
    pars["type"]=="traveling_wave"||error("dt/2 selection must be a forward spatial wave")
    input=make_input("traveling_wave";A=Float64(pars["A"]),f=Float64(pars["f_Hz"]),n=Float64(pars["waves_per_body_length"]))
    halfdir=joinpath(root,"body_wave_dt_half",case)
    run=integrate_body_input(input,p;dt=.000025)
    hashes=Dict{String,String}(string(k)=>string(v) for (k,v) in pairs(src.input_sha256))
    save_bodywave(run,p,halfdir,nothing,hashes,case,pars,utcnow();dt=.000025)
    base=condition_metrics(case,p);half=condition_metrics(case,p;base=joinpath(root,"body_wave_dt_half"))
    rows=Dict{String,Any}[];passes=Bool[]
    for i in 1:3
        a=base.windows[i];b=half.windows[i];delta=Dict{String,Any}()
        for key in ("path_native","net_displacement_native","mean_v_ax_native_s")
            delta[key]=metric_delta(a[key],b[key]);push!(passes,delta[key]["within_5_percent"])
        end
        push!(rows,Dict("window_start_s"=>a["start_s"],"window_end_s"=>a["end_s"],"normal"=>a,"dt_half"=>b,"deltas"=>delta,"distance_pass_agrees"=>a["distance_criteria_pass"]==b["distance_criteria_pass"],"velocity_pass_agrees"=>a["forward_velocity_criteria_pass"]==b["forward_velocity_criteria_pass"]))
    end
    osc=Dict{String,Any}()
    for key in ("head_5to20","mid_5to20","tail_5to20","head_15to20","mid_15to20")
        osc[key]=Dict("normal"=>base.oscillation[key],"dt_half"=>half.oscillation[key],"frequency_delta"=>metric_delta(base.oscillation[key]["frequency_hz"],half.oscillation[key]["frequency_hz"]))
    end
    nname,nt,NS=csvmatrix(joinpath(normaldir,"body_state.csv"));hname,ht,HS=csvmatrix(joinpath(halfdir,"body_state.csv"))
    nname==hname&&nt==ht||error("state output clocks/schema differ")
    kname,kt,NK=csvmatrix(joinpath(normaldir,"curvature_diagnostic_1ms.csv"));hkname,hkt,HK=csvmatrix(joinpath(halfdir,"curvature_diagnostic_1ms.csv"))
    kname==hkname&&kt==hkt||error("curvature output clocks/schema differ")
    crossing=base.body_traveling_wave_mobility_observed!=half.body_traveling_wave_mobility_observed||any(!r["distance_pass_agrees"] for r in rows)
    report=Dict("task"=>"08-1B dt/2","condition"=>case,"selection_was_passing_candidate"=>!isnothing(selected),
        "normal_dt_s"=>.00005,"half_dt_s"=>.000025,"all_windows_5_percent_or_absolute_near_zero"=>all(passes),
        "mobility_status_agrees"=>!crossing,"boundary_crossing"=>crossing,
        "normal_mobility"=>base.body_traveling_wave_mobility_observed,"half_dt_mobility"=>half.body_traveling_wave_mobility_observed,
        "max_abs_state_difference"=>maximum(abs.(NS.-HS)),"max_abs_K_difference"=>maximum(abs.(NK.-HK)),
        "windows"=>rows,"oscillation"=>osc,
        "convergence_verified"=>!crossing&&all(passes)&&!isnothing(selected))
    savejson(joinpath(root,"body_wave_convergence.json"),report)
    println("08-1B convergence complete: condition=$case verified=",report["convergence_verified"])
end
if abspath(PROGRAM_FILE)==@__FILE__;convergence08();end
