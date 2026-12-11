using Test
include("../scripts/import_cook279.jl")
@testset "name mapping and validation" begin
    names = ["A", "B"]
    values = Any[0 7; 3 missing]
    @test extract(values, ["B","A"], ["A","B"], names) == [3 0; 0 7]
    @test_throws ErrorException extract(values, ["B","C"], ["A","B"], names)
    @test_throws ErrorException extract(values, ["A","A"], ["A","B"], names)
    for bad in (-1, "bad", Inf)
        v=copy(values); v[2,1]=bad
        e=try extract(v,["B","A"],["A","B"],names); nothing catch err; err end
        @test e isa ErrorException
        @test occursin("row A, column A", sprint(showerror,e))
    end
end

include("../scripts/register_worm_cells.jl")
@testset "registry mapping and matrix axes" begin
    ids=["A","B","C"]
    selected=["C","A"]
    toreg,tobase=build_mapping(ids,selected,[0,1])
    @test toreg == [2,0]
    @test isequal(tobase, [1,nothing,0])
    @test_throws ErrorException build_mapping(["A","A"],["A"],[0])
    @test_throws ErrorException build_mapping(ids,["A","A"],[0,1])
    @test_throws ErrorException build_mapping(ids,["A","B"],[0,0])
    @test_throws ErrorException build_mapping(ids,["A","D"],[0,1])
    mktempdir() do dir
        p=joinpath(dir,"matrix.csv")
        write(p,"cell_id,C,A\nC,0,1\nA,2,0\n")
        @test check_axes(p,selected) == [0 1; 2 0]
        @test_throws ErrorException check_axes(p,reverse(selected))
        write(p,"cell_id,C,A\nA,0,1\nC,2,0\n")
        @test_throws ErrorException check_axes(p,selected)
    end
end
