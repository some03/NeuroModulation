include("run_worm_food08a.jl")
function finalize08a(root="output/food08")
    sys=setup_closed("output/worm_registry","output/cook279","data/neurons.json","data/emask_mat_v1.npy","output/worm_nmj")
    expected=Dict(path=>sha_file(path) for path in sys.paths);p=body_parameters();cases=[d for d in readdir(root) if isdir(joinpath(root,d)) && (startswith(d,"baseline_")||startswith(d,"perturbed_"))]
    for case in cases
        dir=joinpath(root,case);f=CSV.File(joinpath(dir,"body_state.csv");normalizenames=false);rows=collect(f);names=String.(propertynames(f));ts=Float64[r[1] for r in rows];state=[Float64(r[j]) for r in rows,j in 2:length(names)];kin=NamedTuple[]
        for i in eachindex(ts)
            y=@view state[i,:];g=body_geometry(y,p);dx=g.nx[1]-g.nx[end];dy=g.ny[1]-g.ny[end];L=hypot(dx,dy);vx=sum(p.mass.*g.vx)/sum(p.mass);vy=sum(p.mass.*g.vy)/sum(p.mass);valid=L>.2*24;vax=valid ? (vx*dx+vy*dy)/L : NaN
            push!(kin,(time_s=ts[i],com_x=sum(p.mass.*g.x)/sum(p.mass),com_y=sum(p.mass.*g.y)/sum(p.mass),com_vx=vx,com_vy=vy,v_ax=vax,axis_valid=valid))
        end
        CSV.write(joinpath(dir,"com_kinematics.csv"),kin)
        mpath=joinpath(dir,"08a_manifest.json");m=Dict{String,Any}(string(k)=>v for (k,v) in pairs(JSON3.read(read(mpath,String))))
        m["initial_bend_externally_specified"]=startswith(case,"perturbed_");m["source_hashes_at_final_validation"]=Dict(abspath(q)=>sha_file(q) for q in ["scripts/worm_food.jl","scripts/run_worm_food08a.jl","scripts/run_worm_closed_loop.jl","scripts/worm_body.jl","scripts/worm_muscle.jl"]);m["source_hash_timing"]="Recorded after experiments; experiment-time hash capture was not available, so these hashes identify final reviewed source only."
        m["input_hashes_match_current"]=all(sha_file(q)==h for (q,h) in expected);m["input_hashes_match_current"]||error("input hash mismatch")
        open(mpath,"w") do io;JSON3.pretty(io,m);println(io);end
    end
    println("finalized ",length(cases)," 08A runs; all task inputs unchanged")
end
length(ARGS)<=1 || error("usage: julia --project=. scripts/finalize_worm_food08a.jl [ROOT]")
finalize08a(isempty(ARGS) ? "output/food08" : ARGS[1])
