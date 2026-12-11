using XLSX, CSV, JSON3, SHA

const EXPECTED_HASH = "86d3f24c77752b1f7df4b26cdf9583461fe7e8fc76f86d2d81b3879cdaa0e389"
const SHEETS = ["hermaphrodite chemical", "herm gap jn symmetric"]
const URL = "https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-019-1352-7/MediaObjects/41586_2019_1352_MOESM9_ESM.xlsx"
sha(path) = bytes2hex(open(sha256, path))

function mapping(labels, names, axis)
    positions = Dict{String,Vector{Int}}()
    for (i, label) in enumerate(labels)
        ismissing(label) && error("blank $axis label at position $i")
        push!(get!(positions, string(label), Int[]), i)
    end
    result = Int[]
    for name in names
        p = get(positions, name, Int[])
        length(p) == 1 || error("$axis label $name: expected one match, found $(length(p))")
        push!(result, only(p))
    end
    result
end

function extract(values, rows, cols, names; sheet="fixture")
    ri = mapping(rows, names, "$sheet row")
    ci = mapping(cols, names, "$sheet column")
    out = Matrix{Float64}(undef, length(names), length(names))
    for (i,r) in enumerate(ri), (j,c) in enumerate(ci)
        v = values[r,c]
        if ismissing(v) || v === nothing
            out[i,j] = 0
        elseif !(v isa Real) || v isa Bool || !isfinite(v) || v < 0
            error("$sheet invalid value $(repr(v)) at row $(names[i]), column $(names[j]) (worksheet row $(r+3), column $(c+3))")
        else
            out[i,j] = v
        end
    end
    out
end

function labels_to_blank(s, axis, maxindex)
    result = Any[]
    for i in 4:maxindex
        v = axis == :row ? s[i,3] : s[3,i]
        ismissing(v) && break
        push!(result,v)
    end
    isempty(result) && error("empty $axis label region")
    result
end

function read_matrix(s, names, sheet)
    dim = XLSX.get_dimension(s)
    rows = labels_to_blank(s, :row, dim.stop.row_number)
    cols = labels_to_blank(s, :col, dim.stop.column_number)
    values = s[4:(length(rows)+3), 4:(length(cols)+3)]
    extract(values, rows, cols, names; sheet)
end
function write_matrix(path, names, a)
    columns = [(cell_id=names[i], (Symbol(names[j]) => a[i,j] for j in eachindex(names))...) for i in eachindex(names)]
    CSV.write(path, columns)
end
function check_matrix(path, names, a)
    f = CSV.File(path; normalizenames=false)
    propertynames(f) == [Symbol("cell_id"); Symbol.(names)] || error("CSV column order mismatch: $path")
    rows = collect(f)
    length(rows) == length(names) || error("CSV row count mismatch: $path")
    for i in eachindex(names)
        string(rows[i][1]) == names[i] || error("CSV row order mismatch: $path")
        for j in eachindex(names)
            rows[i][j+1] == a[i,j] || error("CSV value mismatch: $path $(names[i]) -> $(names[j])")
        end
    end
end
function stats(a, names)
    diag = [(cell_id=names[i], value=a[i,i]) for i in eachindex(names) if !iszero(a[i,i])]
    Dict("nonzero_elements"=>count(!iszero,a), "max_asymmetry"=>maximum(abs.(a .- permutedims(a))), "nonzero_diagonal_count"=>length(diag), "nonzero_diagonal"=>diag)
end
function run(cook, neuronfile, out)
    ispath(out) && error("output already exists: $out; choose a new directory")
    inputhash = sha(cook)
    workbook = XLSX.readxlsx(cook)
    sheets = XLSX.sheetnames(workbook)
    println("Cook SHA-256: $inputhash\nSheets: $sheets")
    inputhash == EXPECTED_HASH || error("Cook SHA-256 mismatch; file is not the specified source")
    all(s -> s in sheets, SHEETS) || error("required sheet missing")
    neurons = collect(JSON3.read(read(neuronfile, String)).neurons)
    length(neurons) == 279 || error("expected 279 neurons, got $(length(neurons))")
    all(n -> n.index isa Integer && n.name isa AbstractString && !isempty(n.name), neurons) || error("invalid neuron index or name")
    sort!(neurons; by=n->n.index)
    [n.index for n in neurons] == collect(0:278) || error("indices must be unique and contiguous 0:278")
    names = String[n.name for n in neurons]
    length(unique(names)) == 279 || error("duplicate neuron names")
    matrices = [read_matrix(workbook[s],names,s) for s in SHEETS]
    cs, gs = stats(matrices[1],names), stats(matrices[2],names)
    warnings = String[]
    cs["nonzero_elements"] == 3557 || push!(warnings,"chemical nonzero count differs from expected 3557")
    gs["nonzero_elements"] == 2115 || push!(warnings,"gap nonzero count differs from expected 2115")
    gs["max_asymmetry"] == 2 || push!(warnings,"gap asymmetry differs from expected 2")
    gs["max_asymmetry"] > 0 && push!(warnings,"gap matrix is asymmetric; original values retained")
    provenance = Dict("schema_version"=>"1.0", "dataset"=>"Cook2019_SI5", "species"=>"Caenorhabditis elegans", "sex"=>"hermaphrodite", "life_stage"=>"adult", "source_filename"=>basename(cook), "source_url"=>URL, "source_sha256"=>inputhash, "sheet_names"=>Dict("chemical"=>SHEETS[1], "gap"=>SHEETS[2]), "available_sheet_names"=>sheets, "reference_repository"=>"https://github.com/shlizee/modWorm", "reference_commit"=>"10912b4e09c72ba3430573f0b93a48c6e86b5614", "reference_neuron_file"=>"modWorm/neurons.json", "reference_neuron_file_sha256"=>sha(neuronfile), "cell_order"=>"modWorm source index", "matrix_orientation"=>"pre_rows_post_cols", "weight_semantics"=>"EM_section_connectivity_amount", "blank_value_policy"=>"blank_numeric_cell_to_zero", "adjustments_applied"=>false, "symmetrization_applied"=>false, "normalization_applied"=>false, "missing_target_cells"=>String[])
    parent = dirname(abspath(out)); mkpath(parent)
    stage = mktempdir(parent; prefix=".cook279-")
    try
        CSV.write(joinpath(stage,"neurons_modworm279.csv"), [(source_index=n.index, cell_id=String(n.name)) for n in neurons])
        for (filename,a) in zip(["chemical_raw_279.csv", "gap_raw_279.csv"], matrices)
            p=joinpath(stage,filename); write_matrix(p,names,a); check_matrix(p,names,a)
        end
        reread = collect(CSV.File(joinpath(stage,"neurons_modworm279.csv")))
        [(r.source_index,string(r.cell_id)) for r in reread] == [(Int(n.index),String(n.name)) for n in neurons] || error("neuron CSV round trip mismatch")
        audit = Dict("status"=>"success", "checks"=>Dict("source_hash"=>true, "sheet_names"=>true, "neuron_count"=>279, "unique_names_and_contiguous_indices"=>true, "target_labels_unique_and_present"=>true, "values_valid"=>true, "matrix_dimensions"=>[279,279], "csv_round_trip"=>true), "chemical"=>cs, "gap"=>gs, "errors"=>String[], "warnings"=>warnings)
        for (file,obj) in [("provenance.json",provenance),("audit.json",audit)]
            open(joinpath(stage,file),"w") do io; JSON3.pretty(io,obj); println(io); end
        end
        mv(stage,out)
        println("chemical: $cs\ngap: $gs\nwarnings: $warnings\noutput: $out")
    finally
        isdir(stage) && rm(stage; recursive=true)
    end
end
function main(args)
    length(args)==6 || error("usage: julia --project=. scripts/import_cook279.jl --cook FILE --neurons FILE --out DIRECTORY")
    opts=Dict{String,String}()
    for i in 1:2:length(args)
        args[i] in ("--cook","--neurons","--out") || error("unknown option $(args[i])")
        haskey(opts,args[i]) && error("duplicate option $(args[i])")
        opts[args[i]]=args[i+1]
    end
    all(k->haskey(opts,k), ("--cook","--neurons","--out")) || error("missing required option")
    run(opts["--cook"],opts["--neurons"],opts["--out"])
end
if abspath(PROGRAM_FILE) == @__FILE__
    main(ARGS)
end
