include("run_worm_closed_loop.jl")
using JSON3, CSV, SHA, LinearAlgebra
function threshold_sensitivity(sys,targets)
 n=length(sys.v); se= sys.ar ./ (sys.ar .+ 2 .*sys.ad); L=zeros(n,n); b=sys.g .*sys.EL
 for i in 1:n
   L[i,i]=sys.g[i]+sum(sys.H[i,:])+sum(sys.W[:,i].*se)
   b[i]+=sum(sys.W[:,i].*se.*sys.E[:,i])
   for j in 1:n;L[i,j]-=sys.H[i,j];end
 end
 base=L\b; unit=zeros(n);unit[targets].=1.; base, L\unit
end
function run_threshold_candidate(outroot)
 ispath(outroot)&&error("output exists: $outroot")
 sys=setup_closed("output/worm_registry","output/cook279","data/neurons.json","data/emask_mat_v1.npy","output/worm_nmj")
 hashes=Dict(p=>sha_file(p) for p in sys.paths);dt=parse(Float64,get(ENV,"DT_S","5e-5"));duration=parse(Float64,get(ENV,"DURATION_S","15"));recorddt=.001;nsteps=steps(duration,dt,"duration");stride=steps(recorddt,dt,"record interval");n=length(sys.names);targets=[only(findall(==(id),sys.names)) for id in ("PLML","PLMR")]
 base_theta,theta_per_pA=threshold_sensitivity(sys,targets); maximum(abs.(base_theta.-sys.v))<1e-8||error("constructed and dynamic baselines disagree")
 stage=mktempdir(dirname(abspath(outroot));prefix=".08-2-threshold-")
 try
  conditions=get(ENV,"PLM_ONLY","0")=="1" ? (("PLM_2000pA",2000.),) : (("no_input",0.),("PLM_2000pA",2000.))
  for (label,amp) in conditions
   dir=joinpath(stage,label);mkpath(dir);N=div(nsteps,stride)+1; t=collect(0:recorddt:duration)
   V=zeros(N,n);S=similar(V);TH=similar(V);Iout=similar(V);Lout=similar(V);Qout=similar(V);Gout=similar(V)
   v=copy(sys.v);s=copy(sys.s);I=zeros(n);leak=zeros(n);chem=zeros(n);gap=zeros(n);kv=[zeros(n) for _=1:4];ks=[zeros(n) for _=1:4];tv=zeros(n);ts=zeros(n);dv=zeros(n);ds=zeros(n)
   function rhs!(dv,ds,v,s,I,theta)
    rhs_coupled!(dv,ds,v,s,I,sys.C,sys.g,sys.EL,theta,sys.ar,sys.ad,sys.beta,sys.ce,sys.ge,leak,chem,gap)
   end
   for step in 0:nsteps
    fill!(I,0.);if amp!=0&&step<nsteps;I[targets].=amp;end
    theta=amp==0 ? base_theta : base_theta .+ amp.*theta_per_pA
    if step%stride==0
     row=div(step,stride)+1;currents!(leak,chem,gap,v,s,sys.g,sys.EL,sys.ce,sys.ge)
     V[row,:]=v;S[row,:]=s;TH[row,:]=theta;Iout[row,:]=I;Lout[row,:]=leak;Qout[row,:]=chem;Gout[row,:]=gap
    end
    step==nsteps&&break
    rhs!(kv[1],ks[1],v,s,I,theta);@. tv=v+dt/2*kv[1];@. ts=s+dt/2*ks[1]
    rhs!(kv[2],ks[2],tv,ts,I,theta);@. tv=v+dt/2*kv[2];@. ts=s+dt/2*ks[2]
    rhs!(kv[3],ks[3],tv,ts,I,theta);@. tv=v+dt*kv[3];@. ts=s+dt*ks[3]
    rhs!(kv[4],ks[4],tv,ts,I,theta)
    @. v+=dt/6*(kv[1]+2*kv[2]+2*kv[3]+kv[4]);@. s+=dt/6*(ks[1]+2*ks[2]+2*ks[3]+ks[4])
    all(isfinite,v)&&all(isfinite,s)&&all(x->-1e-10<=x<=1+1e-10,s)||error("invalid state at step $step")
   end
   for (file,a) in (("voltage_mV.csv",V),("synaptic_activity.csv",S),("threshold_mV.csv",TH),("external_current_pA.csv",Iout),("leak_current_pA.csv",Lout),("chemical_current_pA.csv",Qout),("gap_current_pA.csv",Gout))
    write_series(joinpath(dir,file),sys.names,t,a);verify_series(joinpath(dir,file),sys.names,t,a)
   end
   manifest=Dict("status"=>"completed","profile_id"=>"08-2B_threshold_input_conditioned_diagnostic","parent"=>"current PLM matched baseline","changed_mechanism_group"=>"threshold policy only","threshold_policy"=>"at each RHS time, solve same current Cook conductance model's algebraic rest equilibrium L\\(b+I_ext); applied to V-gate sigmoid","kept_fixed"=>["Cook279 matrices and transformations","all conductance gains","C,g,EL,ar,ad,beta","PLM stimulus","initial V_star and s_star","RK4 dt","input and all other equations"],"condition"=>label,"current_pA"=>amp,"stimulated_cells"=>["PLML","PLMR"],"duration_s"=>duration,"dt_s"=>dt,"record_dt_s"=>recorddt,"initialization"=>"same current no-input constructed fixed point for every arm","input_sha256"=>hashes,"julia_version"=>string(VERSION),"solver_note"=>"diagnostic candidate only; no production model changed")
   open(joinpath(dir,"run_manifest.json"),"w") do io;JSON3.pretty(io,manifest);println(io);end
  end
  Dict(p=>sha_file(p) for p in sys.paths)==hashes||error("input changed")
  mv(stage,outroot);println("threshold-only diagnostic saved to $outroot")
 finally;isdir(stage)&&rm(stage;recursive=true);end
end
length(ARGS)==1||error("usage: julia --project=. scripts/run_locomotion08_2_threshold_candidate.jl OUTDIR (optional DT_S,DURATION_S,PLM_ONLY env)")
run_threshold_candidate(ARGS[1])
