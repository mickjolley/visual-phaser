# GEDmatch Q-Score and Visual Phasing

*An interpretation guide based on the Rev C reverse-engineering study*

30 December 2026

## What a score can tell us

Q-Matching adds a measure of statistical support to a reported DNA segment. It is most useful as a check on how convincing that segment is, especially when the segment is short, sparse in markers, or important to a visual-phasing decision. The overall Q-Score assesses aggregate support; Part minQ appears to expose weaker constituent parts within some reported segments. Neither score, by itself, proves that a segment came from a particular grandparent.

GEDmatch’s [February One-to-One Q update](https://gedmatch.launchnotes.io/announcements/gedmatch-february-improvements-updates-massive-catch-up-since-our-last) describes Q as related to the modeled probability of identity by chance (IBC). In the described version, an increase of one Q unit represents a tenfold decrease in the modeled chance-match probability. This is a relative statement about the model, not a calibrated probability that any particular reported match is genealogically genuine.

## Three different questions

| **Question**                                            | **Evidence to examine**                                                                 |
|---------------------------------------------------------|-----------------------------------------------------------------------------------------|
| Is the reported segment statistically convincing?       | Q, Part minQ, SNP coverage, length, consistency under comparison settings.              |
| Was the segment inherited from a common ancestor (IBD)? | Statistical quality plus phase, replication, triangulation and family context.          |
| Which grandparent supplied the segment?                 | Sibling inheritance constraints, known relatives, triangulation and documented descent. |

Identical by state (IBS) means that observed alleles agree. Identical by descent (IBD) means the corresponding DNA was inherited from a common ancestor. A chance match can agree at observed markers without representing one continuous inherited haplotype. Q addresses evidence of matching; it is not a direct measurement of descent, nor a relationship-distance estimator.

**Scope of this guide.** The empirical study ended at Rev C: five kits from Ancestry and MyHeritage, seven kit pairs, 15 MHTML reports, 260 reported observations and 114 distinct pair/interval/SNP-count records. Repeated settings runs were deduplicated. No kit names, identifiers or individual genotypes appear here. This is an observational study, not validation against independently established true and false matches. Source: supplied MHTML settings experiments and local Rev A–C console results, 30 December 2026.

## How the Q algorithm appears to work

### Confirmed behavior: the precision offset

In controlled runs at Precision P = 5, 7 and 9, all 58 pairwise comparisons of unchanged intervals (18 intervals present in all three runs) showed the same normalized scores to the reported two decimal places. For identical boundaries and SNP counts:

**Evidence E = Q + P and Minimum-part evidence = Part minQ + P**

| **Precision** | **Q**  | **Part minQ** | **Q + P** | **Part minQ + P** |
|---------------|--------|---------------|-----------|-------------------|
| 5             | 323.58 | −1.54         | 328.58    | 3.46              |
| 7             | 321.58 | −3.54         | 328.58    | 3.46              |
| 9             | 319.58 | −5.54         | 328.58    | 3.46              |

Example: the same chromosome 9 interval in three runs. The score shifts by the precision change even though the evidence is unchanged. Precision also affects which segments are included and where boundaries fall, so the identity cannot be assumed across changed intervals. Record P with every score; do not compare unnormalized Q values from different P settings as though they were equivalent.

### A provisional evidence-accumulation model

The best absolute-error model in Rev C used chromosome-wide greedy marker thinning at 300 base pairs and the approximate contribution of each retained, jointly called marker:

| **Genotype pair** | **Class**                     | **Evidence weight** |
|-------------------|-------------------------------|---------------------|
| AA / GG           | IBS0 (opposite homozygous)    | −0.13               |
| AA / AG           | IBS1 (one shared allele)      | +0.05               |
| AA / AA           | IBS2 (identical homozygous)   | 0.00                |
| AG / AG           | IBS2 (identical heterozygous) | +0.10               |

**Q ≈ 0.05 × (IBS1 + 2 × IBS2het) − 0.13 × IBS0 − P**

Here the symbols stand for counts after thinning. The fitted 575 bp alternative used +0.053894 per compatible heterozygous call and −0.302293 per IBS0 marker. This suggests informative heterozygosity and disagreement penalties matter more than raw SNP count alone. It does not establish the true per-marker weights, filtering rules, or allele-frequency model used by GEDmatch.

## Part minQ: why a strong overall match can be weak locally

Our experiments support interpreting Part minQ as a minimum evidence score among constituent parts of a reported interval, but the exact definition and partitioning algorithm remain unconfirmed. Many segments have Part minQ equal to Q. Others have much lower or negative Part minQ even when the overall score is strongly positive.

| **Chr 9 example (P = 7)** | **Central interval** | **Extended interval** |
|---------------------------|----------------------|-----------------------|
| Reported SNPs             | 9,798                | 9,894                 |
| Q                         | 318.12               | 321.58                |
| Part minQ                 | 42.98                | −3.54                 |
| Q + P                     | 325.12               | 328.58                |

Changing the bunch limit extended one end of this interval. Its added aggregate evidence was 328.58 − 325.12 = 3.46. The new Part minQ + P was also 3.46. Two other one-ended extension examples produced the same relationship. This is consistent with an added weak part receiving its own precision subtraction. It is not proof that every segment is divided in precisely this way.

### How to interpret the two values

**Q high, Part minQ equal or close to Q.** Aggregate evidence is strong and no markedly weaker part is reported. That is favorable, but does not prove homogeneous local support or exact boundaries.

**Q high, Part minQ much lower or negative.** The whole segment can have strong support despite a questionable internal part or extension. Treat the core and the uncertain area separately; locate the weak area with comparisons rather than guessing from the minimum value alone.

**Q small and Part minQ small or negative.** The call has little statistical margin under the chosen settings. Retain it as a lead if there is independent family evidence; avoid assigning a crossover or naming a grandparent on this observation alone.

### A limit of the investigation

Physical marker gaps could not explain the partitions reliably. In the 114-segment set, a 1 Mb gap rule correctly identified 12 of 40 differing Part minQ results but missed 28 and generated eight false partition predictions. Even 21 Mb gaps could leave Part minQ unchanged. The best Rev C Part minQ approximation had MAE 25.24. Treat this part of the model as unresolved; do not use it to reconstruct unsupported segment endpoints.

## Evaluating the veracity of a match

Compare a match on several dimensions, not by a Q-Score cutoff alone. Start with the reported span and both scores. Then examine coverage, the underlying comparison graphics, and evidence from other relatives. A short or marginal match can still be informative, while a large aggregate score may hide a locally weak stretch.

| **Indicator**                       | **Practical interpretation**                                                                                                                                                                 |
|-------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Q and Q + P                         | Use Q at the same precision setting to rank aggregate evidence; use Q + P to compare unchanged intervals across precision runs. Q is not a posterior probability or a percent confidence.    |
| Part minQ and its difference from Q | A large difference is a review flag. A negative minimum does not invalidate the well-supported remainder; it calls for checking the actual weak region.                                      |
| cM and SNP coverage                 | Both matter. Few markers, poor chip overlap or highly clustered markers may make a match less informative. Reported length alone is insufficient.                                            |
| Parameter stability                 | Rerun a questionable match with controlled settings, changing one parameter at a time. Consistent coordinates and scores support robustness, but repeated runs are not independent evidence. |
| Independent family evidence         | Confirm overlapping segments and known lines using relatives. Check parental side or phased haplotypes where possible; avoid relying on a surname or a shared-match list alone.              |

GEDmatch describes two probability modes in its product update: random probability is order-symmetric, whereas the alternative conditions on the first kit and can be order-dependent. Keep the mode, kit order and homozygous-only setting consistent when comparing scores. The Rev C model was symmetric and did not separately establish behavior under these settings.

### Suggested use, not official thresholds

A positive Q is positive relative to the tested precision offset, not a universal guarantee of a true match; a negative Part minQ flags weak local support, not proof of a false match. Do not treat Q = 7, Part minQ = 0, or any other number as a universally calibrated acceptance boundary. Small segments, endogamy, pedigree collapse, population-specific sharing, low-density regions and genotyping errors all require contextual judgment.

For cross-platform comparisons, inspect marker coverage explicitly. In the study, locally counted jointly called SNPs exceeded GEDmatch-reported counts by different amounts across kit pairs. A single physical spacing filter did not reproduce reported counts. Do not assume that two equal-length intervals, or two similar Q values, have identical evidence quality.

## Using Q-Matching in visual phasing

Visual phasing assigns the maternal and paternal copies of each autosomal interval in three full siblings to their respective grandparental haplotypes using sibling-to-sibling sharing states and crossover patterns. Known relatives then help name those haplotypes. For a general introduction, see [Blaine Bettinger’s visual phasing example, Part 1](https://thegeneticgenealogist.com/2016/11/21/visual-phasing-an-example-part-1-of-5/) and [Part 3 (using cousin matches)](https://thegeneticgenealogist.com/2016/11/25/visual-phasing-an-example-part-3-of-5/).

### Keep the map constraints separate from match quality

| **Evidence type**                       | **Role in the map**                                                                                                                                                                                                          |
|-----------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| FIR / HIR / unshared region             | FIR (fully identical region) supports both corresponding parental haplotypes being shared; HIR (half-identical region) supports one; unshared supports neither. Interpret transitions in all three sibling pair comparisons. |
| Q and Part minQ for sibling comparisons | Quality check around a suspected boundary. Do not infer FIR versus HIR from Q alone; the same score can occur with different genotype composition and segment length.                                                        |
| Known-line cousin or aunt/uncle         | Potential anchor for naming a grandparental haplotype; require genealogical route, overlap and compatible sibling inheritance.                                                                                               |
| Unknown-line match                      | Potential corroboration of an existing assignment or a lead for research. A strong Q alone cannot select maternal vs paternal, or one grandparent vs another.                                                                |

### Recommended workflow

**1. Establish the inheritance map.** Use the three sibling one-to-one FIR/HIR/unshared tracks to locate candidate crossover boundaries. Check all comparisons for consistency. Leave ambiguous or hidden-recombination regions open.

**2. Evaluate each external match.** Record chromosome, start/end (same build), cM, SNP count, P, Q and Part minQ. Check marker coverage and whether the interval is stable under reasonable settings.

**3. Locate the shared haplotype.** Check the overlap on the sibling map, the relative’s known ancestral branch and, where possible, phased or triangulated sharing. GEDmatch’s [triangulation guide](https://www.gedmatch.com/education/how-to-triangulate-your-matches/) explains checking the same shared region in each pair. Pairwise overlaps alone are not proof of a specific ancestral source.

**4. Use the reliable intersection.** A weak tail spanning a crossover must not extend a named grandparental assignment into the next block. If the minimum cannot be localized, mark the boundary or entire affected observation as uncertain.

## Evidence decisions and limitations

### A conservative visual-phasing evidence policy

| **Decision**                          | **When to apply**                                                                                                                                                                         |
|---------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Strong anchor                         | Known lineage; consistent shared haplotype and sibling inheritance; sufficient coverage; stable overlap; no unresolved weak part in the exact block being assigned.                       |
| Supporting evidence                   | Credible overlapping match, but one or more uncertainties remain (lineage, phase, boundary precision, or local evidence). Use to support a compatible assignment, not establish it alone. |
| Provisional / review                  | Small or marginal segment, negative or much lower Part minQ, low coverage, instability, or an unresolved conflict. Retain the lead; do not force a change.                                |
| Incompatible with proposed assignment | Reliable match and lineage contradict an assignment on the same phased haplotype. Recheck the identity, lineage, phase, build and boundaries before revising the map.                     |

These are suggested qualitative evidence classes, not GEDmatch thresholds. In a scoring engine, use Q and Part minQ to qualify or attenuate match evidence rather than count raw Q as votes. Cap the influence of an individual match, collapse duplicate parameter runs and avoid treating closely related matches or multiple sibling observations as independent votes. Do not give missing or below-threshold matches the same weight as positive evidence.

### Example: a crossover near a weak extension

Suppose a documented maternal cousin matches sibling A from 40–65 Mb, and the map has a possible crossover near 60 Mb. Q is high but Part minQ is negative. If A and another sibling triangulate with the cousin from 40–59 Mb, that common core may anchor the maternal grandparental block if the pedigree establishes which branch it represents. Do not use the unverified 60–65 Mb tail to label the next block or move the crossover. Examine the other sibling comparisons and seek independent support. (Illustrative example; not an observed kit result.)

### What the Rev C results do and do not establish

The 300 bp fixed-weight model achieved held-out MAE 3.56 Q units; the 575 bp fitted model achieved MAE 3.74 and pair-averaged WAPE 5.29%. The fixed-weight model was selected from 1,005 candidates. Hold-out folds separated kit pairs, not all related individuals or overlapping intervals; this is exploratory prediction accuracy, not a calibrated false-positive rate. Precision offset is verified for unchanged observed intervals; the internal marker selection and Part minQ procedure have not been recovered.
