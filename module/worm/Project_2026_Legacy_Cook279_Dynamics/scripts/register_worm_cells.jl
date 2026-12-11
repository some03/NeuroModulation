using XLSX, CSV, JSON3, SHA

const SI4_HASH = "cf442a285c43f6fd95fbaa6b50b3e0696187cdf39242377d95a5446354ae2244"
const SI4_URL = "https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-019-1352-7/MediaObjects/41586_2019_1352_MOESM8_ESM.xlsx"
const SHEET_NAMES = ["pharynx", "sex-shared", "hermaphrodite specific"]
const TYPES = Set(["sensory", "interneuron", "motorneuron", "neuron"])
const UNMODELED = Set(split("I1L I1R I2L I2R I3 I4 I5 I6 M1 M2L M2R M3L M3R M4 M5 MCL MCR MI NSML NSMR CANL CANR VC06"))
filehash(path) = bytes2hex(open(sha256, path))

function build_mapping(registry_names, baseline_names, baseline_indices)
    length(unique(registry_names)) == length(registry_names) || error("duplicate registry cell_id")
    length(unique(baseline_names)) == length(baseline_names) || error("duplicate baseline cell_id")
    length(baseline_names) == length(baseline_indices) || error("baseline names/index length mismatch")
    baseline_indices == collect(0:length(baseline_names)-1) || error("baseline indices must be unique, contiguous and ordered from 0")
    byname = Dict(name => i-1 for (i,name) in enumerate(registry_names))
    selected_to_registry = [get(byname, name, -1) for name in baseline_names]
    missing_names = baseline_names[findall(==(-1), selected_to_registry)]
    isempty(missing_names) || error("baseline cells absent from registry: $(join(missing_names, ", "))")
    registry_to_selected = Union{Nothing,Int}[nothing for _ in registry_names]
    for (baseline, registry) in enumerate(selected_to_registry)
        registry_to_selected[registry+1] = baseline-1
    end
    selected_to_registry, registry_to_selected
end
function check_axes(path, names)
    f = CSV.File(path; normalizenames=false)
    propertynames(f) == [Symbol("cell_id"); Symbol.(names)] || error("$path: column names or order mismatch")
    rows = collect(f)
    length(rows) == length(names) || error("$path: wrong row count")
    a = Matrix{Float64}(undef,length(names),length(names))
    for i in eachindex(names)
        string(rows[i][1]) == names[i] || error("$path: row $i label mismatch")
        for j in eachindex(names)
            v=rows[i][j+1]
            v isa Real && !(v isa Bool) && isfinite(v) && v >= 0 || error("$path: invalid value at $(names[i]) -> $(names[j])")
            a[i,j]=v
        end
    end
    a
end
function extract_registry(path)
    x=XLSX.readxlsx(path)
    all(s->s in XLSX.sheetnames(x),SHEET_NAMES) || error("SI4 required sheets missing: $(XLSX.sheetnames(x))")
    rows=NamedTuple[]; counts=Dict{String,Int}()
    for sheet in SHEET_NAMES
        s=x[sheet]; n=0
        for r in 2:XLSX.get_dimension(s).stop.row_number
            rawtype=s[r,2]
            ismissing(rawtype) && continue
            rawtype isa AbstractString || continue
            strip(rawtype) in TYPES || continue
            rawname=s[r,1]
            rawname isa AbstractString && !isempty(strip(rawname)) || error("$sheet row $r missing cell name")
            c=s[r,3]
            push!(rows,(cell_id=strip(String(rawname)),source_sheet=sheet,source_row=r,source_cell_type=String(rawtype),source_category=ismissing(c) ? "" : string(c)))
            n+=1
        end
        counts[sheet]=n
    end
    rows, counts
end
function run_registry(si4, baseline_dir, out)
    ispath(out) && error("output already exists: $out")
    isfile(si4) || error("SI4 file not found: $si4")
    hash=filehash(si4)
    println("SI4 SHA-256: $hash")
    hash == SI4_HASH || error("SI4 SHA-256 mismatch: $si4")
    filenames=["neurons_modworm279.csv","chemical_raw_279.csv","gap_raw_279.csv","provenance.json","audit.json"]
    paths=Dict(n=>abspath(joinpath(baseline_dir,n)) for n in filenames)
    for p in values(paths); isfile(p) || error("baseline input missing: $p"); end
    before=Dict(n=>filehash(paths[n]) for n in filenames)
    prov=JSON3.read(read(paths["provenance.json"],String))
    expected=Dict("reference_repository"=>"https://github.com/shlizee/modWorm", "reference_commit"=>"10912b4e09c72ba3430573f0b93a48c6e86b5614", "reference_neuron_file"=>"modWorm/neurons.json", "reference_neuron_file_sha256"=>"980aedeae31efd1b43ad452676929a33496335c34f69bfc74cf4dd8507687887", "matrix_orientation"=>"pre_rows_post_cols")
    for (k,v) in expected; haskey(prov,Symbol(k)) && getproperty(prov,Symbol(k)) == v || error("baseline provenance mismatch: $k"); end
    for k in (:adjustments_applied,:symmetrization_applied,:normalization_applied); haskey(prov,k) && getproperty(prov,k) === false || error("baseline provenance $k is not false"); end
    base=collect(CSV.File(paths["neurons_modworm279.csv"]))
    length(base)==279 || error("baseline count is $(length(base)), expected 279")
    names=String[string(r.cell_id) for r in base]; indices=[r.source_index for r in base]
    rows, counts=extract_registry(si4)
    counts == Dict("pharynx"=>20,"sex-shared"=>274,"hermaphrodite specific"=>8) || error("SI4 sheet counts differ: $counts")
    length(rows)==302 || error("registry count differs: $(length(rows))")
    ids=[r.cell_id for r in rows]
    toreg,tobase=build_mapping(ids,names,indices)
    omitted=[ids[i] for i in eachindex(ids) if isnothing(tobase[i])]
    Set(omitted)==UNMODELED || error("unexpected unmodeled cells: $omitted")
    chem=check_axes(paths["chemical_raw_279.csv"],names); gap=check_axes(paths["gap_raw_279.csv"],names)
    cn=count(!iszero,chem); gn=count(!iszero,gap); asym=maximum(abs.(gap .- permutedims(gap)))
    (cn,gn,asym)==(3557,2115,2) || error("baseline matrix metrics differ: $((cn,gn,asym))")
    audit01=JSON3.read(read(paths["audit.json"],String))
    audit01.status == "success" && audit01.chemical.nonzero_elements == cn && audit01.gap.nonzero_elements == gn && audit01.gap.max_asymmetry == asym || error("baseline audit mismatch")
    registry=[(registry_index=i-1, cell_id=r.cell_id, source_sheet=r.source_sheet, source_row=r.source_row, source_cell_type=r.source_cell_type, source_category=r.source_category, in_baseline279=!isnothing(tobase[i]), baseline_index=isnothing(tobase[i]) ? missing : tobase[i], model_status=isnothing(tobase[i]) ? "unmodeled" : "selected_baseline") for (i,r) in enumerate(rows)]
    indexmap=[(baseline_index=i-1,cell_id=names[i],registry_index=toreg[i]) for i in eachindex(names)]
    profile=Dict("schema_version"=>"1.0","profile_id"=>"worm_baseline279","index_base"=>0,"catalog_size"=>302,"selection_count"=>279,"selected_cell_ids"=>names,"selected_to_registry"=>toreg,"registry_to_selected"=>tobase,"selection_mask"=>[!isnothing(x) for x in tobase],"matrix_axis_order"=>"selected_cell_ids","model_dynamics_assigned"=>false)
    provenance=Dict("schema_version"=>"1.0","si4_filename"=>basename(si4),"si4_path"=>abspath(si4),"si4_url"=>SI4_URL,"si4_sha256"=>hash,"sheets"=>SHEET_NAMES,"cell_type_allowlist"=>sort(collect(TYPES)),"whitespace_policy"=>"strip cell name and cell type for matching; preserve original cell type and category", "baseline_inputs"=>Dict(n=>Dict("path"=>paths[n],"sha256"=>before[n]) for n in filenames),"baseline_provenance"=>paths["provenance.json"],"index_base"=>0,"registry_order"=>"sheet order then source row order","matrix_order"=>"baseline source index", "adjustments_applied"=>false,"symmetrization_applied"=>false,"normalization_applied"=>false)
    parent=dirname(abspath(out)); mkpath(parent); stage=mktempdir(parent;prefix=".registry-")
    try
        CSV.write(joinpath(stage,"neuron_registry_302.csv"),registry)
        CSV.write(joinpath(stage,"baseline279_index_map.csv"),indexmap)
        open(joinpath(stage,"worm_baseline279.json"),"w") do io; JSON3.pretty(io,profile); println(io); end
        readreg=collect(CSV.File(joinpath(stage,"neuron_registry_302.csv")))
        readmap=collect(CSV.File(joinpath(stage,"baseline279_index_map.csv")))
        p=JSON3.read(read(joinpath(stage,"worm_baseline279.json"),String))
        length(readreg)==302 && length(readmap)==279 || error("CSV round-trip row count mismatch")
        for i in eachindex(registry)
            r=readreg[i]; orig=registry[i]
            isequal((r.registry_index,string(r.cell_id),string(r.source_sheet),r.source_row,string(r.source_cell_type),ismissing(r.source_category) ? "" : string(r.source_category),r.in_baseline279,r.baseline_index,string(r.model_status)), Tuple(orig)) || error("registry CSV round-trip mismatch at $i")
            isequal(p.registry_to_selected[i],tobase[i]) || error("JSON null/index mismatch at registry $i")
            p.selection_mask[i] == !isnothing(tobase[i]) || error("JSON mask mismatch at registry $i")
        end
        for i in eachindex(names)
            r=readmap[i]; k=toreg[i]+1
            (r.baseline_index,string(r.cell_id),r.registry_index)==Tuple(indexmap[i]) || error("mapping CSV mismatch at $i")
            ids[k]==names[i] && tobase[k]==i-1 && p.selected_cell_ids[i]==names[i] && p.selected_to_registry[i]==toreg[i] || error("index round-trip mismatch at $i")
        end
        sum(p.selection_mask)==279 || error("selection mask count mismatch")
        after=Dict(n=>filehash(paths[n]) for n in filenames)
        before==after || error("baseline inputs changed during execution")
        audit=Dict("status"=>"success", "sheet_counts"=>counts,"registry_count"=>302,"duplicate_names"=>String[],"missing_baseline_names"=>String[],"baseline_selection_count"=>279,"unmodeled_count"=>length(omitted),"unmodeled_cell_ids"=>omitted,"index_base"=>0,"index_round_trip"=>true,"csv_json_round_trip"=>true,"selection_mask_true_count"=>279,"matrix_axis_order_matches"=>true,"chemical_nonzero"=>cn,"gap_nonzero"=>gn,"gap_max_asymmetry"=>asym,"baseline_inputs_unchanged"=>true,"baseline_sha256_after"=>after,"checks_not_run"=>String[],"errors"=>String[],"warnings"=>["unmodeled does not imply inactive or absent; gap matrix remains asymmetric"])
        for (file,obj) in [("registry_provenance.json",provenance),("registry_audit.json",audit)]
            open(joinpath(stage,file),"w") do io; JSON3.pretty(io,obj); println(io); end
        end
        mv(stage,out)
        println("registry: 302, sheets: $counts, selected: 279, unmodeled: $(length(omitted))\nunmodeled: $(join(omitted, ", "))\nchemical nonzero: $cn, gap nonzero: $gn, gap asymmetry: $asym\noutput: $out")
    finally
        isdir(stage) && rm(stage; recursive=true)
    end
end
function main_registry(args)
    length(args)==6 || error("usage: julia --project=. scripts/register_worm_cells.jl --cell-lists FILE --baseline-dir DIRECTORY --out DIRECTORY")
    opts=Dict{String,String}()
    for i in 1:2:length(args)
        args[i] in ("--cell-lists","--baseline-dir","--out") || error("unknown option $(args[i])")
        haskey(opts,args[i]) && error("duplicate option $(args[i])")
        opts[args[i]]=args[i+1]
    end
    all(k->haskey(opts,k),("--cell-lists","--baseline-dir","--out")) || error("missing option")
    run_registry(opts["--cell-lists"],opts["--baseline-dir"],opts["--out"])
end
if abspath(PROGRAM_FILE)==@__FILE__
    main_registry(ARGS)
end
