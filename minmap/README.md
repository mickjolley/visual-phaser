# Genetic maps

## Current application map

`min_map.txt` is the existing map used by the application through `MAP_PATH`.
Its columns are `Chromosome`, `Position` (base pairs), and `cM`. Adding another
map to this directory does not select it or change current results.

## Map coverage and unsupported endpoints

Within the first-to-last mapped positions, the application interpolates cM
between adjacent map entries. Outside that span, its current interpolation
clamps to the nearest endpoint cM. This is equivalent to extending a flat cM
value (zero additional genetic distance), not to measuring the region; segments
that reach beyond map support can therefore have understated cM lengths, and a
segment entirely outside the map can collapse to zero measured cM.

Do not treat endpoint clamping as a valid estimate. Extending the endpoint with
a constant local rate would instead assume that the last observed rate continues
unchanged. That may be a rough approximation over a short, well-supported
interval, but is not a generally reliable rule: recombination rates vary, and
telomeric, centromeric, and poorly represented regions are especially unsuitable
for blind extrapolation. Until compatible maps cover these positions, cM lengths
outside map support should be considered unknown rather than repaired by a
constant cM extension or an automatic linear extrapolation.

For now, out-of-map SNP coverage warnings are suppressed from standard output.
This is only an output change: it does not extend the map or change the current
endpoint-clamping behavior. A missing warning must not be interpreted as proof
that all segment positions are covered. The coverage-check helper remains
available for diagnostics and tests.

## Reference maps for future RP determination

The [Bhérer 2017 dataset](bherer2017/README.md) provides separate female, male,
and sex-averaged maps for autosomes 1–22 in GRCh37 coordinates. It is stored in
its original compressed archive, with source information and a validated file
inventory. The opt-in improved RP rules load its sex-averaged maps for diagnostic
context and the narrowly defined suspect-cluster quality guard. Legacy mode does not load it, and segment cM calculations continue to
use `min_map.txt`.

Use these maps to obtain genetic separation between candidate endpoints or
local rates. They describe population recombination patterns, not the
uncertainty of an individual endpoint. See the
[recombination interpretation guide](../RECOMBINATION_README.md).
