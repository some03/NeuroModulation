include("run_worm_closed_loop.jl")
using JSON3, CSV, SHA, LinearAlgebra
function save_matched_current(outroot)
    ispath(outroot) && error("output root exists: $outroot")
    sys=setup_closed("output/worm_registry","output/cook279","data/neurons.json","data/emask_mat_v1.npy","output/worm_nmj")
    hashes=Dict(p=>sha_file(p) for p in sys.paths)
    srcs=["scripts/run_locomotion08_2_current.jl","scripts/run_worm_closed_loop.jl","scripts/run_worm_coupling.jl","scripts/worm_coupling.jl","scripts/run_worm_body.jl","scripts/worm_body.jl","scripts/run_worm_food08a.jl","scripts/worm_muscle.jl"]
    codehash=Dict(abspath(p)=>sha_file(p) for p in srcs if isfile(p))
    dt=5e-5; recorddt=.001; dur=15.; nsteps=steps(dur,dt,"duration"); stride=steps(recorddt,dt,"record interval")
    nsteps%stride==0 || error("invalid sample clock")
    stage=mktempdir(dirname(abspath(outroot));prefix=".08-2-current-")
    names=sys.names; targets=[only(findall(==(id),names)) for id in ("PLML","PLMR")]
    try
      for (label,amp) in (("no_input",0.),("PLM_2000pA",2000.))
        dir=joinpath(stage,label);mkpath(dir); n=length(names)
        V=zeros(div(nsteps,stride)+1,n); S=similar(V); Iout=similar(V); L=similar(V); Q=similar(V); G=similar(V); times=collect(0:recorddt:dur)
        v=copy(sys.v);s=copy(sys.s); I=zeros(n); leak=zeros(n);chem=zeros(n);gap=zeros(n);dv=zeros(n);ds=zeros(n)
        kv=[zeros(n) for _ in 1:4];ks=[zeros(n) for _ in 1:4];tv=zeros(n);ts=zeros(n)
        function rhs!(dv,ds,v,s,I)
          rhs_coupled!(dv,ds,v,s,I,sys.C,sys.g,sys.EL,sys.v,sys.ar,sys.ad,sys.beta,sys.ce,sys.ge,leak,chem,gap)
        end
        for step in 0:nsteps
          fill!(I,0.); if amp!=0 && step<nsteps; I[targets].=amp; end
          if step%stride==0
            row=div(step,stride)+1; currents!(leak,chem,gap,v,s,sys.g,sys.EL,sys.ce,sys.ge)
            V[row,:]=v;S[row,:]=s;Iout[row,:]=I;L[row,:]=leak;Q[row,:]=chem;G[row,:]=gap
          end
          step==nsteps && break
          rhs!(kv[1],ks[1],v,s,I);@. tv=v+dt/2*kv[1];@. ts=s+dt/2*ks[1]
          rhs!(kv[2],ks[2],tv,ts,I);@. tv=v+dt/2*kv[2];@. ts=s+dt/2*ks[2]
          rhs!(kv[3],ks[3],tv,ts,I);@. tv=v+dt*kv[3];@. ts=s+dt*ks[3]
          rhs!(kv[4],ks[4],tv,ts,I)
          @. v+=dt/6*(kv[1]+2*kv[2]+2*kv[3]+kv[4]);@. s+=dt/6*(ks[1]+2*ks[2]+2*ks[3]+ks[4])
          all(isfinite,v)&&all(isfinite,s)||error("nonfinite state step=$step condition=$label")
          all(x->-1e-10<=x<=1+1e-10,s)||error("gate range violation step=$step")
        end
        for (file,a) in (("voltage_mV.csv",V),("synaptic_activity.csv",S),("external_current_pA.csv",Iout),("leak_current_pA.csv",L),("chemical_current_pA.csv",Q),("gap_current_pA.csv",G))
          write_series(joinpath(dir,file),names,times,a);verify_series(joinpath(dir,file),names,times,a)
        end
        CSV.write(joinpath(dir,"threshold_mV.csv"),[(cell_id=names[i],V_theta_fixed_mV=sys.v[i],V_star_mV=sys.v[i]) for i in 1:n])
        manifest=Dict("status"=>"completed","model_id"=>"current_08A_neural_only","parent_profile"=>"output/locomotion08_1/reproduction/drive5_feedback_off","condition"=>label,"cell_order"=>names,"stimulated_cells"=>["PLML","PLMR"],"amplitude_pA"=>amp,"input_interval_s"=>[0.,15.],"input_semantics"=>"constant over [0,15); endpoint current saved as zero","duration_s"=>dur,"dt_s"=>dt,"record_dt_s"=>recorddt,"saved_rows"=>length(times),"integration"=>"current 08A RK4 coupled V/s equations; simultaneous state update; neural-only, no body evaluation","initialization"=>"current 08A constructed reference fixed point from Cook matrices and configured 1nS chemical / 0.5nS gap gains; Vtheta=Vstar=unforced equilibrium voltage; s=s_star","threshold_policy"=>"fixed unforced V_star; not recomputed for PLM input","chemical_input"=>"Cook selected279 raw chemical matrix; incoming normalized conductance; signed reversal from modWorm emask","gap_input"=>"Cook selected279 raw gap matrix symmetrized by mean then normalized; see audit (raw asymmetry retained and reported)","feedback_body_food_odor"=>false,"units"=>Dict("time"=>"s","voltage"=>"mV","current"=>"pA","capacitance"=>"nF","conductance"=>"nS","gate"=>"dimensionless"),"input_sha256"=>hashes,"code_sha256"=>codehash,"git_commit"=>try readchomp(`git rev-parse HEAD`) catch;"unavailable" end,"julia_version"=>string(VERSION),"solver_note"=>"DP5 not used; current 08A explicit RK4 retained")
        open(joinpath(dir,"run_manifest.json"),"w") do io;JSON3.pretty(io,manifest);println(io);end
        maximum(abs.(Iout[:,setdiff(1:n,targets)]))==0 || error("input leakage")
        (amp==0 ? maximum(abs,Iout)==0 : all(Iout[1:end-1,targets].==amp)) || error("stimulus unit / index validation failed")
        JSON3.read(read(joinpath(dir,"run_manifest.json"),String))
      end
      Dict(p=>sha_file(p) for p in sys.paths)==hashes || error("input files changed")
      mv(stage,outroot);println("08-2 current neural runs saved to $outroot")
    finally
      isdir(stage)&&rm(stage;recursive=true)
    end
end
length(ARGS)==1 || error("usage: julia --project=. scripts/run_locomotion08_2_current.jl OUTDIR")
save_matched_current(ARGS[1])
