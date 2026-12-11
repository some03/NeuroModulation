include("run_worm_coupling.jl")
using XLSX, Printf
const NMJ_COOK_HASH="86d3f24c77752b1f7df4b26cdf9583461fe7e8fc76f86d2d81b3879cdaa0e389"
const NMJ_MASK_HASH="89244cc7368811e84c984b036c1594151e8a468ede985bdadf2bc303e649d004"
const NMJ_NEURON_HASH="980aedeae31efd1b43ad452676929a33496335c34f69bfc74cf4dd8507687887"
const NMJ_INPUTS=["muscle_catalog_95.csv","muscle_slots_96.csv","channel_catalog_48.csv","nmj_effective_edges.csv","run_manifest.json"]
function muscle_layout()
    slots=NamedTuple[]; muscles=NamedTuple[]
    for k in 1:24, (offset,(prefix,cook,side,lr)) in enumerate([("MDL","dBWML","D","L"),("MDR","dBWMR","D","R"),("MVL","vBWML","V","L"),("MVR","vBWMR","V","R")])
        id=@sprintf("%s%02d",prefix,k); missing_slot=id=="MVL24"; slot=4*(k-1)+offset-1; channel=@sprintf("%s%02d",side,k)
        push!(slots,(slot_index=slot,slot_label=id,muscle_id=missing_slot ? missing : id,is_placeholder=missing_slot,channel_id=channel))
        !missing_slot && push!(muscles,(muscle_id=id,cook_column=cook*string(k),side=side,left_right=lr,slot_index=slot,channel_id=channel))
    end
    muscles,slots
end
function findlabel(values,label)
    d=Dict{String,Int}()
    for (i,x) in enumerate(values)
        ismissing(x) && continue
        key=string(x); haskey(d,key) && error("duplicate $label: $key"); d[key]=i
    end
    d
end
function build_nmj(cook,regdir,neurons,maskpath,out)
    ispath(out) && error("output exists: $out")
    sha_file(cook)==NMJ_COOK_HASH || error("Cook SI5 hash mismatch")
    sha_file(neurons)==NMJ_NEURON_HASH || error("reference neuron hash mismatch")
    sha_file(maskpath)==NMJ_MASK_HASH || error("reference mask hash mismatch")
    names,registry,_,rpaths=load_selection(regdir); paths=abspath.(vcat(rpaths,[cook,neurons,maskpath])); before=Dict(p=>sha_file(p) for p in paths)
    ref=sort(collect(JSON3.read(read(neurons,String)).neurons);by=x->x.index)
    [x.index for x in ref]==collect(0:278) || error("reference indices invalid")
    refnames=String[string(x.name) for x in ref]; length(unique(refnames))==279 || error("duplicate reference name")
    ix=Dict(name=>i for (i,name) in enumerate(refnames)); all(haskey(ix,name) for name in names) || error("selected neuron missing from mask")
    mask=NPZ.npzread(maskpath); size(mask)==(279,279) && eltype(mask)==Float64 || error("mask shape/type invalid")
    all(x->x==0 || x==1,mask) || error("nonbinary mask")
    all(i->all(mask[i,:].==mask[i,1]),1:279) || error("mask row varies; connection-specific polarity required")
    signs=Int[1-2*mask[ix[name],1] for name in names]
    sheet=XLSX.readxlsx(cook)["hermaphrodite chemical"]; rowmap=findlabel(vec(sheet[4:303,3]),"row"); colmap=findlabel(vec(sheet[3,4:456]),"column")
    muscles,slots=muscle_layout(); all(haskey(colmap,m.cook_column) for m in muscles) || error("missing muscle column")
    missingrows=[name for name in registry if !haskey(rowmap,name)]
    Set(missingrows)==Set(["CANL","CANR"]) || error("unexpected missing rows: $missingrows")
    selected=Dict(name=>i for (i,name) in enumerate(names)); raw=zeros(279,95); totals=zeros(95); omitted=NamedTuple[]; edges=NamedTuple[]
    for name in registry
        haskey(rowmap,name) || continue
        erow=rowmap[name]+3
        for (i,m) in enumerate(muscles)
            ecol=colmap[m.cook_column]+3; x=sheet[erow,ecol]
            value=if ismissing(x); 0.0 elseif x isa Real && !(x isa Bool) && isfinite(x) && x>=0; Float64(x) else; error("invalid value at $name -> $(m.muscle_id) ($erow,$ecol)"); end
            totals[i]+=value; chosen=haskey(selected,name)
            chosen && (raw[selected[name],i]=value)
            if value!=0
                push!(edges,(pre_cell_id=name,muscle_id=m.muscle_id,raw_amount=value,source_row=erow,source_column=ecol,in_baseline279=chosen))
                !chosen && push!(omitted,(pre_cell_id=name,muscle_id=m.muscle_id,raw_amount=value,status="contribution_unmodeled"))
            end
        end
    end
    count(!iszero,raw)==953 && sum(raw)==5510 && length(edges)==956 && sum(e.raw_amount for e in edges)==5515 || error("NMJ aggregate differs from reference")
    Set((e.pre_cell_id,e.muscle_id,e.raw_amount) for e in omitted)==Set([("VC06","MVL17",2.0),("VC06","MVR17",2.0),("VC06","MVR20",1.0)]) || error("unmodeled NMJ differs")
    length(unique(e.pre_cell_id for e in edges if e.in_baseline279))==161 || error("selected presynaptic count differs")
    P=zeros(95,279)
    for i in 1:95,j in 1:279; totals[i]>0 && (P[i,j]=signs[j]*raw[j,i]/totals[i]); end
    catalog=[merge(m,(cook_column_index=colmap[m.cook_column]+3,total_input=totals[i],selected_coverage=totals[i]>0 ? sum(raw[:,i])/totals[i] : missing,unmodeled_input=sum((e.raw_amount for e in omitted if e.muscle_id==m.muscle_id);init=0.0),input_status=totals[i]>0 ? "known_input" : "no_known_input")) for (i,m) in enumerate(muscles)]
    channels=NamedTuple[]
    for side in ("D","V"),k in 1:24
        left=4*(k-1)+(side=="D" ? 0 : 2); right=left+1
        flag=any(e->e.muscle_id in [string(slots[left+1].muscle_id),string(slots[right+1].muscle_id)],omitted)
        push!(channels,(channel_index=(side=="D" ? 0 : 24)+k-1,channel_id=@sprintf("%s%02d",side,k),side=side,left_slot=left,right_slot=right,has_unmodeled_input=flag))
    end
    parent=dirname(abspath(out)); mkpath(parent); stage=mktempdir(parent;prefix=".nmj-")
    try
        for (f,data) in [("muscle_catalog_95.csv",catalog),("muscle_slots_96.csv",slots),("channel_catalog_48.csv",channels),("nmj_edges_all_available.csv",edges),("unmodeled_nmj_inputs.csv",omitted)]
            CSV.write(joinpath(stage,f),data)
        end
        CSV.write(joinpath(stage,"nmj_raw_selected279.csv"),[(cell_id=names[j],(Symbol(muscles[i].muscle_id)=>raw[j,i] for i in 1:95)...) for j in 1:279])
        eff=[(pre_cell_id=names[j],muscle_id=muscles[i].muscle_id,raw_amount=raw[j,i],denominator=totals[i],epsilon=signs[j],weight=P[i,j],effect_origin="assumed_from_modworm_neuron_mask") for j in 1:279 for i in 1:95 if raw[j,i]!=0]
        CSV.write(joinpath(stage,"nmj_effective_edges.csv"),eff)
        before==Dict(p=>sha_file(p) for p in paths) || error("input changed")
        meta=Dict("NMJ_source"=>"Cook2019_SI5","NMJ_model"=>"normalized_signed_voltage_readout_v0","effect_policy"=>"assumed_from_modworm_neuron_mask","NMJ_receptor_model"=>"none","reference_reproduction"=>false,"drive_scope"=>"selected279_contribution","unmodeled_presynaptic_cells_with_NMJ"=>["VC06"],"input_hashes"=>before,"selected_cell_ids"=>names,"missing_cook_rows"=>missingrows,"counts"=>Dict("muscles"=>95,"slots"=>96,"channels"=>48,"selected_edges"=>953,"all_available_edges"=>956,"selected_amount"=>5510,"all_available_amount"=>5515),"julia_version"=>string(VERSION))
        meta["code_sha256"]=sha_file(abspath(@__FILE__)); meta["command"]=["julia","--project=.","scripts/worm_muscle.jl","build","--cook",cook,"--registry-dir",regdir,"--neurons",neurons,"--mask",maskpath,"--out",out]
        audit=Dict("status"=>"success","inputs_unchanged"=>true,"counts"=>meta["counts"],"missing_cook_rows"=>missingrows,"unmodeled_edges"=>omitted)
        for (f,obj) in [("run_manifest.json",meta),("audit.json",audit)];open(joinpath(stage,f),"w") do io;JSON3.pretty(io,obj);println(io);end;end
        mv(stage,out);println("95 muscles, 96 slots, 48 channels; 953 selected edges, 956 total; missing rows: $missingrows")
    finally; isdir(stage) && rm(stage;recursive=true); end
end
function read_mapping(dir,names)
    muscles=collect(CSV.File(joinpath(dir,"muscle_catalog_95.csv"))); slots=collect(CSV.File(joinpath(dir,"muscle_slots_96.csv"))); channels=collect(CSV.File(joinpath(dir,"channel_catalog_48.csv")))
    length(muscles)==95 && length(slots)==96 && length(channels)==48 || error("mapping dimensions invalid")
    edges=collect(CSV.File(joinpath(dir,"nmj_effective_edges.csv"))); ni=Dict(name=>i for (i,name) in enumerate(names)); mi=Dict(string(m.muscle_id)=>i for (i,m) in enumerate(muscles)); P=zeros(95,length(names)); seen=Set{Tuple{Int,Int}}()
    for e in edges
        haskey(ni,string(e.pre_cell_id)) && haskey(mi,string(e.muscle_id)) || error("unknown edge endpoint")
        i=mi[string(e.muscle_id)]; j=ni[string(e.pre_cell_id)]; (i,j) in seen && error("duplicate edge"); push!(seen,(i,j)); P[i,j]=e.weight
    end
    P,muscles,slots,channels
end
function readout(delta,P,muscles;vscale=10.,alpha=1.)
    isfinite(vscale) && vscale>0 && isfinite(alpha) && alpha>0 || error("invalid scale")
    all(isfinite,delta) && all(isfinite,P) || error("non-finite input")
    u95=delta*transpose(P); u=zeros(size(delta,1),96)
    for (i,m) in enumerate(muscles);u[:,Int(m.slot_index)+1]=u95[:,i];end
    z=u./vscale; positive=max.(z,0.0); q=zeros(size(delta,1),48)
    for k in 1:24
        q[:,k]=positive[:,4*(k-1)+1].+positive[:,4*(k-1)+2]
        q[:,24+k]=positive[:,4*(k-1)+3].+positive[:,4*(k-1)+4]
    end
    all(isfinite,q) || error("non-finite drive")
    scaled=alpha.*q; all(isfinite,scaled) || error("saturation input overflow")
    a=map(x->x==0 ? 0.0 : x>=1 ? 1/(1+(1/x)^2) : x^2/(1+x^2),scaled)
    all(isfinite,a) && all(x->0<=x<=1,a) || error("invalid activity")
    (u=u,z=z,positive=positive,q=q,a=a)
end
function replay(runpath,mapdir,regdir,out)
    ispath(out) && error("output exists: $out")
    names,_,_,paths=load_selection(regdir); P,muscles,slots,channels=read_mapping(mapdir,names)
    voltage=abspath(joinpath(runpath,"voltage_mV.csv")); parpath=abspath(joinpath(runpath,"parameters.csv")); manpath=abspath(joinpath(runpath,"run_manifest.json"))
    append!(paths,[voltage,parpath,manpath]);append!(paths,abspath.([joinpath(mapdir,f) for f in NMJ_INPUTS]));before=Dict(p=>sha_file(p) for p in paths)
    manifest=JSON3.read(read(manpath,String)); manifest.model_id=="worm_conductance_coupling_v0" && manifest.initial_state_policy=="constructed reference; fixed V_theta=V_star" || error("unsupported neural model/baseline")
    String.(manifest.cell_order)==names || error("manifest cell order mismatch")
    pp=collect(CSV.File(parpath)); length(pp)==279 || error("parameter count mismatch")
    pd=Dict(string(x.cell_id)=>x for x in pp); length(pd)==279 && Set(keys(pd))==Set(names) || error("parameter cell mismatch")
    star=[Float64(pd[n].V_star_mV) for n in names]; all(i->pd[names[i]].baseline_index==i-1 && pd[names[i]].V_theta_mV==star[i],1:279) || error("baseline mismatch")
    mode=String(manifest.mode); mode in ("none","gap_only","chemical_only","both") || error("unknown neural coupling mode")
    C=[Float64(pd[n].C_nF) for n in names]; gl=[Float64(pd[n].g_L_nS) for n in names]; el=[Float64(pd[n].E_L_mV) for n in names]; ar=[Float64(pd[n].a_r_per_s) for n in names]; ad=[Float64(pd[n].a_d_per_s) for n in names]
    if mode=="none"
        expected=el
    else
        haskey(manifest,:input_sha256) || error("missing task04 input provenance")
        hashes=manifest.input_sha256
        function locate(file)
            matches=[String(k) for k in keys(hashes) if basename(String(k))==file]
            length(matches)==1 || error("missing or ambiguous provenance input $file")
            path=only(matches); isfile(path) && sha_file(path)==String(getproperty(hashes,Symbol(path))) || error("provenance input hash mismatch: $path")
            path
        end
        chemical=locate("chemical_raw_279.csv"); locate("gap_raw_279.csv"); locate("provenance.json"); locate("audit.json"); locate("neurons_modworm279.csv"); neuronfile=locate("neurons.json"); maskfile=locate("emask_mat_v1.npy")
        append!(paths,[chemical,joinpath(dirname(chemical),"gap_raw_279.csv"),neuronfile,maskfile])
        nn,_,_,_,A,B,mask=inputs(regdir,dirname(chemical),neuronfile,maskfile); nn==names || error("task04 provenance cell order mismatch")
        W,H,E=convert_coupling(A,B,mask,Float64(manifest.G_chem_nS),Float64(manifest.G_gap_nS))
        mode in ("chemical_only","both") || fill!(W,0); mode in ("gap_only","both") || fill!(H,0)
        expected,_=reference_state(C,gl,el,ar,ad,W,H,E)
    end
    maximum(abs.(star.-expected))<=1e-9 || error("V_star inconsistent with declared coupling mode")
    before=Dict(p=>sha_file(p) for p in paths)
    vf=CSV.File(voltage;normalizenames=false); fields=String.(propertynames(vf)); length(fields)==280 && first(fields)=="time_s" && length(unique(fields))==280 && Set(fields[2:end])==Set(names) || error("voltage labels invalid")
    vv=collect(vf); times=Float64[x.time_s for x in vv]; all(isfinite,times) && all(diff(times).>0) || error("invalid time axis")
    v=[Float64(getproperty(r,Symbol(name))) for r in vv, name in names];all(isfinite,v) && all(isfinite,star) || error("non-finite voltage")
    result=readout(v.-reshape(star,1,:),P,muscles); slotnames=String[string(x.slot_label) for x in slots]; chnames=String[string(x.channel_id) for x in channels]
    parent=dirname(abspath(out));mkpath(parent);stage=mktempdir(parent;prefix=".muscle-")
    try
        for (file,labels,a) in [("muscle_drive_mV.csv",slotnames,result.u),("muscle_drive_normalized.csv",slotnames,result.z),("rectified_drive.csv",slotnames,result.positive),("channel_drive_48.csv",chnames,result.q),("channel_activity_48.csv",chnames,result.a)]
            p=joinpath(stage,file);write_series(p,labels,times,a);verify_series(p,labels,times,a)
        end
        before==Dict(p=>sha_file(p) for p in paths) || error("input changed during replay")
        audit=Dict("status"=>"success","time_count"=>length(times),"slot_count"=>96,"channel_count"=>48,"csv_round_trip"=>true,"inputs_unchanged"=>true,"max_positive_drive_mV"=>maximum(result.u),"min_drive_mV"=>minimum(result.u),"max_activity"=>maximum(result.a),"saturation_fraction"=>count(>=(0.99),result.a)/length(result.a),"active_slots"=>[slotnames[j] for j in 1:96 if maximum(abs.(result.u[:,j]))>1e-10])
        meta=Dict("NMJ_source"=>"Cook2019_SI5","NMJ_model"=>"normalized_signed_voltage_readout_v0","effect_policy"=>"assumed_from_modworm_neuron_mask","NMJ_receptor_model"=>"none","reference_reproduction"=>false,"drive_scope"=>"selected279_contribution","unmodeled_presynaptic_cells_with_NMJ"=>["VC06"],"baseline_policy"=>"fixed_V_star_from_task04","voltage_scale_mV"=>10.,"saturation_alpha"=>1.,"body_dynamics_enabled"=>false,"muscle_membrane_dynamics_enabled"=>false,"muscle_calcium_dynamics_enabled"=>false,"neural_feedback_enabled"=>false,"input_hashes"=>before,"neural_mode"=>manifest.mode,"neural_condition"=>manifest.condition,"julia_version"=>string(VERSION))
        meta["code_sha256"]=sha_file(abspath(@__FILE__)); meta["command"]=["julia","--project=.","scripts/worm_muscle.jl","replay","--run-dir",runpath,"--map-dir",mapdir,"--registry-dir",regdir,"--out",out]
        meta["selected_cell_ids"]=names;meta["muscle_ids"]=[string(m.muscle_id) for m in muscles];meta["slot_labels"]=slotnames;meta["channel_ids"]=chnames
        for (f,obj) in [("run_manifest.json",meta),("audit.json",audit)];open(joinpath(stage,f),"w") do io;JSON3.pretty(io,obj);println(io);end;end
        mv(stage,out);println("replayed $(manifest.mode) / $(manifest.condition): $audit")
    finally;isdir(stage) && rm(stage;recursive=true);end
end
function muscle_cli(args)
    length(args)>=1 && iseven(length(args)-1) || error("invalid options")
    opts=Dict{String,String}();for i in 2:2:length(args);haskey(opts,args[i]) && error("duplicate option");opts[args[i]]=args[i+1];end
    if args[1]=="build"
        Set(keys(opts))==Set(["--cook","--registry-dir","--neurons","--mask","--out"]) || error("invalid build options")
        build_nmj(opts["--cook"],opts["--registry-dir"],opts["--neurons"],opts["--mask"],opts["--out"])
    elseif args[1]=="replay"
        Set(keys(opts))==Set(["--run-dir","--map-dir","--registry-dir","--out"]) || error("invalid replay options")
        replay(opts["--run-dir"],opts["--map-dir"],opts["--registry-dir"],opts["--out"])
    else;error("unknown command");end
end
if abspath(PROGRAM_FILE)==@__FILE__;muscle_cli(ARGS);end
