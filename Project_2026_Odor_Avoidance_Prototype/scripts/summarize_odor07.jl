using CSV, JSON3
include(joinpath(@__DIR__, "../src/worm_odor.jl"))
function run()
 names,_,_,_=load_selection("output/worm_registry");p=collect(CSV.File("output/worm_coupling_verified/both/rest/parameters.csv"));star=Dict(string(x.cell_id)=>x.V_star_mV for x in p)
 conditions=["sensory_only","main","no_odor","sensory_block","nmj_block","fixed_detection","forced_D","forced_V"]
 cells=NamedTuple[];runs=NamedTuple[]
 for cond in conditions
    dir="output/odor07/$cond";v=collect(CSV.File(joinpath(dir,"voltage_mV.csv");normalizenames=false));sense=collect(CSV.File(joinpath(dir,"sensory_current_pA.csv");normalizenames=false));control=collect(CSV.File(joinpath(dir,"controller_current_pA.csv");normalizenames=false));obs=collect(CSV.File(joinpath(dir,"neural_observation_proxy.csv");normalizenames=false));od=collect(CSV.File(joinpath(dir,"odor_state.csv")));body=collect(CSV.File(joinpath(dir,"body_centers.csv")))
    for id in OBS_CELLS
        sym=Symbol(id);changes=[getproperty(x,sym)-star[id] for x in v];k=argmax(abs.(changes));push!(cells,(condition=cond,cell_id=id,max_abs_delta_v_mV=abs(changes[k]),peak_delta_v_mV=changes[k],peak_time_s=v[k].time_s,max_sensory_pA=maximum(abs(getproperty(x,sym)) for x in sense),max_controller_pA=maximum(abs(getproperty(x,sym)) for x in control),max_filtered_voltage_proxy=maximum(getproperty(x,sym) for x in obs)))
    end
    firstx=sum(body[j].x for j in 1:24)/24;firsty=sum(body[j].y for j in 1:24)/24; maxcom=maximum(hypot(sum(body[(i-1)*24+j].x for j in 1:24)/24-firstx,sum(body[(i-1)*24+j].y for j in 1:24)/24-firsty) for i in eachindex(v))
    maxhead=maximum(hypot(x.head_x_native-od[1].head_x_native,x.head_y_native-od[1].head_y_native) for x in od)
    audit=JSON3.read(read(joinpath(dir,"audit.json"),String));turn=JSON3.read(read(joinpath(dir,"turn_summary.json"),String))
    push!(runs,(condition=cond,event_count=turn.event_count,side=String(turn.turn_side),turn_start_s=turn.turn_start_s,selected_peak_gamma_rad=turn.selected_side_peak_gamma_change_rad,body_angle_change_rad=turn.whole_body_angle_change_rad,max_head_displacement_native=maxhead,max_com_displacement_native=maxcom,q_min=minimum(x.q for x in od),q_max=maximum(x.q for x in od),max_force_native=audit.max_force_native,progress_direction_status=String(turn.progress_direction.status)))
 end
 CSV.write("output/odor07/neural_activity_summary.csv",cells);CSV.write("output/odor07/experiment_summary.csv",runs; transform=(col,val)->isnothing(val) ? missing : val)
 println("wrote ",length(cells)," cell-condition rows and ",length(runs)," experiment rows")
end
run()
