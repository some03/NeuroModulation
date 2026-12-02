using CSV, JSON3, LinearAlgebra
include("worm_body.jl")
function summarize_body(dir)
    state=collect(CSV.File(joinpath(dir,"body_state.csv"))); centers=collect(CSV.File(joinpath(dir,"body_centers.csv")));p=body_parameters();length(centers)==24length(state) || error("center alignment")
    energies=Float64[];comx=Float64[];comy=Float64[];maxspeed=0.;maxjoint=0.
    for k in eachindex(state)
        rows=centers[(k-1)*24+1:k*24];all(r->r.time_s==state[k].time_s,rows) || error("center time mismatch")
        push!(comx,sum(r.x for r in rows)/24);push!(comy,sum(r.y for r in rows)/24)
        maxspeed=max(maxspeed,maximum(hypot(r.vx,r.vy) for r in rows))
        phi=[Float64(state[k][j]) for j in 4:27];omega=[Float64(state[k][j]) for j in 30:53]
        maxjoint=max(maxjoint,maximum(abs.(diff(phi))))
        energy=sum(p.mass[i]*(rows[i].vx^2+rows[i].vy^2)/2 for i in 1:24)+sum(diag(p.J).*omega.^2 ./2)+sum(p.EI[1:23].*diff(phi).^2 ./2)
        push!(energies,energy)
    end
    maxcom=maximum(hypot(comx[k]-comx[1],comy[k]-comy[1]) for k in eachindex(comx))
    audit=JSON3.read(read(joinpath(dir,"audit.json"),String))
    summary=[(max_com_displacement_native=maxcom,max_joint_angle_difference_rad=maxjoint,max_center_speed_native_per_s=maxspeed,energy_initial_native=first(energies),energy_final_native=last(energies),energy_max_native=maximum(energies),max_adjacent_energy_increase_native=maximum(diff(energies)),max_abs_force_native=audit.max_abs_force_native,max_segment_length_error_native=audit.max_segment_length_error_native)]
    CSV.write(joinpath(dir,"body_summary.csv"),summary)
    CSV.write(joinpath(dir,"energy_native.csv"),[(time_s=state[i].time_s,energy_native=energies[i]) for i in eachindex(state)])
    println(basename(dir)," COM=",maxcom," joint=",maxjoint," max energy increase=",maximum(diff(energies)))
end
length(ARGS)==1 || error("usage: julia --project=. scripts/body_summary06.jl BODY_ROOT")
for entry in sort(readdir(ARGS[1];join=true))
    isfile(joinpath(entry,"body_state.csv")) && summarize_body(entry)
end
