module HironakaASERAIY
export current
"""Signed postsynaptic proxy replacing the extant ASER→AIYR Cook edge; pA scale is assumed."""
current(release, reference=0.5, gain_pA=5.0) = gain_pA*(release-reference)
end
