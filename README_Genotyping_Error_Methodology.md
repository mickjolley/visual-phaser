# Visual Phaser — genotyping error detection, repair and flagging

**Upstream:** [mickjolley/visual-phaser](https://github.com/mickjolley/visual-phaser), branch `main`  
**Reviewed:** 24 December 2026  
**Engine:** `Visual_Phaser.V1.4.py`  
**Revision:** [eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e](https://github.com/mickjolley/visual-phaser/commit/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e) (18 December 2026)

This is a source-code-based methodological description of the upstream implementation, not a proposal for a new algorithm. It focuses on the main Visual Phaser engine and its use of direct-to-consumer DNA data in sibling and cousin comparisons.

## 1. Summary

Visual Phaser addresses suspected genotyping errors primarily by smoothing **pairwise SNP match states**, rather than by correcting the individual SNP genotypes in the DNA files. Its underlying assumption is that an unexpected, isolated mismatch within a consistent stretch of matching DNA is more likely to be an assay error than a genuine interruption of inheritance.

There are two distinct mechanisms:

1. **Optional SNP-state repair** — an isolated inconsistent marker is reclassified using neighboring markers or the distance to the nearest other mismatch.
2. **Segment-level mismatch tolerance** — when constructing half-identical regions, the engine allows occasional mismatches, but terminates the segment when two mismatches occur sufficiently close together.

These mechanisms affect segment boundaries, reported cM lengths, chromosome maps and suggested recombination points. Neither establishes which individual has an erroneous genotype, nor what the correct nucleotide should be.

## 2. Input preparation and validation

The engine loads each configured DNA file, recognizes common raw DNA file layouts, extracts the chromosome, base-pair position, marker identifier (rsID) and two alleles, and sorts the data by position.

### 2.1 Marker filtering

The loader:

- Normalizes chromosome labels, including X as chromosome 23.
- Discards nonnumeric positions and rows whose two alleles are not in A, C, G, T or the configured phased no-call character.
- Keeps valid-looking genotypes without assigning a probability of correctness to them.
- Does not use vendor-specific call-quality scores, probe-level signal intensities or a per-marker genotyping-error model.

The default no-call character is `X`. Ordinary vendor no-calls such as `--` do not survive the core loader's allele filter with this default.

### 2.2 Coordinate and map checks

Before matching, `check_coordinate_consistency()` compares every pair of loaded individuals on shared rsIDs and chromosomes. It deduplicates the validation inputs, thins one sample deterministically (target approximately 20,000 markers), and compares the physical positions of the shared markers.

- Fewer than 100 shared markers produces an input problem.
- More than 1% of shared validation markers having different positions produces an input problem.
- Either problem causes the main program to print `[VP_INPUT_ERROR]` and exit with status 2.

This detects relative coordinate inconsistencies, not the absolute genome build. Two consistently Build 38 files could pass the check even though downstream maps and chromosome lengths assume GRCh37/hg19.

The engine also reports `[VP_MAP_WARNING]` for positions outside the genetic map's coverage. Segment lengths lying entirely outside the mapped range are not reported as valid cM values; partly overlapping segments may have underestimated lengths because interpolation clamps the out-of-range endpoint.

Missing chromosomes in a configured sibling or cousin cause the chromosome worker to print a message and skip that chromosome. These are data-validation warnings, **not** calls identifying erroneous nucleotides.

Sources: [loader and coordinate checks, lines 282–472][loader]; [main preflight, lines 1287–1378][preflight].

## 3. Initial SNP comparison

For each chromosome and each configured comparison pair, the engine creates an inner join on the three fields:

`(rsid, chromosome, position)`

Only mutually available markers are used in the pair's analysis. A marker missing from one file is not counted as a mismatch.

The unphased allele order is ignored. Each shared marker is assigned a state by `apply_conditions_vectorized()`:

| State | Meaning in the comparator | Example calls | Plot color |
|---|---|---|---|
| FIR | Both allele values match, allowing either order | AG vs GA | Limegreen |
| HIR | Not identical at both alleles, but ordinarily at least one allele is shared | AA vs AG | Yellow |
| NIR | Opposite homozygous calls | AA vs GG | Crimson |
| No data | No pairwise classification at a position in the combined display table | marker absent | Grey |

At an ordinary biallelic SNP, this distinguishes zero, one or two shared allele values. The implementation initializes every compared site as yellow, then overrides identical allele pairs, opposite homozygotes and phased no-calls. It does not explicitly verify allele overlap for every possible multiallelic genotype; for example, two heterozygous calls with disjoint allele sets would fall into its default yellow class.

**These are identity-by-state observations at individual SNPs, not proof that the alleles are identical by descent.** A biologically meaningful inheritance segment is inferred from a run of compatible markers.

### Phased no-calls

If the *first* allele of either input is the configured no-call character, the state is forced to limegreen for continuity. For example, XX vs AA is displayed as limegreen. The check does not explicitly test the second allele for this override.

This permits phased files with unknown alleles to be processed without introducing artificial breaks, but it also means green is not invariably positive evidence of a fully identical genotype. Such retained markers can contribute to segment SNP counts. This treatment occurs before the optional repair stage and applies even when `REPAIR_FILES = False`.

Source: [classification and pair merge, lines 370–385 and 698–717][classify].

## 4. Optional repair of the pairwise match states

The routine is `repair_files_optimized(dm, fir_snp_min, mm_dist)`, invoked separately for every pair on each chromosome if `REPAIR_FILES` is enabled (the supplied default is `True`).

The input is the merged pair's position-ordered match-state array. The routine modifies the `match` column only: it neither edits the original allele columns nor rewrites the input DNA files.

### 4.1 Repair A — an isolated non-FIR marker inside a FIR run

Let:

- `FIR_SNP_MIN = 75` by default;
- `firs = FIR_SNP_MIN // 2 = 37`.

For each eligible index `i` whose original state is crimson or yellow, the algorithm checks whether both of these surrounding slices contain only limegreen markers:

- Left: `[i - firs, i)`.
- Right: `[i + 1, i + firs)`.

Because Python's slice end is exclusive, the exact implementation checks **37 preceding markers and 36 following markers** at the default setting. The loop also excludes the first and last 38 positions of the array from this repair.

If both tests succeed, the marker is reclassified limegreen.

Example (G = FIR, Y = HIR, R = NIR):

```text
Before: G G G ... G G [Y or R] G G ... G G
After:  G G G ... G G    G     G G ... G G
```

Rationale: one apparent single-marker interruption inside a long fully identical region is suspicious. A genotype error may make one member of an otherwise identical pair appear heterozygous or oppositely homozygous.

Important implementation details:

- The neighbor masks are taken from the original state array. A newly repaired marker does not become supporting evidence for another repair in the same pass.
- The rule is based on marker count, not physical distance or genetic distance. The same number of surrounding markers can span very different distances on different chips or chromosomes.
- The algorithm corrects an isolated state, not a consecutive cluster of non-FIR markers.

### 4.2 Repair B — isolated NIR markers

After Repair A, the routine finds all remaining crimson markers. It computes the physical-distance threshold:

`D = MM_DIST × 1,000 bp`.

With `MM_DIST = 1000` (in kilobases), **D = 1,000,000 bp = 1 Mb**.

A crimson marker is treated as isolated if neither its nearest preceding crimson marker nor its nearest following crimson marker is within or exactly at D. A missing neighbor on one side does not prevent isolation.

- If isolated, the marker changes from crimson to yellow.
- If another crimson marker lies at a distance of D or less, it remains crimson.

For example, two otherwise isolated mismatches 1.2 Mb apart are individually converted to yellow. Two mismatches 0.8 Mb apart remain crimson. At exactly 1 Mb they also remain crimson.

This is a spatial test on the remaining mismatch positions, not a requirement for specifically yellow flanking markers. A solitary crimson marker anywhere in a pair's chromosome can be reclassified.

**Interpretation:** Repair B removes a plausible single-locus interruption from a potential HIR segment. It does not establish whether the locus truly shares an allele.

Source: [repair_files_optimized, lines 570–603][repair].

## 5. Segment scanning — a second layer of error tolerance

Whether or not optional repair is enabled, `scan_genomes_optimized()` scans the state array to infer longer segments. This is important when comparing a run with repair enabled against a supposedly “unrepaired” run.

### 5.1 HIR segment construction

A HIR candidate starts at either a yellow or limegreen marker. Both states contribute to its matching SNP count; HIR as exported therefore includes any FIR subregions.

On encountering a crimson marker:

1. The first mismatch is remembered without ending the HIR.
2. A later crimson marker less than D base pairs from the preceding crimson marker terminates the current HIR at the most recently recorded compatible position.
3. If the later mismatch is D or more away, it becomes the new remembered mismatch and the HIR continues.

Intervening matching markers do not clear the remembered mismatch. Tolerated crimson markers are not added to the matching SNP count. The first of the terminating pair can therefore lie within the reported HIR interval, since the endpoint follows the last compatible marker rather than being moved back before the first mismatch.

Note the strict boundary distinction:

| Separation of two remaining crimson markers | Repair B | HIR scanner |
|---|---|---|
| Less than 1 Mb | Preserve crimson | Terminate HIR at second mismatch |
| Exactly 1 Mb | Preserve crimson | Continue HIR |
| Greater than 1 Mb | Reclassify if each otherwise isolated | Continue HIR if not reclassified |

This is neither a maximum percentage error rate nor a maximum count of mismatches across an entire segment. The tolerance is local, defined by inter-mismatch physical spacing.

### 5.2 FIR segment construction

FIR candidates require a continuous run of limegreen states after optional repair. A yellow or crimson state ends the FIR. Unlike HIR, the scanner does not independently bridge isolated non-FIR states. The principal interruption tolerance for FIR is therefore Repair A and the phased no-call policy.

### 5.3 Segment acceptance

The genetic map is used to interpolate each interval's start and end cM coordinates; the difference is the estimated genetic length. The main thresholds are:

| Configuration | Default | Effect |
|---|---:|---|
| `REPAIR_FILES` | True | Enable both state-repair rules |
| `HIR_SNP_MIN` | 200 | HIR matching marker cutoff |
| `FIR_SNP_MIN` | 75 | FIR marker cutoff; also controls Repair A's flank size |
| `MM_DIST` | 1000 kb | Repair B and HIR mismatch spacing |
| `HIR_CUTOFF` | 7 cM | Autosomal HIR length cutoff |
| `FIR_CUTOFF` | 1 cM | Autosomal FIR length cutoff |
| `X_HIR_CUTOFF` | 15 cM | X chromosome HIR length cutoff |
| `X_FIR_CUTOFF` | 15 cM | X chromosome FIR length cutoff |
| `NO_CALL` | X | Phased unknown allele |

The code uses strict greater-than comparisons for both SNP counts and unrounded cM lengths. For the default autosomal thresholds, a segment needs at least 201 matching SNPs and more than 7 cM (HIR), or at least 76 green SNPs and more than 1 cM (FIR). Reported cM values are rounded to one decimal.

The scanner does not independently impose a minimum marker density or a maximum inter-marker gap. Long gaps in data can therefore affect confidence even when a segment meets the global SNP and cM cutoffs.

Sources: [scanner, lines 474–568][scan]; [default configuration, lines 153–199][config].

## 6. What is flagged or visible to the user?

After pairwise segment extraction, the engine combines the pairwise state arrays into a chromosome display table. Missing entries are grey if an outer merge is used. The graphical output aggregates markers into bins according to the selected resolution.

The upper SNP-state plot uses priority rules: any remaining crimson in a bin makes the bin crimson; otherwise yellow or limegreen can be selected based on counts relative to grey. This is not a vote about an individual's genotype. It is a display aggregation within a single comparison.

The lower plot overlays accepted HIR (blue) and FIR (orange) segments. No accepted segment is represented by the background rather than a separate claim that every SNP is NIR.

Consequently, a crimson SNP-level bin inside a blue HIR bar is possible and can represent a tolerated mismatch.

What the engine records:

| Event | Treatment visible to the user |
|---|---|
| Isolated NIR/HIR inside FIR flanks | Blended into the green state; no individual repair marker |
| Isolated NIR | Blended into yellow; no individual repair marker |
| Remaining opposite homozygotes | Potential crimson bins in the SNP plot |
| Closely spaced NIRs | Can end an HIR; remain crimson unless handled by Repair A |
| Unknown phased allele | Often rendered green for continuity, not marked as a repair |
| Coordinate inconsistency | Input-error message; run stops |
| Out-of-map positions | Map warning |
| Missing chromosome | Skip message |

With `SAVE_SEG_FILES = True`, the program saves segment-level CSV and JSON alongside the workbook, plus a HIR-only DNA Painter CSV. The full tables include pair, segment type, chromosome, base-pair endpoints, SNP count and cM. The JSON records relevant settings including `repair_files` and `mm_dist`.

**There is no dedicated SNP-error report** in this revision of the core engine: no list of the rsIDs repaired, original versus replacement match states, repair reason, estimated genotype error probability, or inferred erroneous tester. The maps show the post-repair state when repair is enabled.

Sources: [plot generation, lines 605–664][plot]; [pair table and plotting workflow, lines 698–767][pipeline]; [segment export, lines 1197–1271][export]; [JSON parameters, lines 1482–1492][params].

## 7. Recombination points and multiple siblings

In normal sibling mode, the engine creates all unordered sibling pairs. Cousin mode instead compares the cousins against the siblings from an existing workbook. Each pair is repaired and scanned independently.

For sibling pairs, automatic recombination-point detection looks for changes in the plotted segment bars. `do_arp_main()` pools those candidate boundaries, sorts them, and suppresses nearby boundaries within the configured image-space tolerance. The default `ARP_TOLERANCE` is 5, multiplied by `RESOLUTION`.

When automatic assignment is enabled and more than two siblings are present, it counts sibling names involved in pairwise transitions near a retained boundary and assigns the most frequently occurring name.

This uses multiple sibling comparisons to help identify a likely crossover location and sibling assignment. **It does not use those comparisons to identify or correct the underlying erroneous SNP calls.** There is no joint three-sibling Mendelian consistency check or across-pair genotype-error vote in the main engine.

The distinction matters: smoothing an apparent short segment can avoid an erroneous crossover suggestion, but can also hide a real short inheritance transition. A reported crossover is inferred from segment-bar transitions, not directly observed.

Sources: [pair selection, lines 1341–1355][pairs]; [recombination detection, lines 645–652][rp]; [boundary consolidation and assignment, lines 1045–1087][arp].

## 8. Practical interpretation and limitations

A genotyping-error hypothesis is biologically reasonable when an isolated incompatible site interrupts a long and otherwise coherent inherited segment. But an unexpected match state can also be caused by missing data, strand-orientation problems, platform differences, genuine variation, short real inheritance regions or coincidental identity by state. These rules have no formal model distinguishing these explanations.

The current approach deliberately prioritizes smooth, interpretable chromosome maps. It is not a calibrated statistical test of genotyping error and has no error-probability threshold.

Other points to consider:

- Neither comparison contestant is identified as the erroneous tester.
- The engine does not infer the corrected allele or write a repaired raw genotype file.
- The repair algorithm does not look at the same SNP across all sibling and cousin pairs together.
- Reclassified markers influence later segment selection and SNP counts; no separate imputed/observed marker count is retained.
- SNP density varies by chip, and marker counts and physical distance are not interchangeable.
- Setting `REPAIR_FILES = False` does not disable the HIR scan's mismatch tolerance or the no-call override.
- The VCF reader is not a genotype-quality filter. It reads the first sample when present, decodes GT, and can substitute reference or previously decoded allele values for missing GT alleles; it does not use genotype-quality fields to assess call reliability.
- The separate `phased files/Phased_Kit_Maker_V8.py` utility infers alleles from a child/reference-parent comparison and outputs a configured unknown character when certain rules cannot assign an allele. That is a distinct phasing step, not the main engine's error-repair routine.

## 9. Suggested diagnostic workflow

To examine the effect of the existing repair logic on a visual-phasing project:

1. Preserve the raw test files and the manually annotated workbook.
2. Run the same configuration twice with distinct output names or working directories: first `REPAIR_FILES = False`, then `True`. If adding cousins, work on separate copies of the same starting workbook.
3. Keep the genetic map, SNP thresholds, cM cutoffs, comparison pairs and resolution identical.
4. Compare the two full segment CSV files by pair, chromosome and type. Examine changed endpoints, newly joined segments, changes in marker counts and changes in FIR intervals.
5. Inspect any changed recombination boundaries in the maps. A newly merged HIR or FIR is evidence of the effect of smoothing, not proof that a laboratory error was present.
6. Verify suspicious loci against raw SNP calls and independent sibling/cousin comparisons where possible.

For finer diagnostics, a future extension could save a per-marker audit table with the pair, chromosome, rsID, position, both original genotypes, state before and after repair, rule, neighboring-marker counts and mismatch distances. A separate across-pair algorithm could then use known local sibling inheritance constraints to help identify which tester may carry an erroneous call. That would be a new feature; the current main branch does not implement it.

## 10. Verification of this review

The exact upstream revision was retrieved and inspected. In addition to reading the source, small synthetic examples were run directly through the unmodified classifier, repair function and scanner:

| Synthetic case | Observed result |
|---|---|
| AG vs GA | Limegreen |
| AA vs AG | Yellow |
| AA vs GG | Crimson |
| XX vs AA (first-allele no-call) | Limegreen |
| AX vs GG (second-allele no-call only) | Yellow |
| One yellow or crimson with 40 green markers on each side | Reclassified limegreen |
| One crimson surrounded by yellow | Reclassified yellow |
| Two remaining crimson markers 999,999 bp apart | Both kept crimson; HIR scan split |
| Two remaining crimson markers exactly 1,000,000 bp apart | Both kept crimson; HIR scan continued |
| Two otherwise isolated crimson markers 1,000,001 bp apart | Both reclassified yellow; unrepaired HIR scan also continued |

The scanner checks used an artificial linear genetic map and enough matching markers to pass the ordinary length and SNP cutoffs. They establish the behavior of the specified rules, not their accuracy on real genotype data.

The repository's available automated tests address coordinate-system consistency and genetic-map coverage. The full pytest suite was not run because pytest was unavailable in the review environment. No personal DNA files were used, and no upstream code was changed.

## Source references

All implementation references below are pinned to the reviewed revision.

- [Core engine][engine]
- [Configuration][config]
- [Repository genome-build tests][tests]
- [Phased Kit Maker][phased]
- [Upstream README][upstreamreadme]

[engine]: https://github.com/mickjolley/visual-phaser/blob/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e/Visual_Phaser.V1.4.py
[loader]: https://github.com/mickjolley/visual-phaser/blob/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e/Visual_Phaser.V1.4.py#L282-L472
[preflight]: https://github.com/mickjolley/visual-phaser/blob/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e/Visual_Phaser.V1.4.py#L1287-L1378
[classify]: https://github.com/mickjolley/visual-phaser/blob/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e/Visual_Phaser.V1.4.py#L370-L385
[repair]: https://github.com/mickjolley/visual-phaser/blob/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e/Visual_Phaser.V1.4.py#L570-L603
[scan]: https://github.com/mickjolley/visual-phaser/blob/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e/Visual_Phaser.V1.4.py#L474-L568
[config]: https://github.com/mickjolley/visual-phaser/blob/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e/VP_configV1.py#L153-L199
[plot]: https://github.com/mickjolley/visual-phaser/blob/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e/Visual_Phaser.V1.4.py#L605-L664
[pipeline]: https://github.com/mickjolley/visual-phaser/blob/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e/Visual_Phaser.V1.4.py#L698-L767
[export]: https://github.com/mickjolley/visual-phaser/blob/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e/Visual_Phaser.V1.4.py#L1197-L1271
[params]: https://github.com/mickjolley/visual-phaser/blob/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e/Visual_Phaser.V1.4.py#L1482-L1492
[pairs]: https://github.com/mickjolley/visual-phaser/blob/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e/Visual_Phaser.V1.4.py#L1341-L1355
[rp]: https://github.com/mickjolley/visual-phaser/blob/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e/Visual_Phaser.V1.4.py#L645-L652
[arp]: https://github.com/mickjolley/visual-phaser/blob/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e/Visual_Phaser.V1.4.py#L1045-L1087
[tests]: https://github.com/mickjolley/visual-phaser/blob/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e/tests/test_genome_build.py
[phased]: https://github.com/mickjolley/visual-phaser/blob/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e/phased%20files/Phased_Kit_Maker_V8.py#L35-L63
[upstreamreadme]: https://github.com/mickjolley/visual-phaser/blob/eab7d66e41a47a2d242cadeb34ba0e92e6ffbb8e/README.md
