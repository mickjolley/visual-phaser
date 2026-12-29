# Interpreting Recombination in Sibling and Cousin Data

This guide explains the genetic principles used to interpret recombination points in sibling and cousin comparisons. It distinguishes biological constraints from statistical expectations and practical rules for interpreting imperfect DNA test data.

The sibling rules below apply primarily to autosomal data from full siblings whose parents are unrelated. Related parents, pedigree collapse, structural variation, and other complex circumstances can require a different interpretation. Sex chromosomes require separate inheritance rules.

## Inheritance and recombination

Each person inherits one copy of each autosome from each parent. Each transmitted copy can be a mosaic of the parent's two copies, which came from that person's grandparents.

A crossover switches the grandparental source along a transmitted chromosome. Maternal and paternal inheritance must be considered separately. A recombination point inferred in a child's DNA represents an event during the formation of a parental egg or sperm; it is not a new event occurring in the child.

See the [human pedigree recombination study](https://pmc.ncbi.nlm.nih.gov/articles/PMC2760526/).

## Sharing states between full siblings

At a location, two full siblings can share zero, one, or two chromosome copies by descent:

| Inheritance state | Visual-phasing term | Meaning |
| --- | --- | --- |
| IBD0 | NIR | Neither parental copy is shared by descent |
| IBD1 | HIR | One parental copy is shared by descent |
| IBD2 | FIR | Both parental copies are shared by descent |

Across many full-sibling pairs, the expected proportions are approximately 25% IBD0, 50% IBD1, and 25% IBD2. Individual pairs and individual chromosomes vary; these proportions should never be forced onto an analysis.

Matching SNP alleles are observations, whereas identity by descent is an inference about inheritance. A single matching SNP does not establish HIR or FIR, and an isolated mismatch does not establish a segment boundary. See the [study of IBD inference from observed allele sharing](https://pmc.ncbi.nlm.nih.gov/articles/PMC3178600/).

## Changes expected from one crossover

Under a simple model with one isolated crossover, only one parental inheritance choice changes. A sibling pair's sharing state therefore changes by one level:

| Transition | Explained by one ordinary crossover? |
| --- | --- |
| NIR ↔ HIR | Yes |
| HIR ↔ FIR | Yes |
| NIR ↔ FIR | No |

An apparent direct NIR-to-FIR transition warrants investigation. Possible explanations include two nearby events, an undetected HIR interval, a classification error, or a more complicated inheritance situation.

These transition constraints follow from the [IBD inheritance framework](https://pmc.ncbi.nlm.nih.gov/articles/PMC3664843/).

## Using three siblings together

For three siblings, a single isolated crossover in one sibling's inherited chromosome should change both comparisons involving that sibling. The comparison between the other two siblings should remain unchanged.

For example, if sibling A carries the crossover:

- A–B changes state.
- A–C changes state.
- B–C remains unchanged.

The two changes can run in opposite directions, such as HIR-to-FIR in one comparison and FIR-to-HIR in the other. Their reported endpoints may differ because different comparisons contain different informative markers.

This pattern supports assignment of a candidate recombination point to the common sibling. Nearby coordinates alone do not prove that the changes represent the same event.

### Consistent combinations of sharing states

Assigning each sibling one of two maternal copies and one of two paternal copies gives the following possible combinations at a location:

| Three pairwise states, in any order | Consistent with the simple inheritance model? |
| --- | --- |
| FIR, FIR, FIR | Yes |
| FIR, HIR, HIR | Yes |
| FIR, NIR, NIR | Yes |
| HIR, HIR, NIR | Yes |
| Any other combination | Requires investigation |

This table is a deduction from the inheritance model. It applies to true inheritance states, not individual SNP colors. Imperfect segment detection can produce apparently inconsistent combinations, including HIR/HIR/HIR.

## Distance and nearby recombination points

Crossover interference reduces the probability of nearby crossovers within the same meiosis. It does not prohibit them, and it does not apply between separate parental transmissions. Some human crossovers also escape interference. See the [human crossover interference study](https://pmc.ncbi.nlm.nih.gov/articles/PMC1180580/).

There is consequently no universal rule that all short segments are false or that all nearby endpoints represent one event. Grouping should consider:

- Whether the transitions have a compatible sibling assignment.
- Whether the sharing states before and after the transitions are consistent.
- Whether the observations support one event or multiple events.
- Marker density, missing coverage, and possible genotyping errors.
- Physical and genetic separation.

Physical distance, measured in base pairs, is not interchangeable with genetic distance, measured in centimorgans. Recombination rates vary along chromosomes and between maternal and paternal meioses. A fixed physical-distance grouping threshold is a practical analysis choice, not a biological constant. See the [study of sex-specific maps and crossover interference](https://pmc.ncbi.nlm.nih.gov/articles/PMC6944377/).

## Endpoint uncertainty and representative positions

A detected segment endpoint is not usually the exact biological crossover coordinate. The available evidence generally localizes the event to an interval between informative markers.

FIR boundaries can provide stronger localization evidence than uncertain NIR/HIR transitions, but FIR endpoints are also affected by marker spacing, genotyping errors, missing data, and detection thresholds. See the [study of IBD endpoint uncertainty](https://pmc.ncbi.nlm.nih.gov/articles/PMC7332656/).

A midpoint can be a useful representative position for an uncertain interval. It should not be described as the exact or necessarily most probable crossover position. A midpoint in base pairs and a midpoint in centimorgans can differ because recombination rates are not uniform.

Preserving a detected FIR coordinate, centering an uncertain transition, or merging nearby candidate points are interpretation or display conventions. They do not improve the underlying marker resolution by themselves.

## What cousin comparisons contribute

Cousin matches can help identify the parental or grandparental source of a sibling's chromosome segment. Multiple relatives can constrain alternative inheritance explanations, especially when their relationships and shared haplotypes are understood.

However, a sibling–cousin match endpoint can reflect a crossover anywhere along the relevant ancestral transmission paths. It does not automatically identify a crossover in the sibling's parental transmission.

Comparisons involving the candidate sibling can provide direct supporting context. Comparisons involving other siblings can also help establish which inherited copies they carry. These observations are interconnected and should not be counted as independent votes simply because there are many pairings.

The absence of a cousin match is not, by itself, evidence of a sibling recombination point. It can reflect ordinary inheritance, insufficient segment length, missing coverage, or detection limitations. See the [study of multi-relative IBD inference](https://pmc.ncbi.nlm.nih.gov/articles/PMC7820736/).

## Consumer DNA test accuracy and marker spacing

Consumer SNP arrays usually call common SNPs very accurately. However, accuracy of a genotype call and precision of an inferred recombination coordinate are different measurements. For visual phasing, the spacing of informative markers and the segment-detection method can matter more than the overall percentage of correct calls.

### Published accuracy evidence

| Evidence | Reported result | Qualification |
| --- | --- | --- |
| AncestryDNA technical whitepaper | Average per-SNP concordance above 99.9% in repeat testing | Reproducibility measures agreement between runs; systematic errors can be shared between runs. |
| Independent comparison of consumer services | 99.6% agreement at overlapping SNPs between two array services | A one-person study; this does not establish a universal error rate. |
| Study of 49,908 UK Biobank participants | Common-variant sensitivity approximately 99.7–99.8% and specificity approximately 99.7% | Research arrays and selected sequenced regions; performance varied with variant rarity. |

Sources: [AncestryDNA whitepaper](https://www.ancestry.com.au/cs/dna-help/ethnicity/whitepaper), [consumer-service comparison](https://pubmed.ncbi.nlm.nih.gov/32436989/), and [array-versus-sequencing study](https://www.bmj.com/content/372/bmj.n214).

These measurements describe different aspects of performance and should not be combined into one error percentage. Very rare variants can perform much worse than common SNPs on some arrays. That finding does not mean ordinary genealogy markers have similarly poor accuracy, nor does a high average accuracy guarantee that every individual marker is reliable. See the [array validation study](https://www.bmj.com/content/372/bmj.n214).

### Genotype errors do not displace SNP positions

A SNP-array probe targets a predetermined genomic location. An error generally means that the genotype reported at that location is wrong, such as AA instead of AG, or that no genotype can be called. It does not mean the SNP has moved several hundred kilobases. Coordinates must also be compared using a consistent genome build.

Consequently, a statement such as "DNA-test error of 300 kb" is usually better expressed as uncertainty in an inferred segment endpoint. See the [description of SNP-array genotype reporting](https://support.23andme.org/hc/en-us/articles/42965202914711-How-23andMe-Reports-Genotypes).

### Raw marker spacing versus informative-marker spacing

As an illustrative calculation, distributing 600,000 markers across roughly three billion bases gives an average spacing of approximately 5 kb. This arithmetic average is not a guaranteed recombination resolution:

- Markers are distributed unevenly.
- Different chips and chip versions test different marker sets.
- Pairwise comparisons use markers shared and usable in both samples.
- Only some markers distinguish the inheritance states being considered.
- Missing calls and genotype errors reduce the useful evidence.

Consumer platforms can test substantially different sets of sites, reducing overlap even when both samples individually contain many markers. See the [consumer-service comparison](https://pubmed.ncbi.nlm.nih.gov/32436989/).

For example, two people both called AG at one SNP have the same observed genotype, but that observation alone does not establish whether they share zero, one, or two copies by descent. Conversely, a reliable AA-versus-GG comparison provides strong evidence against sharing a copy at that marker. Dense raw SNP coverage can therefore still leave an uncertain inheritance transition. See the [IBD inference study](https://pmc.ncbi.nlm.nih.gov/articles/PMC3178600/).

### Interpreting an uncertainty interval

Under a one-crossover interpretation, useful bounds come from the last reliable evidence supporting the old inheritance state and the first reliable evidence supporting the new state, allowing for possible errors. Segment-detection algorithms can report different endpoints because they require runs of supporting markers and tolerate some mismatches. Genotype and phasing errors are documented causes of inaccurate IBD endpoints. See the [IBD endpoint study](https://pmc.ncbi.nlm.nih.gov/articles/PMC7332656/).

For illustration:

| Reliable evidence | Position |
| --- | ---: |
| Old state supported through | 4,000,000 bp |
| New state supported from | 4,050,000 bp |

If the evidence supports one crossover, this suggests a 50 kb localization interval. The midpoint, 4,025,000 bp, is a convenient representative position. It is neither an exact coordinate nor, by itself, a statistical confidence interval.

Two endpoints reported by different comparisons do not automatically bracket the true crossover. Their underlying marker evidence and surrounding inheritance states must support that interpretation. Missing observations should be treated as missing evidence, not as proof of NIR, HIR, or FIR.

### Implications for grouping nearby endpoints

Published consumer-test accuracy percentages do not establish a universal endpoint uncertainty in kilobases. A fixed grouping allowance, such as 750 kb, is a practical analysis setting rather than a measured test-error margin.

The strongest support for grouping comes from compatible changes in the two comparisons involving the same sibling, an unchanged third comparison, and local marker evidence consistent with a single inheritance switch. Physical proximity supports this interpretation but cannot establish it alone. Local informative-marker spacing determines how precisely the event can be located.

## Local recombination maps available in this repository

The [genetic-map directory](minmap/README.md) includes the existing application
map and a separate [Bhérer 2017 reference dataset](minmap/bherer2017/README.md)
for future RP analysis. The reference archive contains maternal, paternal, and
sex-averaged maps for autosomes 1–22 in GRCh37 coordinates, with source
attribution, checksums, format documentation, and a validated file inventory.

Differences in cumulative cM can measure genetic separation between candidate
endpoints. Combined with physical separation and marker evidence, this can
provide better biological context than a chromosome-wide average rate.
Including the reference dataset does not change the application's active map,
graphics, or RP grouping rules.

## Optional RP event rules

```python
RP_SET_RULES = 'legacy'  # 'legacy' or 'improved'
ARP_TOLERANCE = 750     # kb
```

Missing `RP_SET_RULES` defaults to `legacy`. The existing selector remains in
the engine unchanged; an explicit if/else selects the shared chromosome-wide
workflow in `vp_rp_pipeline.py`. `UNKNOWN_SNPS` independently controls no-call handling.

The improved mode is an opt-in chromosome-wide inheritance search for
three or more full siblings on autosomes, under the unrelated-parent model.
It combines candidate event rules with raw genotype costs, midpoint association
of uncertain NIR/HIR transitions, and FIR provenance/density checks. Search is
exact through six siblings and approximate for larger sets. The objective is
provisional, rather than a calibrated full genotype-likelihood model. Final
lower bands follow the selected joint path. The local rules below supply its
candidate grid; they no longer independently determine the final output.
Chromosome X continues to use legacy RP rules. Cousin append retains the saved
reference layout and does not recompute RPs.

### Implemented decision sequence

1. Copy directed NIR/HIR/FIR transitions from the existing pairwise segment
   plots, retaining both states and the preceding display-marker position.
   A display-bin interval is not a crossover confidence interval.
2. Establish FIR-supported anchors. Distinct transitions in the same pairing
   stay separate. Nearby FIR transitions from different pairings can join only
   when their directions support one crossover in a common sibling and no
   intervening transition in a pairing excluding the common sibling blocks
   that association.
3. Associate a nearby NIR/HIR transition with the nearest compatible FIR event.
   Each pairing can contribute only one transition to an event. An observation
   cannot be reused as support for multiple events.
4. Group remaining compatible NIR/HIR observations and use their physical
   midpoint. Keep unmatched observations as separate, potentially unresolved
   events. Association uses the full event span, preventing distance chaining.
5. Check surrounding pair states against maternal/paternal inheritance states.
   An impossible detected combination, including HIR/HIR/HIR, is recorded as
   uncertain evidence rather than accepted as a true inheritance state.
6. Assign the common sibling when multiple transition directions support it, or
   when the complete single-crossover model identifies one sibling. Record
   which basis supplied the assignment. When a unique assignment is blocked
   by a black band, try treating that band as uncertain: black means no reported
   HIR/FIR segment, not proven IBD0. A unique result from this relaxed model is
   provisional; positive HIR/FIR calls remain constraints. This affects RP
   assignment only, not segment detection, grouping or band colours.
   Every retained RP has a visible label when `AUTO_RP_ASSIGN` is enabled.
   If no unique sibling can be established, use the legacy local-transition
   vote to supply one provisional sibling name. Preserve upstream voting
   windows and pair-order tie handling. Record the model candidates, vote
   counts and ties in diagnostics; RP cell comments explain the uncertainty.
   Apply this fallback after RP selection and quality review, so a provisional
   vote cannot justify a merge or dismissal. Previously supported assignments
   take precedence over fallback votes.
   A paired assignment with conflicting surrounding observations remains
   explicitly flagged as uncertain. For N siblings, check all N(N-1)/2 pairings
   against one shared maternal/paternal inheritance model. The checks use parity
   constraints rather than enumerating exponentially many inheritance states.
   An additional sibling's conflicting evidence is retained and flagged.
7. Record sex-averaged Bhérer genetic separation. Genetic distance alone does
   not merge or split observations: the map describes population crossover
   rates, not endpoint error. It also supplies context for the multi-evidence
   cluster-quality guard below.
8. Review rapid same-sibling FIR/HIR reversals as a sequence before displaying
   the selected RPs. Suppress the two brief reversals only when every quality
   condition below holds, retaining the first candidate for the net crossover.
   Record all evidence and endpoint uncertainty in diagnostics.

`ARP_TOLERANCE` is an association allowance, not an automatic merge rule.
Evidence may require multiple events inside that distance. Conversely, a
large mapped distance does not automatically split paired observations of one
event. A future adaptive tolerance or probabilistic model needs further
calibration; this implementation does not claim that 750 kb is optimal.

### Suspect reversal-cluster quality guard

The improved rules collapse a suspect cluster to one provisional RP only when
all these conditions hold:

- Three consecutive candidate events have the same sibling assignment and
  include all N-1 pairings involving that sibling.
- Every affected pairing shows FIR-to-HIR, HIR-to-FIR, then FIR-to-HIR.
  Every pairing between the other siblings remains FIR throughout the region.
- The entire cluster spans at most **0.5 cM** in the Bhérer sex-averaged map.
- All affected segment tables report an overlapping interior FIR island
  with support barely above the configured `FIR_SNP_MIN`: no more than the
  cutoff plus 10%, rounded upward. For a cutoff of 75, this permits 76–83 SNPs.
- The complete surrounding pair states support one net crossover in that
  sibling. Retain the first observed FIR-supported candidate and suppress the
  two brief reversals; do not erase the net inheritance change.
  When the FIR table supplies an unambiguous end within that transition's
  preceding-marker/display-bin interval, use the reported endpoint for the RP
  coordinate and column geometry. Prefer the earliest supported endpoint,
  without crossing a preceding RP. Otherwise retain the binned coordinate.
  Diagnostics preserve the original plot position and the source segment.

These are provisional quality criteria, not universal biological limits or a
general minimum crossover distance. The constants live in `vp_recombination.py`;
no additional config setting is required. A short map span alone never removes
an RP. Strong support in any affected comparison prevents dismissal. Missing
map coverage or support metadata retains the candidates and flags review.
Overlapping three-event windows are not chained into a larger dismissal.

Historical sibling/cousin phasing supplied the basis for these provisional
heuristics and the reviewed regression expectations. The rules use no specific
kit names or chromosome coordinates. The guard itself evaluates sibling
transitions and segment support, and does not automatically read or validate
historical cousin phasing. General applicability to larger full-sibling sets
does not establish biological accuracy on every dataset; these thresholds
still need validation on independent families.

Suppression changes RP columns and assignments only. The segment bands and
tables remain the original observations, including centromere space. The
retained coordinate is an existing observed candidate, not an invented
replacement or a claim that the exact crossover has been resolved. Sparse
coverage near a centromere warrants particular caution about endpoint accuracy.

### Output and inspection

The improved mode changes RP selection, supported assignments, and resulting
column geometry. It does not alter genetic classification, segment detection,
segment table endpoints, or the segment evidence drawn in the bands.

After successful sibling workbook generation, the application writes
`<EXCEL_FILE_NAME>_rp_decisions.json` in the working directory. Each event
records its selected coordinate, supporting directed transitions, placement
rule, blocked associations, assignment basis, surrounding observations, map
separation, and unresolved issues. A singleton's zero evidence span does not
mean its biological location is exact. Treat changed assignments and uncertain
events as review items, not independently verified genetic results.

Records marked `status = 'dismissed_suspect_cluster'` remain in the JSON audit
trail but do not create a workbook RP or assignment. Records marked `retained`
are the displayed candidates. `cluster_quality_review` records the quality
criteria, FIR support, mapped span, and dismissal or review decision.

Synthetic regression cases cover the uncertain NIR/HIR midpoint, paired FIR
edges, preservation of same-pair FIR boundaries, and a four-event region with
intervening third-pair evidence. The four-event case checks event count and
ordered transition regions rather than requiring immutable coordinates.
Additional cases cover 4, 5, 6, 8 and 20 siblings, order-independent event
assignment, close crossovers in different siblings, and extra-sibling support
that prevents reversal suppression. Four-sibling inheritance consistency and
single-crossover assignments are checked against an independent exhaustive
inheritance model. The cluster cases retain one net crossover while leaving
the input bands and tables unchanged.

## Practical interpretation

A sound interpretation first checks whether the sibling sharing states and proposed transitions fit a consistent inheritance model. It then uses marker support, uncertainty intervals, distance, and cousin evidence to assess competing explanations.

When the data cannot distinguish alternatives, retaining uncertainty is more informative than forcing an exact coordinate or sibling assignment. A displayed recombination point should be understood as an estimate supported by the available evidence.

The Chr19 test produced a particularly interesting result: **the Bhérer maps support the proposed two-crossover solution, but cannot establish the second crossover without an additional inheritance constraint.**

I used the existing inference engine, your `drt.xlsx` raw SNP data, the 1 cM / 75 SNP decision audit, and the combined Bhérer Build 37 maps shipped with Visual Phaser.

## **1. Comparison using the existing RP grid**

Chr19 coverage: 34.000–53.004 Mb, containing 4,473 complete SNP triplets.

| Inference method        | Crossovers | Incompatible SNP calls |
| ----------------------- | ---------- | ---------------------- |
| Fixed crossover penalty | 5          | 10                     |
| Bhérer sex-averaged     | 5          | 10                     |
| Bhérer sex-specific     | 5          | 10                     |

All three methods retained the same assignments:

| Position (Mb) | Sibling |
| ------------- | ------- |
| 34.436        | Ray     |
| 36.849        | Diane   |
| 49.287        | Diane   |
| 51.454        | Diane   |
| 52.216        | Diane   |

The map alone cannot discover a crossover at a position absent from the supplied RP grid.

## **2. Raw-SNP-based discovery near 51.4 Mb**

I then allowed every SNP gap to be a possible crossover location within the disputed region.

- Range: 51,136,844–51,699,614 bp
- Complete SNP triplets: 225
- Candidate RP locations: 224
- Known flanking inheritance states retained
- Interior segment assignments left unknown

## **Selected crossover locations**

Chr19 · GRCh37 · Positions in Mb

Ray

Tom

| Method        | Crossovers | Incompatible SNP calls | Objective cost |
| ------------- | ---------- | ---------------------- | -------------- |
| Fixed penalty | 2          | 0                      | 2.000          |
| Sex-averaged  | 2          | 0                      | 1.337          |
| Sex-specific  | 2          | 0                      | 1.259          |

The fixed-penalty solution has numerous equally optimal crossover locations. Both Bhérer methods select the same two specific SNP gaps.

The objective costs are experimental scoring units, not calibrated likelihoods.

## **3. Local recombination rates at the selected RPs**

|                         | Ray crossover | Tom crossover |
| ----------------------- | ------------- | ------------- |
| Bracket start           | 51,377,163    | 51,525,703    |
| Bracket end             | 51,379,893    | 51,530,693    |
| Bracket width           | 2,730 bp      | 4,990 bp      |
| Female genetic distance | 0.31370 cM    | 0.29381 cM    |
| Male genetic distance   | 0.01065 cM    | 0.26063 cM    |
| Female rate             | 114.9 cM/Mb   | 58.9 cM/Mb    |
| Male rate               | 3.9 cM/Mb     | 52.2 cM/Mb    |
| Female/male rate ratio  | **29.45**     | **1.13**      |

The first crossover falls in a particularly strong female recombination hotspot. The second falls in a region of high recombination activity for both sexes.

The sex-specific decoder selects both events on the female-map-oriented parental axis.

This is supportive of a maternal interpretation, but does not independently establish parental identity.

## **4. Sensitivity to the map weighting**

I also varied the new configuration parameters.

| `RP_MAP_REFERENCE_CM` | `RP_MAP_STRENGTH` | Ray RP (Mb) | Tom RP (Mb) |
| --------------------- | ----------------- | ----------- | ----------- |
| 0.001                 | 1.0               | 51.380      | 51.531      |
| 0.010                 | 0.5               | 51.380      | 51.531      |
| 0.010                 | 1.0               | 51.380      | 51.531      |
| 0.100                 | 1.0               | 51.380      | 51.531      |

The selected solution was stable across these settings, with zero incompatible SNP calls in each case.

There is no immediate reason to change our current defaults:

```python
RP_MAP_REFERENCE_CM = 0.01
RP_MAP_MIN_CM = 0.000001
RP_MAP_STRENGTH = 1.0
```

## **5. The most important result: removing the flank constraints**

I repeated the raw-SNP inference while selectively removing the assumed flanking inheritance states.

| Available constraints | Inferred crossovers | Incompatible SNP calls |
| --------------------- | ------------------- | ---------------------- |
| Neither flank         | Ray                 | 0                      |
| Left flank only       | Ray                 | 0                      |
| Right flank only      | Ray, Tom            | 0                      |
| Both flanks           | Ray, Tom            | 0                      |

The decisive right-hand constraint is:

| Sibling pair | IBD state |
| ------------ | --------- |
| Diane–Tom    | FIR       |
| Diane–Ray    | HIR       |
| Tom–Ray      | HIR       |

Under the selected two-event solution, the inferred inheritance sequence is:

Before Ray RP

HIR

NIR

HIR

Between RPs

HIR

HIR

NIR

After Tom RP

FIR

HIR

HIR

Pair order, top to bottom: Diane–Tom, Diane–Ray, Tom–Ray.Ray switches near 51.380 Mb; Tom switches near 51.531 Mb.

This confirms your earlier suspicion: **the raw sibling genotypes alone do not necessarily expose the second crossover.** Both the one-event and two-event explanations can accommodate every SNP in this window.

We therefore need independent cousin-based evidence to distinguish them.

Also, strictly speaking, these are two crossovers in separate siblings' parental transmissions, rather than a double crossover within one meiosis.

## **6. Implications for the inference engine**

I additionally tested expanding the original 34–53 Mb inference grid with the 224 raw SNP candidate positions while preserving the original segment observations.

That produced six crossovers instead of five, but still retained ten incompatible SNP calls and did not recover the desired local two-event solution.

Consequently, raw-SNP candidate expansion by itself is insufficient. My recommendation is the following development sequence:

Existing HIR / FIR segmentscannerInitial RP candidate gridRaw SNP triplet analysisAdditional RP candidatesCombined candidate gridVerified cousin matchconstraintsChromosome-wide inferenceBherer sex-specific transitionpriorsSelected and alternative RPassignmentsVisual phasing checker

The next implementation priority should be incorporating **cousin-derived inheritance constraints into the chromosome-wide inference objective**, allowing independently supported assignments to resolve cases such as Chr19.

The present experiment used the available partial Chr19 raw data, not the complete chromosome or all chromosomes. No production code or workbook was modified during the test.

Agreed. The intended workflow is **iterative refinement of a user-curated workbook**, rather than automatic phasing from scratch. I've implemented the first conservative version of that workflow.

VP_Config_GUI.py generatesworkbookUser assigns knowngrandparent segmentsVisual phasing checkerSibling SNP data andMATCH/FIR tablesBherer recombination mapsNew refined workbook +diagnostic logUser reviews uncertainassignments and RPs

## **Default refinement behavior**

| Condition                                   | Action in output workbook                                   |
| ------------------------------------------- | ----------------------------------------------------------- |
| Uniquely supported blank assignment         | Fill using the appropriate grandparent color and white font |
| Ambiguous blank assignment                  | Leave blank                                                 |
| Potentially incorrect white-font assignment | Retain and flag                                             |
| Potentially incorrect black-font assignment | Retain and flag for high-confidence review                  |
| Missing, incorrect or misplaced RP          | Report proposed revision                                    |
| Multiple equally scoring solutions          | Report alternatives without forcing a choice                |

The input workbook is never overwritten.

## **Implementation**

visual_phaser_workbook_refinement.patch

The patch contains:

- Updated `tools/visual_phasing_checker.py`
- New modular `tools/workbook_refinement.py`
- Updated documentation
- Five regression tests

Apply it from the repository root, assuming the previous Bhérer integration is already installed:

```cmd
git apply --check visual_phaser_workbook_refinement.patch
git apply visual_phaser_workbook_refinement.patch
```

### **Normal usage**

```cmd
python tools/visual_phasing_checker.py --input "siblings.xlsx"
```

Creates:

```plaintext
siblings_refined.xlsx
check_result.log
```

An existing refined workbook is not overwritten; subsequent copies receive a numeric suffix.

### **Include raw SNP evidence**

```cmd
python tools/visual_phasing_checker.py --input "siblings.xlsx" --raw-snps "drt.xlsx"
```

### **Preserve the previous report-only behavior**

```cmd
python tools/visual_phasing_checker.py --input "siblings.xlsx" --check-only
```

## **Validation**

- Five new refinement tests passed.
- Ten existing checker tests passed.
- Tested against your `siblings 6(3).xlsx`.
- The conservative fill criteria left that workbook unchanged while flagging competing assignments for review.
- The output passed ZIP integrity testing and reopened successfully.

**An important remaining limitation:** the first named-grandparent decoder evaluates existing mapped phase columns. It reports newly discovered candidate RPs but does not yet automatically insert or resize RP columns. That structural refinement should be the next development stage, particularly given the Chr19 example.

I have not pushed the changes to GitHub or rerun the full pytest suite.

