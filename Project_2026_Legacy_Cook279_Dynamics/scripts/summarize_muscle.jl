using CSV, JSON3, SHA
function readtable(path)
    f=CSV.File(path;normalizenames=false); rows=collect(f); names=String.(propertynames(f)); names[1]=="time_s" || error("time column missing $path")
    t=[Float64(x[1]) for x in rows]; v=[Float64(x[j]) for x in rows,j in 2:length(names)]
    names[2:end],t,v
end
function summarize(root)
    categories=["none_rest","none_pulse","both_rest","both_pulse","probe_VB01","probe_VD01"]
    summary=NamedTuple[]; comparisons=NamedTuple[]
    for label in categories
        dir=joinpath(root,label); slots,t,u=readtable(joinpath(dir,"muscle_drive_mV.csv")); channels,t2,a=readtable(joinpath(dir,"channel_activity_48.csv")); t==t2 || error("time mismatch")
        audit=JSON3.read(read(joinpath(dir,"audit.json"),String))
        push!(summary,(condition=label,max_positive_drive_mV=maximum(u),min_drive_mV=minimum(u),nonzero_muscles=count(j->maximum(abs.(u[:,j]))>1e-10,1:size(u,2)),positive_muscles=count(j->maximum(u[:,j])>1e-10,1:size(u,2)),negative_muscles=count(j->minimum(u[:,j])< -1e-10,1:size(u,2)),max_activity=maximum(a),saturation_fraction=count(>=(.99),a)/length(a)))
        if label in ("none_pulse","both_pulse")
            rest=replace(label,"pulse"=>"rest"); restnames,tr,ar=readtable(joinpath(root,rest,"channel_activity_48.csv")); channels==restnames && t==tr || error("condition time or channels mismatch")
            for j in eachindex(channels)
                push!(comparisons,(mode=replace(label,"_pulse"=>""),channel_id=channels[j],max_abs_delta_activity=maximum(abs.(a[:,j].-ar[:,j])),max_delta_activity=maximum(a[:,j].-ar[:,j]),min_delta_activity=minimum(a[:,j].-ar[:,j])))
            end
        end
    end
    CSV.write(joinpath(root,"response_summary.csv"),summary);CSV.write(joinpath(root,"channel_activity_difference.csv"),comparisons)
    println("response summary written: ",length(summary)," conditions; channel comparisons: ",length(comparisons))
end
length(ARGS)==1 || error("usage: julia --project=. scripts/summarize_muscle.jl OUTPUT_ROOT")
summarize(ARGS[1])
