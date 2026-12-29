# Bhérer recombination priors in the existing chromosome-wide solver

**Development base:** `clean_dev_rjs` at `27dd67f` (2026-12-28 checkout).
This implementation extends the existing solver. It is not a replacement
checker, not a separate 64-state engine and not a change to HIR/FIR scanning.

## Enable it

The shared path is:

```
Visual_Phaser.V1.3.3.py (normal application/GUI run)
                 or tools/infer_rp_chromosomes.py (review-only CLI)
                            |
                    vp_rp_pipeline.py
                            |
      vp_rp_priors.py + vp_recombination.py map loader
                            |
                    vp_joint_inference.py
```

In the existing config file:

```python
RP_SET_RULES = 'improved'
RP_TRANSITION_MODE = 'bherer_sex_specific'
RP_BHERER_MAP_PATH = ''        # use the archive already in the repository
RP_MAP_REFERENCE_CM = 0.01     # provisional reference for old cost units
RP_MAP_MIN_CM = 0.000001       # documented floor for effectively zero map distance
RP_MAP_STRENGTH = 1.0         # 0 = old cost, 1 = full normalized map weighting
```

Three modes are supported:

| Mode | Behavior |
|---|---|
| `fixed` | Original uniform crossover cost; the default for old configs and the supplied template. |
| `bherer_sex_specific` | Separate female and male map-derived parental transition coefficients. |
| `bherer_sex_average` | Both parental axes use the sex-averaged map; useful control experiment. |

All 22 autosomes are supported. X, cousins appended to a reference workbook,
manual RPs and legacy selection retain their existing behavior. The GUI's
existing save method retains unknown config assignments; set the new options
in the config file itself. No new GUI widgets are necessary for this revision.

**Neither the HIR/FIR detection thresholds nor the existing sex-averaged
`min_map.txt` for measuring and displaying reported segments are changed.**
For your 1 cM / 75 SNP experiment keep the current values in your own
configuration; the shipped defaults are deliberately left unchanged.

## Map data

The repository already includes Bhérer et al. (2017) combined refined maps
at `minmap/bherer2017/Refined_genetic_map_b37.tar.gz`. An additional download
is unnecessary for the default map-enabled configuration. These maps derive
from 104,246 meioses and approximately 3.3 million crossover observations.

To reproduce the earlier European-only regression, download
[Refined_EUR_genetic_map_b37.tar.gz](https://raw.githubusercontent.com/cbherer/Bherer_etal_SexualDimorphismRecombination/master/Refined_EUR_genetic_map_b37.tar.gz)
from the [authors' repository](https://github.com/cbherer/Bherer_etal_SexualDimorphismRecombination)
and set `RP_BHERER_MAP_PATH` to that archive or its extracted directory.
The European maps use 97,723 meioses; they are not the identical dataset
to the combined archive. The existing local candidate-quality context
continues to use the bundled combined sex-averaged map, independently of
the new transition objective; this makes fixed versus map-weighted
comparisons controlled.

Source: Bhérer, C., Campbell, C. L., and Auton, A. (2017). *Refined genetic
maps reveal sexual dimorphism in human meiotic recombination at multiple
scales*. Nature Communications 8, 14994.
https://doi.org/10.1038/ncomms14994

The existing cached map loader has been generalized to read either archive
layout or an extracted directory. It validates all 22 maps per requested
series, reads the archive sequentially and keeps immutable arrays cached
for worker threads. It does not extract files or download anything.
Coordinates are Build 37/hg19, matching this branch's existing assumptions.
The application preflights the requested map series; a missing/corrupt
configured archive is an explicit error rather than a silent fixed-mode run.

## Mathematical method

For a candidate boundary, define a feasible local bracket [a,b].
Interpolate **cumulative cM linearly** in each requested map:
`d_s = G_s(b) - G_s(a)`. Use the Haldane map function

    r_s = (1 - exp(-2*d_s/100))/2

where d_s is in cM. It is the switch-parity (odd number of crossovers)
probability over one transmitted chromosome, assuming a Poisson process.

The existing solver uses two bit masks, first sibling fixed to zero in each
parental mask. For n siblings, there are 2^(2(n-1)) canonical states (16
states for three siblings, compared with 64 explicit physical states).
For a transition compare the ancestral homologs; a pattern of k switches
and its complement of n-k switches represent the same relative inheritance
change. Since Haldane r <= 0.5, choosing the smaller number gives the
maximum-probability physical orientation. The result is a **joint MAP
path**, not marginalization over the alternate physical paths; a tie
retains all possible minimum-count sibling assignments.

For one parent axis, P(specific flip pattern) = r^k (1-r)^(n-k).
Divide by the no-flip probability (1-r)^n, a path-independent term for
each boundary on a fixed grid:

    transition log-odds cost = k * ln((1-r)/r)

For two axes, add the two costs. This is derived from the same six
transmissions as the earlier standalone three-sibling model, but does
not require expanding the actual solver's canonical state space.
The absolute probability of a path is not returned.

### Preserve the existing evidence-cost scale

The existing objective weights (1.0 crossover, 0.4 per genotype error,
4.0 FIR disagreement, 0.5 other disagreement, 0.05 unsupported NIR)
are not calibrated negative log likelihoods. Rather than substitute
unscaled nats, normalize the map-derived log odds by their value at a
configurable reference distance, then blend with the old cost:

    D_s = max(d_s, RP_MAP_MIN_CM)
    L_s = ln((1-r(D_s))/r(D_s))
    L_ref = ln((1-r(reference_cm))/r(reference_cm))
    w_s = (1-strength) + strength * L_s/L_ref

    C_transition = crossover_cost * (w_1*k_1 + w_2*k_2)

At the default reference interval of 0.01 cM a switch costs exactly 1
legacy crossover unit. Smaller distances increase its cost; longer
distances reduce it. The normalization and floor are provisional;
they must be sensitivity-tested, not interpreted as empirically fitted
genotyping-error probabilities. Run fixed, sex-average and sex-specific
cases and vary the reference scale before accepting biological changes.

### Determine the bracket without treating all of an RP cell as uncertainty

For an ordinary retained grid position p, identify the last raw locus
with at least two called sibling genotypes strictly before p and the first
such locus at/after p. Use that gap as the bracket. This is a **conditional
localization interval on the supplied grid**, not a statement that all
possible biological RPs are limited to this gap. For an explicitly
centered NIR bridge, reuse the existing midpoint review's full
uncertainty interval. Partition overlapping brackets between adjacent
candidates; leave adjoining independent gaps intact. Recompute these
priors when the pipeline adds centered candidates.

When either axis lacks coverage, or there is no usable bracket, fall
back to the original cost **on both axes** at that candidate and record
the reason. Do not infer a sex from unequal map coverage. When the
cumulative distance is zero or below the floor, retain the raw distance
and audit the floor separately. This avoids a falsely infinite score from
finite map resolution, but is a modeling choice, not a published rule.

### Viterbi and uncertainty

The same boundary-specific coefficients enter all three calculations:
forward recurrence, backward minimum scores and tied-edge review.
Exact canonical search still covers two to six siblings and the current
bounded beam remains approximate for larger sibling sets. The parent
axes remain anonymous in results (`parent1`, `parent2`). In
sex-specific mode those axes respectively use female and male priors
globally across the chromosome. The raw data can support either global
orientation, but a map preference is not an independent genealogical
determination of maternal or paternal identity.

JSON audit additions in each candidate review:

- `transition_prior`: localization bracket, bracket source/partition status,
  map status, each axis's cumulative distance, recombination fraction,
  effective distance and normalized weight, whether the floor was applied.
- `transition_cost`: selected map-adjusted cost for this candidate.
- `possible_parent_axes`: map-oriented parental axes appearing in
  equally optimal event explanations.
- Result-level `transition_prior_model`: mode, source path, settings,
  parent map convention, coverage policy.

Workbook RP-label comments also include the map bracket/status/distances.
The raw calls, observed scanner segment tables, and existing cousin
annotations are not changed by the map.

## Diagnostic workflow without editing the workbook

Use an existing RP decisions JSON and the same config/raw inputs:

```cmd
python tools/infer_rp_chromosomes.py --config VP_configV1.py --decisions "output/siblings_test_cM_1cM_75HIR_rp_decisions.json" --output "output/fixed_review" --transition-mode fixed
python tools/infer_rp_chromosomes.py --config VP_configV1.py --decisions "output/siblings_test_cM_1cM_75HIR_rp_decisions.json" --output "output/map_review" --transition-mode bherer_sex_specific
python tools/infer_rp_chromosomes.py --config VP_configV1.py --decisions "output/siblings_test_cM_1cM_75HIR_rp_decisions.json" --output "output/sexavg_review" --transition-mode bherer_sex_average
```

Use actual local paths and fresh output directories. Optional CLI overrides:
`--bherer-map`, `--map-reference-cm`, `--map-strength`.
The reviewer preserves the existing selected grid by default (`groups`);
`--grid observed` considers observed interval boundaries.

**The new map weights cannot recover an RP absent from the candidate grid.**
The raw-marker regression below explicitly expands the grid to every SNP
gap in the disputed window. Unrestricted chromosome-wide raw RP discovery
is not enabled by this change to the production pipeline. The next
separate change would feed targeted raw candidate discoveries into the
same solver, preserving valid flanks and avoiding hard anchors in disputed
regions. Do not silently treat a positional shift caused by this prior as
new raw-SNP evidence.

## Regression and tests

The previously supplied Chr19 raw workbook covers a portion of the
chromosome. For the 225 complete SNPs in the established 51,136,844–
51,699,614 bp window, we aid the test with the known left and right
pair-state flanks (25 markers each), and leave the interior unknown.
This test uses the *existing* canonical chromosome-wide decoder and
its unchanged genotype cost (0.4); it is not a standalone model.
The candidate grid is explicitly all 224 interior raw marker gaps.

With the European-only map, the optimum has zero incompatible calls and
two crossover assignments on the female-map-oriented axis:

| Sibling | Conditional bracket |
|---|---:|
| Ray | 51,377,163–51,379,893 |
| Tom | 51,525,703–51,530,693 |

The fixed-cost decoder also finds two events in this expanded test grid
but selects different tied marker gaps. The map favors particular gaps;
it does not establish exact crossover coordinates or maternal identity.
There is no curated-reference target leakage into the recurrence.

Test commands:

```cmd
python -m pytest -q tests
set VP_BHERER_TEST_RAW=input\drt.xlsx
set VP_BHERER_EUR_MAP=maps\Refined_EUR_genetic_map_b37
python -m pytest -q tests/test_rp_priors.py
```

The raw regression is optional because private sibling genotype data
are not in version control. Tests also cover every autosomal map, cost
normalization, bracket overlap, missing-map fallback, exact tie
accounting, approximate large-family search, and a synthetic end-to-end
application/diagnostic CLI comparison.

Haldane does not model crossover interference or individual hotspot
variation. Map windows containing several feasible event positions
would need marginalization for calibrated posterior odds. Neither the
current objective nor this revision reports posterior confidence;
uncertainty and cousin evidence remain integral to final visual phasing.

The new code was tested using Python 3.12 and NumPy/pandas on this branch.
The pre-existing branch uses annotations requiring newer Python versions
than 3.8; this patch does not attempt a repository-wide 3.8 conversion.
