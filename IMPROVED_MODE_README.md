# Improved recombination-point inference

Implementation guide for Visual Phaser V1.3.3, reviewed 20 December 2026.

`RP_SET_RULES = 'improved'` selects a chromosome-wide inheritance analysis for
automatic sibling recombination points (RPs). The GUI and command-line application
use the same implementation as the latest inference experiments. Earlier local
grouping and quality rules propose candidates; a joint inheritance path determines
the final RP positions, sibling assignments and lower graphic bands.

The method is experimental. It produces internally consistent inheritance
hypotheses and has substantially improved agreement with the reviewed family
workbook, but remaining disagreements prevent claiming that it is generally more
accurate than legacy mode. The parameter values below include provisional
engineering choices, not just established genetic results.

## Selecting the mode

In the configuration selected by the GUI:

```python
AUTO_REC_PNTS = True
AUTO_RP_ASSIGN = True
RP_SET_RULES = 'improved'

# Independent choice: handling of unknown SNP calls during comparison/scanning.
UNKNOWN_SNPS = 'legacy'  # Or 'improved' to test unknown-aware scanning.
```

The distributed configuration and configurations without `RP_SET_RULES` use
`'legacy'`. Selecting improved RP rules does not implicitly change
`UNKNOWN_SNPS`, `REPAIR_FILES` or the segment-reporting thresholds.

The application uses this model for sibling reference workbooks on autosomes.
X retains its existing processing. Appending cousins preserves the reference
workbook's saved RP layout and sibling graphics. With `AUTO_REC_PNTS = False`,
the chromosome-wide pass is skipped. With `AUTO_RP_ASSIGN = False`, inferred
positions remain but automatic sibling labels are omitted.

See also the shorter [joint-inference guide](JOINT_INFERENCE_README.md),
[general recombination discussion](RECOMBINATION_README.md), and
[revision notes](REVISION_1_3_3.md).

## Concept: infer inheritance jointly, then draw it

For a full sibling, represent inheritance at a location with two bits: which
homolog came from one parent, and which came from the other. For siblings `i`
and `j`, the number of shared parental homologs is:

```text
sharing(i, j) = [parent1_bit(i) == parent1_bit(j)]
              + [parent2_bit(i) == parent2_bit(j)]

0 -> NIR, 1 -> HIR, 2 -> FIR
```

All sibling comparisons must be explainable by one set of these bits. For three
siblings, three simultaneous HIR inheritance relationships cannot satisfy this
model: three binary pairs cannot all be at Hamming distance one. Checking each
pair independently would miss that contradiction. For four or more siblings,
the implementation checks the entire family, rather than relying only on
three-sibling examples.

For a fully observed three-sibling inheritance interval, the allowed sets of
pairwise states, in any pair order, are:

| Pairwise inheritance states | Interpretation |
| --- | --- |
| FIR, FIR, FIR | All three carry the same two parental homologs |
| FIR, HIR, HIR | Two share both homologs; the third shares one with them |
| FIR, NIR, NIR | Two share both homologs; the third carries the opposite two |
| HIR, HIR, NIR | Two are opposite; the third shares one homolog with each |

A single parental switch in one child changes that child's sharing count with
every other sibling by one. Transitions from FIR directly to NIR require more
than one switch or unresolved intervening structure; they are not a one-switch
event. The model can represent multiple switches instead of treating a manual
single-crossover simplification as an absolute biological prohibition.

This is an inference about **identity by descent (IBD)** relative to the parents.
Raw SNP comparisons measure **identity by state (IBS)**. Green, yellow or red
markers are observations that can include chance agreement, errors and missing
calls. Raw SNP patterns resembling all-HIR are therefore not themselves
mathematically impossible. The consistency restriction applies to the decoded
inheritance interpretation. The distinction between shared allelic states and
shared ancestry is fundamental to IBD analysis. [Thompson, 2013](https://doi.org/10.1534/genetics.112.148825)

The model assumes the usual full-sibling autosomal setting. It does not explicitly
model parental relatedness, endogamy, copy-number variation, mutation or gene
conversion. The two parents are anonymous: their bit labels do not establish
maternal/paternal identity or identify named grandparents. Fixing the first
sibling's bits to zero removes redundant labeling, not biological possibilities.

An RP is a selected change in a child's transmitted parental homolog. Multiple
parental switches can occur at one candidate coordinate; the implementation does
not prohibit them simply because one crossover would be a simpler explanation.

## Difference from legacy

| Aspect | `legacy` | `improved` |
| --- | --- | --- |
| Final RP selection | Existing local selector and assignment behavior | Whole-chromosome path over candidates proposed by local rules |
| Relationship between comparisons | Existing pairwise/local evidence | One inheritance vector explains all sibling comparisons in every decoded interval |
| Later evidence | No chromosome-wide inheritance optimization | Evidence to the right can change an earlier decision through traceback |
| SNP evidence used by the global model | No global genotype objective | Cached, unrepaired genotypes contribute per-kit incompatibility costs |
| Uncertain NIR/HIR placement | Existing placement behavior | Qualified unsupported bridges can become one midpoint RP with saved bounds |
| Repaired FIR islands | Existing scanner interpretation | Raw support and marker density are reviewed before an island can anchor inheritance |
| Lower segment bands | Existing scanner-derived display | Entire covered band is redrawn from the selected joint path |
| Reported segment tables | Existing scanner output | Same scanner output for the same scanning settings; provenance comments explain reviewed FIR evidence |
| Ambiguity | Existing assignment behavior | Selected explanation plus equal-cost alternatives and uncertainty metadata |
| Missing mode setting | Legacy | Explicit opt-in required |

The shared classifier, repair routine and scanner still run first. Improved RP
inference does not rewrite the DNA files or replace those algorithms. It can
disagree with scanner tables, because a reported pairwise segment and the best
joint inheritance explanation answer different questions.

## Order of analysis: from a09 to the current GUI workflow

The a09 approach introduced the chromosome-wide path and consistent inferred
bands. Subsequent revisions added stricter rendering checks, uncertainty
midpoints, FIR provenance/density review and shared GUI integration. The sequence
below describes the **current implementation**, rather than suggesting that all
these later checks existed in a09.

In manual visual phasing, one can start at the left end or an informative FIR
segment and extend assignments. The GEDmatch tutorial describes comparing all
sibling pairs and identifying the sibling common to changing comparisons.
[GEDmatch: Visual Phasing Part 1](https://www.gedmatch.com/education/visual-phasing-part-1-setup/)

The automated pass does not commit to one initial FIR segment. It scores paths
from the first observed evidence toward the right, retaining competing histories,
then traces the best complete path backward. Each chromosome is independent.

1. **Load and prepare the chromosome.** Reuse cached sibling DNA and the existing
   genetic map. Preserve unrepaired genotypes for independent inference evidence.
   The evidence domain follows observed coverage; the analysis does not invent
   informative markers at zero or at the chromosome's nominal end.
2. **Compare every sibling pair.** Classify SNP comparisons, apply the selected
   unknown-call behavior, run optional legacy repair, and scan for HIR/FIR using
   the configured SNP and cM thresholds. These results supply the segment tables.
3. **Build genomic RP evidence.** Use exact genomic segment endpoints, observed
   opposite-homozygous mismatch clusters and coverage boundaries. RP evidence is
   independent of the image's pixel bins. Apply the short-excursion checks and
   directed-transition grouping rules to propose candidate boundaries.
4. **Apply recorded local quality reviews.** Use the sparse-mismatch and
   marginal-FIR reviews described below to prepare a copy of the observations.
   Preserve the original observation audit.
5. **Prepare raw genotype evidence.** Join cached chromosome calls by physical
   position. Mask repeated positions within a kit, partial no-calls and loci with
   more than two observed alleles for this biallelic model. Missing values have
   no genotype mismatch cost. The source files remain unchanged.
6. **Annotate FIR provenance and NIR support.** Measure unrepaired FIR support,
   spacing and density; qualify sparse repair-dependent islands. Identify raw
   opposite-homozygous clusters that can support NIR anchors. A black band alone
   does not establish NIR.
7. **Construct candidate cells and anchors.** The normal workflow uses retained
   local RP groups as the candidate grid. All overlapping source observations
   still contribute over their actual physical spans. In each cell, the uniquely
   longest jointly consistent observation pattern becomes an anchor. Unsupported
   NIR and softened FIR entries cannot impose those hard constraints. Tied
   longest patterns remain soft evidence.
8. **Run the forward inheritance search.** Score candidate inheritance states
   against interval observations and raw genotypes, adding costs for parental
   homolog switches. For exact search, all initial states have equal starting
   cost. Retain the best prefix reaching each state, rather than committing to
   the locally best sibling at each boundary.
9. **Trace back and examine alternatives.** Select a best complete path. Backward
   scores expose equally optimal state and crossover explanations, including
   alternatives with no event at a candidate. Later evidence can therefore
   change the selected interpretation of earlier conflicting intervals.
10. **Review uncertain NIR/HIR bridges and decode again if needed.** Where the
    qualified rule admits one crossover between two uncertain bounds, replace
    those candidate edges with a physical midpoint, weaken only the directional
    observations in that gap, and repeat inference. Raw genotypes remain active.
11. **Generate final events, labels and geometry.** Use the decoded events for
    RP columns and sibling assignments. Save ambiguity and midpoint bounds in
    comments. Derive column widths and ruler placement from the selected cM/BP
    display transform.
12. **Render, audit and save.** Rebuild the whole covered lower segment band from
    the chosen path. Preserve the SNP graphic and genuine coverage gaps. Reopen
    the serialized PNGs and check the sibling bands jointly at every modeled
    pixel before publishing the workbook and diagnostic sidecar.

The search can only choose among permitted candidate locations, including a
midpoint introduced by the bridge rule. A missed candidate is not automatically
recovered by global optimization. The diagnostic CLI also offers an `observed`
grid containing all observation boundaries; this can recover candidates but can
also introduce false events, and is not the normal GUI grid.

## Search objective, anchors and uncertainty

The path minimizes a sum of interval disagreement, raw genotype incompatibility
and crossover costs, subject to valid inheritance states and the selected
anchors. This uses dynamic programming in the spirit of multipoint inheritance
analysis; it is not an implementation of a published, fitted likelihood model.
Multipoint linkage analysis provides the methodological precedent for combining
many linked loci rather than deciding each independently.
[Lander and Green, 1987](https://doi.org/10.1073/pnas.84.8.2363)

Current internal `InferenceCosts` defaults are:

| Component | Cost | Meaning |
| --- | ---: | --- |
| Parental homolog switch | 1.0 | Penalizes an additional crossover in the selected path |
| FIR disagreement | 4.0 | Stronger positive segment evidence |
| HIR disagreement | 0.5 | Positive HIR evidence |
| NIR disagreement | 0.05 | Weaker black/absence-of-accepted-HIR evidence |
| Raw genotype incompatibility | 0.4 | Per called kit/site discrepancy under the best compatible founder alleles |
| Interval normalization | 750,000 bp | Converts observation duration to score units |

For each SNP, the genotype term considers possible biallelic founder allele
configurations and minimizes the number of incompatible called kit genotypes.
This avoids counting one kit's error independently in every pair containing that
kit. Pairwise interval evidence still contributes separately; the complete
objective is not a calibrated independent-observation likelihood.

Interval weights use **physical duration**, not mapped cM. The internal
750,000-bp normalization is a separate constant from configuration
`ARP_TOLERANCE`; changing the latter does not change the former. Softened FIR
uses the HIR disagreement weight multiplied by capped relative marker density.

Exact search covers two through six siblings, with `4^(n-1)` canonical states
(1,024 for six). The normal visual-phasing application expects at least three
siblings. Seven through thirty use a bounded beam, default width 64, with local
neighbors and observation-fitting seeds. The result explicitly identifies this
approximate search. Equal-cost alternatives then refer to the searched paths;
paths discarded by the beam may have been better or tied.

`state_ambiguous`, `assignment_ambiguous`, `possible_siblings` and
`possible_event_counts` report alternative optimal explanations. A displayed
name is the selected explanation, not proof of a unique biological assignment.
Even a unique optimum can be wrong when the observations, anchors, candidate
grid or costs are wrong. Scores and score differences are not probabilities or
confidence intervals.

## Quality and placement rules

### Positive FIR boundaries

Supported FIR transitions provide precise observed segment boundaries and are
protected from the NIR/HIR midpoint rule. Nearby transitions are not merged
solely because they lie within `ARP_TOLERANCE`. Distinct supported transitions
in one pair, or jointly required separate crossovers, can remain separate.

An observed FIR endpoint is still limited by marker spacing, genotyping and the
scanner's interpretation. In particular, a repair-created FIR is not necessarily
equivalent evidence to an independently supported unrepaired FIR.

### Uncertain NIR/HIR bridges

A bridge can replace two boundaries with one midpoint only when the reviewed
flanks admit exactly one sibling's single crossover, the necessary flanking
NIR has positive raw support, the gap has complete pair coverage, no pair has
a supporting NIR cluster inside it, and no internal candidate must be retained.
The rule preserves observed FIR transitions and positive raw FIR evidence.
Unchanged FIR relationships among additional siblings do not prevent review of
the changing relationships.

Placement is `(start_bp + end_bp + 1) // 2`: a **physical midpoint**. It is a
display and uncertainty convention, not a maximum-likelihood crossover estimate
or a genetic-map midpoint. The bounds and decoded outcome are recorded. On the
reviewed chr8 example, 90,607,469–92,044,528 bp gives 91,325,999 bp, assigned to
Tom by the selected path. Adjacent supported events remain separate.

### Raw-supported versus repair-dependent FIR

For each observed FIR span, record called/equal/nonidentical raw SNP counts,
longest unrepaired equal run, maximum called-marker gap and called-marker
density relative to equally wide flanking windows. A direct raw run must pass
both configured FIR reporting thresholds strictly.

A FIR island is softened only when all these conditions hold:

- No unrepaired equal run independently passes both FIR thresholds, and there
  are actual nonidentical called SNPs that distinguish the repaired evidence.
- Relative called-marker density is below the internal threshold **0.5**.
- Both complete joint flanks agree, are inheritance-consistent, and describe a
  returning island rather than a supported net inheritance change.
- Each NIR relationship in those flanks has at least two raw opposite-homozygous
  markers on each side.
- All required pairwise coverage is present through the island.

The global path can still retain a softened island. Directly supported FIR,
dense repaired islands, incomplete coverage or different flanks do not qualify
for this relaxation. The 0.5 density threshold is provisional.

In the reviewed chr15 28,267,700–29,339,209-bp island, repair changed one yellow
marker into green: 96 raw equal markers became a 97-marker apparent FIR. The
longest raw equal run was 57, below the configured 75-marker threshold, and
relative density was approximately 0.371. Quality-aware inference removed the
two extra Ray events there. The original scanner table remains available with
a provenance comment; its numerical values are not silently replaced.

### Earlier local candidate guards

These continue to act before the global pass:

| Guard | Requirements and limits |
| --- | --- |
| Short HIR hole inside FIR | An independent path of positive FIR comparisons through other siblings must contradict the hole; no NIR or UNKNOWN interval is overwritten |
| Sparse returning NIR excursion | Exactly two mismatch loci in the affected comparisons, a mismatch fraction at most 0.01, more than `HIR_SNP_MIN` total support, compatible inverse transitions and joint flanks |
| Marginal FIR followed by an invalid joint interval | FIR length above the cutoff but at most 1.1 times it; invalid interval at most twice that cutoff; the net transition must identify one sibling |
| Rapid same-sibling FIR/HIR reversals | Three synchronized candidate transitions in all affected comparisons, unaffected comparisons remaining FIR, overlapping marginal FIR islands and one net child switch; Bhérer map span at most 0.5 cM |

For the last guard, marginal island SNP support is at most
`FIR_SNP_MIN + max(1, ceil(0.10 * FIR_SNP_MIN))`. Missing map/support information
retains candidates with a review note. None of these rules is a universal
minimum segment length or a ban on close crossovers. Their cutoffs are
provisional and their decisions remain inspectable.

## Configuration values: units, purpose and evidence

These are the current distributed defaults, not claimed optima:

| Setting | Default | Role and consequences |
| --- | --- | --- |
| `RP_SET_RULES` | `'legacy'` | Selects RP inference; `'improved'` enables the workflow described here |
| `UNKNOWN_SNPS` | `'legacy'` | Independent no-call handling; `'improved'` treats partial no-calls as UNKNOWN and excludes them from repair/scanner support and endpoint extension |
| `ARP_TOLERANCE` | 750 **kb** | Physical association distance for candidate transitions; not a mandatory merge, SNP error radius or minimum crossover spacing |
| `MM_DIST` | 1000 **kb** | Mismatch-neighbor distance used in repair, HIR termination and NIR-support clustering |
| `HIR_SNP_MIN` | 200 | Scanner HIR support must be strictly greater: at least 201 counted SNPs |
| `FIR_SNP_MIN` | 75 | Scanner FIR support must be strictly greater: at least 76 counted SNPs; also influences legacy repair windows |
| `HIR_CUTOFF` | 7 **cM** | Reported HIR run must exceed this mapped genetic length; does not suppress short HIR inferred in the lower band |
| `FIR_CUTOFF` | 1 **cM** | Reported FIR run must exceed this length; affects which FIR candidates enter subsequent analysis |
| `REPAIR_FILES` | `True` | Enables inherited isolated-marker smoothing before scanning; provenance review compares with unrepaired calls |
| `AUTO_REC_PNTS` | `True` | Enables automatic RP selection |
| `AUTO_RP_ASSIGN` | `True` | Enables labels on selected events |
| `LINEAR_CHROMOSOME` | `False` | `False`: BP-linear; `True`: cM-linear; `'lmo'`: legacy marker order with Mb labels; does not select a different inheritance model |
| `RESOLUTION` | 1 | Graphic sampling/width setting; RP evidence is constructed from genomic coordinates rather than image-bin edges |

The inherited `MM_DIST` behavior has an important boundary detail:

- The scanner terminates an HIR when successive mismatches are **strictly
  closer than** `MM_DIST * 1000` bp. NIR-support clustering also uses strict `<`.
- Isolated-crimson repair considers another crimson marker a neighbor at
  **less than or equal to** that distance. Equality can therefore protect a
  marker from repair without joining a supporting NIR cluster.

Increasing `MM_DIST` can preserve more red markers from isolated-error repair
and allow more distant mismatch pairs to interrupt HIR. Reducing it can do the
reverse. It is a mismatch-processing parameter, not an independent estimate of
crossover-location uncertainty.

With `FIR_SNP_MIN = 75`, the inherited green smoothing uses 37 preceding and
36 following green markers around an isolated yellow/crimson marker. It has no
physical-gap test at that step. This explains why a sparse region can acquire
an apparently convincing repaired FIR and why the new provenance check matters.

The scanner's HIR represents a run sharing at least one allele, including FIR.
Overlaying FIR can leave a short exclusive blue piece from a longer accepted
HIR run. Improved inferred HIR can also be shorter than 7 cM. Consequently, a
short blue graphic is not by itself evidence that `HIR_CUTOFF` was ignored.

### Why these values, and what the literature supports

**750 kb is a practical candidate-association default.** It was chosen during
review to accommodate nearby uncertain pairwise transitions. It is not a
theoretically optimal value, and the physical interval corresponding to a given
recombination probability varies by location and transmitting parent.
Bhérer et al. provide population maps that demonstrate this local and
sex-specific variation. [Bhérer, Campbell and Auton, 2017](https://doi.org/10.1038/ncomms14994)

**The map is context, not an adaptive tolerance implementation.** The pinned
build-37 maps in [minmap/bherer2017](minmap/bherer2017/README.md) supply
sex-averaged separation diagnostics and the particular 0.5-cM candidate guard
above. They do not currently turn `ARP_TOLERANCE` into a location-dependent cM
threshold or replace the existing `minmap/min_map.txt` scanner/display map.
Female/male maps describe the transmitting parent's meiosis, not the tested
child's sex. Map resolution does not establish an individual's exact crossover.
[Authors' map repository](https://github.com/cbherer/Bherer_etal_SexualDimorphismRecombination)

**Close repeated crossovers deserve scrutiny, not automatic deletion.** Human
crossover interference and the difficulty of distinguishing tight recombinants
from genotyping errors support reviewing rapid reversals. They do not establish
a universal 750-kb or 0.5-cM exclusion zone. The current objective does not fit an
interference distribution or a sex-specific crossover process.
[Housworth and Stahl, 2003](https://doi.org/10.1086/376610)

**Marker density, errors and genetic length all matter.** The hap-IBD paper
discusses allowing short discordant gaps and requiring marker support to reduce
problems in low-density regions. This supports considering spacing and support
alongside genetic length. Its phased-haplotype IBD algorithm is different from
this unphased sibling implementation; its defaults cannot validate our 200/75
SNP thresholds, 1000-kb mismatch distance or 0.5 density ratio.
[Zhou, Browning and Browning, 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7118582/)

**The exact numerical choices remain to be calibrated.** No cited publication
establishes this application's combined defaults as optimal. The 200/75-marker,
7/1-cM and 1000-kb scanner settings are inherited operational choices; the local
quality thresholds and inference weights are development heuristics motivated
by reviewed failures. They require independent validation, especially across
test platforms, marker densities and larger families.

## Modules and responsibilities

| Module | Place in the flow |
| --- | --- |
| [VP_Config_GUI.py](VP_Config_GUI.py) | Loads/saves configuration and launches the newest engine; exposes the mode selection |
| [Visual_Phaser.V1.3.3.py](Visual_Phaser.V1.3.3.py) | Application orchestration, pairwise classification/repair/scanning, chromosome workers, inference dispatch and normal workbook output |
| [vp_rp_evidence.py](vp_rp_evidence.py) | Exact genomic evidence, mismatch clusters, coverage boundaries and independently supported short FIR-excursion reconciliation |
| [vp_recombination.py](vp_recombination.py) | Directed transition association, parity/inheritance consistency, local candidate assignments, map context, suspect-cluster guard and decisions JSON writing |
| [vp_rp_quality.py](vp_rp_quality.py) | Sparse returning mismatch and marginal-FIR/invalid-interval candidate reviews |
| [vp_rp_pipeline.py](vp_rp_pipeline.py) | Shared GUI/application/CLI pipeline: raw genotype preparation, recorded quality adjustments, annotations, decoding, midpoint re-decoding and final label metadata |
| [vp_fir_quality.py](vp_fir_quality.py) | Unrepaired FIR provenance, density/spacing review, softening policy and workbook provenance comments |
| [vp_joint_inference.py](vp_joint_inference.py) | Inheritance states, NIR-support annotation, observation/genotype scoring, exact/beam search, traceback and tied alternatives |
| [vp_rp_uncertainty.py](vp_rp_uncertainty.py) | Qualified unsupported-NIR bridge review and midpoint candidate replacement |
| [vp_graphics.py](vp_graphics.py) | Shared coordinate transforms, coverage rendering, inferred lower bands and serialized-image inheritance checks |
| [vp_workbook.py](vp_workbook.py) | Workbook creation, saved layout metadata and geometry used by reference/cousin workflows |
| [tools/infer_rp_chromosomes.py](tools/infer_rp_chromosomes.py) | Diagnostic entry point using the shared pipeline; compares reference events after decoding and writes review artifacts |
| [tools/render_inferred_hir.py](tools/render_inferred_hir.py) | Separate rendering tool for existing inference-review workbooks; normal GUI output now renders inferred bands directly |

The inference does not read curated reference labels to choose its path. Cousin
matches, prior manually phased grandparent tracks and GEDmatch screenshots are
not automatic inputs to the global decoder. They have motivated reviews and
provide external checks, but the current implementation must not be described
as integrating cousin inheritance evidence.

## Workbook interpretation and diagnostics

The upper band retains SNP evidence. The lower band depicts the selected
inheritance path: **orange FIR, blue HIR, black NIR** in covered regions, and grey
for missing coverage. Coverage gaps remain visible, including internal gaps;
display begins at the covered region rather than adding a leading zero-origin
blank region. Inferred colors are hypotheses, including where alternatives tie.

Repainting the entire lower band matters: leaving old scanner blue beneath
selected inferred blue previously allowed an apparently all-HIR graphic even
when the inference JSON was consistent. The publisher now checks the actual
serialized images jointly. Internal consistency is a necessary display check,
not validation that the chosen state is biologically correct.

Column widths, RP positions and the ruler use the same display transform in
BP-linear or cM-linear mode. A physical midpoint RP can therefore appear away
from the visual center of its bounds in cM-linear mode.

### Legacy marker-order display

```python
LINEAR_CHROMOSOME = 'lmo'
```

This third display option spaces distinct positions in the chromosome's merged
master marker table equally. Physical positions between markers are interpolated
on that axis. Sparse regions, including centromeric marker gaps, compress;
dense regions expand. The ruler and row-2 RP labels show **Mb**, with unequal
physical increments along the marker-order ruler. `G1` identifies this as LMO.

The marker axis is saved in the workbook and reused when cousins are appended,
even if their marker set differs. Cousin appends must select the same display
mode as the reference. RP inference, assignments and segment thresholds are
independent of this display choice. `CHROM_TRUE_SIZE`, if enabled in LMO, adjusts
the overall width by physical chromosome span as in BP mode.

LMO restores the legacy style of non-linear physical spacing; it is not a
pixel-identical reconstruction of an old workbook. It uses distinct master-table
positions with continuous interpolation, while historical graphics used bins of
marker rows. Old manual column adjustments and different input/merge choices
can also change the appearance. Gaps occupy marker steps rather than their full
physical width; no centromere coordinates are deleted from the data.

The normal `<workbook_name>_rp_decisions.json` contains:

| Key | Interpretation |
| --- | --- |
| `algorithm` | `chromosome_wide_inference` when the global sibling pass supplies the output |
| `chromosomes` | Earlier local candidate decisions retained for inspection; these are not the final RP list in improved mode |
| `joint_interval_audits` | Original interval evidence before global inference |
| `chromosome_inferences` | Final intervals, selected events, alternatives, candidate grid, raw support and applied quality reviews |
| `rendered_inheritance_audits` | Checks of actual saved lower-band pixels |

Within each inference, inspect `events`, `fir_evidence_reviews`,
`uncertain_transition_reviews`, `nir_support_intervals` and
`applied_quality_reviews`. Workbook RP comments expose selected-event ambiguity
and midpoint bounds; FIR table comments explain provenance decisions. Scanner
tables retain their original meaning and thresholds.

One physical RP column can contain more than one parental crossover. A sibling
switching both parental homologs is labeled once at that coordinate, while the
diagnostic event list retains both changes. Count physical boundaries and
individual crossover events separately when comparing results.

## Validation performed

### Automated regression suite

The latest integration run completed **233 tests: 233 passed**, in 194.39 seconds:

```powershell
python -m pytest -q
```

This count covers the repository suite, not 233 independent biological families.
The relevant tests exercise:

| Test file | What it validates |
| --- | --- |
| [test_joint_inference.py](tests/test_joint_inference.py) | Valid family states, future evidence changing earlier interpretations, short definite FIR preservation, four distinct supported events, ties, multi-switch boundaries, per-kit costs, missing evidence, sibling-order invariance, exact and bounded searches |
| [test_rp_uncertainty.py](tests/test_rp_uncertainty.py) | One midpoint for a qualified bridge; positive NIR/FIR evidence, coverage gaps and distinct internal events prevent inappropriate collapse; larger sibling sets |
| [test_fir_quality.py](tests/test_fir_quality.py) | Sparse repair-created FIR relaxation; protection of direct raw FIR, dense islands and different flanks; missing calls, observation subdivision and larger families |
| [test_rp_evidence.py](tests/test_rp_evidence.py) | Genomic rather than pixel-bin evidence, mismatch/coverage handling and supported FIR relationships |
| [test_rp_quality.py](tests/test_rp_quality.py) | Conditional local noise/quality reviews and protection against unsupported simplification |
| [test_recombination_rules.py](tests/test_recombination_rules.py) | Candidate grouping and assignment, nearby distinct events, mode fallback, scanner-output preservation and worker/application regressions |
| [test_rp_pipeline.py](tests/test_rp_pipeline.py) | Actual normal-engine output, GUI launch path, assignment-off/manual flags, cached duplicate masking and cousin append preservation |
| [test_inferred_hir_graphics.py](tests/test_inferred_hir_graphics.py) | Rendering selected inferred states and detecting inconsistent saved graphics |
| [test_snp_rendering.py](tests/test_snp_rendering.py), [test_graphics.py](tests/test_graphics.py) | SNP visibility, scaling and graphic behavior |
| [test_rp_map_comparison.py](tests/test_rp_map_comparison.py) | Diagnostic map interpolation and fixed-versus-map comparison behavior; not proof that an adaptive map tolerance is enabled in the application |

Targeted Pyright checks of the integration modules, GUI, engine and tests
reported zero errors and warnings. These are software correctness checks;
neither static analysis nor synthetic consistency tests establish genetic accuracy.

### Normal application versus the latest experimental output

A complete normal-application run used the private three-sibling input with a
workspace-only configuration and wrote:

`local-output/gui-improved-20261219-a02/siblings_gui_improved.xlsx`

The saved-output verifier established:

- Selected events and inferred intervals match the latest FIR-quality
  experiment on all 22 modeled autosomes.
- All 92 saved ruler/pair images across 23 chromosomes have identical decoded
  pixels to that experimental output, and numeric layout data match.
- Saved RP labels and comments match the final inference.
- The 22 autosomal rendered-band audits report zero inconsistent and zero
  all-HIR pixels.
- The chr8 midpoint is Tom at 91,325,999 bp; the two chr15 sparse-island RPs
  are absent, with provenance disclosed.
- Scanner exports remain unchanged, X output retains legacy behavior, the
  workbook ZIP is valid, and private input fingerprints are unchanged.

Evidence is in
[verification.json](local-output/gui-improved-20261219-a02/verification.json) and
[verify_saved.py](local-output/gui-improved-20261219-a02/verify_saved.py).
These private-data artifacts are local and may be absent in another checkout.
The GUI launch handler test invokes the real engine with a saved configuration
using widget/thread stubs; it is not an interactive desktop or compiled-EXE test.

### Agreement with the curated workbook

Against the reloaded `siblings 6.xlsx`, exact event counts and ordered sibling
labels agree on **19 of 22 autosomes**. Five event differences remain across
chr8, chr10 and chr15. This excludes coordinate shifts of aligned events and X.

| Chromosome | Remaining issue |
| --- | --- |
| 8 | One terminal Diane event missing; reducing the FIR minimum is deferred for later review |
| 10 | Two Tom parental switches at the same 47,570,696-bp boundary; current manual review favors one RP near 46.2 Mb |
| 15 | Extra Tom event at 67,442,386 bp and a Ray-versus-Diane assignment disagreement near 68 Mb |

The updated reference comparison is in
[REPORT.md](local-output/rp-fir-quality-20261219-a01/current-reference-comparison/REPORT.md).
Reference coordinates are reconstructed partly from column geometry, so exact
bp equality is not the acceptance criterion. The comparison's 5-Mb alignment
limit is a reporting device, not an RP merge rule. Its event counts distinguish
two crossovers at one boundary from one worksheet column.

The reference has itself been corrected during review. Agreement therefore
measures conformance to the current curated interpretation, not independently
established crossover truth. The remaining chr10/chr15 differences mean the
previous acceptance target has not been achieved.

## Limits and next validation work

The algorithm is formulated for general sibling sets and has synthetic tests
with four or more siblings. Real-data validation so far is concentrated on one
three-sibling family, and several heuristics were developed from its failures.
General applicability of the code does not establish general accuracy.

Parameter evaluation should use independent families or simulations with known
inheritance and realistic platform-specific missingness, spacing and error.
Compare missed/extra crossovers, sibling-assignment errors, uncertainty coverage
and bp/cM placement errors, not just segment totals or reference agreement.
Separate training/review families from final evaluation families.

Vary `HIR_SNP_MIN`, `FIR_SNP_MIN`, cM cutoffs, `MM_DIST` and `ARP_TOLERANCE`
systematically, and test `UNKNOWN_SNPS` and repair choices separately. Include
sparse regions, centromere-spanning gaps, short genuine FIR, close true
crossovers, duplicate probes and multiple test platforms. Test beam results
against exact search where both can run. Changing several controls together
would obscure which change helped.

Future map-aware inference could use local, parent-specific genetic distances
and calibrated crossover/error probabilities. Those features, automatic cousin
evidence integration and a calibrated confidence model are not supplied by the
current `improved` switch.

## Literature

These sources support the principles discussed above; they do not validate this
application's exact parameter set.

1. Lander ES, Green P. **Construction of multilocus genetic linkage maps in
   humans.** PNAS 84:2363–2367 (1987).
   [doi:10.1073/pnas.84.8.2363](https://doi.org/10.1073/pnas.84.8.2363).
2. Thompson EA. **Identity by Descent: Variation in Meiosis, Across Genomes,
   and in Populations.** Genetics 194:301–326 (2013).
   [doi:10.1534/genetics.112.148825](https://doi.org/10.1534/genetics.112.148825).
3. Bhérer C, Campbell CL, Auton A. **Refined genetic maps reveal sexual
   dimorphism in human meiotic recombination at multiple scales.** Nature
   Communications 8:14994 (2017).
   [doi:10.1038/ncomms14994](https://doi.org/10.1038/ncomms14994).
4. Housworth EA, Stahl FW. **Crossover Interference in Humans.** American
   Journal of Human Genetics 73:188–197 (2003).
   [doi:10.1086/376610](https://doi.org/10.1086/376610).
5. Zhou Y, Browning SR, Browning BL. **A Fast and Simple Method for Detecting
   Identity-by-Descent Segments in Large-Scale Data.** American Journal of Human
   Genetics 106:426–437 (2020).
   [Full text, PMC7118582](https://pmc.ncbi.nlm.nih.gov/articles/PMC7118582/).
6. GEDmatch / Andy Lee, Family History Fanatics. **Visual Phasing Part 1 –
   Setup.** Educational tutorial, rather than a parameter-validation study.
   [Tutorial and transcript](https://www.gedmatch.com/education/visual-phasing-part-1-setup/).
