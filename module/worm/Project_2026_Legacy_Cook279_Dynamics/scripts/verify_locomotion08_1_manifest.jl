include("run_worm_food08a.jl")
using JSON3
sys=setup_closed("output/worm_registry","output/cook279","data/neurons.json","data/emask_mat_v1.npy","output/worm_nmj")
p=body_parameters()
root="output/locomotion08_1/manifest_semantics"
mkpath(root)
hashes=Dict(path=>sha_file(path) for path in sys.paths)
for (name,drive,imax,enabled,bend) in (("off_zero",0.,0.,false,false),("on_zero_cap",0.,0.,true,false),("on_no_stimulus",0.,.1,true,false),("on_bend",0.,.1,true,true))
    out=joinpath(root,name)
    run=locomotion_sim(sys,p,drive,imax,.02,.00005;initial_bend=bend)
    store_locomotion(run,sys,p,out,drive,imax,.00005,.02,hashes;initial_bend=bend,feedback_configured_enabled=enabled)
    m=JSON3.read(read(joinpath(out,"run_manifest.json"),String))
    m.feedback_configured_enabled==enabled&&m.feedback_enabled==enabled&&m.feedback_Imax_pA==imax||error("configured feedback manifest mismatch $name")
    m.feedback_nonzero_observed==(maximum(abs,run.fbs)>0)||error("observed feedback manifest mismatch $name")
    m.feedback_current_max_abs_pA==maximum(abs,run.fbs)||error("feedback maximum manifest mismatch $name")
    m.execution_status=="completed"&&m.baseline_locomotion_status=="not_run"&&isnothing(m.baseline_locomotion_verified)||error("status semantics mismatch $name")
    println(name," configured=",enabled," max_current_pA=",m.feedback_current_max_abs_pA)
end
