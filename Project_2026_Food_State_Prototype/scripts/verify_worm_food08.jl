using JSON3, CSV, SHA
root="output/food08";a=JSON3.read(read(joinpath(root,"08a_summary.json"),String));b=JSON3.read(read(joinpath(root,"components.json"),String))
a.status=="success" && b.status=="success" || error("08A/08B report status failed")
length(a.results)==16 && a.all_straight_conditions_complete && a.initial_perturbation_conditions_complete || error("incomplete 08A matrix")
isnothing(a.selected_condition) && a.straight_candidate_count==0 && a.initial_perturbation_candidate_count==0 || error("unexpected 08A candidate/gate")
b.input_unchanged || error("08B input changed")
for x in a.results
    dir=joinpath(root,String(x.condition));audit=JSON3.read(read(joinpath(dir,"audit.json"),String));m=JSON3.read(read(joinpath(dir,"08a_manifest.json"),String))
    audit.status=="success" && audit.states_finite && audit.csv_roundtrip || error("08A audit failed: $(x.condition)")
    m.input_hashes_match_current || error("input hash mismatch: $(x.condition)")
end
report=Dict("status"=>"success","task"=>"08","08A_attempted_and_validated"=>true,"baseline_forward_locomotion_valid"=>false,"straight_conditions"=>8,"initial_perturbation_conditions"=>8,"08B_component_validation_passed"=>true,"08C_status"=>"not_run_gate_closed_baseline_locomotion_unavailable","08D_status"=>"not_evaluated_no_validated_baseline_speed","biological_validation_passed"=>false,"public_data_fit_performed"=>false,"movement_candidate"=>nothing,"reason_to_stop"=>"All 16 specified 08A drive/body-feedback conditions fail the frozen movement criteria; no candidate exists to extend to 60 s or compare at dt/2. The design calls for movement-foundation review before 08C.","08A_summary"=>abspath(joinpath(root,"08a_summary.json")),"08B_components"=>abspath(joinpath(root,"components.json")))
open(joinpath(root,"verification.json"),"w") do io;JSON3.pretty(io,report);println(io);end
println(JSON3.write(report))
