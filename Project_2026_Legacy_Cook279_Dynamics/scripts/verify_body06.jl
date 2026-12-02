using CSV, JSON3
function mat(path)
    f=CSV.File(path;normalizenames=false);r=collect(f); names=String.(propertynames(f)); t=[Float64(x[1]) for x in r]; a=[Float64(x[j]) for x in r,j in 2:length(names)]
    names,t,a
end
function difference(a,b,file)
    na,ta,va=mat(joinpath("output/body06",a,file));nb,tb,vb=mat(joinpath("output/body06",b,file))
    na==nb && ta==tb || error("time/columns mismatch $a $b $file")
    maximum(abs.(va.-vb))
end
function maxbody(a,b)
    _,ta,A=mat(joinpath("output/body06",a,"body_state.csv"));_,tb,B=mat(joinpath("output/body06",b,"body_state.csv"));ta==tb || error("time mismatch")
    (position=maximum(abs.(A[:,1:2].-B[:,1:2])),angle=maximum(abs.(A[:,3:26].-B[:,3:26])),velocity=maximum(abs.(A[:,27:52].-B[:,27:52])))
end
report=Dict{String,Any}("status"=>"success","initial_bend_adopted_dt_s"=>0.00005,"other_conditions_dt_s"=>0.0001,"comparisons"=>Dict{String,Any}(),"feedback_off_vs_task04"=>Dict{String,Any}(),"feedback_comparisons"=>Dict{String,Any}())
for (a,b) in [("dorsal","dorsal_half"),("replay_both_pulse","replay_both_pulse_half"),("closed_initial_bend_off_half","closed_initial_bend_off_quarter"),("closed_initial_bend_on_half","closed_initial_bend_on_quarter")]
    d=maxbody(a,b);d.position<=1e-5 && d.angle<=1e-6 || error("body convergence failed $a: $d")
    report["comparisons"][a]=Dict("reference"=>b,"position"=>d.position,"angle"=>d.angle,"velocity"=>d.velocity)
    println("$a half-step: $d")
    if startswith(a,"closed")
        ev=difference(a,b,"voltage_mV.csv");es=difference(a,b,"synaptic_activity.csv");ef=difference(a,b,"feedback_state.csv")
        ev<=1e-4 && es<=1e-6 && ef<=1e-5 || error("closed convergence failed $a: $ev $es $ef")
        merge!(report["comparisons"][a],Dict("voltage_mV"=>ev,"gate"=>es,"feedback_state"=>ef))
        println("  voltage=$ev gate=$es feedback=$ef")
    end
end
for condition in ("rest","pulse")
    a="closed_$(condition)_off";b="../worm_coupling_verified/both/$condition"
    ev=difference(a,b,"voltage_mV.csv");es=difference(a,b,"synaptic_activity.csv")
    ev<=1e-6 && es<=1e-8 || error("feedback-off regression failed $condition: $ev $es")
    report["feedback_off_vs_task04"][condition]=Dict("voltage_mV"=>ev,"gate"=>es)
    println("feedback OFF vs task04 $condition: voltage=$ev gate=$es")
end
for condition in ("rest","pulse","initial_bend")
    suffix=condition=="initial_bend" ? "_half" : ""
    off="closed_$(condition)_off$(suffix)";on="closed_$(condition)_on$(suffix)"
    ev=difference(off,on,"voltage_mV.csv");ef=difference(off,on,"muscle_force_native.csv");b=maxbody(off,on)
    audit=JSON3.read(read(joinpath("output/body06",on,"audit.json"),String))
    condition=="initial_bend" && (audit.max_feedback_pA>1e-8 && ev>1e-6 || error("initial bend feedback too small"))
    condition=="rest" && (audit.max_feedback_pA==0 && ev<1e-10 || error("rest fixed point failure"))
    report["feedback_comparisons"][condition]=Dict("max_feedback_pA"=>audit.max_feedback_pA,"voltage_max_mV"=>ev,"force_max_native"=>ef,"body_position_native"=>b.position,"body_angle_rad"=>b.angle,"body_velocity"=>b.velocity)
    println("ON/OFF $condition: max feedback=$(audit.max_feedback_pA) pA, voltage=$ev mV, force=$ef, body=$b")
end

open("output/body06/verification.json","w") do io; JSON3.pretty(io,report);println(io);end
