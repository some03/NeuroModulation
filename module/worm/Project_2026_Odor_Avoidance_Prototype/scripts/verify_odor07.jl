using CSV, JSON3
const ROOT="output/odor07"
function table(path)
 f=CSV.File(path;normalizenames=false);rows=collect(f);names=String.(propertynames(f));times=Float64[r[1] for r in rows];data=[Float64(r[j]) for r in rows,j in 2:length(names)]
 names,times,data
end
function compare(a,b,file)
 na,ta,A=table(joinpath(ROOT,a,file));nb,tb,B=table(joinpath(ROOT,b,file));na==nb && ta==tb || error("clock/columns differ: $a $b $file");A,B,maximum(abs.(A.-B))
end
function events(case)
 collect(CSV.File(joinpath(ROOT,case,"controller_events.csv")))
end
function summary(case)
 JSON3.read(read(joinpath(ROOT,case,"turn_summary.json"),String))
end
function nodes_error(a,b)
 A=collect(CSV.File(joinpath(ROOT,a,"body_nodes.csv")));B=collect(CSV.File(joinpath(ROOT,b,"body_nodes.csv")));length(A)==length(B) || error("node count mismatch")
 all(i->A[i].time_s==B[i].time_s && A[i].node_index==B[i].node_index,eachindex(A)) || error("node clock mismatch")
 maximum(max(abs(A[i].x-B[i].x),abs(A[i].y-B[i].y)) for i in eachindex(A))
end
report=Dict{String,Any}("status"=>"success","convergence"=>Dict{String,Any}(),"biological_validation_passed"=>false)
for case in ("main","forced_D","forced_V")
 fine=case*"_half";_,_,v=compare(case,fine,"voltage_mV.csv");_,_,s=compare(case,fine,"synaptic_activity.csv");_,_,o=compare(case,fine,"odor_state.csv");_,_,c=compare(case,fine,"neural_observation_proxy.csv");_,_,body=compare(case,fine,"body_state.csv");pos=nodes_error(case,fine)
 _,_,S1=table(joinpath(ROOT,case,"body_state.csv"));_,_,S2=table(joinpath(ROOT,fine,"body_state.csv"));phi=maximum(abs.(S1[:,3:26].-S2[:,3:26]))
 e1=events(case);e2=events(fine);length(e1)==length(e2) && all(i->string(e1[i].state)==string(e2[i].state) && abs(e1[i].time_s-e2[i].time_s)<=.005+1e-12 && isequal(e1[i].side,e2[i].side),eachindex(e1)) || error("event timing or side differs for $case; event-log replay diagnostic required")
 v<=1e-4 && s<=1e-6 && o<=1e-5 && c<=1e-5 && pos<=1e-5 && phi<=1e-6 || error("numerical convergence failed $case: $v $s $o $c $pos $phi")
 report["convergence"][case]=Dict("voltage_mV"=>v,"gate"=>s,"odor_fields_all"=>o,"observation_proxy"=>c,"all_nodes_native"=>pos,"angle_rad"=>phi,"events_equal_within_tick"=>true)
end
_,_,vrep=compare("main","main_repeat","voltage_mV.csv");_,_,orep=compare("main","main_repeat","odor_state.csv");_,_,brep=compare("main","main_repeat","body_state.csv")
e1=events("main");e2=events("main_repeat");length(e1)==length(e2) && all(i->isequal(Tuple(e1[i]),Tuple(e2[i])),eachindex(e1)) || error("repeat event mismatch")
max(vrep,orep,brep)==0 || error("same-seed run differs")
report["same_seed_repeat_max_difference"]=max(vrep,orep,brep)
for case in ("no_odor","no_odor_off","sensory_block")
 controlsum=summary(case);controlsum.event_count==0 || error("unexpected control event: $case")
end
nmjsum=summary("nmj_block");nmjsum.event_count==1 || error("NMJ block unexpectedly prevented controller event")
_,_,zero=table(joinpath(ROOT,"nmj_block","muscle_force_native.csv"));maximum(abs,zero)==0 || error("NMJ block muscle force nonzero")
_,_,steer=table(joinpath(ROOT,"nmj_block","steering_metrics.csv"));maximum(abs.(steer[:,3]))==0 || error("NMJ block body angle nonzero")
_,_,free=compare("main","fixed_detection","odor_state.csv"); # shape checked; extract q separately below
_,_,F=table(joinpath(ROOT,"main","odor_state.csv"));_,_,K=table(joinpath(ROOT,"fixed_detection","odor_state.csv"));dq=maximum(abs.(F[:,5].-K[:,5]));report["free_vs_fixed_q_max_difference"]=dq;report["position_sampling_effective"]=dq>1e-6
for side in ("D","V")
 x=summary("forced_"*side);x.turn_side==side && x.head_turn_5deg_reached || error("forced $side physical turn criterion failed")
end
main=summary("main");report["path_controls_passed"]=true;report["head_turn_5deg_reached"]=main.event_count==1 && main.head_turn_5deg_reached && report["position_sampling_effective"];report["progress_direction_status"]=main.progress_direction.status;report["remaining_validation"]=["biological validation and published-data fitting not performed","progress direction and odor avoidance not evaluated for this main run (displacement threshold not met)"]
# q=0/controller-OFF returns to the 06 reference, allowing the specified 0.5-native translation.
_,_,Y=table(joinpath(ROOT,"no_odor_off","body_state.csv"));initial=copy(Y[1,:]);bodydrift=maximum(abs.(Y.-reshape(initial,1,:)))
_,_,V=table(joinpath(ROOT,"no_odor_off","voltage_mV.csv"));neuraldrift=maximum(abs.(V.-reshape(V[1,:],1,:)));bodydrift<=1e-10 && neuraldrift<=1e-10 || error("zero-odor fixed-point regression failed")
_,_,S=table(joinpath(ROOT,"no_odor_off","synaptic_activity.csv"));gatedrift=maximum(abs.(S.-reshape(S[1,:],1,:)))
_,_,force=table(joinpath(ROOT,"no_odor_off","muscle_force_native.csv"));gatedrift<=1e-10 && maximum(abs,force)==0 || error("zero-odor gate or muscle fixed-point failure")
report["no_odor_off_body_drift"]=bodydrift;report["no_odor_off_neural_drift_mV"]=neuraldrift;report["no_odor_off_gate_drift"]=gatedrift
open(joinpath(ROOT,"verification.json"),"w") do io;JSON3.pretty(io,report);println(io);end
for case in ("main","sensory_only","no_odor","sensory_block","nmj_block","fixed_detection","forced_D","forced_V","main_half","forced_D_half","forced_V_half","main_repeat","no_odor_off","uniform")
 path=joinpath(ROOT,case,"turn_summary.json");s=Dict{String,Any}(string(k)=>v for (k,v) in pairs(JSON3.read(read(path,String))))
 s["odor_closed_loop_effectiveness"]=case in ("main","main_half","main_repeat") ? (dq>1e-6 ? "confirmed_against_fixed_detection" : "not_confirmed") : "not_applicable"
 s["path_controls_passed"]=report["path_controls_passed"]
 open(path,"w") do io;JSON3.pretty(io,s);println(io);end
 path=joinpath(ROOT,case,"audit.json");a=Dict{String,Any}(string(k)=>v for (k,v) in pairs(JSON3.read(read(path,String))))
 a["remaining_validation"]=["biological validation and published-data fitting not performed","progress direction is not evaluable unless both displacement windows reach 0.02 body length"];a["cross_condition_verification"]=abspath(joinpath(ROOT,"verification.json"))
 open(path,"w") do io;JSON3.pretty(io,a);println(io);end
end
println(JSON3.write(report))
