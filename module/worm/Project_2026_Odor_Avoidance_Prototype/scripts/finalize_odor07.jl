using CSV, JSON3, SHA
include(joinpath(@__DIR__, "../../Project_2026_Legacy_Cook279_Dynamics/scripts/worm_membrane_core.jl"))
function finish(root)
    cases=["sensory_only","main","no_odor","sensory_block","nmj_block","fixed_detection","forced_D","forced_V","main_half","forced_D_half","forced_V_half","main_repeat","no_odor_off","uniform"]
    for case in cases
        dir=joinpath(root,case);path=joinpath(dir,"steering_metrics.csv");f=CSV.File(path;normalizenames=false);r=collect(f);cols=String.(propertynames(f))
        if !("head_displacement_native" in cols)
            names=cols[2:end];t=Float64[x[1] for x in r];a=[Float64(x[j]) for x in r,j in 2:length(cols)]
            head=[hypot(a[i,4]-a[1,4],a[i,5]-a[1,5]) for i in eachindex(t)];com=[hypot(a[i,6]-a[1,6],a[i,7]-a[1,7]) for i in eachindex(t)]
            append!(names,["head_displacement_native","com_displacement_native"]);values=[a head com];tmp=path*".tmp";write_series(tmp,names,t,values);verify_series(tmp,names,t,values);mv(tmp,path;force=true)
        end
        odorpath=joinpath(dir,"odor_state.csv");of=CSV.File(odorpath;normalizenames=false);orows=collect(of);ocols=String.(propertynames(of))
        if !("I_sens_ASH_pA" in ocols)
            sf=collect(CSV.File(joinpath(dir,"sensory_current_pA.csv");normalizenames=false));length(sf)==length(orows) || error("sensory time count mismatch")
            all(i->sf[i].time_s==orows[i].time_s && sf[i].ASHL==sf[i].ASHR,eachindex(sf)) || error("ASH sensory mismatch")
            ot=Float64[x[1] for x in orows];ov=[Float64(x[j]) for x in orows,j in 2:length(ocols)];labels=[ocols[2:end];"I_sens_ASH_pA"];values=[ov [Float64(x.ASHL) for x in sf]]
            tmp=odorpath*".tmp";write_series(tmp,labels,ot,values);verify_series(tmp,labels,ot,values);mv(tmp,odorpath;force=true)
        end
        mp=joinpath(dir,"run_manifest.json");m=Dict{String,Any}(string(k)=>v for (k,v) in pairs(JSON3.read(read(mp,String))))
        m["reference_commit"]="10912b4e09c72ba3430573f0b93a48c6e86b5614"
        m["body_backend"]="modworm_uniform_rod_research_v0";m["body_force_gain"]=1.;m["force_physically_calibrated"]=false
        m["controller_parameters"]=Dict("ash_threshold"=>.05,"sustain_s"=>.05,"reversal_s"=>.5,"prep_s"=>.2,"turn_s"=>.75,"refractory_s"=>2.,"max_events"=>1,"direction_gamma"=>4.)
        m["sensory_parameters"]=Dict("adaptation_tau_s"=>2.,"adaptation_alpha"=>.5,"direction_tau_s"=>2.)
        m["neural_coupling"]="both";m["neural_reference"]="fixed V_star";m["observation_model"]="filtered_voltage_proxy";m["observation_tau_s"]=.5;m["body_length_mm_assumed"]=1.
        m["source_hashes_at_final_validation"]=Dict(abspath(p)=>sha_file(p) for p in ["scripts/worm_odor.jl","scripts/run_worm_odor.jl","scripts/run_worm_closed_loop.jl","scripts/worm_body.jl","scripts/worm_coupling.jl","scripts/worm_muscle.jl"])
        m["source_hash_timing"]="Recorded after experiments; some CLI/reporting changes occurred during this batch, so these hashes are not claimed to identify the exact source of every run."
        open(mp,"w") do io;JSON3.pretty(io,m);println(io);end
    end
    println("validated displacement columns and enriched manifests for ",length(cases)," conditions")
end
length(ARGS)==1 || error("usage: julia --project=. scripts/finalize_odor07.jl ROOT")
finish(ARGS[1])
