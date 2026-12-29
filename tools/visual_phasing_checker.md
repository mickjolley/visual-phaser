# Visual Phasing Checker

**Technical description and user guide**  
Companion module: `visual_phasing_checker.py`  
Revision: provisional workbook refinement, 28 December 2026
Related project: [Visual Phaser — mickjolley/visual-phaser](https://github.com/mickjolley/visual-phaser)

## 1. Purpose

Visual Phaser generates Excel workbooks from DNA comparisons between siblings, with additional cousin comparisons supporting the assignment of ancestral chromosome segments. A researcher may subsequently edit recombination points (RPs), fill colors, grandparent labels, segment boundaries, and merged cells.

Those edits can leave a workbook visually plausible but internally inconsistent. For example, an RP may name one sibling while the colors of another sibling change at that boundary. A copied cell may display the name of a grandparent but retain the color of a different grandparent. An assigned fully identical region may disagree with the original pairwise chromosome comparison.

`visual_phasing_checker.py` is a standalone, **consistency checker and new-copy refinement tool** intended to be run repeatedly as a visual phasing workbook is developed. It can validate the edited workbook without reopening the original raw DNA files, or optionally test its phase assignments against three siblings' raw genotypes.

Its objectives are to:

- Recognize the workbook's sibling layout and four grandparent assignments.
- Check each haplotype assignment for consistent names, fills, and parental side.
- Compare changes between adjacent phase blocks with the recorded RPs.
- Flag probable missing, mislabeled, extra, or coincident recombination events.
- Independently compare the assigned phase with the HIR/FIR/NIR information visible in the embedded Visual Phaser graphics, when those graphics can be read and aligned.
- Optionally check exact three-sibling genotype compatibility and test the order of up to two crossovers in an explicitly mapped RP gap.
- Produce a human-readable diagnostic report on standard output and in a text log.
- Make the same results available programmatically for later integration into Visual Phaser.

**The source workbook is never modified.** The default command creates a separate refined copy, applying only conservative blank-cell fills. Existing assignments and RP labels/columns remain unchanged; other findings identify locations requiring review. The programmatic checking API and `--check-only` retain the read-only behavior.

### 1.1 Intended iterative workflow

1. Generate a fresh visual phasing workbook with VP_Config_GUI.py.
2. Assign grandparents wherever independently identified IBD cousins permit. Use
   explicit black font for higher-confidence assignments and white for provisional
   assignments. Leave the remaining phase cells blank.
3. Run the checker. The new `*_refined.xlsx` copy retains all existing populated
   assignments and RPs, fills supported blanks in white font, and logs competing
   assignments, candidate RP problems, and ambiguities.
4. Inspect the log, especially `REFINE_HIGH_REVIEW` findings, and independently
   confirm or correct disputed assignments/RPs in the **copy**. Re-run the checker
   as additional evidence becomes available. Keep the original as a baseline.

```cmd
python tools/visual_phasing_checker.py --input "siblings.xlsx"
python tools/visual_phasing_checker.py --input "siblings.xlsx" --output "review.xlsx" --raw-snps "drt.xlsx"
python tools/visual_phasing_checker.py --input "siblings.xlsx" --check-only
```

An explicit output must be a fresh .xlsx; implicit output names receive a numeric
suffix if already present. For new unphased VP output, `--unphased` remains
report-only. Exit status describes the checks of the original input, not a claim
that the copy is fully corrected. No matching table, SNP file, GUI configuration
or input workbook is written. No full openpyxl resave is used: the output archive
copies all unchanged ZIP members byte-for-byte. Only worksheet cell XML and
styles required for fills are changed. No fill means a byte-identical workbook
copy. New fills are logged and white-font provisional.

### 1.2 Method and limitations of the first refinement implementation

The separate `workbook_refinement.py` module performs exact named-grandparent
state inference (4^N states for 2–5 siblings) over contiguous, mapped existing
phase cores. It does not canonicalize by complementing the maternal or paternal
bits, which would destroy actual grandparent identity. Unsupported or unmapped
cores and Ignore boundaries break inference runs. Existing text/color assignments
are soft observations, not fixed truth. Explicit black starts at 8 objective
units for disagreement; ordinary assignments start at 2. Genotype, FIR, other
segment, and unsupported absence penalties follow the established provisional
scales. Positive MATCH evidence is at least HIR, not automatically exactly HIR.
Detected RP text contributes a small soft preference (0.25 per differing sibling).
Bhérer sex-specific crossover costs are the default; use
`--refine-transition-mode fixed` or `bherer_sex_average` for comparisons.
`--refine-bherer-map` selects a different Build 37 archive. The map distance is
integrated between adjacent mapped cores, a localization window, not a measured
RP position. Out-of-map brackets use the fixed penalty. Map sex is the labelled
maternal or paternal side in this workbook, not the child's sex.

All state alternatives are scored with a forward/backward minimum-cost pass.
A sensitivity pass weakens provisional workbook evidence, drops unmatched
segment absence, removes RP-label preferences and uses fixed crossover costs.
A blank cell is proposed only if the same color is favored in both passes with
a minimum 0.25 objective-unit margin, local positive segment or raw evidence
exists, local independent evidence has no incompatibility for that color, and
there is no high-confidence conflict in the core. Unknown, merged, nonempty,
commented, or unrecognized colored cells are not overwritten (the two standard
unlabelled VP placeholder fills are allowed). Palette colors are inferred from
labelled cells; the default unlabelled placeholders cannot outvote them.
The original cell style is retained except for its inferred fill and white font.
No per-cousin evidence is independently counted in addition to the user's
assignment unless separately supplied in a future structured constraint format.

Findings include:
- `REFINE_FILL`: applied provisional assignment in the copy.
- `REFINE_AMBIGUOUS`: leave an unassigned cell unfilled.
- `REFINE_ASSIGNMENT_REVIEW` / `REFINE_HIGH_REVIEW`: candidate correction;
  retain populated cells, especially high-confidence ones, until reviewed.
- `REFINE_RP_REVIEW` / `REFINE_RP_ALTERNATIVES`: competing existing-boundary
  switch sets. No structural edit.
- `REFINE_RAW_RP_CANDIDATE`: targeted raw-SNP search in a conflicting assigned
  core. A one-switch or returning two-switch model must improve on the best
  constant fit, not merely the user's assignment. The existing raw gap check
  also tests misplaced or split RPs. Candidate brackets are logged, not inserted.

These are experimental objective weights and score margins, **not** calibrated
posterior probabilities or proof of a true crossover. The initial named-state
decoder is limited to the existing mapped column grid; raw discoveries are
review suggestions, not automatically reinserted into the global grid.
Mapping from numeric tables can be uncertain. High-confidence assignments
are never automatically corrected. Independent cousin data, exact full-genome
coordinates, and a general expanded-grid decoder would be subsequent refinements.


---

## 2. Installation and quick start

### Requirements

- The read-only checker remains Python 3.8-compatible. New-copy named refinement uses the Visual Phaser project modules and NumPy/pandas; test it with the current project Python 3.12 environment.
- `openpyxl` to read the XLSX workbook, worksheet styles, merged ranges, column dimensions, and embedded drawing information.
- `Pillow` for the optional image-based comparison (enabled by default).

Install compatible dependency releases in the Python environment that runs the checker:

```cmd
python -m pip install openpyxl pillow
```

For an older Python installation, use versions of the dependencies that support that Python release.

The read-only checker does not require Microsoft Excel, LibreOffice, pandas, a GEDCOM file, a genetic map, or an internet connection. New-copy refinement additionally requires the existing Visual Phaser Python dependencies and bundled maps (or fixed mode). It reads an existing workbook directly.

Copy the module into the Visual Phaser project directory, or another directory from which it can be executed.

### Basic usage

```cmd
python visual_phasing_checker.py --input "siblings 6.xlsx"
```

A report is printed to the console and written to:

```text
check_result.log
```

The log is created in the current working directory, not necessarily the directory containing the workbook. It is replaced on each run unless a different log filename is supplied.

### Check cells and recombination assignments only

```cmd
python visual_phasing_checker.py --input "siblings 6.xlsx" --no-images
```

This is particularly useful while editing, when comparing a workbook saved by a different spreadsheet application, or when the embedded graphics have been removed or altered.

### Save a separate report for each workbook revision

```cmd
python visual_phasing_checker.py --input "siblings 6.xlsx" --log "siblings 6 check.log"
```

```cmd
python visual_phasing_checker.py --input "siblings 7.xlsx" --log "siblings 7 check.log"
```

The input and output paths must be different. The CLI rejects an attempt to use the input workbook itself as the log filename.

---

## 3. Genetic model

### 3.1 Four grandparent haplotypes

For each autosomal chromosome, a sibling inherits one homolog from each parent. The maternal homolog is composed of chromosome fragments inherited by the mother from her two parents, and the paternal homolog is composed of fragments inherited by the father from his two parents.

For full siblings with the same biological parents, the four grandparent-of-origin assignments can therefore be represented as follows:

| Parental chromosome | Possible assignment |
|---|---|
| Maternal | M0 or M1 |
| Paternal | P0 or P1 |

In the workbook, each of the four assignments is represented by a distinct background color and a distinct base label, normally a grandparent surname.

The checker learns the assignments from the workbook. The following palette was inferred from the original test workbook; these colors and names are **not hard-coded**:

| Side | Grandparent | Fill RGB |
|---|---|---|
| Maternal | Billson | `#7030A0` |
| Maternal | Whalen | `#92D050` |
| Paternal | Koran | `#0070C0` |
| Paternal | Schumacher | `#ED7D31` |

The convention used by this implementation is maternal row first, paternal row second, for every sibling.

### 3.2 Phase blocks and recombination

A phase block is a worksheet column representing a chromosome interval bounded by successive candidate recombination points. A sibling retains the same assigned grandparent on a given parental homolog throughout a block.

At an isolated, correctly identified RP:

1. One sibling changes assignment on one parental chromosome.
2. That sibling's other parental chromosome does not change.
3. The other siblings' assigned haplotypes remain unchanged at that boundary.

An event may be more complicated if two crossovers fall within the same unresolved interval or several crossovers occur at nearly indistinguishable coordinates. Such cases require review rather than automatic rejection.

A recorded RP is interpreted as belonging to the **right edge of its cell**. Thus, an RP recorded in `H9` describes the transition from phase block H to phase block I, not the transition from G to H.

### 3.3 Pairwise identity states

For two full siblings A and B, let their grandparent-of-origin assignments in a particular block be:

- A = (maternal A, paternal A)
- B = (maternal B, paternal B)

The number of matching assigned homologs is:

```math
I(A,B) = \mathbf{1}(M_A=M_B) + \mathbf{1}(P_A=P_B)
```

Here the indicator is 1 when the two assignments are equal and 0 otherwise.

| Number of matching homologs | Expected state | Interpretation |
|---:|---|---|
| 0 | NIR | Neither assigned parental homolog is shared. |
| 1 | HIR | One assigned parental homolog is shared. |
| 2 | FIR | Both assigned parental homologs are shared. |

For example:

| Sibling | Maternal | Paternal |
|---|---|---|
| A | Billson | Koran |
| B | Billson | Schumacher |
| C | Whalen | Schumacher |

The inferred comparison results are A/B = HIR, A/C = NIR, B/C = HIR.

If A alone changes from Koran to Schumacher on the paternal homolog, A/B becomes FIR, A/C becomes HIR, and B/C remains HIR. This provides a useful independent visual test of the proposed RP.

This model concerns **grandparent-of-origin phase**, not general population-level identity by descent. The image layer contains observed comparison calls that can differ from the ideal model due to detection thresholds, missing genotypes, endogamy, or other causes. Consequently, image disagreement is advisory.

For N siblings, there are N × (N − 1) / 2 distinct sibling pairs. The implementation is not restricted to three siblings.

---

## 4. Workbook conventions and automatic recognition

### 4.1 Standard three-sibling layout

The initial test workbook used this layout:

| Worksheet location | Meaning |
|---|---|
| Column G | Sibling and pairwise comparison labels |
| H onward | Adjacent phase blocks |
| Row 9 | RP markers |
| Row 10 | Spacer / optional ignore instruction |
| Rows 11–12 | Diane: maternal, paternal |
| Row 13 | Spacer |
| Rows 14–15 | Tom: maternal, paternal |
| Row 16 | Spacer |
| Rows 17–18 | Ray: maternal, paternal |

A simplified example:

```text
               H              I              J
Row 9          d              t
Row 11 Diane   Billson        Whalen         Whalen
Row 12         Schumacher     Schumacher     Schumacher
Row 14 Tom     Billson        Billson        Billson
Row 15         Koran          Koran          Schumacher
Row 17 Ray     Whalen         Whalen         Whalen
Row 18         Koran          Koran          Koran
```

Assuming correct fills, this is consistent: Diane changes maternal origin at the H/I boundary, and Tom changes paternal origin at the I/J boundary.

With N siblings, the default first row of sibling i (zero-based) is:

```text
maternal_row(i) = first_sibling_row + i * stride
paternal_row(i) = maternal_row(i) + 1
```

The default stride is 3: two haplotype rows and a spacer row.

The name column may differ from the example. Column I is supported when that is where a particular workbook stores the sibling labels.

### 4.2 Chromosome worksheets

Recognized worksheet names include:

- `Chr1` through `Chr22`
- `Chromosome 1` through `Chromosome 22`
- `1` through `22`

Matching is case-insensitive; nonchromosome worksheets, such as notes or GEDCOM summaries, are ignored.

The current implementation explicitly skips recognized X/Y/MT sheets and numeric chromosome sheets 23–25. Their inheritance rules and possible assignment palettes are different. A separate model is needed for X-chromosome checking, including the sexes of the siblings and the source of the X homolog.

Absence of a particular autosomal worksheet is not itself a reported error. Review the number of chromosomes checked in the summary rather than assuming all 22 were present.

### 4.3 Layout discovery

Unless specified on the command line, the program searches the first twelve worksheet columns as possible name columns, and rows 8–220 (limited by the sheet) as possible initial sibling rows.

For each candidate layout it looks for:

- At least two distinct sibling names in the expected row spacing.
- Populated solid fills in the two assignment rows to the right.
- Where available, consistent pair labels such as `Diane-Tom` above the RP row.
- A plausible relationship between the name column, first phase column, RP row, and sibling rows.

The default first phase column is the next column after the name column. The default RP row is two rows above the first sibling's maternal row. Corroboration by pair headings is favored when choosing the layout.

The most frequently detected layout across the workbook is used as a reference. If an individual worksheet cannot be interpreted, the program attempts to use that reference and reports a fallback warning. A conflicting detected set of siblings is reported as an error. This prevents one damaged sheet from silently redefining the sibling set for the entire workbook.

Explicit layout flags are available if the workbook significantly differs from these assumptions.

### 4.4 Determining the phase-block range

For each chromosome, the checker finds the last column with solid fills in at least half of the expected assignment rows (minimum two filled rows). It includes all phase columns between the first and last detected block. It may extend the range to include a partly deleted final block immediately following a nonempty RP marker.

This heuristic avoids treating isolated notes or decorative cells to the right as additional DNA blocks. It assumes that most real blocks have populated assignment rows. A damaged terminal region without enough fill information or a preceding RP may be missed.

### 4.5 Merged cells

A horizontally merged assignment is read as one continuous haplotype. Every column within the merged range uses the top-left cell's value and fill color.

For example, a single `Schumacher` cell merged across H12:J12 represents an unchanged paternal assignment through all three blocks, even when other siblings have recombination points at the boundaries.

A vertical merge spanning assignment rows is reported as an error because it obscures independent haplotypes.

---

## 5. Validation methodology

### 5.1 Learning the grandparent palette

Across the usable autosomal worksheets, the checker counts occurrences of solid fills separately in maternal and paternal assignment rows.

It selects the two most frequently occurring colors for each parental side. These four colors must be distinct.

For each selected color, it determines the most frequently associated normalized base grandparent name. Four distinct names are required. If a selected color has no majority text label, a low-confidence warning is issued. If a usable four-color/four-name palette cannot be inferred, the checker reports an error and stops the assignment-based analysis.

The approach assumes that most existing assignments in the workbook are correct. It does not take a separate externally supplied palette as ground truth.

#### Fill normalization

Solid background fills may be stored in the XLSX as RGB, indexed colors, or Excel theme colors. The checker resolves these to six-digit RGB values, applying a theme tint if present. It compares the resulting background colors rather than Excel style IDs or font colors.

Exact normalized RGB equality is used; similar-looking colors are not automatically considered interchangeable. Conditional formatting, gradients, and other non-solid visual effects are not interpreted.

#### Text normalization

Grandparent names are compared after trimming, case-insensitive normalization, and removal of text starting at the first opening parenthesis.

Thus:

- `Schumacher`
- `SCHUMACHER`
- `Schumacher (Johanna)`
- `Schumacher (Anton, possible source)`

all represent the same base assignment, Schumacher.

A change in a parenthetical note does **not** create a recombination event. A blank label or an unfamiliar base label is still reported, even if a valid fill is present.

The four distinct base labels serve as identifiers; the checker does not establish which real ancestor a label represents.

### 5.2 Validating each assignment cell

For each sibling and parental row in every detected block:

1. Read the effective fill and base text, resolving horizontal merges.
2. Check that its fill belongs to the inferred palette.
3. Check that the fill belongs to the maternal or paternal side appropriate for that row.
4. If the text is one of the four recognized names, verify that it matches the color's inferred name.
5. If the text is blank or unfamiliar but the color is valid for that side, record a warning and use the color as the phase state.
6. If the color is missing, unknown, on the wrong side, or in conflict with a known grandparent label, record the finding and treat the state as unknown for downstream comparisons.

An unknown state is deliberately not guessed from the text or neighboring blocks. This avoids cascading false crossover and pairwise conclusions from one corrupted assignment.

### 5.3 Checking adjacent blocks against RPs

For each boundary between consecutive columns, define:

```text
changed_tracks = all (sibling, side) pairs with different valid
                 grandparent colors in the two adjacent blocks

actual_siblings = the distinct siblings in changed_tracks

expected_siblings = siblings named in the RP cell
```

The checker compares these sets:

| Observation | Finding |
|---|---|
| A haplotype switches and the RP cell is blank. | `UNMARKED_SWITCH` |
| A haplotype switches for a sibling not named by the RP. | `RP_WRONG_SIBLING` |
| A sibling named by the RP has two known, unchanged haplotypes. | `RP_WITHOUT_SWITCH` |
| More than one known haplotype changes at the boundary. | `MULTIPLE_SWITCHES` |
| The RP explicitly names more than one sibling. | `MULTIPLE_RP_NAMES` |
| An RP does not resolve to a valid, unique sibling. | `INVALID_RP` |

A boundary involving an unknown assignment is counted as incomplete. The checker can still report an observed unmarked switch in another valid haplotype, but it does not conclude that an RP is unnecessary when the named sibling's relevant assignment is unknown.

The RP parser accepts a full sibling name, a first name, or an unambiguous first initial, ignoring case. Multiple labels can be separated by spaces, commas, slashes, semicolons, ampersands, or plus signs. An initial shared by two sibling names is ambiguous; a unique name must be used instead. An unparseable label is an error, and further RP comparisons at that boundary are skipped.

A final block with a nonempty RP (and no following block) is flagged; recognizable RP labels beyond the detected range also receive warnings.

#### Example: an incorrect RP

Consider the following boundary:

```text
                    H              I
RP                  d
Tom paternal        Koran          Schumacher
Ray paternal        Schumacher     Koran
Diane maternal      Billson        Billson
Diane paternal      Schumacher     Schumacher
```

The checker can report:

```text
ERROR   RP_WRONG_SIBLING  Chr1 H9 -> I9: RP='d'; observed switch(es):
         Tom paternal (H15 -> I15), Ray paternal (H18 -> I18).
WARNING RP_WITHOUT_SWITCH Chr1 H9 -> I9: RP names Diane, but neither
         assigned haplotype changes.
WARNING MULTIPLE_SWITCHES Chr1 H9 -> I9: 2 switches at one boundary.
```

The correct repair is not established by these messages alone. The RP could be wrong, the assignments could be wrong, or closely spaced events could have been collapsed into a single boundary.

### 5.4 Intentionally ignored boundaries

The exact case-insensitive instruction `ignore` or `ignore>` is recognized in the RP row **or the row immediately below it**, in the column on the left of the boundary.

Such a boundary is excluded from RP-switch checking and counted in the `ignored` statistic. Assignment and independent image-based checks remain enabled for these blocks. This is useful for documented, unresolved exceptions without suppressing an entire chromosome.

---

## 6. Independent check against the comparison graphics

### 6.1 Reason for using the embedded graphics

A worksheet may contain a perfectly consistent sequence of colored cells and RP labels that nevertheless disagrees with the underlying DNA comparison. Merely checking that the RP labels agree with the edited cells cannot catch all such mistakes.

Visual Phaser's embedded pairwise comparison graphics provide an additional source of evidence. The checker examines the lower segment-summary bar, not the detailed SNP-level plot, cousin-match overlays, or the raw genotype data.

### 6.2 Pairwise bar color definitions

The current implementation recognizes exact RGB values in that lower bar:

| Color | RGB | Meaning in the checker |
|---|---|---|
| Black | `#000000` | NIR / no accepted plotted segment |
| Blue | `#0000FF` | HIR |
| Orange | `#FFA500` | FIR |

These are **comparison bar colors**, distinct from the four grandparent assignment colors. Other colors are treated as unclassified pixels.

Black is particularly important: the absence of a plotted accepted segment is not necessarily proof of true non-identity. A minimum segment length, minimum SNP count, missing data, or a plotting decision can produce a black interval even where a true shared haplotype is present.

### 6.3 Identifying and aligning graphics

The checker:

1. Identifies pair headings in the name column above the RP row.
2. Associates an embedded image with the pair heading on its anchor row.
3. Reads the anchor position and width from the worksheet drawing metadata.
4. Converts Excel column widths to approximate display pixels, using a configurable digit width (default 7 pixels per width unit). Hidden columns contribute zero width.
5. Converts the displayed phase-block boundaries to coordinates in the source image.

Let the left edge of the phase area be zero. For a graphic with origin offset o, displayed width D, and source image width W, the image pixel corresponding to a phase boundary at display position x is:

```math
x_{\mathrm{image}} = \frac{(x-o)W}{D}
```

The checker rejects an image alignment if:

- The displayed width is nonpositive;
- The origin differs from the phase-area start by more than the larger of 10 pixels or 2% of the estimated phase-area width;
- The graphic's right edge differs from the phase-area end by more than the larger of 10 pixels or 5% of the phase-area width.

The width conversion is approximate. Rescaling, changes to the workbook's font, layout, or image anchors, or Excel/LibreOffice differences can cause a graphic to fail these checks or, in rare cases, appear aligned while still being inaccurate.

### 6.4 Per-block image scoring

The following numerical thresholds are implemented in the initial release. They are engineering heuristics, **not validated statistical confidence limits**.

| Parameter | Value |
|---|---:|
| Minimum readable image size | 30 × 10 pixels |
| Scan-line position | 85% of image height, measured from the top |
| Minimum recognized bar-color coverage across scan line | 50% |
| Interior margin from each phase-block edge | Larger of 2 pixels or 8% of block width |
| Minimum remaining interior | 8 pixels |
| Minimum recognized color coverage within block interior | 85% |
| Dominant state required for ordinary pairwise test | At least 85% of all interior pixels |
| Secondary state required for mixed-block review | At least 20% of all interior pixels |
| Minimum substantial contiguous run for mixed-block warning | Larger of 5 pixels or 15% of interior width |

The edge margin avoids scoring tiny plotting artifacts and line transitions directly at an RP. Blocks without complete valid assignments for both siblings, sufficient image resolution, or enough recognizable bar colors are skipped.

If a dominant observed comparison state can be determined, it is compared with the NIR/HIR/FIR state implied by the two assigned haplotypes. A difference produces `PAIRWISE_IBD_MISMATCH`.

The percentage in the finding describes the proportion of the scored interior pixels with that color. It is not the probability that the grandparent assignment is wrong.

### 6.5 Possible hidden recombination points

A block may contain substantial portions of two different comparison states, even though a single pair of colored assignments is supposed to apply throughout the block.

For example, a long HIR-to-FIR transition within a block could indicate a missing RP. The checker flags `MIXED_PAIRWISE_BLOCK` if:

- No state reaches the 85% dominant-state threshold;
- A second state covers at least 20% of the scored interior;
- At least two different recognized colors each form a substantial contiguous run satisfying the threshold above.

This final condition helps distinguish sustained segments from scattered pixel noise. It does not establish that the transition is caused by recombination; an accepted-segment cutoff, a plot artifact, or a gap in DNA comparison coverage can also create it.

To investigate, compare the original pairwise bars for the other siblings:

- Pairwise changes involving the same sibling may support a hidden crossover.
- Pairs not involving the proposed crossover sibling should normally retain their phase state.
- Isolated disagreements warrant a closer look at the original SNP/segment evidence.

The current image checker reports pair-by-pair discrepancies; it does not automatically solve the complete cross-sibling transition pattern, localize a crossover in genomic coordinates, insert an RP, or repair an assignment.

### 6.6 Graphic availability

The checker uses the first successfully recognized chart for each sibling pair per worksheet. Missing, incompatible, unreadable, or unrecognizable graphics do not become valid genetic evidence. A missing chart coverage notice or specific image warning is produced where applicable.

Openpyxl/Pillow raster support and Visual Phaser's drawing format may vary. The implementation uses openpyxl's internal image list and image byte accessor, so changes to those interfaces could require an update. Use `--no-images` if the workbook's graphics cannot be reliably accessed.

---


## 6A. Automatic numeric RP mapping and optional raw SNP triplet consistency (revision 27 December 2026)

The checker can now use three original genotype exports instead of relying solely on worksheet colors and rendered HIR/FIR/NIR bars. This is an **additional read-only layer**; all existing worksheet checks and exit codes remain in force. Numeric sibling-pair tables are now read by default, with or without raw genotypes. Raw checking is enabled with `--raw-snps` alone; `--snp-map` is an optional per-chromosome override. Pillow is unnecessary if `--no-images` is used.

### Input: three-sibling genotype workbook

Use a single XLSX file (such as `drt.xlsx`) with exactly one appropriately named tab for each of the three siblings in the phase workbook. Tab order is irrelevant; names are matched case-insensitively. Additional unrelated tabs are ignored. The first row of each sibling's tab contains the following fields:

| rsid | chromosome | position | result |
|---|---:|---:|---|
| rs198972 | 19 | 51379893 | CC |

The chromosome must be an autosome, the position a positive integer in base pairs, and the call an unordered diploid A/C/G/T genotype. The reader also accepts common header aliases (`chr`, `chrom`, `bp`, `position_bp`, `genotype`, `call`, `snp`, `rs_id`). Calls such as CT and TC are equivalent; slash-/pipe-separated calls are accepted and treated as unphased. Unknown, missing, indel and non-diploid calls are excluded from this version.

SNPs are joined by chromosome, physical position **and rsID**. Identical duplicate records are collapsed; conflicting duplicate calls are excluded. The report distinguishes positions not common to all three inputs, missing or invalid calls, and multiallelic sites. Only complete biallelic or monomorphic SNP triplets contribute to the score. All raw genotypes and mapping coordinates must refer to the **same genome assembly** (for instance GRCh37/Build 37); the checker does not perform liftover, strand correction or build detection.

### Default input: sibling MATCH and FIR tables in columns B:F

Visual Phaser writes its numeric pairwise segment tables in columns B:F, using sibling-pair headings such as `Diane-Tom` and `Diane-Tom FIR Table`. The five columns contain chromosome, beginning and ending physical positions, SNP count and cM. These tables are the source of the accepted HIR/MATCH and FIR bars used by Visual Phaser's RP generator. The match table can include FIR portions; a MATCH requires at least one shared homolog, whereas a FIR requires both. Only headings exactly identifying two configured siblings are used. Cousin tables, arbitrary notes, and unrelated tables are excluded.

The original RP generator uses plotted changes on a common SNP/pixel axis, so the numeric table endpoints are generally a *superset* of the displayed RPs. They provide an initial physical mapping, not exact RP positions. The automatic procedure is:

1. Read and validate the named B:F tables. Retain physical endpoints, count and cM, with missing numeric tables marked unknown.
2. Merge overlapping segments of the same pair/type. For *initial endpoint discovery only*, also join interruptions up to 100,000 bp by default. The numeric comparison uses the original unbridged intervals.
3. Collect internal start/end positions, excluding the overall observed segment-span endpoints. Group neighboring changes from different sibling pairs within 400,000 bp by default; do not collapse separate endpoints from the same pair. If this gives fewer candidates than the displayed RP count, try the individual endpoint positions instead.
4. Align an ordered subset of groups to the existing phase-column boundaries. When there is exactly one group per boundary, use the order. For a superset, dynamic programming minimizes differences in relative column widths with soft RP-name and multi-pair evidence preferences. The assignment colors and raw genotypes do not enter this selection.
5. Enclose all near-optimal alignments (within 0.008 of the heuristic alignment score); add up to 100,000 bp padding on either side of the candidate windows. Reduce padding when adjacent windows are close. The regions between uncertain windows are **provisional cores**. If windows overlap, omit the affected core and do not optimize across its missing column. Never invent a position when there are too few endpoints. Mapping is restricted to the observed numeric segment span, not extended to nominal telomeres.
6. Compare each assigned pair's implied IBD state with the fraction of the mapped core covered by the original MATCH/FIR tables. At least 85% FIR is compared to FIR; at least 85% MATCH with a named FIR table and at most 15% FIR is compared to reported HIR; with no named FIR table, require at least HIR only. At most 15% accepted MATCH and FIR with a named MATCH table is compared to no accepted segment. Other mixtures are not scored as definitive states. All discrepancies are **advisory warnings**, not proof of erroneous genotypes or assignments.

The group and pad distances are configurable heuristics, not genetic distance thresholds or statistical confidence intervals. Column width represents plotted SNPs/pixels, not necessarily a linear physical distance; the mapper reports relative-width residuals, widened windows and missing cores. Review maps before relying on a raw conflict to adjudicate phase. Manual/authoritative coordinates can supersede them. The table checks are not independent of the raster bars or original raw SNPs from which VP derived them.

Typical command, with no coordinate CSV required:

```cmd
python visual_phasing_checker.py --input "siblings 6(2).xlsx" --raw-snps drt.xlsx --no-images
```

To inspect, edit or reuse the automatically inferred map:

```cmd
python visual_phasing_checker.py --input "siblings 6(2).xlsx" --write-snp-map inferred_cores.csv --no-images
```

### Optional input: physical coordinate map override

A CSV specifies the stable **core** of each mapped phase column, in inclusive base-pair coordinates:

```csv
chromosome,column,start_bp,end_bp
19,L,34000000,34444207
19,M,34568094,36828217
19,N,36848604,49287231
19,O,49300605,51320580
19,P,51453876,52160305
19,Q,52216154,53003542
```

This example is provided as `chr19_snp_map.csv`, for the unsplit original L:Q column numbering of the chromosome 19 case. The entries delimit core regions and leave deliberate gaps in which RPs are uncertain. They are conditional on the current interpretation of the original genotype/segment data, not universal chromosome coordinates. The checker treats these core bounds as user-supplied constraints; it does not independently prove that an RP lies within a specified gap.

The CSV can reference one chromosome, part of a chromosome, or multiple chromosomes. It replaces automatic mapping for the entire chromosome(s) it names; all other chromosomes still use numeric tables. Every mapped column must be a detected phase column. The cores for a chromosome must have unique columns, be ordered in chromosome-coordinate order, and not overlap. Update the CSV when columns are inserted, moved or deleted. Column widths, merged regions and raster alignment do not supply sufficiently reliable exact positions; the automatic mapper uses widths only as a weak endpoint-alignment hint.

Run from the directory containing the checker, phase workbook, SNP workbook and coordinate map:

```cmd
python visual_phasing_checker.py --input "siblings 6(2).xlsx" --raw-snps drt.xlsx --snp-map chr19_snp_map.csv --no-images
```

Omit `--no-images` to run both the original graphic checks and the new raw checks. The log receives a separate **RAW SNP TRIPLET CONSISTENCY** section, as does stdout.

### Method: exact per-SNP compatibility

Consider the six phase tracks of three full siblings, with one of two maternal grandparental homologs and one of two paternal homologs per sibling. Each site has a genotype for each sibling, but the two alleles in that genotype are not individually phased.

At each complete locus, the checker:

1. Reads the assigned grandparent colors for the six tracks.
2. Enumerates the possible allele assignments to the distinct inherited grandparental homologs (at most two alleles to each of four homologs, or 16 assignments).
3. Reconstructs the unordered diploid genotype of each sibling from its two assigned homologs.
4. Counts the minimum number of the three observed genotype calls that would disagree with any allele assignment.
5. Scores zero if at least one joint assignment agrees with all three genotypes, and otherwise records the incompatibility.

The colors encode inheritance equivalence, not allele identity. Different ancestral homologs can carry identical alleles. Thus a lack of opposite homozygotes cannot by itself prove HIR or rule out NIR; and a compatible locus does not prove the assigned ancestry is correct. No independence assumption, allele-frequency model, or cM likelihood enters this exact feasibility calculation.

A fully assigned core is tested at every complete SNP in the core. If assignments are missing or invalid, the program enumerates all constant completions of the missing tracks and reports the best score, number of tied completions, and up to three illustrative assignments. These completions are **not** propagated into the workbook, and no single completion is automatically selected. The counts for incomplete cores are kept separate from scores of fully assigned cores. A completed worksheet is required to compare exact crossover orders across its adjacent mapped cores.

### Resolving uncertain crossover gaps

The checker examines the unmapped interval between two adjacent mapped phase columns, provided neither endpoint is incomplete and the RP is not marked ignored. It tries all possible breakpoint gaps between the observed complete SNPs, bounded by the two core endpoints. For no change it tests constant phase; for one changed haplotype it fits a single crossover. For two changed haplotypes it compares:

- A collapsed transition (both changes at the same physical gap);
- First changed track, then second changed track;
- Second changed track, then first changed track.

Each ordered intermediate phase is tested against every genotype triplet falling within it. Prefix and suffix minimum sums evaluate all valid cut combinations in linear time in the number of SNPs. A cut cannot separate records having the same physical coordinate. Equal cut indices are allowed, so separated RPs are not forced when the raw data cannot distinguish them. The report gives the minimum incompatible-call cost, and the minimum-to-maximum range of each cut across all optimal fits. The individual cut ranges are marginal ranges; arbitrary combinations of the two ranges need not both be optimal. Bounds at the ends of the gap are conditioned on the supplied core boundaries.

The program flags `SNP_SPLIT_RP` when a separated transition lowers the conflict count relative to the collapsed transition. A single minimum-cost order is reported as preferred, not proven. When orders tie, the report preserves the ambiguity. Gaps with missing endpoints, nonadjacent mapped columns, more than two changed haplotypes, an ignored RP or no complete internal SNPs are not resolved by this bounded checker. The original row-9 validation still checks that the names of changed siblings agree with the RP annotation.

### Error handling

| Code | Level | Meaning |
|---|---|---|
| SNP_INCOMPATIBLE | WARNING (isolated) / INFO (within error cluster) | Exact genotype conflict in assigned core or representative optimal gap fit; reports rsID, physical position, all three genotypes and minimum incompatible-call count. |
| SNP_CONFLICT_CLUSTER | ERROR | Spatial cluster of incompatible sites; suspect a phase error, missing crossover, coordinate mismatch, or local genotype problems. |
| SNP_SPLIT_RP | WARNING | Separate crossovers improve compatibility over the collapsed transition; review the proposed order and intermediate state. |
| SNP_PARTIAL_CONFLICT | WARNING | Even the best constant completion of an incomplete core has nonzero genotype conflict cost. |
| SNP_NO_DATA / SNP_NO_CORE_DATA | WARNING | No complete SNP triplets to evaluate in the chromosome/core. |

Default cluster rule: at least three conflicting SNPs, chained by gaps of at most 100,000 bp within a scored region. Both parameters are configurable (`--snp-min-cluster`, `--snp-cluster-bp`). They are diagnostic thresholds, **not** statistical significance or calibrated genotype-error rates. The program does not change calls; the identity of an erroneous sibling cannot be established solely by the minimum-conflict count. The code reports one representative optimum if several cuts or orders tie; incompatible marker locations in the gap may consequently vary. Clustering is done within the tested core or gap, not across separate regions.

### Regression example: chromosome 19, 34–53 Mb

The supplied `drt.xlsx` contained 4,506 common positions, including 4,473 complete genotype triplets (33 missing/invalid). Testing the original, unfinished phase workbook correctly leaves O/P/Q as incomplete: best completions are reported without selecting an ancestral label or scoring the unresolved gaps.

For validation, a **temporary test copy** with the proposed endpoint phases was evaluated:

| Block | Diane maternal/paternal | Tom maternal/paternal | Ray maternal/paternal |
|---|---|---|---|
| O | Billson/Koran | Whalen/Koran | Whalen/Schumacher |
| P | Billson/Koran | Billson/Koran | Billson/Schumacher |
| Q | Billson/Schumacher | Billson/Koran | Billson/Schumacher |

With the original O and P columns still adjacent, the O9 RP annotation is Ray/Tom. The gap search reproduces the previous finding:

```text
O->P gap: 65 SNPs; collapsed transition minimum 8 call changes.
  Tom maternal then Ray maternal: minimum 8 call changes.
  Ray maternal then Tom maternal: minimum 0 call changes.
    RP ranges: 51,320,580-51,379,893 bp ; 51,450,534-51,453,876 bp
    intermediate: Diane=Billson/Koran; Tom=Whalen/Koran; Ray=Billson/Schumacher
raw SNP totals: 4473 scored, 1 incompatible in selected fits, 1 minimum call changes
```

Eight SNPs with identically homozygous Diane and Ray, but heterozygous Tom, establish the need for an intermediate state under these endpoints. The one remaining incompatibility is rs7248691 at 52,139,927 bp (Diane CC, Tom CC, Ray AA), flagged for review rather than repaired. A temporary alternative single-transition O/P phase incurred eight local conflicts and nine total, including the isolated marker. These are conditional results, not proof of absolute grandparent identity or the exact physical RP coordinates.

With the new automatic numeric map and the same temporary phase assignments, Chr19 independently produced nine ordered endpoint groups for its nine displayed RPs, mapping all ten columns H:Q. The broader automatic O/P gap included 140 complete SNPs versus 65 in the manual map; the direct and Tom-first alternatives still required eight call changes, the Ray-first order required zero, with eight intermediate-only SNPs. All 4,473 complete triplets were scored and the same isolated rs7248691 remained. Across the 22 autosomes of the supplied workbook, the automatic procedure produced 254 provisional cores; three columns across Chr3 and Chr5 lacked stable cores and were omitted. Several other chromosomes had less certain alignments, so these are not verified physical maps.

Regression tests are included in `test_visual_phasing_checker.py`, including exhaustive comparison of the linear breakpoint fitter against small brute-force cases, same-position records, missing calls, duplicate records, invalid coordinate maps, and a synthetic end-to-end XLSX test:

```cmd
python -m unittest -v test_visual_phasing_checker.py
```

The normal checker remains independent of raw genotype files. The source is Python 3.8 syntax-compatible; testing here was under Python 3.12.


---

## 7. Command-line reference

| Option | Default | Purpose |
|---|---|---|
| `--input PATH` | Required | Path of the XLSX workbook. |
| `--log PATH` | `check_result.log` | UTF-8 diagnostic log; overwritten on each run. |
| `--no-images` | Off | Disable the graphic-based layer. |
| `--strict` | Off | Return a failure status on warnings as well as errors. |
| `--name-column COL` | Auto | Sibling name column, as an Excel letter or 1-based column number. |
| `--first-segment-column COL` | Name column + 1 | First phase-block column. |
| `--rp-row ROW` | First sibling row − 2 | Recombination-marker row. |
| `--first-sibling-row ROW` | Auto | First sibling's maternal assignment row. |
| `--siblings N` | Auto | Expected number of siblings (at least two are needed for discovery). |
| `--stride N` | 3 | Number of rows per sibling, including the two haplotype rows. Must be at least 2. |
| `--digit-width FLOAT` | 7.0 | Approximate display pixels per Excel column-width unit, used for graphic alignment. |
| `--raw-snps PATH` | Off | XLSX with one raw genotype tab per sibling (three siblings). Automatically maps from B:F. |
| `--snp-map PATH` | Off | Optional CSV override of automatically mapped chromosomes (inclusive cores). |
| `--write-snp-map PATH` | Off | Export derived and overridden core intervals for inspection/editing. |
| `--rp-group-bp N` | 400000 | Maximum endpoint grouping span (physical bp). |
| `--segment-join-bp N` | 100000 | Small same-pair/type segment gaps joined for endpoint discovery only. |
| `--rp-pad-bp N` | 100000 | Extra uncertainty padding around candidate RP windows. |
| `--unphased` | Off | Fresh generator workbook: no assigned grandparent labels assumed. |
| `--no-table-check` | Off | Disable numeric table versus assigned phase comparisons; mapping remains available. |
| `--snp-cluster-bp N` | 100000 | Maximum gap between consecutive incompatible SNPs in a cluster. |
| `--snp-min-cluster N` | 3 | Minimum number of clustered incompatible SNPs for an error; at least 2. |
| `-h`, `--help` | — | Show usage. |

Rows and columns use Excel's one-based numbering. Supplying an explicit layout still requires recognizable sibling names and usable assignment cells; it is not a bypass of workbook validation.

Example for the tested layout:

```cmd
python visual_phasing_checker.py --input "siblings 6.xlsx" --name-column G --first-segment-column H --rp-row 9 --first-sibling-row 11 --siblings 3
```

Example for a workbook with names in I and the phase area beginning J:

```cmd
python visual_phasing_checker.py --input "other workbook.xlsx" --name-column I --first-segment-column J --rp-row 9 --first-sibling-row 11 --siblings 3
```

### Exit status

| Exit code | Meaning |
|---:|---|
| 0 | Completed with no errors. Warnings may still exist unless `--strict` is enabled. |
| 1 | One or more validation errors; or warnings when `--strict` is enabled. |
| 2 | CLI/input/processing failure or log-write failure. |

In Windows Command Prompt, inspect the exit status with:

```cmd
echo %ERRORLEVEL%
```

In PowerShell, use:

```powershell
$LASTEXITCODE
```

Information-only notices do not count as errors or warnings. Exit code 0 is not proof that every assignment is genetically correct or that every sheet or graphic was checked. Review coverage statistics as well as the exit code.

---

## 8. Diagnostic report

### 8.1 Report structure

The output contains:

1. Workbook path and analysis mode (including graphics enabled/disabled).
2. Detected reference layout and sibling rows.
3. Inferred four-color grandparent palette.
4. Per-chromosome coverage and finding counts.
5. Individual findings, including severity, short diagnostic code, worksheet, cell or boundary, and explanation.
6. Aggregate error and warning counts and an overall result.

A normal scan produces a line like:

```text
Chr1: blocks=20, boundaries=19, ignored=0, incomplete=0,
      pairwise image checks=59, mixed=1, errors=1, warnings=7
```

| Statistic | Interpretation |
|---|---|
| blocks | Number of detected phase columns. |
| boundaries | Number of adjacent-block boundaries considered for RP checks, excluding ignored boundaries. |
| ignored | Number of boundaries skipped due to an ignore instruction. |
| incomplete | Number of considered boundaries containing one or more unknown assignments. Included in the boundary count. |
| pairwise image checks | Number of sibling-pair/block comparisons with scorable dominant image states. |
| mixed | Number of scored interiors meeting the mixed-state frequency condition, before applying the contiguous-run requirement for a warning. |
| errors / warnings | Number of reported findings of that severity on the sheet. |

For a chromosome containing B phase blocks and N siblings, there are B − 1 possible inter-block boundaries and at most B × N × (N − 1) / 2 dominant-state pairwise block tests. The actual count can be smaller due to excluded or unavailable evidence.

Workbook-level findings, such as an ambiguous palette, can appear in the aggregate totals without belonging to an individual chromosome.

### 8.2 Severity

- **ERROR:** Definite violation of the implemented representation/layout/RP rules, or inability to establish the required model. This does not necessarily identify which specific cell should be repaired.
- **WARNING:** Suspicious or incomplete evidence, a noncanonical annotation, a possible coincident/hidden crossover, or a graphic-based inconsistency that needs review.
- **INFO:** An analysis limitation or intentional exclusion.

### 8.3 Diagnostic codes

All diagnostic codes in the initial implementation are listed below.

#### Workbook structure and inferred palette

| Code | Severity | Meaning |
|---|---|---|
| `NO_AUTOSOMES` | ERROR | No usable autosomal worksheets with detected phase blocks. |
| `LAYOUT_NOT_FOUND` | ERROR | No usable reference layout could be established. |
| `LAYOUT_FALLBACK` | WARNING | A damaged or incomplete sheet uses the workbook reference layout. |
| `SIBLING_SET_MISMATCH` | ERROR | Detected names differ from the workbook's reference sibling set. |
| `SIBLING_LABEL_MISMATCH` | ERROR | A name cell does not contain the expected sibling. |
| `NO_PHASE_BLOCKS` | ERROR | No populated phase columns could be identified on the sheet. |
| `PALETTE_AMBIGUOUS` | ERROR | Four distinct colors and four distinct base names cannot be learned. |
| `PALETTE_LOW_CONFIDENCE` | WARNING | The most frequent label for a selected color is not a majority. |
| `NON_AUTOSOME_SKIPPED` | INFO | X, Y, MT, or a recognized numeric nonautosomal sheet is excluded. |

#### Grandparent assignments

| Code | Severity | Meaning |
|---|---|---|
| `VERTICAL_PHASE_MERGE` | ERROR | Merged rows obscure independent haplotypes. |
| `MISSING_FILL` | ERROR or WARNING | No recognizable solid fill; an error if a known grandparent name is present, otherwise a warning. |
| `UNKNOWN_FILL` | ERROR or WARNING | Solid color not part of the inferred palette; an error if a known grandparent name is present, otherwise a warning. |
| `WRONG_PARENTAL_SIDE` | ERROR | A maternal fill appears on a paternal row or vice versa. |
| `COLOR_TEXT_MISMATCH` | ERROR | Color and text specify different known grandparents. |
| `MISSING_GP_TEXT` | WARNING | Valid color, but no base label; color is used. |
| `UNRECOGNIZED_GP_TEXT` | WARNING | Valid color with unfamiliar base text; color is used. |

#### Recombination boundaries

| Code | Severity | Meaning |
|---|---|---|
| `INVALID_RP` | ERROR | The RP label cannot resolve unambiguously to the sibling set. |
| `UNMARKED_SWITCH` | ERROR | Known haplotype changes at an unmarked boundary. |
| `RP_WRONG_SIBLING` | ERROR | A sibling changes but is not named by the recorded RP. |
| `RP_WITHOUT_SWITCH` | WARNING | A named sibling has no change in either known haplotype. |
| `MULTIPLE_SWITCHES` | WARNING | More than one known haplotype changes at the boundary. |
| `MULTIPLE_RP_NAMES` | WARNING | A marker explicitly names multiple siblings. |
| `TERMINAL_RP` | WARNING | Final phase block has a nonignored RP but no next block. |
| `RP_OUTSIDE_BLOCKS` | WARNING | Recognizable RP appears to the right of the detected phase region. |

#### Independent pairwise graphics

| Code | Severity | Meaning |
|---|---|---|
| `PAIRWISE_IBD_MISMATCH` | WARNING | Phase-implied and dominant graphic comparison states disagree. |
| `MIXED_PAIRWISE_BLOCK` | WARNING | Two substantial comparison states occur within one phase block. |
| `IMAGE_ALIGNMENT` | WARNING | Graphic anchor/width does not match the estimated phase area. |
| `IMAGE_UNREADABLE` | WARNING | Image bytes could not be decoded. |
| `IMAGE_PALETTE` | WARNING | The expected comparison bar colors do not sufficiently cover the scan line. |
| `IMAGE_NOT_CHECKED` | INFO | A sibling pair lacks a successfully recognized pairwise chart. |

A single underlying problem can generate several findings. For example, a wrong RP label may also cause a missing-switch warning for the named sibling. The number of messages is not the number of independent biological errors.

---

## 9. Python integration

### 9.1 Public entry point

The checker is also an importable module. Importing it does not execute the CLI.

```python
from visual_phasing_checker import check_workbook

result = check_workbook(
    "siblings 6.xlsx",
    check_images=True,
)

print("Errors:", result.errors)
print("Warnings:", result.warnings)

for issue in result.issues:
    print(issue.line())
```

The function returns a `CheckResult`. It neither writes the log nor prints its own report. Exceptions encountered during input or processing propagate to the calling program; the CLI catches them and produces a failure message.

### Integration into a future Visual Phaser version

There is no requirement to run a separate process or create an intermediate CSV/XLSX. The public API has the following layers:

| API | Purpose |
|---|---|
| `read_pairwise_segments(ws, names)` | Parse one sheet's B:F sibling tables into typed segments. |
| `make_table_snp_map(ws, layout, end, tables=None, ...)` | Align table endpoints and return provisional cores, RP windows and diagnostic notes. |
| `build_raw_snp_triplets(records_by_name, names, chromosomes)` | Join the existing genotype cache into complete raw triplets. |
| `check_open_workbook(wb, **options)` | Core read/validate API on a caller-owned openpyxl workbook. |
| `check_workbook(path, **options)` | File-based wrapper; opens/closes the workbook it owns. |
| `format_check_report(result)` | Return the text of the report. |
| `write_check_report(result, log, stream)` | Explicitly publish the report to a log and/or stream. |
| `write_snp_map(path, result.snp_maps)` | Optionally export the physical cores. |

The methods do not change assignment values or styles, repair data, save or close a caller-owned workbook. Normal openpyxl cell lookups may instantiate blank cell objects. The in-memory checker defaults to skipping images, so generator-owned image references are not consumed. The file wrapper defaults to checking images.

In the examined V1.4 source, `worker_dna_cache` contains the main process's normalized DataFrames, including `rsid, chromosome, position, allele1, allele2`. The final workbook exists after `ensure_visible_worksheet(wb)` and before `wb.save(xlname)` / `delete_images(wdir)`. Place the checker beside the future Visual Phaser script (or put it on the Python path). Within the generator's existing main block, this is the suggested integration immediately after `ensure_visible_worksheet(wb)`:

```python
import sys
from visual_phasing_checker import check_open_workbook, write_check_report

# Existing generator has now created all sheets, tables and RP columns.
# A new VP workbook normally has placeholder tracks, not assigned ancestors.
result = check_open_workbook(
    wb,
    source_name=str(xlname),
    siblings=len(SIBLINGS),
    phase_assigned=False,
    raw_genotypes=worker_dna_cache if len(SIBLINGS) == 3 else None,
    check_images=False,
)
write_check_report(result, log="check_result.log", stream=sys.stdout)

# Preserve the generator's original final save/cleanup.
wb.save(xlname)
delete_images(wdir)
```

Do not duplicate the existing save or cleanup calls. Decide explicitly whether checker failures should prevent export; the recommended first integration treats findings as diagnostics so the original workbook can still be reviewed. If needed, catch input/processing exceptions around the checker call, report them, and proceed with the normal save. The checker itself never exits the calling process.

The **unassigned** mode is necessary for freshly generated worksheets with two placeholder colors in the tracks. Numeric endpoint mapping still operates; if raw genotypes are supplied for three siblings, each SNP within the trimmed interior of one or more accepted segments is checked for feasibility among the 16 relative grandparent-sharing patterns of three full siblings. FIR constrains the corresponding pair to share both homologs; MATCH constrains it to share at least one. No accepted segment is *not* a constraint, nor is absence of FIR. The minimum incompatible calls are calculated per SNP; this preliminary test does not infer a continuous phase, name grandparents, or locate a particular faulty call. Clusters are reported as reviewable inconsistency findings. The test uses segment interiors trimmed by `rp_pad_bp` at both ends and does not need exact RP coordinates. When the workbook has manually assigned four-grandparent colors, use `phase_assigned=True` (the default) to check labels, boundaries, table coverage and assigned-core / crossover-gap genotypes.

If integrating after saving instead, use the original file wrapper:

```python
from visual_phasing_checker import check_workbook, write_check_report

result = check_workbook(
    xlname,
    phase_assigned=False,
    raw_genotypes=worker_dna_cache if len(SIBLINGS) == 3 else None,
    check_images=False,
    siblings=len(SIBLINGS),
)
write_check_report(result, stream=sys.stdout)
```

The raw inputs are mutually exclusive: `raw_snps` is a genotype XLSX path, or `raw_genotypes` is a mapping of sibling names to VP DataFrames or iterables of four-tuples `(rsid, chromosome, position, call)`. No pandas import is necessary in the checker. It uses strict rsID AND bp agreement; all coordinates must have the same genome build. The raw-triplet check is limited to exactly three siblings; other sibling counts can still use layout, numeric and assigned-phase checks.

For a future generator able to retain the *actual* physical RP coordinate bounds from its native common SNP axis before converting to pixels, supply an exact map directly, not a CSV roundtrip:

```python
from visual_phasing_checker import SNPCore, check_open_workbook
# Example only: replace these bounds with VP's actual physical core data.
exact_cores = {19: [SNPCore(19, 15, 49300605, 51320580),
                    SNPCore(19, 16, 51453876, 52160305)]}
result = check_open_workbook(wb, snp_map=exact_cores)
```

This overrides only chromosome 19. The column index is one-based; the example assumes the original unsplit O/P columns. Exact native coordinates would remove the need for width-based heuristic alignment on those chromosomes. The current implementation does not modify the Visual Phaser source or its RP generator.

For all API layout overrides use numeric one-based column indices. Other keywords correspond to the CLI options in §7 (e.g. `rp_group_bp`, `segment_join_bp`, `rp_pad_bp`, `snp_cluster_bp`, `snp_min_cluster`, `check_tables`).

### 9.2 Structured results

`CheckResult` provides:

- `issues`: list of structured `Issue` records.
- `stats`: list of `SheetStats` records for examined chromosomes.
- `notes`: report header, layout, palette, numeric mapping and SNP information.
- `snp_maps`: dictionary mapping chromosome integers to lists of inclusive `SNPCore` objects.
- `errors`, `warnings`: aggregate counts.
- `lines()`: iterator yielding the formatted report, without trailing line terminators.

An `Issue` has the following fields:

```python
level       # "ERROR", "WARNING", or "INFO"
code        # stable short diagnostic category
sheet       # worksheet name, or empty for workbook-level issues
location    # cell address, range, boundary, or empty
message     # explanatory text
```

For example, extract only RP labeling errors:

```python
for issue in result.issues:
    if issue.code in {"RP_WRONG_SIBLING", "UNMARKED_SWITCH"}:
        print(issue.sheet, issue.location, issue.message)
```

Or write a report from the calling application:

```python
from pathlib import Path

Path("phase_check.log").write_text(
    "\n".join(result.lines()) + "\n",
    encoding="utf-8",
)
```

An application could eventually use these fields to highlight problem locations, group findings by chromosome, provide a review list, or block final workbook export. Such GUI integration is not included in this standalone implementation.

### 9.3 Internal implementation map

The module is intentionally self-contained.

| Component | Responsibility |
|---|---|
| `Layout`, `Layout.tracks` | Define name column, RP row, first phase block, sibling names and paired rows. |
| `SheetView` | Resolve merged cell values and styles with an in-memory cache. |
| `theme_colors()`, `fill_rgb()` | Decode workbook color representations into normalized solid RGB fills. |
| `gp_name()`, `sibling_key()` | Normalize grandparent and sibling label strings. |
| `find_pairs()`, `infer_layout()` | Detect pair headings and candidate sibling row layouts. |
| `block_end()` | Determine the final populated phase column. |
| `Palette`, `infer_palette()` | Learn the color-to-name and color-to-parental-side mappings. |
| `validate_assignments()` | Populate known or unknown per-track states and flag invalid cells. |
| `parse_rp()`, `check_boundaries()` | Interpret RP labels and identify incompatible adjacent-block changes. |
| `expected_ibd()` | Compute the expected 0/1/2 identical-haplotype state for a sibling pair. |
| `column_pixels()`, `check_pair_images()` | Align comparison graphics and score their lower bars. |
| `Issue`, `SheetStats`, `CheckResult` | Store and format diagnostic information. |
| `check_workbook()` | Coordinate the complete analysis and close the workbook. |
| `main()` | Parse CLI arguments, print and write results, return exit status. |

### 9.4 Processing sequence

```text
Existing XLSX workbook
       |
       v
Load sheets, styles, merges, drawings
       |
       v
Identify autosomes and sibling layouts
       |
       v
Infer workbook-wide grandparent palette
       |
       v
For each usable chromosome:
  1. Validate assignment cells
  2. Check adjacent blocks against RP markers
  3. Read numeric sibling tables and align RP windows
  4. Compare assigned pairwise states with tables and graphics (optional)
  5. Check raw SNP triplets / uncertain RP gaps (optional)
       |
       v
Structured CheckResult
       |
       +----> Calling Python application
       |
       +----> CLI console and UTF-8 log
```

Loading is deliberately performed in normal openpyxl mode, rather than streaming read-only mode, so that styles, merges, and drawings are available. The **checking API is read-only**: no workbook save or style modifications are performed. The separate refinement writer can create a new copy as described in section 1.1. Formula cells are read as cached values (`data_only=True`), not recalculated.

---

## 10. Initial validation results

The initial checker was run against the supplied workbook `siblings 6(1).xlsx`. The attached report from that run is the companion `check_result.log`.

### 10.1 Coverage

| Metric | Count |
|---|---:|
| Autosomal chromosomes checked | 22 |
| Phase blocks | 257 |
| Potential neighboring-block boundaries | 235 |
| Boundaries checked (including incomplete comparisons) | 232 |
| Explicitly ignored boundaries | 3 |
| Incomplete boundaries | 1 |
| Dominant-state pairwise graphic tests | 739 |
| Interiors meeting the mixed-state frequency condition | 11 |
| Error findings | 5 |
| Warning findings | 51 |
| Information notices | 2 |

For three siblings and 257 blocks, the theoretical maximum number of dominant pairwise image tests is 771. The observed 739 tests reflect the exclusion of uncertain, unavailable, and mixed/non-dominant interiors. Of the eleven interiors that met the mixed-state frequency condition, eight also met the contiguous-run requirement and generated mixed-block warnings.

### 10.2 Error findings

| Chromosome | Location | Finding |
|---|---|---|
| Chr1 | H9 → I9 | RP names Diane; Tom paternal and Ray paternal assignments change. |
| Chr5 | U9 → V9 | RP names Tom; both Diane maternal and Tom maternal assignments change. |
| Chr11 | H9 → I9 | RP names Diane; Tom maternal and Ray maternal assignments change. |
| Chr16 | Q15 | Tom's paternal assignment uses the maternal Billson fill `#7030A0`. |
| Chr19 | M9 → N9 | RP names Diane; Tom maternal assignment changes. |

These are direct violations of the workbook rules; the checker does not determine whether each RP or the associated segment assignments contain the original error.

### 10.3 Warning breakdown

| Warning | Count |
|---|---:|
| `PAIRWISE_IBD_MISMATCH` | 30 |
| `MIXED_PAIRWISE_BLOCK` | 8 |
| `RP_WITHOUT_SWITCH` | 6 |
| `MULTIPLE_SWITCHES` | 3 |
| `UNRECOGNIZED_GP_TEXT` | 3 |
| `MISSING_GP_TEXT` | 1 |
| **Total** | **51** |

One pairwise comparison was unavailable or unscorable on Chr15 (Diane/Ray); Chr23 was intentionally skipped. These are information notices rather than additional warnings.

### 10.4 Additional implementation tests

The initial release was also tested with synthetic workbooks, including a four-sibling layout with names in column I. The test cases covered:

- A consistent worksheet with properly assigned RPs;
- Grandparent labels with ignored parenthetical annotations;
- Horizontal merged assignments;
- A missing RP;
- A wrongly assigned RP;
- Multiple changes at one boundary;
- A grandparent assigned to the wrong parental side;
- Mismatched recognized name and fill;
- A deliberately ignored boundary;
- An invalid RP label.

Synthetic testing verified that the checker recognizes intentional inconsistencies. It did not establish the biological sensitivity or specificity of the graphic-based heuristics.

The source workbook's SHA-256 hash was checked before and after the original run and was unchanged. Console and log output were also compared. The initial CLI returned status 1, as expected given the validation errors.

---

## 11. Recommended investigation workflow

1. Make a working copy of the workbook before editing it.
2. Run the checker with `--no-images` to isolate structural and RP issues.
3. Review the inferred layout and palette first. Resolve a wrong layout or ambiguous palette before acting on downstream findings.
4. Address assignment inconsistencies such as wrong parental side or recognized label/fill disagreement.
5. Investigate RP errors by comparing adjacent phase columns and all relevant pairwise sibling plots.
6. Review `RP_WITHOUT_SWITCH` and `MULTIPLE_SWITCHES` warnings; distinguish a transcription or copy/paste mistake from a genuine unresolved close crossover.
7. Run with the image layer enabled. Investigate strong pairwise disagreements and substantial mixed-block transitions using the original comparison segments, SNP evidence, and cousin triangulations as available.
8. Correct the workbook manually only when the evidence justifies a change. Add an explicit ignore instruction to a boundary only when the unresolved exception is intentionally documented.
9. Save the next workbook revision and repeat the analysis. Preserve the separate log for auditability.

The goal is not necessarily zero warnings. A documented ambiguous region is preferable to a speculative change made solely to satisfy an automated check.

---

## 12. Current limitations and future work

### What the checker can establish

- Whether the visible assignments and RP markers agree under the specified autosomal phasing rules.
- Whether a stored fill and known grandparent label agree with the learned palette.
- Whether an assignment is on the correct declared parental side.
- Whether available pairwise graphics contain a strong contradiction or a possible unrepresented transition.

### What it cannot establish

- The correctness of the original genotype calls, SNP-level segment processing, or the exact physical position of a recombination. Optional raw checking can flag incompatibilities and bound RPs under explicit core constraints, but cannot identify ground truth.
- Whether the grandparent names themselves are genealogically correct. A systematic swap of two grandparent labels and colors can remain internally consistent.
- Whether two siblings sharing the same inferred grandparent-origin state genuinely share every SNP in that chromosome interval.
- All segment contradictions, especially with short blocks, inaccessible images, missing assignments, or a systematically mislabeled palette.
- Whether a graphic mismatch represents a genuine biological event rather than a segment cutoff, image alignment issue, endogamous sharing, genotype error, or other upstream artifact.
- Biological correctness for half siblings, mixed-parent groups, X/Y/MT, nonstandard pedigree relationships, or atypical chromosome inheritance.
- That all 22 autosomal sheets are present. The report only counts sheets it examined.
- Actual rendered conditional formatting, non-solid fills, or all possible Excel/LibreOffice drawing variations.

Because the workbook itself supplies the baseline palette and layout, this is a consistency check rather than an independent ground-truth reconstruction.

### Potential future enhancements

The following remain possible future enhancements:

1. A user-supplied authoritative palette and a per-workbook configuration file.
2. Automatic reporting of missing autosomal sheets or unusually truncated phase regions.
3. A sex-aware X-chromosome analyzer.
4. Extend the implemented numeric-table and optional raw SNP triplet modes to additional siblings and unconstrained RP discovery.
5. Export authoritative RP-coordinate bounds directly from the generator’s SNP/pixel axis, replacing provisional numeric alignment.
6. A multi-sibling transition solver that uses all pairwise observations to propose missing RP candidates, including event confidence and alternative solutions.
7. Use of cousin-segment and triangulation evidence to validate absolute grandparent identity.
8. Unit-test fixtures for additional image formats, themes, and workbooks saved by Excel 2010 and LibreOffice.
9. JSON/CSV reports, persistent review decisions and regression comparison of successive workbook revisions.
10. Optional, explicitly authorized repair suggestions or edits, with a separate output workbook and a detailed change audit.

---

## 13. Summary

The standalone checker formalizes complementary sources of consistency evidence:

1. **Assignment consistency:** each sibling's inherited maternal and paternal haplotypes must have the appropriate, consistently named grandparent color.
2. **Boundary consistency:** changes in those haplotypes must agree with the sibling names recorded at recombination points.
3. **Independent comparison consistency:** the observed pairwise chromosome graphics should be compatible with the phase implied by the assignments.

4. **Numeric comparison and optional raw triplets:** derive initial physical cores from MATCH/FIR tables, compare assignments and test SNP feasibility within the cores and uncertain RP windows.

The first two layers report rule violations; the other layers provide additional evidence for further investigation. Together, they give a repeatable method for checking a hand-edited Visual Phaser workbook without destroying the original evidence or introducing speculative automatic repairs.
