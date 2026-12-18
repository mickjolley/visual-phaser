# Genetic maps

## Current application map

`min_map.txt` is the existing map used by the application through `MAP_PATH`.
Its columns are `Chromosome`, `Position` (base pairs), and `cM`. Adding another
map to this directory does not select it or change current results.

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
