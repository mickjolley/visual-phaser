# Visual Phasing: Rules for Inheritance, Recombination and Ancestral Haplotype Recovery

**Revision B — 1 January 2027**  
**Scope:** Visual Phaser / `clean_dev_rjs`, full-sibling autosomal analysis, workbook checker and future pedigree-aware extensions.

## 0. Visual phasing for beginners — quick-reference rules

Visual phasing is a way to work out which portions of your chromosomes came from each of your four grandparents. It is most useful when the grandparents or parents cannot be tested, but DNA results for three or more full siblings are available. Two siblings can also be used, although more assignments may remain ambiguous. Known relatives, including cousins, can provide the additional evidence necessary to identify the grandparents by name.

Start with these practical rules. The numbered technical catalogue beginning in Section 1 explains the reasoning, exceptions and software implementation.

### Core inheritance rules

1. **Work on one chromosome at a time.** Phase each of the 22 autosomes separately. A crossover on chromosome 7 tells you nothing about the position of a crossover on chromosome 8. Established family relationships may nevertheless help identify the same grandparent on several chromosomes.

2. **Keep the two parental copies separate.** Each sibling has a maternal copy and a paternal copy of each autosome. In the ordinary inheritance model, a maternal segment cannot change into a paternal segment. The two copies are separate tracks in the phasing chart.

3. **Use four grandparental colors.** On every paternal track, only the paternal grandfather (PGF) and paternal grandmother (PGM) colors are allowed. On every maternal track, only the maternal grandfather (MGF) and maternal grandmother (MGM) colors are allowed. Each track is a mosaic of DNA inherited through those two grandparents.

4. **A recombination point (RP) belongs to a child and a parental track.** Recombination occurred when that child's parent made the egg or sperm. It changes the child’s inherited grandparental origin on one track, not both. A simple RP on a father's transmitted chromosome changes PGF to PGM, or PGM to PGF. It does not change the child's maternal track or another sibling's tracks.

5. **Keep an assignment until evidence requires a switch.** If a child's paternal track is PGF in one block, it remains PGF across subsequent boundaries belonging only to other siblings. It switches to PGM at a genuine paternal RP belonging to that child. Apply the same rule independently to the maternal track. An unknown or uncertain interval must remain open to further review.

### Understanding the three sibling-matching states

At any position, two full siblings can share both parental chromosome copies, one copy, or neither. These are the three fundamental inheritance states used for visual phasing.

| State | What the siblings inherited | Rule for assigning grandparental colors |
|---|---|---|
| **FIR — fully identical (IBD2)** | Same maternal copy and same paternal copy | Both colors agree |
| **HIR — half identical (IBD1)** | Same copy from one parent; different copies from the other | Exactly one color agrees |
| **NIR — non-identical (IBD0)** | Different maternal copies and different paternal copies | Both colors differ: the two siblings have opposite GP colors on each side |

IBD means *identical by descent*: the corresponding DNA was inherited from the same parental chromosome copy. The above states describe actual immediate-family inheritance, not merely whether two unphased genotypes look alike.

**Reading GEDmatch and Visual Phaser colors.** The upper SNP band in GEDmatch's standard one-to-one chart uses green, yellow and red to describe individual genotype comparisons. A single green marker can occur inside an HIR or even an NIR because the alleles can agree by chance. Likewise, an isolated red marker inside a genuine shared segment can be a genotyping error. Do not assign ancestral blocks using individual marker colors alone.

| Color in the SNP band | Simple example | What it means |
|---|---|---|
| Green | AG versus AG | Both called alleles agree as an unordered genotype |
| Yellow | AA versus AG | One called allele agrees |
| Red | AA versus GG | Neither called allele agrees |

In conventional hand-drawn visual-phasing diagrams, green/yellow/red can also be used as shorthand for FIR/HIR/NIR **segments**. The distinction between a marker and an inferred region matters. In GEDmatch's segment display, blue marks significant reported matching DNA; consult its current legend when using other displays. In this Visual Phaser project's **lower comparison bar**, orange denotes reported FIR, blue denotes HIR (MATCH outside the plotted FIR), and black denotes no accepted segment; improved mode may also depict inferred inheritance states. These comparison colors are not the grandparental assignment colors.

A black bar or absent segment may mean a true NIR, but may also be a short, weak, poorly covered or otherwise unreported match. Treat a missing match as uncertain until other evidence establishes nonsharing. See [GEDmatch's one-to-one tool](https://www.gedmatch.com/applications/one-to-one-autosomal-dna-comparison/) and [Ullrich's illustrated GEDmatch comparison guide](https://rootsusers.org/downloads/20221111-SteveUllrich-NewFeaturesAndUpdatesInGedMatch.pdf), pp. 6–7.

### Recombination and transition rules

6. **One genuine RP changes sharing by one level.** A single crossover in one inherited track can change FIR ↔ HIR or HIR ↔ NIR. It cannot turn genuine FIR directly into genuine NIR. Such a jump requires at least two relevant switches, an unresolved intervening HIR, or incorrect/insufficient segment evidence. Two events need not occur at the exact same base pair to appear adjacent on a chart: they can be closer than the marker or display resolution.

7. **The three-sibling crossover rule.** Compare siblings A, B and C using AB, AC and BC. Under the assumption of one genuine event, if AB and AC change at the same RP while BC remains unchanged, then A is the switching child. Similarly, AB and BC implicate B; AC and BC implicate C. For N siblings, a single event changes all N−1 true comparisons involving that child and none of the others. Nearby plotted endpoints need not align exactly, and a short undetected segment can hide an expected change.

8. **The changing child's other chromosome copy stays unchanged.** After locating an RP, work out whether the maternal or paternal track changes; that is a separate question from identifying the child. Preserve both possible orientations if the pairwise data do not distinguish them.

9. **Do not force all nearby boundaries into one RP.** Closely spaced genuine crossovers can occur, including two in different children, or two on one child's track that change the grandparent and then change back. The latter can be entirely hidden if the short intervening block is not detected. Sometimes one child's single switch and two other children's switches give exactly the same three pairwise charts. Test both possibilities when independent data warrant it.

10. **More maternal RPs is a tendency, not an assignment rule.** Genome-wide female crossover rates are approximately 1.6 times male rates in humans (about 60% greater on average), with variation by chromosome and location; male rates can be higher near chromosome ends. Use a sex-specific genetic map as a probabilistic guide if helpful. Do not label the more frequently changing track maternal merely because it has more RPs. See [Bhérer et al. (2017)](https://doi.org/10.1038/ncomms14994).

### Resolution and grandparent assignment rules

11. **Start with long, well-supported FIR and NIR regions.** Reliable FIR forces identical maternal and paternal colors between two siblings; reliable NIR forces the opposite colors on both sides. These are strong constraints once the true state has been established. HIR is useful but, without other evidence, it does not identify which parent provided the shared copy.

12. **Check all three sibling comparisons together.** The following are the only possible combinations of *true* states for three full siblings under the ordinary model, with the order of the three comparisons interchangeable:

    | AB, AC, BC in any order | Interpretation |
    |---|---|
    | FIR, FIR, FIR | All three have the same pair of parental copies |
    | FIR, HIR, HIR | Two have the same pair; the third shares one copy with both |
    | FIR, NIR, NIR | Two have the same pair; the third carries both opposite copies |
    | HIR, HIR, NIR | All three have different pairs of copies; the HIRs share different parental sides |

    For example, if A and B are FIR, their relationship to C must be identical. Three genuine HIRs are impossible under this model. An apparent invalid pattern tells you to check the data or boundaries, not that you know which specific assignment is wrong.

13. **Temporarily give the four colors neutral names.** Before identifying ancestors, use M1/M2 and P1/P2 (or two anonymous parental groups if the sides have not been established). Pairwise sharing can identify inherited-copy patterns without establishing which GP supplied them, or even which anonymous group is maternal.

14. **Use known cousins to identify the colors.** A cousin known to connect exclusively through one grandparent, with a reliable IBD segment on the correct chromosome copy, can anchor that grandparent over the supported interval. A conventional first cousin usually identifies the shared *grandparental couple*, not which member supplied the segment. A cousin through a grandparent's sibling or other independently established single-line relative may provide greater specificity. Triangulation and parental phasing can strengthen the assignment.

15. **Propagate an established color by logic, not just by matching.** If A carries PGF and A–B share the paternal copy, B carries PGF as well. If A–B instead carry demonstrably opposite paternal copies, B carries PGM. FIR allows propagation on both sides. An unspecified HIR alone cannot tell you whether the common copy is maternal or paternal.

16. **Only use cousin evidence over its actual interval.** A cousin's segment endpoint need not be your sibling's RP: it could reflect a crossover in another generation or a detection limit. A cousin who does not match you may simply have inherited a different ancestral copy. Do not assign the opposite grandparent solely because a match is absent.

17. **Keep competing possibilities visible.** Leave a block unresolved when more than one inheritance pattern fits the evidence. Strong, independently verified assignments (black-font anchors under this project's workbook convention) should not be changed merely to make the chart look simpler.

18. **A missing ancestral copy may survive in another relative.** If all tested siblings carry the same paternal copy in a region, the other copy may be absent from the entire tested sibship. A deceased sibling's child can sometimes preserve that missing copy, as illustrated by the project's Chr22 niece example. The child's relevant parental side and the ancestral haplotype must be established before reconstructing specific SNP alleles.

### A worked example: assigning a single RP

Suppose the following grandparental assignments have been established on the left of a boundary. The maternal and paternal tracks are shown as M1/M2 and P1/P2. Only A's paternal track changes at the boundary.

| Sibling | Before RP | After RP |
|---|---|---|
| A | M1 + P1 | M1 + **P2** |
| B | M1 + P1 | M1 + P1 |
| C | M2 + P1 | M2 + P1 |

The predicted pairwise comparisons are:

| Pair | Before | After |
|---|---|---|
| A–B | FIR | HIR |
| A–C | HIR | NIR |
| B–C | HIR | HIR |

AB and AC both change; BC does not. Under the single-RP assumption, A is the switching sibling. Once an independent assignment identifies P1 as the paternal grandfather, P2 represents the paternal grandmother. A's paternal track switches from grandfather to grandmother; all other tracks remain unchanged.

Without the named or side-specific evidence, one cannot necessarily deduce that A's paternal rather than maternal track switched merely from the three charts. Close multiple events can also produce an alternative explanation.

### A practical beginner's workflow

- **Collect comparisons:** for three siblings, obtain AB, AC and BC; with more siblings, use all pairwise comparisons and any reliable known relatives.
- **Align positions:** put the pairwise plots on the same chromosome coordinate axis and mark credible changes in matching state.
- **Locate and assign likely RPs:** look for changes in the expected comparisons involving a common sibling. Mark uncertain boundaries as tentative.
- **Build anonymous phase blocks:** use the three matching-state rules and the four-color constraint, keeping each track unchanged except at its attributed RPs.
- **Name the grandparents:** use well-established relatives, parental tests or other independent family evidence. Apply only to the intervals actually supported.
- **Verify the entire chromosome:** every assigned block should explain all available sibling comparisons; every real RP should be consistent with the corresponding tracks.
- **Review unexpected results:** examine SNP coverage, genotyping errors, missing short segments, possible double crossovers and independent anchors. Do not alter confirmed cousin-derived colors just to satisfy a single problematic bar.
- **Repeat on the other chromosomes.** Save the original workbook, keep uncertain assignments distinct from established facts, and retain the alternatives if the available family data do not resolve them.

For the biological details and historical background, see [Athey (2010)](https://jogg.info/wp-content/uploads/2021/09/61.004.pdf). The technical rule catalogue below expands these beginner rules into precise constraints, evidence-quality checks, correction hypotheses, and extensions for more than three siblings and other relatives. In particular, R001–R040 develop the basic inheritance and recombination logic, R041–R076 explain the reliability of SNP and segment observations, R077–R113 describe cousin information and ancestral reconstruction, and R126 onward covers workbook validation.

### About the complete rule catalogue

This is a numbered rule catalogue, not a replacement for the existing user guide or an assertion that every rule has already been implemented. It is intended for manual visual phasing, automated validation, correction-hypothesis generation, refinement of the RP inference engine, and regression-test design.

The central principle is that pairwise segment recognition, reconstruction of a jointly valid inheritance pattern, assignment of named grandparents, and recovery of actual ancestral alleles are **four distinct inference problems**. Evidence adequate for the first may be inadequate for the last.

## 1. Reading the rules

Every numbered rule has two classifications.

| Symbol | Force |
|---|---|
| **L** | Logical consequence of the standard autosomal inheritance model, conditional on correct identities, true IBD and correct genotypes. |
| **E** | Evidence rule: conditional on the quality, phase, ancestral origin or independence of the observation. |
| **P** | Probabilistic prior or practical heuristic; cannot establish biological impossibility. |
| **W** | Workbook, data-handling or reporting policy. |

Implementation status:

- **VP:** present in the Visual Phaser scanner or improved RP pipeline.
- **CK:** present in the checker or workbook-refinement module.
- **Partial:** underlying capability exists, but the stated extension is not necessarily automated or fully tested.
- **Future:** theoretically possible or recommended; not implemented as a verified feature.

A logic rule is not an injunction to reject noisy empirical data. When a real observation appears to violate it, the program must compare competing explanations: genotype call error, missing coverage, false or truncated segment, incorrectly attributed ancestry, wrong sample, mapping error, unrecognized RP, or an exception to the pedigree model.

### Scope and notation

Assume N biological full siblings, diploid autosomes, a conventional two-parent pedigree, four distinguishable parental homologs at each locus, and no additional cross-parent IBD affecting the *immediate sibling-sharing* states. The four tracks are the two homologs transmitted by the mother and the two transmitted by the father, labelled by their origin in the siblings' four grandparents. A named GP is not necessarily a single continuous haplotype of that GP over the whole chromosome: the parent's chromosome inherited from that GP may itself be a recombinant of the GP's two homologs.

For sibling i at a particular locus or constant-inheritance interval:

    state(i) = (m_i, p_i),   m_i,p_i ∈ {0,1}
    q_ij = [m_i = m_j] + [p_i = p_j]

Here brackets are indicators (1 if true, otherwise 0). The true immediate-pedigree sharing state q is 0, 1 or 2. Use NIR, HIR and FIR as convenient names for those **true** states only when explicitly distinguished from observed scanner bars. MATCH includes FIR. A black graphical bar normally means *no accepted match*, not established IBD0.

For clarity, "RP" below means a change of inherited homolog in a particular transmitted chromosome, not every biochemical crossover in a parent's meiosis and not every change in a segment-finder's output.

## 2. Fundamental inheritance and pairwise consistency

**R001 — Two homologs per person. [L; VP/CK]** Each sibling receives one maternal and one paternal autosomal copy at every locus in this model. A maternal track cannot switch to a paternal grandparent.

**R002 — Two possible origins per parent. [L; VP/CK]** Each parental track has precisely two possible homolog identities. There is no third maternal or third paternal grandparent state.

**R003 — Joint state space. [L; VP/CK]** With N siblings, there are 4^N labelled binary inheritance vectors before observations restrict them. The proper feasibility question is whether a single vector explains all N(N−1)/2 pair comparisons, not whether each pair separately looks reasonable.

**R004 — State of one pair. [L; VP/CK]** FIR (q=2) means equality on both parental tracks. HIR (q=1) means equality on exactly one. NIR (q=0) means both differ. Neither HIR nor NIR alone specifies which named grandparents are present.

**R005 — FIR equivalence. [L; VP/CK]** If A and B are FIR and B and C are FIR, A and C must be FIR. More generally, FIR groups are equivalence classes.

**R006 — Identical comparisons to a third sibling. [L; VP/CK]** If A and B are truly FIR, they have the same sharing state with every other sibling C. One pair reporting HIR and another FIR, or one NIR and another HIR, requires investigation.

**R007 — NIR complement. [L; VP/CK]** If A is NIR to B and C, then B and C are FIR. There is only one state opposite any particular two-bit state.

**R008 — Complement sum. [L; VP/CK]** If A and B are NIR, q_AC + q_BC = 2 for any C. HIR to one entails HIR to the other; FIR to one entails NIR to the other.

**R009 — HIR is not transitive. [L; VP/CK]** If A–B and B–C are HIR, A–C must be FIR or NIR. It cannot also be HIR.

**R010 — All valid three-sibling triples. [L; VP/CK]** Sorting the three true sharing values produces exactly the four patterns in Table 1. This is a useful minimal regression test for every decoder and every drawn lower band.

**R011 — Same-side equality is transitive. [L; VP/CK]** If A and B share their maternal homolog and B and C share their maternal homolog, A and C share it too. Equal paternal bits obey the same rule. The inference requires the side to be known; unspecified HIR is insufficient.

**R012 — Same-side inequality partitions siblings into two groups. [L; VP/CK]** If A and B differ on a given parental side and B and C differ on that side, A and C must agree. No three siblings can all be mutually different on one parental side.

**R013 — Four-state square. [L; VP/CK]** Once identical states are collapsed, there can be at most four distinct sibling states. The HIR relation is adjacency on a square; NIR is the opposing diagonal. This characterization applies to any N.

**R014 — Global consistency, not only triplets. [L; VP/CK]** For incomplete, noisy or contradictory larger-family comparisons, solve the full equality/inequality constraints. A collection of individually satisfiable triples is not a substitute for checking a common global assignment.

**R015 — Unknown is a separate state of knowledge. [E; VP/CK]** Missing calls, unavailable pair tables, uncertain boundaries and unscored regions do not constrain q to zero. Carry explicit uncertainty rather than inventing absence.

**R016 — Anonymous versus named phasing. [L; VP/CK]** Swapping the two homolog labels on either parental axis preserves all pairwise sharing. If parental axes are unidentified, swapping the axes also preserves sharing. Pairwise data alone do not name a grandparent or invariably identify maternal versus paternal.

**R017 — Genome-wide identity linkage. [E; Partial]** A fixed label learned in one interval must be linked to another by a consistent inheritance history or independently identified IBD anchor. Arbitrarily chosen labels on different chromosomes or separated unresolved blocks do not by themselves identify the same GP.

**R018 — The consequence of additional siblings. [L; VP/CK]** Additional siblings add comparisons and may break many ambiguities, but they do not guarantee identification of every event. A homolog absent from all the tested siblings still produces no direct observations of its alleles.

### Table 1. Complete true pairwise states for three siblings

| Sorted sharing scores | States example (A,B,C) | Meaning |
|---|---|---|
| 2,2,2 | 00,00,00 | All inherit the same maternal and paternal copies. |
| 1,1,2 | 00,00,01 | Two are FIR; the third shares one homolog with both. |
| 0,0,2 | 00,00,11 | Two are FIR; the third inherits the opposite copies. |
| 0,1,1 | 00,01,11 | Three distinct states; the middle state shares a different homolog with each of the others. |

All permutations are allowed. Examples of impossible true patterns include HIR/HIR/HIR, NIR/NIR/NIR, FIR/FIR/HIR, and FIR/HIR/NIR. Such observed patterns are diagnostic, not proof that a particular pair is wrong.

For a fully observed N-sibling state, pairwise distances 2−q_ij are Hamming distances between two-bit vectors. Thus exact feasibility can be tested by the current joint inheritance representation or a constraint solver.

## 3. Rules governing recombination transitions

**R019 — Continuity. [L; VP/CK]** A track retains its inherited homolog until a crossover changes it. A GP color should not change merely because a cousin match ends or because a graphics column ends.

**R020 — One-event definition. [L; VP/CK]** One transmitted crossover changes exactly one maternal or paternal bit of exactly one sibling. The other 2N−1 bits stay unchanged.

**R021 — One-event pair signature. [L; VP/CK]** With complete true sharing observations, one crossover changes exactly N−1 pairwise q values, all incident on the same sibling, each by +1 or −1. All pairs not involving that sibling remain unchanged.

**R022 — Identify the switching child. [L; VP/CK]** For N≥3, the star of affected pairs identifies a unique common child under the assumption of one visible event. With two siblings, either may be the switcher. With missing observations or multiple events, uniqueness must be re-evaluated.

**R023 — Forbidden one-event jump. [L; VP/CK]** A single track switch cannot produce direct NIR↔FIR in a genuine continuous observation. At least two relevant bit flips, a missing intermediate HIR state, or a bad observation are required.

**R024 — FIR/HIR and HIR/NIR transitions may be the same RP. [L; VP]** The directions need not be identical for every affected pair. One child's switch can increase sharing with one sibling while decreasing it with another.

**R025 — Parental attribution. [L; CK]** If the known maternal and paternal assignments on both sides differ only on one track, the parental side is identified. Anonymous pairwise states may identify a child without identifying maternal versus paternal origin.

**R026 — Transition parity. [L; VP/CK]** The change between two observed endpoints specifies the parity of the number of crossovers on each transmitted track: different means odd; the same means even, including zero.

**R027 — Invisible returning excursion. [L; CK partial]** Two switches on the same track can return to its starting state. If no informative observation occurs between them, the pairwise and named flanks cannot detect the excursion. A raw genotype or independently phased cousin anchor inside it can require that intermediate state.

**R028 — Simultaneous or unresolved same-side switches in two children. [L; Partial]** When two siblings change the same parental bit, their comparison with each other stays unchanged. Comparisons between a switching and a nonswitching child change by one. With three siblings this is observationally equivalent, in pairwise equality, to the remaining child changing alone on that side.

**R029 — Two parental switches in the same child. [L; CK partial]** Changing both bits of one child complements its pairwise q to 2−q. HIR can remain HIR while its shared parental side reverses. Consequently an apparently uninterrupted HIR need not mean unchanged inheritance.

**R030 — Switches on different sides in different siblings. [L; Partial]** The pair joining two switching children may change by two or remain unchanged because one contribution increases and the other decreases. Compute the full two-bit transition rather than counting changed comparisons.

**R031 — Side-wide symmetry. [L; Partial]** Complementing every sibling's bit on the same parental side leaves every pair unchanged. A real combination of crossovers and an arbitrary relabeling may be observationally indistinguishable to sibling-only pairwise data. Absolute anchors are needed to distinguish them.

**R032 — Minimal crossover count is only a lower bound. [L/P; VP/CK]** For named flanks, the number of differing track bits is the minimum number of transmitted crossovers. For anonymous flanks consider both homolog orientations and parental-axis alignment. An optimal minimum-switch solution is not proof that additional events did not occur.

**R033 — Nearby events are possible. [P; VP/CK]** No fixed physical or cM separation universally proves that two candidate RPs must be one event. Distinct meioses are not subject to a shared crossover interference constraint.

**R034 — One observed endpoint is not necessarily a separate event. [E; VP]** Several pairwise segment endpoints can belong to one crossover. Group them only where their directions, involved children, intervening observations and localization windows admit a common transition.

**R035 — No duplicate endpoint vote. [W; VP]** A transition in one pair is used once for an RP group; distinct endpoints in the same comparison cannot be assumed to be one event. Association should constrain the whole group span, not chain nearby endpoints indefinitely.

**R036 — Order of two events. [L/E; CK]** If two distinct tracks differ between flanks, test both orders, and compare their intermediate states against raw markers, accepted segments and cousin anchors. If no observation separates the orders, both remain possible.

**R037 — Localization interval. [L/E; VP/CK]** Locate a switch between the last informative evidence of the old state and the first informative evidence of the new state. Report a bracket, with any plotted midpoint or endpoint explicitly identified as representative.

**R038 — Uninformative markers do not localize. [E; Partial]** The nearest called SNPs need not distinguish two inheritance states. Physical marker density overstates localization precision when adjacent genotypes are compatible with both states.

**R039 — Prior versus constraint. [P; VP/CK]** Prefer parsimonious paths or map-supported transitions when observations tie, but permit multiple RPs if a better-supported path requires them. A displayed label or threshold cannot override a logically necessary transition between trusted states.

**R040 — Boundary and scan coverage. [E; VP/CK]** A segment starting at a coverage edge or ending at a coverage gap is not, without internal evidence, a crossover. The earliest and latest markers do not establish the state out to the physical telomere.

### A general transition identity

For parental side s, let f_i be 1 when sibling i changes homolog an odd number of times between two endpoints. Equality between i and j changes if and only if f_i XOR f_j = 1. Compute the new sum of maternal and paternal equality indicators. This single identity generalizes R020–R031 to arbitrary N and any number of flips.

A useful example, starting with all three siblings FIR:

| Post-boundary states A,B,C | Interpretation | Observed sharing |
|---|---|---|
| 01,00,00 | A paternal switch | A–B HIR, A–C HIR, B–C FIR |
| 00,01,01 | B and C paternal switches | Exactly the same pairwise pattern |
| 11,00,00 | Both A tracks switch | A–B NIR, A–C NIR, B–C FIR |
| 01,01,01 | All paternal tracks switch | All FIR, unchanged pairwise observation |

Independent named anchors can distinguish the first two. The fourth has no pairwise RP signature at all.

## 4. Raw SNP and genotype-based constraints

**R041 — One allele per inherited homolog. [L; VP/CK]** At a biallelic locus there are four latent ancestral alleles, one on each of the parents' two copies. Siblings sharing a track must inherit the same allele there, barring mutation or bad calls.

**R042 — Diploid genotype prediction. [L; VP/CK]** For a state (m_i,p_i), its predicted genotype is the unordered pair of the allele on maternal m_i and paternal p_i. Exact comparison uses both alleles, not a majority vote of pair bars.

**R043 — Opposite homozygotes. [L/E; VP/CK]** Reliable AA versus BB, where A and B are distinct alleles, excludes sharing either immediate-pedigree homolog at that locus in the standard model. In practice a single opposite-homozygote observation may be a genotyping error.

**R044 — FIR genotype equality. [L/E; VP/CK]** True FIR requires the same unordered genotype at every fully called locus, except genuine mutation or error. One mismatch is evidence against perfect observed compatibility, not necessarily against the underlying long FIR.

**R045 — HIR allele intersection. [L/E; VP/CK]** True HIR requires at least one common allele. Sharing an allele, or even having identical SNP genotypes, does not prove that the copies are IBD.

**R046 — Homozygous-child propagation. [L; Partial]** A called homozygous child fixes the alleles on both homologs that child inherited. This can constrain other children who share either of those copies.

**R047 — Heterozygous-child subtraction. [L; Partial]** When one inherited allele is known, a reliable heterozygous child's other allele follows by subtraction. This may propagate information through additional sharing constraints.

**R048 — Tested-parent transmission. [L; Future]** A homozygous parent identifies the transmitted allele at a called locus. A heterozygous parent's genotype can restrict the alternatives; a phased parent can identify homolog transmission at informative sites. Parent and child must share at least one allele, subject to genotyping errors and exceptional inheritance.

**R049 — Different homologs can carry the same allele. [L; VP/CK]** A locally homozygous parent can transmit either homolog with the same observed SNP allele. Identical alleles do not imply absence of crossover or identical homolog origin.

**R050 — Joint allele consistency. [L; VP/CK]** For a biallelic marker enumerate the 2^4 possible ancestral allele configurations, or an equivalent exact calculation, for each candidate inheritance state. Count the minimum number of incompatible called sibling genotypes.

**R051 — Error attribution is not unique. [E; VP/CK]** The minimum incompatible-call count does not identify the incorrect kit or base. Do not count a single bad call N−1 times merely because it appears in many pairwise comparisons.

**R052 — Missing, repeated and incompatible markers. [W/E; VP/CK]** Normalize chromosome, build, allele orientation and positions; exclude no-calls, duplicate/nonindependent positions and unsupported multiallelic cases. Do not treat an uncalled allele as a mismatch or as positive support.

**R053 — Raw evidence must survive smoothing. [E; VP/CK]** Retain the original genotype calls and evidence provenance. A repair in a pairwise comparison changes a derived observation, not the original DNA file.

**R054 — Error cluster versus isolated mismatch. [E/P; VP/CK]** A geographically coherent cluster of incompatible calls deserves a phase/RP or data-quality investigation; one isolated error in an otherwise strongly supported block may be noise. A local cluster can also arise from bad mapping or shared technical artifacts.

**R055 — Compare a missing-RP hypothesis against the best constant hypothesis. [E/P; CK]** A proposed internal one-switch or returning two-switch path must improve on the best constant state, not merely on the user's possibly wrong existing assignment. Otherwise a single bad label may be misdiagnosed as crossovers.

**R056 — Independent raw-SNP discovery. [E; CK partial]** Scan incompatible-marker clusters and compare constant, one-switch and two-switch fits, even where no accepted HIR/FIR boundary exists. Restrict candidate cuts by evidence or report search incompleteness. The current checker proposes such cuts for review; automatic expanded-grid reinference remains incomplete.

**R057 — Uninformative runs. [L/E; Partial]** If all candidate states predict the same called genotypes across an interval, exact SNP comparisons cannot distinguish their RP histories. Preserve alternatives even if one has a slightly better prior.

**R058 — Allele reconstruction versus state reconstruction. [L; Future]** Assign an allele only when every admissible reconstruction gives that allele (or a separately calibrated probability warrants an uncertain imputation). A unique GP color does not guarantee phase-resolved SNP data at every marker.

## 5. Segment detection, noise and RP quality guards

**R059 — A reported MATCH is positive at-least-one evidence. [E; VP/CK]** A detected matched segment may include FIR portions. It must not automatically be interpreted as exclusive HIR across its entire length.

**R060 — Positive FIR has stronger specificity. [E; VP/CK]** A well-supported full-identical segment is evidence for both copies, and a change to or from such a segment is a useful RP anchor. Verify whether it is independently supported by raw calls.

**R061 — Nonreporting is censored evidence. [E; VP/CK]** No accepted segment can result from cM/SNP cutoffs, gaps, false negatives or missed alignment. A sibling pair with a known table but no reported match is weak negative evidence at most, unless raw data support actual nonsharing.

**R062 — Missing FIR is not affirmative HIR. [E; VP/CK]** A positive MATCH with no accepted FIR cannot categorically exclude true FIR. Missing the entire FIR table makes the distinction even less identifiable.

**R063 — Positive NIR support. [E; VP]** Clusters of reliable opposite homozygotes support actual IBD0. The improved pipeline distinguishes them from unsupported black scan intervals and does not impose unsupported NIR as a hard anchor.

**R064 — Short genuine intervals are possible. [L/E; VP/CK]** There is no universal lower genetic or physical size of a real inherited interval. A genuine short HIR, FIR or returning switch may fall below the usual reporting threshold.

**R065 — Scanner thresholds are operational. [P; VP]** The user's 1 cM / 75 SNP experiment increases sensitivity to short sibling segments; it also increases incidental/noisy calls. In this scanner the reported length/count tests are strict greater-than thresholds. These values are not general-purpose distant-cousin IBD acceptance thresholds.

**R066 — The three axes are distinct. [E/W; VP/CK]** Physical length in bp, genetic length in cM, and count of informative markers measure different things. A long physical region with few SNPs or little recombination may be poorly supported.

**R067 — Isolated red-marker smoothing. [P; VP]** The inherited repair routine relabels an isolated opposite-homozygote comparison as yellow when no neighboring crimson marker lies within the configured mismatch distance. This may remove an isolated error, but must not erase the original raw call.

**R068 — Isolated interruption of FIR. [P; VP]** The inherited green smoothing can bridge a single yellow/crimson observation flanked by sufficient green markers. The smoothing window is marker-count based and not itself a physical gap criterion. Compare repaired and unrepaired evidence.

**R069 — Transitive FIR repair. [L/E; VP improved]** A short HIR hole can be contradicted by an independent path of positive FIR comparisons via other siblings. Under true FIR the transitive conclusion is exact; applying it to scanner observations is conditional. The current guard does not overwrite NIR/UNKNOWN intervals by this rule.

**R070 — Sparse NIR excursion guard. [P; VP improved]** A returning excursion supported only by two sparse mismatch loci in affected comparisons, with a mismatch fraction ≤0.01, more than the HIR SNP minimum and consistent inverse transitions/flanks, may be downgraded. This is a specific quality heuristic, not a ban on real short NIR.

**R071 — Marginal FIR and impossible joint interval. [P; VP improved]** A very marginal FIR followed by an invalid joint interval may be reviewed when the combined net transition identifies one sibling (the current length limits are 1.1× and 2× the FIR cutoff respectively). Retain strong contradictory observations.

**R072 — Rapid reversal cluster guard. [P; VP improved]** Three synchronized FIR→HIR→FIR→HIR transitions attributable to the same child may be reduced to one provisional event only under the implemented multi-evidence guard: complete affected pairs, constant FIR among other siblings, marginal overlapping interior FIR, compatible flanks and ≤0.5 cM sex-averaged genetic span. Missing or strong contrary evidence retains candidates.

**R073 — Sparse repair-dependent FIR quality. [P; VP improved]** A purported FIR island depending on repaired calls can have its anchor status weakened when its local called-marker density is below half the flanking density, the joint flanks agree, NIR flanks have raw support and required coverage is present. Inference may still retain it. The 0.5 ratio is experimental.

**R074 — Unsupported NIR bridge localization. [E/P; VP improved]** Between distinct positive-support flanks permitting a single child crossover, an intervening fully covered gap without NIR cluster support may be treated as uncertain rather than two forced events. The midpoint is a representative RP, not its exact location.

**R075 — Preserve competing evidence streams. [W/E; VP/CK]** Graphics, segment tables and raw genotypes derived from the same tests are correlated. A rendered bar must not be scored again as an independent genetic observation on top of its own source table.

**R076 — Re-evaluate on threshold sensitivity. [P; VP/CK partial]** Changing scan thresholds, repair settings or map priors should reveal fragile calls, not silently rewrite factual anchor assignments. Prefer an improvement that remains under reasonable alternative models.

## 6. Cousin and other relative evidence

These rules are central to extending sibling-only visual phasing. A positive segment can convey ancestral-origin information in addition to a generic degree of matching.

**R077 — Absolute GP anchor. [E; CK]** A well-established IBD segment with a known relative whose connection is specifically through one GP supports that named color on the corresponding parental track of the matching sibling, over the actual supported interval.

**R078 — Parent-side or GP-couple evidence is a disjunction. [E; CK]** A paternal first cousin normally supplies evidence for a copy descending from one of the two paternal GPs, not for one particular GP without further phasing or lineage evidence. The constraint is an OR, not two requirements.

**R079 — Multiple ancestry paths. [E; CK partial]** Double cousins, pedigree collapse, relationships on both parental sides and undocumented paths require a set of possible origins. Do not enforce a single GP or common relative-side homolog where the relationship does not establish it.

**R080 — Restrict the actual interval. [E; CK]** Apply a cousin constraint only where the supported IBD segment overlaps a phase core. A segment crossing several workbook columns can constrain each overlap, but one small overlap does not prove the whole column.

**R081 — Interval-specific lineage. [E; CK]** A cousin's global relationship may allow several grandparents while a particular phased segment identifies one. An override narrows the allowed set only within the established segment, chromosome and relevant sibling.

**R082 — Propagate through verified sibling sharing. [L/E; CK]** If a sibling inherits a positively identified GP on a track and another demonstrably shares that same parental homolog, propagate the assignment. True FIR permits propagation of both named tracks, not just one.

**R083 — Propagate opposition on the known side. [L/E; CK]** If A is assigned to GP1 and B is demonstrably opposite A on that parent axis, then B descends from GP2 at that locus. This is logical elimination, much stronger than merely noting that B has no cousin match.

**R084 — HIR-side disambiguation. [L/E; CK partial]** An independent known-side equality can identify which side accounts for an otherwise unspecified HIR. Once that side is known, the other side must differ. A true FIR rules out an opposite assignment on either side.

**R085 — Common relative, common haplotype. [E; CK]** Two siblings matching the same known-side cousin on overlapping coordinates favor equal homolog origin only if those matches represent the same related haplotype. Presently the same-side overlap rule is soft/conditional, not proof of triangulation.

**R086 — Triangulation. [E; Partial]** Properly phased or otherwise established three-person IBD on the same ancestral haplotype provides more informative relative constraints than three pairwise matches alone. Unphased overlaps, especially in endogamous families, can involve different copies or ancestral paths.

**R087 — Different known GP anchors. [L/E; CK]** Two verified assignments to different grandparents on the same parental side at the same locus imply those siblings do not share that side. They may nevertheless share the other side (HIR).

**R088 — Incompatible anchors within one child. [L/E; CK]** Two mutually exclusive absolute GP anchors on the same track at overlapping coordinates cannot both be correct in the standard model. Investigate genuine phase, origin, interval boundaries and data quality; an RP cannot make overlapping incompatible assignments true at the same locus.

**R089 — Opposite anchors across an interval require a transition. [L/E; CK partial]** If disjoint intervals on one child's track establish GP1 on the left and GP2 on the right, an odd number of switches is required between them. This can expose an RP omitted by the HIR/FIR scanner.

**R090 — Equal flanking anchors do not exclude internal changes. [L/E; CK partial]** GP1 on both flanks requires even switch parity. An independent GP2 anchor inside requires at least two crossovers on that track, even if no accepted sibling segment endpoints show them.

**R091 — A cousin match endpoint is not necessarily the sibling's RP. [E; Partial]** It may arise from the cousin's own recombination, an earlier ancestral meiosis, segment truncation or detection failure. Use differential matches, sibling data and raw SNPs to localize the event.

**R092 — Nonmatching cousins. [E; CK]** A missing cousin match is not ordinarily a negative GP assignment. The cousin may have inherited another homolog of the same ancestor, no copy from that ancestor in the interval, or a segment below the threshold.

**R093 — Conditional exclusion with an identified haplotype. [L/E; Future]** If reliable phase and sufficiently complete evidence establish that a particular IBD haplotype H is absent from a sibling's relevant parental chromosome, that sibling cannot carry H there. A failed provider/Q-match call alone does not establish the premise.

**R094 — Sibling-specific and pair-specific coverage. [E; CK]** Evaluate each cousin comparison over its own actual reported coordinates. Neither whole-chromosome matches nor matches to other siblings may be projected into unobserved regions.

**R095 — Nonindependence of relative observations. [E/W; CK partial]** Repeated platform calls, overlapping matches, and closely related cousins can reflect the same inherited block. Deduplicate equivalent constraints; do not multiply them into artificially high confidence. Independent branches can add information, not necessarily independent likelihoods.

**R096 — Descendant assignment. [E; Partial]** A deceased sibling's child carries a mosaic of that sibling's two homologs on the relevant parental side. A known cousin match can identify a transmitted ancestral segment; testing/phasing the child's other parent can distinguish the two sides and greatly strengthen recovery.

**R097 — Ancestor-specific versus regional evidence. [E; Future]** Geographic or population affinity (e.g. multiple Swedish or Westphalian matches) can motivate a line-of-origin hypothesis. It does not alone identify a specific grandparent or establish recent IBD. Strong, well-documented path and interval evidence is more specific.

**R098 — More evidence is optional, not a prerequisite. [W; CK]** The checker must still diagnose and propose useful hypotheses from N siblings, trusted existing assignments and saved pairwise tables when no additional cousins are available.

**R099 — Joint use of anchors and SNPs. [E; CK partial]** A cousin anchor can choose between inheritance vectors that explain exactly the same raw genotypes, and raw genotypes can counter a questionable cousin-derived assignment. Neither evidence type should simply overwrite the other without an explicit conflict review.

## 7. Collateral recovery of untransmitted ancestral DNA

### The qualification to Athey (and to rules based only on siblings)

Athey's limitation applies to reconstruction **from the sampled children**. It does not imply that an ancestral haplotype absent from that sibship has ceased to exist in all descendants. A collateral branch may preserve a transmitted copy of the very same ancestral haplotype. In that enlarged observation set, the missing sequence is not necessarily missing.

Take two brothers F and U who both carry the same GP-derived haplotype H at a locus. F is the father of the tested siblings; U is the first cousin's father. Suppose every tested sibling inherited F's other homolog, whereas U transmitted H to the cousin.

    common GP:                 H | H'
                              /       \
    father F:                H | J    H | K : uncle U
    tested siblings:          J J J    H     : first cousin

J and K are other parental homologs, not necessarily the same physical sequences. In this example they descend from the other common GP; the cousin may also carry a homolog from her mother that must be phased away. The first cousin carries H, although none of the tested siblings inherited F's copy. If that H is phased and **the fact that F carried that same H is independently established**, F's untransmitted alleles can be recovered at the observed markers. The GP's H can likewise be reconstructed locally.

The difficult condition is not merely that F and U both received DNA from the same GP. The GP had two copies at that locus. They might have inherited different copies. The GP-of-origin label alone therefore cannot establish that the cousin's haplotype fills the father's missing copy.

Two hypotheses can produce the same observation of a cousin who does not match the siblings:

| Hypothesis | F's GP-derived copy | U's GP-derived copy | Tested siblings carry U's copy? |
|---|---|---|---|
| Shared surviving copy | H | H | No |
| Separate GP homologs | H' | H | No |

The cousin can still recover an ancestral GP haplotype in the second hypothesis, but not necessarily F's missing homolog. This distinction is essential.

**R100 — Observation-set-relative identifiability. [L; Future]** DNA not transmitted to any sampled child is not directly recoverable from those children's genotypes alone. Enlarging the sampled descendants may introduce observations of that DNA.

**R101 — Collateral ancestral recovery. [E; Future]** A tested child of the parent's sibling may preserve an ancestral haplotype absent from the tested sibship. With reliable ancestral attribution and phase, record it as recovered ancestral DNA without automatically assigning it to the missing parent.

**R102 — Recover the missing parental copy only with a transmission bridge. [L/E; Future]** To insert the collateral haplotype into the missing parent's reconstructed genome, show that the parent carried that particular ancestral copy. A direct parental/uncle comparison, surviving descendant of the parent, phased close relative, or sufficiently constraining pedigree-wide inference may provide such a bridge.

**R103 — Elimination requires actual exclusion. [L/E; Future]** Suppose the father's GP-origin track is established as H, the cousin is known to carry H IBD, and each tested child is demonstrably opposite that paternal copy. H is then a missing paternal homolog in the sampled sibship, not simply an undetected cousin match. The conclusions must be limited to supported intervals.

**R104 — Recover alleles, not merely SNP coordinates. [L/E; Future]** A phased copy H determines the ancestral allele at each reliable, overlapping typed marker. Usually the SNP coordinate already exists in the siblings' data; it is the ancestral allele on an unrepresented homolog that is missing.

**R105 — Unphased collateral genotype is insufficient in general. [L/E; Future]** Homozygous calls on the identified IBD segment may determine the allele directly. Heterozygous calls need phasing, parental data, compatible overlaps, or additional constraints. A list of segment endpoints by itself contains no allele sequence.

**R106 — Distinguish GP reconstruction from parent reconstruction. [L/E; Future]** Recovering one of GP's two homologs at a locus does not establish that every child of GP inherited it. Maintain separate variables for ancestral copies and the mosaic transmitted in every descendant meiosis.

**R107 — Extend to an nth ancestor. [E; Future]** The same logic applies to any ancestor with tested collateral descendants. Use a pedigree graph whose edges represent specific homolog transmission paths, allowing changes across successive meioses. Each extra generation increases possible ancestral-copy paths and uncertainty.

**R108 — Overlap and stitch only on established identity. [E; Future]** Combine phased segments from different descendant branches where the same ancestral homolog is established over their overlap. Do not join merely adjacent same-GP matches or extrapolate through an unresolved ancestral crossover.

**R109 — Reconstruct both ancestral copies when distinguishable. [E; Future]** Complementary descendants can identify two different homologs of one GP. Label them separately and record the evidence supporting their distinction. Where only one survives in the observed descendants, the other remains unresolved.

**R110 — Recovery provenance. [W; Future]** Store ancestor identity, homolog identifier (or alternatives), physical interval, SNP/allele calls, transmitting pedigree paths, phasing method, supporting kits and uncertainty. Never confuse a reconstructed ancestor with a directly genotyped kit.

**R111 — No recovery from an absent observation alone. [L/E; Future]** True DNA can be absent from every sampled branch. No method recovers its exact bases purely by elimination of all other observed possibilities unless additional constraints fix those bases. Population-based imputation is a separate, probabilistic method.

**R112 — Recoverable versus observed coverage. [L/P; Future]** Under simple independent Mendelian transmission, at a locus the probability that a specified parental homolog is absent from all N children is 2^(-N). The probability both homologs are represented is 1−2^(1−N). These are expected locus-level quantities, not a guarantee of full-chromosome coverage.

**R113 — Account for shared transmissions in collateral pedigrees. [L/P; Future]** Collateral descendants are not independent direct offspring of the ancestral GP. Several descendants of one child all depend on that child's initial transmission. An ancestral homolog lost in that child's meiosis cannot be recovered from anyone below that child.

### Expected recovery from collateral branches

For one specific ancestor homolog H at one locus and a descendant g transmissions away, its unconditional transmission probability along one pedigree path is 2^(-g). Along a collection of *edge-disjoint* paths descending from different children of that ancestor, the probability that H is observed in at least one sampled descendant can be calculated from the corresponding independent path probabilities. When paths share an edge, calculate jointly, not with a naive independent product.

For a simple tree, define U(v) as the probability that H, **conditional on being present in person v**, is not observed in any sampled members of that person's descendant subtree. If v is directly sampled with perfect phased observation, U(v)=0. Otherwise, for children c of v,

    U(v) = product over children c of [ 1/2 + (1/2) U(c) ]

A child either does not inherit H, or inherits H but H goes unobserved below that child. With no sampled descendants U(v)=1. The probability of at least one recovery is 1−U(ancestor). This simplified recursion assumes independent transmissions to children, one distinguishable copy, no pedigree collapse or other path, and perfect detection. A real pedigree with multiple routes, ascertainment, phase uncertainty and linked loci needs a more general joint model.

| N direct children sampled | Expected fraction of parental homolog-copy content observed at a locus | P(both parental copies represented) |
|---:|---:|---:|
| 2 | 75% | 50% |
| 3 | 87.5% | 75% |
| 4 | 93.75% | 87.5% |
| 5 | 96.875% | 93.75% |
| 6 | 98.4375% | 96.875% |

For three siblings, the two parents can each have missing homologs in different intervals. The 87.5% expectation refers to homolog-copy representation, **not** 87.5% of phased ancestral genotype calls guaranteed accurate. Detection and identifiability can reduce practical coverage. Collateral branches can increase the ancestral coverage, but will not in general supply every missing copy of each immediate parent.

### Proposed software representation

This is a distinct future module, not a change to the existing cousin segment constraints.

    Ancestor A
        homolog 0 at [start,end] — phased SNP vector / unknowns
        homolog 1 at [start,end] — phased SNP vector / unknowns
        transmission edges to children (local origin, confidence)
        observations in sibling group and collateral descendants
        possible paths / origin alternatives
        support and conflict provenance

Separate the outputs into (1) directly observed descendant sequence, (2) inferred ancestral copy, (3) inferred copy of a specific missing parent, and (4) unresolved sites. Derive a reconstruction only for the interval and markers actually phased. For example, a first cousin may recover a GP-derived haplotype across 15 Mb, but support the deceased father's copy across only a 5 Mb intersection with independent transmission evidence.

## 8. Genetic distance and crossover probabilities

**R114 — Map distance, not physical span alone. [P; VP/CK]** Integrate the local cumulative genetic map over a candidate interval. Two physical intervals of the same width can have very different crossover priors.

**R115 — Correct genome assembly. [W; VP/CK]** The current Bhérer maps are Build 37. Confirm the raw genotypes and segment endpoints are in the same coordinate system; do not compare Build 38 values or differently normalized positions directly.

**R116 — Sex of transmitting parent. [P; VP/CK]** Use the female map for a maternal meiosis and male map for a paternal meiosis. The child's sex does not determine the autosomal recombination map for that transmission.

**R117 — Interpolate cumulative cM. [P; VP/CK]** Use piecewise linear interpolation between valid cumulative map positions and subtract interpolated endpoints. This preserves the local piecewise-constant rate of the supplied map. Smooth extrapolation or arbitrary high-order interpolation is not extra empirical information.

**R118 — Haldane switch-parity model. [P; VP/CK]** With d in Morgans and Poisson crossovers, the probability of an odd number of events is r=(1−exp(−2d))/2. For cM divide by 100. This is a switch-parity probability, not a probability of exactly one crossover or of a detected RP.

**R119 — Transition log odds. [P; VP/CK]** For independent transmitted copies under the simplified map model, the negative log odds cost of a specified flip relative to no flip is ln((1−r)/r). Sum these costs across tracks. The current solver scales them into heuristic evidence-cost units; the objective is not a calibrated posterior.

**R120 — Anonymous-axis ambiguity. [P; VP]** Until maternal and paternal origin is known, a sex-specific map preference is probabilistic. Consider axis/orientation alternatives or a sex-averaged control rather than treating inferred parent sex as a fact.

**R121 — Interval-dependent cost must follow actual brackets. [P; VP/CK]** Integrate across a defensible RP localization bracket, not an arbitrary entire phase-block length. Competing grids or cut positions can change the prior; do not misrepresent heuristic brackets as precise confidence intervals.

**R122 — Map coverage and finite resolution. [W/P; VP/CK]** Outside reliable map coverage, use a documented fixed-cost fallback rather than inventing a zero probability. The current floor prevents zero map distance from automatically prohibiting a candidate.

**R123 — Interference and biological complexity. [P; Future]** Crossover interference affects the joint spacing of crossovers within a meiosis. An interference-aware renewal/counting model could refine double-event priors. It should not impose interference between separate children or parental meioses. Gene conversion and rare nonstandard inheritance need separate models.

**R124 — No obligatory observed switch. [L/P; Future]** The transmitted chromatid can have no observed switch in a chromosome or region even though meiosis included crossovers elsewhere or on other chromatids. Do not enforce at least one RP per child per chromosome.

**R125 — Map support is not individual proof. [P; VP/CK]** Higher local recombination rate supports a candidate statistically, but a population map does not identify the actual breakpoint or demonstrate that a proposed double crossover occurred. Strong direct evidence can justify low-prior events.

## 9. Workbook validation and localization

The visual-phasing workbook is a human-curated hypothesis plus derived scanner evidence. It is not itself a genotype dataset.

**R126 — Four named GP colors. [W; CK]** Learn a one-to-one mapping between four distinguishable fills and four base GP labels; detect ambiguous or conflicting mappings. Ignore parenthetical ancestor-name annotations when normalizing the base label.

**R127 — Row and side conventions. [W; CK]** Each sibling has separate maternal/paternal rows (typical three-sibling layout: 11–12, 14–15, 17–18). Detect the actual name column and layout rather than hardcode it. A vertical merge obscuring independent tracks is invalid.

**R128 — Color-text agreement. [W; CK]** Flag mismatched known label and fill, missing fill/text, wrong parental color, mixed/unsupported style and unrecognized labels. A contradictory style is not automatically a factual anchor.

**R129 — Black versus white. [W; CK]** Explicit consistent populated black-font GP labels are the user's high-confidence facts and fixed constraints in normal decoding. White assignments are provisional. Blank/placeholder cells are unknown; automatic font is not independent evidence of high confidence.

**R130 — Known switch without RP. [W/L; CK]** At the boundary right of a row-9 label column, a change in an assigned track must be explained by an RP attributed to that sibling. If styles and assignments are correct, an absent or different label is inconsistent.

**R131 — RP without known switch. [W/L; CK]** A named RP with both assigned tracks known and unchanged contradicts a one-visible-switch interpretation. Investigate erroneous attribution, superfluous boundaries or a hidden even-switch interval. Do not use the rule when a necessary track is unknown.

**R132 — Multiple tracks or siblings at one boundary. [W/E; CK]** Flag multiple changes and multiple RP names for review, not as biologically impossible. Two true events may be collapsed into one workbook boundary.

**R133 — Invalid or terminal RP. [W; CK]** Flag ambiguous names/initials, labels outside the phase region and a nonignored label on the final block with no following block.

**R134 — Explicit unresolved exceptions. [W; CK]** Preserve documented Ignore boundaries; they suppress applicable RP continuity checks, not all independent evidence in those blocks.

**R135 — Match by actual sheet and column. [W; CK]** Never refer to a coordinate or column from an earlier workbook revision as if it belonged to the current file. Record input path, sheet, cell coordinates, physical bounds and mapping provenance.

**R136 — Default numeric evidence. [W; CK]** Use the workbook's saved B:F sibling MATCH and FIR tables as primary numeric interval evidence (chromosome, start, end, SNP count, cM). Cousin and unrelated tables must not masquerade as sibling comparisons.

**R137 — Correct plotting axis. [W/E; CK]** Align phase columns using the generating axis: physical bp, cM or legacy marker-order display. Old marker-index widths may be approximated by common raw SNP rank; they must not automatically be interpreted as physical length.

**R138 — Ordered endpoint alignment. [E/P; CK]** A numeric endpoint set can be a superset of RPs. Select a consistent ordered alignment, preserve close separate endpoints when necessary, and retain near-optimal mappings rather than force an arbitrary matching position.

**R139 — Stable cores and uncertain gaps. [E/W; CK]** Score evidence within provisional stable cores separately from RP gaps. A mixed bar near an uncertain boundary may be a mapping/cutoff issue. Do not compare the entire graphical column as if it had exact physical borders.

**R140 — Alignment uncertainty blocks automatic fills. [W; CK]** Missing coverage, overlapping bounds, excessive residuals and ambiguous physical fallback mappings require review. Authoritative coordinates can override the provisional map.

**R141 — Independent graphical validation. [W; VP/CK]** Check recognized bars against the same inheritance model projected into graphic space. Jointly consistent serialized lower bands are required for an inferred graphic, but consistency of the rendered output does not establish biological truth.

**R142 — Audit coverage and omission. [W; CK]** Explicitly report unscored pairs, skipped sheets, missing markers, excluded loci and unknown core regions. Silence is not a successful validation where input was incomplete.

## 10. Correction hypotheses and reporting

**R143 — Enumerate alternatives rather than diagnose by warning count. [P/W; CK]** One error may cause several warnings. Compare concrete candidate assignments and paths against the same positive evidence rather than treating each symptom as an independent vote.

**R144 — H0 is the reference. [W; CK]** Retain current valid assignments and optimize constant completion of unknown tracks. Compare each correction with that baseline, not an arbitrary existing incomplete state.

**R145 — Constant corrections. [W; CK]** Evaluate H1 (a single known-track label change across a core) and H2 (multiple label changes) where admissible, keeping neighboring phase context.

**R146 — Existing edge corrections. [W; CK]** Review H3 (remove a superfluous RP), H4 (relocate a boundary into a proposed internal cut) and H5 (change its switching-child attribution). Currently these are derived annotations on candidate paths, not independently exhaustive searches.

**R147 — Internal changes. [W; CK]** Evaluate H6 (one internal track switch) and H7 (two internal flips, including a returning excursion). Score the same retained candidate grid for alternatives. State the search bounds and whether cuts were omitted.

**R148 — Protect factual anchors throughout all paths. [W; CK]** A recognized high-confidence black assignment constrains every internal interval, not just the flanks or whole-column average. A competing hypothesis that requires it to change is inadmissible in the normal correction/fill evaluator.

**R149 — Exceptional possible anchor-label anomaly. [P/W; CK]** A separate diagnostic may counterfactually alter exactly one black anchor across its core while retaining other known labels. The current implementation applies a 50-unit penalty and compares against the best anchor-preserving path in both scoring policies; both gains must reach 0.25, with substantial direct conflict improvement and no increase in direct-conflict categories. It never authorizes an edit. This policy is meant to flag an evident label typo or evidence/mapping anomaly, not to casually challenge established cousin facts.

**R150 — Evaluate real evidence improvement. [P/W; CK]** Compare raw incompatible calls, positive FIR/MATCH disagreements, relative evidence and transition cost separately. Improvement due solely to fewer RPs, weaker label preference or unreported matches is not proof of a correction.

**R151 — Hide degrading hypotheses in the human report. [W; CK]** Suppress candidate corrections with negative expected objective gain against H0; retain full diagnostic results programmatically and retain equal alternatives where informative. A high-confidence violation is not presented as an ordinary correction.

**R152 — Score robustness. [P; CK]** Test a sensitivity policy with different priors/soft evidence weights and little or no weight on unsupported absence; a useful recommendation should improve direct evidence and remain plausible under a reasonable alternative model.

**R153 — Keep tied answers. [W; VP/CK]** Retain alternative equally supported states, orders and RP labels. A selected representative path or alphabetic ordering is not uniqueness.

**R154 — Conservative fill only. [W; CK]** Fill a blank workbook cell only where a uniform named assignment is robust across applicable inference intervals and scoring policies, local positive/raw support exists and no anchor/mapping conflict blocks it. Retain the populated assignments and all RP columns.

**R155 — Non-destructive correction. [W; CK]** Default to a new workbook copy, preserving the source, and report recommended changes and their evidence. No populated cell or RP is silently changed by the correction-hypothesis evaluator.

**R156 — Actionable summaries. [W; CK]** Prioritize credible positive-gain corrections and unresolved factual-anchor conflicts; present the detailed findings in numeric chromosome order and include exact cells/intervals, evidence and next steps. Negative-gain noise should not obscure useful cases.

**R157 — Local versus chromosome-wide inference. [W/P; VP/CK partial]** Local review held to neighboring states may miss corrections requiring several adjacent columns to change together. Re-evaluate the whole chromosome after accepted manual corrections; future integration should allow the expanded candidate grid to feed a global constrained decoder.

**R158 — Independent validation and calibration. [W/P; Future]** Compare candidate algorithms on independent families with known parent genotypes and curated recombination truth, including deliberately injected errors, missing segments and close events. Objective-unit margins are not calibrated probabilities or evidence that any one visible workbook is correct.

## 11. Special biological and technical cases

**R159 — The autosomal model has limits. [L/W; CK excludes nonautosomes]** X chromosome inheritance depends on sex and pseudoautosomal status; Y and mitochondrial inheritance use other models. Do not apply four-GP autosomal constraints to them unchanged.

**R160 — Half-siblings and other pedigrees. [L/W; Future]** The two-bit full-sibling model assumes two common parents. Half-siblings, donor conception and more complex pedigrees need a graph of actual parental copies, not a forced common four-GP model.

**R161 — Additional ancestral IBD. [E; Future]** In endogamy or pedigree collapse, two different immediate parental homologs may themselves be IBD further back. A provider's apparent FIR/HIR can exceed immediate-pedigree sharing. Distinguish track identity from deeper ancestral sequence sharing.

**R162 — Rare exceptional inheritance and artifact. [E; Future]** Structural variation, mosaicism, gene conversion, uniparental disomy, allele calling/strand errors and sample identity problems may violate the simple diploid model locally. Flag alternative explanations; do not convert every dense discordance into ordinary crossovers.

**R163 — Event invisible in sampled markers. [L/E; Future]** Even a known GP-of-origin change may be unidentifiable to an SNP array if informative variation is absent. A method may exclude specific alternatives or infer a broad interval, but cannot reconstruct an exact unobserved sequence or event coordinate without data.

## 12. Athey's limitations reconsidered

Athey (2010) describes phasing multiple children with one tested parent. His limitations are meaningful for that observation set. He also explicitly discusses cousin comparisons for origin labeling earlier in the paper, so the novelty is not the mere use of cousins, but their integrated role as constraints on otherwise ambiguous inheritance paths and, where possible, recovery of missing ancestral copies. Later HAPI-RECAP research demonstrates the practical value of incorporating IBD between reconstructed parental haplotypes and other relatives.

| Limitation or ambiguity | Additional evidence that can help | Remaining limit |
|---|---|---|
| Multiple closely spaced crossovers difficult to assign with three siblings | Full N-sibling constraints, raw SNP fits, positive GP/cousin anchors, test both orders | No method resolves order if all available observations are unchanged by it |
| Same/different genotypes may arise from IBS and uninformative parental alleles | Raw joint allele constraints, tested/phase-resolved parent, phased collateral haplotype | Identical alleles alone do not identify homologs |
| More than one child may have transmitted the same parental copy everywhere in a region | Independent collateral descendant can preserve the other ancestral copy | Need separate evidence that the specific untransmitted parent copy is that same ancestral haplotype |
| Part of a parental chromosome not passed to any sampled child | A sibling of the parent, another descendant, or qualified collateral reconstruction may supply its sequence | Sampled children alone cannot directly supply missing alleles; no exact reconstruction if no informative copy/constraint exists anywhere |
| Parent/GP origin ambiguous even with consistent sibling comparisons | Known relatives, pedigree and modest sex-map priors | Relative matches cannot label a particular homolog when multiple routes remain possible |
| X chromosome special cases | A sex-aware X/PAR inheritance engine and appropriate relatives | Autosomal rules cannot simply be reused unchanged |

The extended formulation differs from the original limitation chiefly by making *the observation set* explicit. Collateral data can change the mathematical identifiability of a problem. They do not remove the need to demonstrate ancestral-copy identity.

## 13. Worked examples inspired by our investigations

These are interpretation patterns, not validated revisions to a particular workbook. Coordinates and descriptions are from the project's prior review conversations; recheck the actual working file and raw data before making a change.

### Example A — Chr19, close events near 51.4 Mb

A single-event model can be equivalent in pairwise observations to two different siblings switching on one side (R028). It can also fail where an unobserved returning excursion occurs (R027). Swedish ancestral anchors or other high-confidence family-tree assignments can restrict the actual track states (R077–R091). Compare both crossover orders and a one-event model using raw SNP incompatible-call counts and actual cousin intervals. A local Bhérer map gives a prior, not confirmation (R114–R125). If one or both alternatives would change a factual black assignment, flag the conflict rather than overwrite it (R148–R149).

### Example B — Chr19, John Evans matches Ray and Diane but not Tom

A long positive IBD interval shared with Ray and Diane can support their sharing the same ancestral copy if a common origin and relative homolog are established. The lack of a reported Tom match, even after loose Q settings, is not alone a proof of opposite GP assignment. If raw/phased evidence demonstrates nonsharing of the exact anchored haplotype, logical exclusion becomes possible. A pairwise HIR or FIR pattern can then constrain the remaining tracks (R082–R093).

### Example C — Chr1, potential RP near 4 Mb

Where a known paternal cousin's segment differs in extent between siblings, test a missing RP, differing relative/ancestor segment boundaries, and mapping errors. The cousin's actual shared interval supports a GP assignment; its endpoint need not be the sibling's RP. Require positive support for a changed local state beyond that endpoint, or raw SNP evidence, before concluding an RP exists (R037, R055–R056, R089–R091).

### Example D — Chr2 short FIR; Chr4 short HIR

A positive transition in one comparison can locate a candidate even if another expected short FIR/HIR was omitted by the scanner threshold. A 1.1 cM inherited interval is not biologically implausible merely because it fails a reporting threshold. Examine raw markers and all pairwise states; do not create an additional crossover merely to reconcile a missing reported segment (R059–R066).

### Example E — Chr16, anchored Schumacher interval

Given the user's established Schumacher cousin interval 83–90.2 Mb and a reported Ray/Diane match with Cathy around 86.3–90.1 Mb (Q=30), any proposed correction should preserve the verified, correctly mapped black-font assignments. Tom's suggested RP near 89.9 Mb is an investigation target, not proof merely from the other siblings' match endpoints. Test which track changes, raw and table evidence, actual cousin overlap and the alternative no/relocated RP explanations.

### Example F — Niece of three siblings and recovery of deceased father's DNA

The niece can inherit different homologs of her deceased father along the chromosome. A phase-established paternal segment may represent an ancestral copy not found in any of the three living siblings. If her mother's data are available, subtract or phase away the maternal contribution. A known paternal cousin match supports ancestral attribution. To recover a specific absent father's haplotype, use the niece's paternal transmission, not her unphased diploid genotype or absence of a reported match alone. Across additional cousins, identify the same ancestral copies rather than treating all same-GP segments as interchangeable (R096, R100–R113).

## 14. Implementation crosswalk

Reviewed against the local development workspace based on commit `27dd67f`, including the subsequent uncommitted checker/refinement modifications available in the workspace. This does not assert that those modifications are already merged into upstream main.

| Module / documentation | Main rule groups | Current role |
|---|---|---|
| `Visual_Phaser.V1.3.3.py` | R041–R045, R052–R053, R059–R068 | Raw pair comparison, smoothing, scanner, tables and graphics |
| `vp_recombination.py` | R003–R014, R020–R024, R034–R035, R069–R072 | Joint parity constraints, local RP grouping, evidence review |
| `vp_joint_inference.py`, `vp_rp_pipeline.py` | R001–R040, R050–R055, R063, R073–R076, R153 | Global anonymous-state inference and quality-adjusted observations |
| `vp_rp_priors.py`, `vp_recombination.py` map loading | R114–R125 | Bhérer map and local transition costs |
| `tools/visual_phasing_checker.py` | R001–R015, R041–R057, R077–R094, R126–R142 | Layout, RP consistency, numeric and graphics checks, raw SNP and cousin constraints |
| `tools/vp_checker_inputs.py` | R052, R077–R081, R094, R136 | Input data reuse and interval evidence |
| `tools/workbook_refinement.py` | R055–R056, R077–R099, R126–R158 | Named-state inference, correction alternatives, black anchors, copy/report |
| **Future pedigree-aware haplotype recovery module** | R058, R100–R113, R159–R163 | Ancestral homolog reconstruction from phased relatives and transmission paths |

For existing detailed implementation descriptions see `RECOMBINATION_README.md`, `IMPROVED_MODE_README.md`, `JOINT_INFERENCE_README.md`, `BHERER_INFERENCE_README.md` and `tools/visual_phasing_checker.md`. The rule catalogue does not duplicate all configuration settings. In particular, exact search sizes differ by engine: anonymous chromosome-wide search supports 2–6 siblings before approximation; named refinement 2–5; local correction review 2–6 with at most two internal track flips on a capped grid. A rule's mathematical generality does not extend these implementation limits.

### Suggested regression tests

A useful long-term suite would implement the numbered rules as parameterized tests rather than just check output on the current family.

| Test | Required result |
|---|---|
| T01: Enumerate all 4^3 states | Exactly the four sorted patterns of Table 1; every impossible triple rejected as a true state |
| T02: Exhaustive N=4 and N=5 state consistency | Correct complete and partial pair constraints; no independent-pair false acceptance |
| T03: One-bit flips over all states | N−1 affected pairs, unit changes, correct common child for N≥3 |
| T04: Two siblings flip versus remaining one | Same anonymous evidence; named cousin anchor distinguishes states if informative |
| T05: Same-track returning excursion | Identical flanks; internal positive absolute anchor or raw evidence favors two events |
| T06: A single heterozygote or missing-call error | Minimum incompatible calls, no multiplication by affected comparisons; provenance preserved |
| T07: Genuine short FIR/HIR versus sparse artifact | Evaluate completeness and scanner sensitivity; do not simply reject all short events |
| T08: Known parent and phased cousin overlaps | Anchor propagation on correct side/interval; no forced assignment outside overlap |
| T09: Duplicate and multipath relatives | No duplicate votes, OR constraints, ambiguous homolog remains unresolved |
| T10: Nonreported cousin segment | No hard opposition or negative GP label from nonreporting alone |
| T11: Collateral recovery with known shared ancestor H | Recover phased H where father and cousin share established identity; absent SNP alleles remain unknown elsewhere |
| T12: Collateral recovery with opposite GP homologs | Recover GP H only; do not insert it into father's H' reconstruction |
| T13: Shared pedigree transmission | Recursion matches small exact pedigree enumeration; no false independence of siblings/cousins |
| T14: SNP-rank and BP display axes | Correct mapping and no automatic fill when an alignment is ambiguous |
| T15: Black anchors | Normal hypotheses never change a factual anchor; exceptional typo report review-only |
| T16: Multiple equally optimal paths | All relevant alternatives preserved; no arbitrary unique winner |
| T17: Unhelpful negative-gain candidates | Hidden from human correction report, available in structured API |
| T18: Map-prior sensitivity | Positive evidence can retain a short event; unknown map coverage falls back; parent sex correctly applied |

## 15. Recommended interpretation order

1. Validate the workbook, layout, palette, identities, coordinate system and concrete factual anchors.
2. Map the saved numeric pair tables and determine stable cores and uncertain gaps.
3. Convert accepted observations to constraints retaining the difference between positive segment evidence, actual nonsharing and unknown.
4. Enforce all-N sibling inheritance feasibility and find inconsistencies.
5. Evaluate original raw genotype compatibility where available, with no-call and error provenance.
6. Integrate established cousin/relative anchors over actual supported intervals. Propagate absolute and relative constraints only where justified.
7. Compare the best constant completion with label corrections, RP removal/relocation/attribution, one-switch and double-switch alternatives.
8. Use genetic-distance-dependent crossover priors and sensitivity analysis; never force an unsupported event or dismiss direct positive evidence on distance alone.
9. Protect factual anchors. Report any extraordinary anchor-label anomaly separately and as a review.
10. Publish positive-gain, actionable hypotheses and unresolved ties. Fill only robust blank cells in a distinct workbook copy.
11. After accepted manual corrections, re-run the complete checker. Where possible, compare against independent family data.
12. In a future ancestral-reconstruction pass, collect positively identified phased copies from other branches, distinguish the ancestor's homologs from each descendant's transmission, and record the missing-copy provenance.

## 16. Sources and further reading

These publications support the principles, not a claim that the project's empirical parameter settings or all numbered proposed rules have been externally validated. The binary-state and transmission arguments are direct Mendelian derivations under the explicit assumptions in Section 1. The workbook-specific policies and guards are documented project design choices.

- T. Whit Athey (2010). *Phasing the Chromosomes of a Family Group When One Parent is Missing*. Journal of Genetic Genealogy 6(1). [PDF](https://jogg.info/wp-content/uploads/2021/09/61.004.pdf). The Limitations section and the earlier discussion of cousin-based origin identification motivated this catalogue.
- [Reconstructing parent genomes using siblings and other relatives (2024)](https://pmc.ncbi.nlm.nih.gov/articles/PMC11118276/). HAPI2 and HAPI-RECAP combine family phasing with IBD to relatives to resolve source-parent linkage across ambiguities, and use sex-specific genetic maps for probabilistic inference. This supports pursuing integrated relative information, not a claim that their method recovers every untransmitted parental copy.
- [HAPI: efficient haplotype inference from a nuclear family (2011)](https://pmc.ncbi.nlm.nih.gov/articles/PMC3218664/). Family-based inheritance-vector reasoning and informative/uninformative marker states.
- C. Bhérer, C. L. Campbell and A. Auton (2017). *Refined genetic maps reveal sexual dimorphism in human meiotic recombination at multiple scales*. Nature Communications 8, 14994. [DOI](https://doi.org/10.1038/ncomms14994), [map repository](https://github.com/cbherer/Bherer_etal_SexualDimorphismRecombination). Population-level, sex-specific maps for local crossover priors.
- E. Y. Durand, N. Eriksson and C. Y. McLean (2014). *Reducing pervasive false-positive identical-by-descent segments detected by large-scale pedigree analysis*. [Article](https://pmc.ncbi.nlm.nih.gov/articles/PMC4104314/). Empirical warning about haplotype/segment matching errors and detector-specific short-IBD reliability. Its reported error rates are not universal thresholds for close relatives or another vendor's detection algorithm.
- [Visual Phaser main project](https://github.com/mickjolley/visual-phaser), [clean_dev_rjs branch](https://github.com/mickjolley/visual-phaser/tree/clean_dev_rjs). Local implementation crosswalk based on the inspected workspace snapshot, not a live assurance that its changes have been pushed.

## 17. Conclusion

Sibling sharing describes relationships among the inherited copies, but does not necessarily identify named grandparents. Raw genotypes constrain possible inheritance configurations, but not always their orientation. Established relatives can provide positive ancestral identity, detect previously invisible crossovers, and identify complementary branches that preserve missing ancestral DNA.

The best checker should combine these sources without converting weak absence or an unlikely crossover into a hard biological constraint. It must also distinguish reconstruction of a GP-derived segment from recovery of the exact homolog previously present in a particular parent. The latter distinction transforms Athey's limitation from a blanket apparent impossibility to an explicit, testable question about which ancestral copies and transmission paths remain observable.

