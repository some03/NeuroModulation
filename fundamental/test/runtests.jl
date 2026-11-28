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
