include("run_worm_closed_loop.jl")
using JSON3, CSV, SHA, LinearAlgebra, NPZ
function run_reference_connection_candidate(outroot)
 ispath(outroot)&&error("output exists: $outroot")
 sys0=setup_closed("output/worm_registry","output/cook279","data/neurons.json","data/emask_mat_v1.npy","output/worm_nmj")
 refnpz="output/locomotion08_1/reference/tutorial_1_2/connectomes_and_muscle_map.npz"
 refneur=JSON3.read(read("output/locomotion08_1/reference/modWorm/modWorm/neurons.json",String)).neurons
 refnames=String[string(x.name) for x in refneur];length(refnames)==279&&length(unique(refnames))==279||error("bad reference cell order")
 perm=[only(findall(==(name),refnames)) for name in sys0.names]
 mats=NPZ.npzread(refnpz);Ar=Float64.(mats["conn_syn"][perm,perm]);Br=Float64.(mats["conn_gap"][perm,perm]);mask=Float64.(sys0.E.==-48.)
 W,H,E=convert_coupling(Ar,Br,mask,1.,.5);v=sys0.v;s=sys0.s;ce,ge=edges_for(W,H,E)
 sys=merge(sys0,(W=W,H=H,E=E,v=v,s=s,ce=ce,ge=ge));hashes=Dict(p=>sha_file(p) for p in sys.paths);hashes[abspath(refnpz)]=sha_file(refnpz);hashes[abspath("output/locomotion08_1/reference/modWorm/modWorm/neurons.json")]=sha_file("output/locomotion08_1/reference/modWorm/modWorm/neurons.json")
 dt=5e-5;recorddt=.001;duration=15.;nsteps=steps(duration,dt,"duration");stride=steps(recorddt,dt,"record interval");n=length(sys.names);targets=[only(findall(==(id),sys.names)) for id in ("PLML","PLMR")]
 stage=mktempdir(dirname(abspath(outroot));prefix=".08-2-connection-")
 try
  for (label,amp) in (("no_input",0.),("PLM_2000pA",2000.))
   dir=joinpath(stage,label);mkpath(dir);N=div(nsteps,stride)+1;t=collect(0:recorddt:duration);V=zeros(N,n);S=similar(V);Iout=similar(V);Lout=similar(V);Qout=similar(V);Gout=similar(V)
   v=copy(sys.v);s=copy(sys.s);I=zeros(n);leak=zeros(n);chem=zeros(n);gap=zeros(n);kv=[zeros(n) for _=1:4];ks=[zeros(n) for _=1:4];tv=zeros(n);ts=zeros(n);dv=zeros(n);ds=zeros(n)
   for step in 0:nsteps
    fill!(I,0.);if amp!=0&&step<nsteps;I[targets].=amp;end
    if step%stride==0
      row=div(step,stride)+1;currents!(leak,chem,gap,v,s,sys.g,sys.EL,sys.ce,sys.ge);V[row,:]=v;S[row,:]=s;Iout[row,:]=I;Lout[row,:]=leak;Qout[row,:]=chem;Gout[row,:]=gap
    end
    step==nsteps&&break
    rhs_coupled!(kv[1],ks[1],v,s,I,sys.C,sys.g,sys.EL,sys.v,sys.ar,sys.ad,sys.beta,sys.ce,sys.ge,leak,chem,gap);@. tv=v+dt/2*kv[1];@. ts=s+dt/2*ks[1]
    rhs_coupled!(kv[2],ks[2],tv,ts,I,sys.C,sys.g,sys.EL,sys.v,sys.ar,sys.ad,sys.beta,sys.ce,sys.ge,leak,chem,gap);@. tv=v+dt/2*kv[2];@. ts=s+dt/2*ks[2]
    rhs_coupled!(kv[3],ks[3],tv,ts,I,sys.C,sys.g,sys.EL,sys.v,sys.ar,sys.ad,sys.beta,sys.ce,sys.ge,leak,chem,gap);@. tv=v+dt*kv[3];@. ts=s+dt*ks[3]
    rhs_coupled!(kv[4],ks[4],tv,ts,I,sys.C,sys.g,sys.EL,sys.v,sys.ar,sys.ad,sys.beta,sys.ce,sys.ge,leak,chem,gap)
    @. v+=dt/6*(kv[1]+2*kv[2]+2*kv[3]+kv[4]);@. s+=dt/6*(ks[1]+2*ks[2]+2*ks[3]+ks[4]);all(isfinite,v)&&all(isfinite,s)&&all(x->-1e-10<=x<=1+1e-10,s)||error("invalid state at $step")
   end
   for (file,a) in (("voltage_mV.csv",V),("synaptic_activity.csv",S),("external_current_pA.csv",Iout),("leak_current_pA.csv",Lout),("chemical_current_pA.csv",Qout),("gap_current_pA.csv",Gout));write_series(joinpath(dir,file),sys.names,t,a);verify_series(joinpath(dir,file),sys.names,t,a);end
   manifest=Dict("status"=>"completed","profile_id"=>"08-2B_connection_data_only","parent"=>"current 08A PLM matched baseline","condition"=>label,"changed_group"=>"chemical and gap raw connection tables (reference Varshney + Haspel adjustment)","input_current_pA"=>amp,"stimulated_cells"=>["PLML","PLMR"],"threshold_policy"=>"fixed constructed no-input V_star, unchanged","conductance_transformations_held"=>"current 1 nS chemical incoming normalization; current .5 nS gap max-degree normalization; current reversal mask and polarity; gap symmetric mean and zero diagonal","initialization"=>"same numeric V0=Vstar and s0=s_star as current 08A baseline, held fixed to isolate connection data; profile-specific no-input response separately saved","duration_s"=>duration,"dt_s"=>dt,"record_dt_s"=>recorddt,"cell_name_reordering_applied"=>true,"reference_to_current_permutation_1based"=>perm,"raw_connection_counts"=>Dict("chemical_nonzero"=>count(!iszero,Ar),"gap_nonzero"=>count(!iszero,Br),"gap_max_asymmetry"=>maximum(abs.(Br.-Br'))),"unit_policy"=>"raw counts unchanged before current conversion; input remains physical pA","input_sha256"=>hashes,"julia_version"=>string(VERSION),"solver_note"=>"current 08A RK4 equations, no body, food, odor, or feedback")
   open(joinpath(dir,"run_manifest.json"),"w") do io;JSON3.pretty(io,manifest);println(io);end
  end
  Dict(p=>sha_file(p) for p in sys.paths)==Dict(p=>hashes[p] for p in sys.paths)||error("current source data changed")
  mv(stage,outroot);println("connection-data-only diagnostic saved to $outroot")
 finally;isdir(stage)&&rm(stage;recursive=true);end
end
length(ARGS)==1||error("usage: julia --project=. scripts/run_locomotion08_2_connection_candidate.jl OUTDIR")
run_reference_connection_candidate(ARGS[1])
