include("run_locomotion08_1.jl")

const FIXED_SOURCE = "output/food08/baseline_drive_5_feedback_0"
const FIXED_ROOT = "output/locomotion08_1/constant_force_body_diagnostic"

function row_at_5(path)
    file = CSV.File(path; normalizenames=false)
    names = String.(propertynames(file))[2:end]
    matches = [r for r in file if isapprox(Float64(r[1]), 5.; atol=1e-12)]
    length(matches) == 1 || error("expected exactly one t=5 row in $path, found $(length(matches))")
    names, Float64[matches[1][j] for j in 2:length(names)+1]
end

function constant_force_diagnostic()
    state_path = joinpath(FIXED_SOURCE, "body_state.csv")
    force_path = joinpath(FIXED_SOURCE, "muscle_force_native.csv")
    state_names, initial = row_at_5(state_path)
    force_names, fixed_force = row_at_5(force_path)
    length(initial) == 52 || error("body state must have 52 values")
    force_names == WAVE_CHANNELS || error("force channel mapping changed")
    length(fixed_force) == 48 || error("force must have 48 channels")
    all(isfinite, initial) && all(isfinite, fixed_force) || error("nonfinite initial state or fixed force")
    mkpath(FIXED_ROOT)
    write_series(joinpath(FIXED_ROOT, "initial_full_state_at_5s.csv"), state_names, [5.], reshape(initial, 1, :))
    write_series(joinpath(FIXED_ROOT, "fixed_force_at_5s.csv"), force_names, [5.], reshape(fixed_force, 1, :))
    hashes = Dict(state_path=>sha_file(state_path), force_path=>sha_file(force_path))
    p = body_parameters()
    for dt in (.00005, .000025)
        dir = joinpath(FIXED_ROOT, dt == .00005 ? "dt_0.00005" : "dt_0.000025")
        ispath(dir) && error("output exists: $dir")
        started = utcnow()
        activity = fixed_force ./ 6000.
        result = integrate_body_input(t->activity, p; duration=5., dt, initial)
        save_body((times=result.times, states=result.states, activ=result.acts), p, dir;
            mode="08-1_fixed_force_body_only", input_hashes=hashes,
            details=Dict("initial_source_time_s"=>5., "initial_full_continuous_state_including_velocity"=>true,
                "fixed_force_from_source_at_5s"=>true, "body_rhs_relative_time_origin_s"=>5.,
                "neural_simulated"=>false, "feedback_simulated"=>false,
                "dt_s"=>dt, "duration_s"=>5., "record_dt_s"=>.02, "curvature_dt_s"=>.001))
        k_names = ["K_"*lpad(i,2,'0') for i in 1:23]
        write_series(joinpath(dir, "curvature_diagnostic_1ms.csv"), k_names, result.dtime, result.kdiag)
        savejson(joinpath(dir, "fixed_force_manifest.json"), Dict(
            "execution_status"=>"completed", "verification_status"=>"pending_analysis",
            "initial_source_time_s"=>5., "initial_state_includes_all_velocities"=>true,
            "force_rule"=>"body_rhs receives frozen force/6000 as activation, then multiplies by 6000 once",
            "force_max_abs_native"=>maximum(abs, fixed_force), "dt_s"=>dt, "duration_s"=>5.,
            "start_utc"=>started, "completed_utc"=>utcnow(), "source_sha256"=>hashes))
        println("fixed-force body diagnostic complete: $dir")
    end
end
if abspath(PROGRAM_FILE) == @__FILE__; constant_force_diagnostic(); end
