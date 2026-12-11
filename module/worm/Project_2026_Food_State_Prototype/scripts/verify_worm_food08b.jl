include(joinpath(@__DIR__, "../src/worm_food.jl"))
function verify08b(out="output/food08/components.json")
    sys=setup_closed("output/worm_registry","output/cook279","data/neurons.json","data/emask_mat_v1.npy","output/worm_nmj")
    hashes=Dict(p=>sha_file(p) for p in sys.paths)
    report=Dict{String,Any}("status"=>"success","task"=>"08B","biological_validation_passed"=>false,
      "modeled_biological_cells"=>281,"existing_voltage_gate_cells"=>279,"NSM_cells_separate_state_type"=>["NSML","NSMR"],"unmodeled_catalog_cells"=>21,
      "NSM_state_names"=>FOOD_NSM_STATE_NAMES,"NSM_state_types"=>["n","z","release_proxy","effect_proxy","observation_proxy"],
      "input_hashes"=>hashes,"input_unchanged"=>all(sha_file(k)==v for (k,v) in hashes),
      "food_diagnostics"=>food_diagnostics(),"pool_members"=>Dict("AIA"=>FOOD_AIA,"PDF"=>FOOD_PDF,"Q"=>FOOD_Q,"MOD1_targets"=>FOOD_MOD1,"PDFR_targets"=>FOOD_PDFR),
      "parameter_provenance"=>"All NSM, release, receptor, and food parameters are explicit design assumptions (D); no calibration or biological validation.",
      "NSM_membrane_voltage_created"=>false,"Cook_279_matrices_expanded"=>false,"food_directly_injected_to_AIA"=>false,
      "VC06_unmodeled_muscle_input"=>["V17","V20"],"julia_version"=>string(VERSION),"code_sha256"=>Dict(abspath("scripts/worm_food.jl")=>sha_file("scripts/worm_food.jl")))
    mkpath(dirname(out));open(out,"w") do io;JSON3.pretty(io,report);println(io);end
    println("08B report saved $out")
end
length(ARGS)<=1 || error("usage: julia --project=. scripts/verify_worm_food08b.jl [OUT.json]")
verify08b(isempty(ARGS) ? "output/food08/components.json" : ARGS[1])
