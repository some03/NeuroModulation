include("run_worm_food08a.jl")
length(ARGS)<=2 && iseven(length(ARGS)) || error("usage: julia --project=. scripts/run_worm_food08a_perturb.jl [--out-root DIR]")
opt=Dict{String,String}();for i in 1:2:length(ARGS);ARGS[i]=="--out-root" && !haskey(opt,ARGS[i]) || error("invalid or duplicate option");opt[ARGS[i]]=ARGS[i+1];end
outroot=get(opt,"--out-root","output/food08");mkpath(outroot)
summary_path=joinpath(outroot,"08a_summary.json");isfile(summary_path)||error("run and summarize all eight straight-start conditions first")
straight=JSON3.read(read(summary_path,String));straight.all_straight_conditions_complete && straight.straight_candidate_count==0 && !straight.food08C_gate_open || error("initial perturbation screen is allowed only after all straight-start conditions fail")
sys=setup_closed("output/worm_registry","output/cook279","data/neurons.json","data/emask_mat_v1.npy","output/worm_nmj")
hashes=Dict(path=>sha_file(path) for path in sys.paths);p=body_parameters()
for drive in (0.,.2,2.,5.), imax in (0.,.1)
    out=joinpath(outroot,@sprintf("perturbed_drive_%g_feedback_%g",drive,imax))
    res=locomotion_sim(sys,p,drive,imax,20.;initial_bend=true)
    store_locomotion(res,sys,p,out,drive,imax,.00005,20.,hashes;initial_bend=true)
end
