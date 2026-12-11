include("run_locomotion08_1.jl")
root="output/locomotion08_1/reproduction"
cases=[("drive5_feedback_off","output/food08/baseline_drive_5_feedback_0",0.),("drive5_feedback_on","output/food08/baseline_drive_5_feedback_0.1",.1)]
files=["body_state.csv","voltage_mV.csv","synaptic_activity.csv","external_current_pA.csv","feedback_current_pA.csv","muscle_force_native.csv","body_curvature.csv","curvature_diagnostic_1ms.csv"]
results=Dict{String,Any}();tol=1e-10
for (name,old,imax) in cases
    new=joinpath(root,name);details,err=compare_old_new(old,new,files);legacy=JSON3.read(read(joinpath(old,"run_manifest.json"),String));m=Dict{String,Any}(string(k)=>v for (k,v) in pairs(JSON3.read(read(joinpath(new,"run_manifest.json"),String))))
    r=Dict("legacy_top_level_feedback_enabled"=>legacy.feedback_enabled,"legacy_details_feedback_enabled"=>get(get(legacy,:details,Dict{String,Any}()),:feedback_enabled,nothing),"legacy_details_Imax_pA"=>get(get(legacy,:details,Dict{String,Any}()),:feedback_Imax_pA,nothing),"configured_enabled"=>(imax>0),"Imax_pA"=>imax,"nonzero_observed"=>maximum(abs,csvmatrix(joinpath(new,"feedback_current_pA.csv"))[3])>0,"current_max_abs_pA"=>maximum(abs,csvmatrix(joinpath(new,"feedback_current_pA.csv"))[3]),"max_abs_difference_all_files"=>err,"tolerance"=>tol,"reproduced"=>(err<=tol),"files"=>details)
    results[name]=r
    m["verification_status"]=err<=tol ? "passed" : "difference_detected";m["execution_status"]="completed";open(joinpath(new,"run_manifest.json"),"w") do io;JSON3.pretty(io,m);println(io);end
end
summary=Dict("status"=>all(x["reproduced"] for x in values(results)) ? "passed" : "difference_detected","completed_utc"=>utcnow(),"dt_s"=>.00005,"duration_s"=>20.,"drive_cells"=>["AVBL","AVBR","PVCL","PVCR"],"drive_each_pA"=>5.,"comparisons"=>results,"legacy_outputs_modified"=>false,"comparison_postprocessor_sha256"=>sha_file(@__FILE__))
savejson(joinpath(dirname(root),"reproduction_summary.json"),summary)
# Audit the eight legacy feedback flags without writing into output/food08.
legacy_cases=vcat([joinpath("output/food08","baseline_drive_"*d*"_feedback_"*f) for d in ("0","0.2","2","5") for f in ("0","0.1")],[joinpath("output/food08","perturbed_drive_"*d*"_feedback_"*f) for d in ("0","0.2","2","5") for f in ("0","0.1")])
items=Any[]
for dir in legacy_cases
    man=JSON3.read(read(joinpath(dir,"08a_manifest.json"),String));run=JSON3.read(read(joinpath(dir,"run_manifest.json"),String));fb=csvmatrix(joinpath(dir,"feedback_current_pA.csv"))[3]
    imax=Float64(man.feedback_Imax_pA);configured=imax>0;observed=maximum(abs,fb)>0
    push!(items,Dict("case"=>basename(dir),"legacy_run_manifest_feedback_enabled"=>run.feedback_enabled,"configured_enabled_derived_from_saved_Imax"=>configured,"Imax_pA"=>imax,"feedback_nonzero_observed"=>observed,"feedback_current_max_abs_pA"=>maximum(abs,fb),"flag_mismatch"=>(Bool(run.feedback_enabled)!=configured)))
end
zero_enabled=feedback_record(0.,true,zeros(1,1));
ma=Dict("status"=>"audit_complete","legacy_outputs_modified"=>false,"legacy_flag_mismatch_count"=>count(x->x["flag_mismatch"],items),"legacy_flags"=>items,"new_manifest_definition"=>Dict("feedback_configured_enabled"=>"explicit switch configured for the RHS","feedback_Imax_pA"=>"same upper bound used by feedback()","feedback_enabled"=>"alias of configured_enabled; remains true when configured with Imax=0","feedback_nonzero_observed"=>"true iff any recorded current is nonzero","feedback_current_max_abs_pA"=>"max absolute value of saved feedback current"),"on_with_zero_bound_semantics"=>Dict("feedback_configured_enabled"=>zero_enabled.feedback_configured_enabled,"feedback_Imax_pA"=>zero_enabled.feedback_Imax_pA,"feedback_enabled"=>zero_enabled.feedback_enabled,"feedback_nonzero_observed"=>zero_enabled.feedback_nonzero_observed,"feedback_current_max_abs_pA"=>zero_enabled.feedback_current_max_abs_pA,"meaning"=>"switch is enabled but bound is zero, so current is identically zero"),"status_schema_for_new_runs"=>Dict("execution_status"=>"completed","verification_status"=>"passed|failed","functional_goal_achieved"=>false,"body_traveling_wave_diagnostic_status"=>"not_run","reference_execution_status"=>"not_run","baseline_locomotion_status"=>"not_run","baseline_locomotion_verified"=>nothing,"food_body_experiment_status"=>"not_run","biological_validation_passed"=>false),"note"=>"The old run_manifest files say feedback_enabled=false because save_body's generic default was left at the top level; the exact Imax is present in each companion 08a_manifest/details and saved feedback current is nonzero when appropriate. All eight ON settings are audited. Old output files remain untouched.")
savejson(joinpath(dirname(root),"manifest_audit.json"),ma)
println(JSON3.write(Dict("reproduction_status"=>summary["status"],"max_diff"=>maximum(x["max_abs_difference_all_files"] for x in values(results)),"legacy_flag_mismatch_count"=>ma["legacy_flag_mismatch_count"])))
