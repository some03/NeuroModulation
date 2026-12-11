include("run_worm_closed_loop.jl")
using JSON3, CSV, SHA, LinearAlgebra
function rhs_presynaptic_chemical!(dv,ds,leak,chem,gap,v,s,I,sys)
 @. leak=sys.g*(v-sys.EL);fill!(chem,0.);fill!(gap,0.)
 for e in sys.ce;chem[e.post]+=e.g*s[e.pre]*(v[e.pre]-e.E);end
 for e in sys.ge
  z=e.g*(v[e.a]-v[e.b]);gap[e.a]+=z;gap[e.b]-=z
 end
 for i in eachindex(v)
  dv[i]=(I[i]-leak[i]-chem[i]-gap[i])/sys.C[i]
  r=1/(1+exp(-sys.beta[i]*(v[i]-sys.v[i])))
  ds[i]=sys.ar[i]*r*(1-s[i])-sys.ad[i]*s[i]
 end
end
function run_chem_operand(outroot)
 ispath(outroot)&&error("output exists: $outroot")
 sys=setup_closed("output/worm_registry","output/cook279","data/neurons.json","data/emask_mat_v1.npy","output/worm_nmj");hashes=Dict(p=>sha_file(p) for p in sys.paths)
 dt=5e-5;recorddt=.001;duration=15.;nsteps=steps(duration,dt,"duration");stride=steps(recorddt,dt,"record interval");n=length(sys.names);targets=[only(findall(==(id),sys.names)) for id in ("PLML","PLMR")]
 stage=mktempdir(dirname(abspath(outroot));prefix=".08-2-chemical-operand-")
 try
  for (label,amp) in (("no_input",0.),("PLM_2000pA",2000.))
   dir=joinpath(stage,label);mkpath(dir);N=div(nsteps,stride)+1;t=collect(0:recorddt:duration);V=zeros(N,n);S=similar(V);Iout=similar(V);Lout=similar(V);Qout=similar(V);Gout=similar(V)
   v=copy(sys.v);s=copy(sys.s);I=zeros(n);leak=zeros(n);chem=zeros(n);gap=zeros(n);kv=[zeros(n) for _=1:4];ks=[zeros(n) for _=1:4];tv=zeros(n);ts=zeros(n);dv=zeros(n);ds=zeros(n)
   for step in 0:nsteps
    fill!(I,0.);if amp!=0&&step<nsteps;I[targets].=amp;end
    if step%stride==0
     row=div(step,stride)+1;rhs_presynaptic_chemical!(dv,ds,leak,chem,gap,v,s,I,sys);V[row,:]=v;S[row,:]=s;Iout[row,:]=I;Lout[row,:]=leak;Qout[row,:]=chem;Gout[row,:]=gap
    end
    step==nsteps&&break
    rhs_presynaptic_chemical!(kv[1],ks[1],leak,chem,gap,v,s,I,sys);@. tv=v+dt/2*kv[1];@. ts=s+dt/2*ks[1]
    rhs_presynaptic_chemical!(kv[2],ks[2],leak,chem,gap,tv,ts,I,sys);@. tv=v+dt/2*kv[2];@. ts=s+dt/2*ks[2]
    rhs_presynaptic_chemical!(kv[3],ks[3],leak,chem,gap,tv,ts,I,sys);@. tv=v+dt*kv[3];@. ts=s+dt*ks[3]
    rhs_presynaptic_chemical!(kv[4],ks[4],leak,chem,gap,tv,ts,I,sys)
    @. v+=dt/6*(kv[1]+2*kv[2]+2*kv[3]+kv[4]);@. s+=dt/6*(ks[1]+2*ks[2]+2*ks[3]+ks[4]);all(isfinite,v)&&all(isfinite,s)&&all(x->-1e-10<=x<=1+1e-10,s)||error("invalid state at step $step")
   end
   for (file,a) in (("voltage_mV.csv",V),("synaptic_activity.csv",S),("external_current_pA.csv",Iout),("leak_current_pA.csv",Lout),("chemical_current_pA.csv",Qout),("gap_current_pA.csv",Gout));write_series(joinpath(dir,file),sys.names,t,a);verify_series(joinpath(dir,file),sys.names,t,a);end
   manifest=Dict("status"=>"completed","profile_id"=>"08-2B_chemical_current_voltage_operand_only","parent"=>"current 08A matched baseline","condition"=>label,"changed_group"=>"chemical synaptic current voltage operand","parent_formula"=>"g*s_pre*(V_post-E_syn)","candidate_formula"=>"g*s_pre*(V_pre-E_syn), matching the official modWorm source operand","held_fixed"=>["Cook chemical and gap matrices","current chemical/gap normalization and gains","EMask reversal potential","fixed baseline V_star threshold","numeric baseline V0/s0","C/g/EL, gate rates and slope","PLM input, integration method, dt and save interval"],"input_current_pA"=>amp,"stimulated_cells"=>["PLML","PLMR"],"duration_s"=>duration,"dt_s"=>dt,"record_dt_s"=>recorddt,"cell_order"=>sys.names,"input_sha256"=>hashes,"code_sha256"=>Dict(abspath(@__FILE__)=>sha_file(abspath(@__FILE__)),abspath("scripts/worm_coupling.jl")=>sha_file("scripts/worm_coupling.jl")),"julia_version"=>string(VERSION),"solver_note"=>"diagnostic only; no production source changed")
   open(joinpath(dir,"run_manifest.json"),"w") do io;JSON3.pretty(io,manifest);println(io);end
  end
  Dict(p=>sha_file(p) for p in sys.paths)==hashes||error("input changed");mv(stage,outroot);println("chemical operand candidate saved to $outroot")
 finally;isdir(stage)&&rm(stage;recursive=true);end
end
length(ARGS)==1||error("usage: julia --project=. scripts/run_locomotion08_2_chemical_operand_candidate.jl OUTDIR")
run_chem_operand(ARGS[1])
