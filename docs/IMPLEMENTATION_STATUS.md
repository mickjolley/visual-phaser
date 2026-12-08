# Implementation status

Work branch: `new_dev_rjs` (user confirmed underscore spelling after branch
creation permission was declined). No commits, pushes or remote changes.
The supplied implementation document and audit documents were pre-existing
untracked files and are preserved.

## Current requirements audit

This overview supersedes the earlier stage notes where later user instructions
changed the design. The original implementation document remains unchanged.
The complete original definition of done has **not** been achieved.

Audit verification: `VP_TEST_LIBREOFFICE=1` with `.venv/Scripts/python -m pytest -q`
returned **86 passed, 1 skipped** (34.95 s). The skip is actual Excel integration.

| Requirement group | Current disposition |
|---|---|
| A: baseline and reproducibility | Implemented: pinned upstream source, original tests, synthetic fixtures, genetic golden, structural workbook snapshot and hashes. This is regression evidence, not independent biological validation. |
| B: safety and ingestion | Implemented for tested modes: explicit kit/file identity, normalization, duplicate/conflict handling, per-pair statuses, build checks, GT-based VCF, scoped temporary files, backups and rollback. Manual content preservation tested in synthetic OOXML and actual Calc round trips. Broader input/assembly and all-office-feature certification remain incomplete. |
| C: coordinates and layout | Shared physical axes, metadata, explicit BP mapping, realignment and inactive SCALE_FACTOR implemented. Default offline dimensions are estimated using a character-to-point conversion; the document's actual measured <=0.75-point Excel geometry gate is NOT satisfied. COM is optional by later user instruction. Continuous images replace per-column tiles by later user instruction and need realignment after individual column width changes. |
| D: genetic corrections | Corrected IBS/missing calls, repair, endpoints, map precision/coverage and gap diagnostics implemented in the improved preset. Current default is legacy as the working baseline; therefore these changes are not all active in default runs. Broader independent map/build provenance and scientific truth validation remain open. |
| E: RP and cousin workflow | Candidate/audit tables, review notes, explicit boundary split/merge mapping, distinct pair IDs, cousin imports, duplicate-import prevention and exports implemented. The replacement segment-edge RP selector failed user evaluation of placement and count. Original binned RP selection, tolerance suppression and deterministic tied-kit choice were restored to recover working behavior. Consequently the original document's resolution-independent and never-suppress-close-events RP requirements are not implemented in the active selection path. |
| F: validation and delivery | Local Python 3.12, regression/OOXML tests and actual LibreOffice 26.2.2.2 integration verified. CI matrix configured but not run here. Excel 2010/2024, DPI/font/zoom matrix, broader peak-memory/capacity and independent inheritance truth checks remain incomplete. Existing packaged executables have not been rebuilt. |

Other limits: native cell-color rendering has not been prototyped; review text
alone does not automatically reject an RP/remove its column (explicit boundary
mapping is required). The separate parental relationship/Parental_Relationship_V4.py
script still uses its original plotting implementation; it is not routed through
the new visual_phaser modules. X/PAR/ploidy limits remain documented.

Historical audit IDs below describe implemented corrections and original checks;
where genetic IDs refer to genetics.py they apply to the improved preset, not
necessarily to the default legacy preset. Earlier COM-only statements are
superseded by the offline update section and the user's later instructions.

## Stage A — baseline

- Upstream: https://github.com/mickjolley/visual-phaser.git
- HEAD: `9e00b0a05b3aef4c238ba7d679af901d4fb94713`, Delete Visual_Phaser.V1.3.1.py.
- Initial status: `?? docs/`; initial branch: `new_dev_rjs`.
- GPL v3 license in LICENSE.txt; upstream author Mick Jolley retained.
- Python 3.12.10. Installed numpy 2.4.2, pandas 3.0.2, Pillow 12.1.1,
  openpyxl 3.1.5, pytest 9.0.2. Historical Python 3.8 support unverified.
- `python -m pytest -q`: 6 passed (4.68 s), no baseline failures.
- Original engine SHA256: f7d30bb6991bd3353cb1dd09a0d87f2360ba3670bd09e4bdd86bfc8b809b9b5b.
- Both bundled maps SHA256: dca74d57b790302cd628e20b7c98ffecf0e6fda7a4094409e45ca600ef1d5f96.
- Confirmed defaults: HIR 7 cM/200 SNPs; FIR 1 cM/75 SNPs; X 15 cM;
  MM_DIST 1000 kb; repair enabled. Scanner uses strict `>` cutoffs;
  repair uses `<=` while scanner used `<` for mismatch spacing.
- Trace: filename loader → per-pair marker merge → classifier → repair → scanner
  → cross-pair merge → rank raster → pixel RP voting → openpyxl save → global
  PNG deletion. Cousin mode reloads/resaves workbook and stretches new images.
- Virtual environment created using installed packages; no genotype data sent
  externally. Dependency ranges and tested versions recorded separately.

## Earlier stage results and gate status

| Stage | Implemented / checked | Gate disposition |
|---|---|---|
| A | Source/dependency inventory, original six tests, deterministic synthetic generator and legacy genetic golden | Baseline captured; pinned upstream workbook structural snapshot captured in tests/fixtures/legacy_workbook_structure.json |
| B | `ingestion.py`, `project.py`, adapters: explicit IDs/files/VCF samples, normalized calls, one-to-one keys, conflict rejection, build checks, backups, staging, rollback, scoped temporary graphics | Pure failure/ingestion checks pass; actual Excel preservation/locks pending |
| C | `coordinates.py`, `render.py`, `workbook.py`: immutable bp axes, interval tiles per RP column, point solver, boundary table, COM realign, explicit offline fallback | Fake measurement checks 60 boundaries without drift; actual Excel 2010/2024 and DPI/font tests NOT RUN |
| D | `genetics.py`: general diploid IBS, UNKNOWN, raw/repaired evidence, symmetric repair, <= MM_DIST, first-conflict endpoints, full precision, map validation/limits, density/bridge diagnostics | Pure regression checks pass; real-data scientific truth validation pending |
| E | Genomic transitions before rendering, distinct pair IDs, retained close events/ties, visible candidate/BP tables, per-pair statuses, input-key idempotency, explicit replace, per-run exports/manifest | Pure tests pass; explicit native Excel split/merge boundary mapping implemented; actual Excel verification pending |
| F | Synthetic all-autosome tests, CLI/mode tests, offline structural checks, CI configuration, local actual-Excel integration runner, benchmark and guides | Release gate OPEN: no Excel installation here; Python/version matrix not executed locally; whole-genome capacity not certified |

These are implemented development capabilities, not a claim that every mandatory
release gate is complete. Changes remain uncommitted and unpushed.

## Validation record

- Local virtual environment: `.venv` created with `--system-site-packages` using
  installed dependencies. Fresh-install instructions use an isolated venv and
  requirements files. Exact tested packages are in requirements-tested-py312.txt.
- Earlier full suite including missing-versus-called alias handling and stable
  original filtered-bar RP selection and kit assignment:
  `.venv/Scripts/python -m pytest -q`: **75 passed, 1 skipped** (20.09 s), followed by all six focused RP/repair regression tests passing (2.00 s).
  The skip is the explicitly opt-in actual-Excel test, not a passing COM test.
- `.venv/Scripts/python -m compileall -q visual_phaser Visual_Phaser.V1.3.2.py tests`: passed.
- Bundled map: all chromosome groups validated as increasing unique bp and
  nondecreasing finite cM. Hash pinned; original build provenance is not established
  independently from a header. Custom map build must be explicitly verified.
- COM probe: `win32com.client.DispatchEx('Excel.Application')` failed with
  `-2147221005, Invalid class string`. pywin32 is installed; Excel is unavailable.
- `.venv/Scripts/python tools/benchmark_synthetic.py`: **7.6114 seconds**,
  **16,086,974 peak Python-tracked allocated bytes** for 22 chromosomes × 360 markers
  per kit/chromosome × three sibling comparisons. Native allocations are excluded;
  this is not a whole-genome memory claim. No parallel strategy optimization made.
- `git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check`:
  passed; VP_configV1.py retains its original CRLF format.
- Canonical legacy golden SHA256:
  `ba7e4ebee983ce88827b12304dba140ca58fdeaa7b9e44fcac2c84199895371f`.
- Generator SHA256:
  `7eb2c23cee74badd9b9085b639990c2efaabf1745df2434e6b0906d449a029ab`.
- Tests include real invocation of the existing script with custom config;
  missing chromosomes affect only relevant pairs; phased/evil-twin lists and
  explicit X work in diploid compatibility mode. X sex/PAR/ploidy remain unmodeled.

## Improved preset and workbook differences

The original genetics are now the default working baseline. The following
genetic changes apply only to the explicit improved preset. Workbook and ingestion
safety changes remain active in both presets.

- Disjoint heterozygotes are IBS0; any missing allele is UNKNOWN and counts as no
  observed support. HIR includes FIR; neither establishes genealogical IBD alone.
- Repairs use original, symmetric observed flanks and preserve raw evidence.
- Equality at MM_DIST terminates mismatch clusters; strict genetic/SNP cutoffs
  remain `>`. HIR termination is bounded before the first unresolved conflict.
- Any map-external endpoint has unknown length; no clamping or report rounding.
- New projects always use physical bp axes. MERGE_FILES cannot shrink a pair's
  overlap to markers shared by unrelated third kits. RESOLUTION/ARP_TOLERANCE control the restored upstream RP selection.
  SCALE_FACTOR does not control the shared physical genomic axis.
- All 22 autosomes are the default; select X explicitly. CHROM_TRUE_SIZE supports
  proportional track widths. SCALE_ON/SHOW_NO_MATCHES affect display only; statuses
  remain in reports. Genome-wide processing is currently serial in the adapter;
  no claim of improved throughput over upstream is made.
- The default legacy preset retains upstream classification/repair/scanning on
  normalized input; ingestion safety and workbook safety remain active.

## Audit traceability

| Audit ID | Source / representative tests | Disposition |
|---|---|---|
| VP-01 | ingestion.normalize/merge_pair; normalization_and_duplicates, no_overlap_is_per_pair | Implemented |
| VP-02 | ingestion.validate_build, genetics.validate_map; build_and_marker_mismatch, bundled_reference_anchor, map_validation | Two primary-source chr1 anchors pinned; absent anchors explicitly reported; broader assembly certification open |
| VP-03 | ingestion.normalize, genetics.classify; ibs_multiset, no_call_never_contributes_matching_count | UNKNOWN preserved; unresolved strand noted; no flips inferred |
| VP-04 | genetics.classify; ibs_multiset | General diploid classification implemented |
| VP-05 | runner.compare_pair; missing_chromosome_only_skips_affected_pair | Per-pair handling implemented |
| VP-06 | ingestion.decode_vcf; vcf_explicit_gt, multi_sample_vcf | Explicit GT/sample; haploid/polyploid unsupported/UNKNOWN |
| VP-07 | genetics.repair; repair_symmetric_and_raw_retained, repair_does_not_bridge_sparse_flanks | Implemented |
| VP-08 | genetics.scan; first_conflict_endpoint, isolated_conflict_recovers | Implemented conservative endpoint |
| VP-09 | genetics.scan/render.state_intervals; repair_does_not_bridge_sparse_flanks | Density/gaps/bridges retained; unobserved gaps grey |
| VP-10 | genetics.scan; exact_cutoffs_terminal_and_map_precision | Strict > retained; subthreshold evidence stored |
| VP-11 | genetics.scan/repair; first_conflict_endpoint_and_exact_mm_distance | <= MM_DIST consistency implemented |
| VP-12 | genetics.genetic_position/validate_map; partial_map, map_precision | Full precision, map-external unknown |
| VP-13 | render.tile; all_autosomes_resolution_invariance | Direct physical interval rendering |
| VP-14 | entry get_dplot_optimized; plot_skipped_pairs_use_names_and_no_terminal_bin | Legacy helper corrected |
| VP-15 | recombination.select_recombination_points; pinned upstream regression | Original tolerance suppression restored per user instruction; track diagnostics retained |
| VP-16 | recombination.select_recombination_points; pinned upstream and shared-kit tests | Distinct-pair votes, one visible kit assignment, explicit tied-choice audit |
| VP-17 | coordinates.solve_columns; geometry_no_accumulated_rounding_at_50_boundaries | Pure solver checked; actual Excel open |
| VP-18 | coordinates.Axis/piecewise_x, render.tile; resolution_invariance | Shared bp transform implemented |
| VP-19 | workbook.update_com; cousin_selection_and_idempotency, actual Excel test | Shared measured piecewise mapping; COM unverified |
| VP-20 | ingestion.resolve_file, runner.run; one_file_per_id, cousin_selection | Stable IDs and selected chromosomes preserved |
| VP-21 | project.output_transaction; failure_preserves_original, publish_failure_rolls_back, existing_workbook_not_resaved | Pure rollback passes; Excel features/locks open |
| VP-22 | runner fingerprint/exports; idempotency, empty_outputs | Implemented |
| VP-23 | scoped TemporaryDirectory; failure_preserves_original_and_unrelated_png | No global deletion |
| VP-24 | runner.export_run/export_manifest; empty_outputs, per-run cousin export checks | Empty/per-run/cumulative exports implemented |
| VP-25 | workbook.update_com, coordinates.solve_columns; resolution_invariance | No SCALE_FACTOR in new path; actual Excel accuracy open |

## Remaining requirements and next action

1. Run the actual Excel integration test on Excel 2010 and separately on 2024;
   finish the DPI/font/zoom, unsupported-feature, locked-file/save-failure and
   visible no-repair-prompt matrix in EXCEL_VERIFICATION.md.
2. Verify the implemented explicit native Excel split/merge mapping workflow
   with actual Excel; pure mapping validation tests pass.
3. Establish broader independent build-marker/map provenance and validate input
   modes on consented private data. Two verified marker anchors are sourced from
   https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GPL17913 (build 37.1).
4. Run fresh-install Python support matrix and broader realistic whole-genome
   performance/peak working-set measurements before release. The pinned historical
   workbook structural snapshot is captured; historical hyphenated-label parsing
   failed upstream and is fixed in the fork.

The user supplied three local MyHeritage test inputs under C:/temp/Visual-phaser
and confirmed build 37 and sibling relationships. The initial parser incorrectly
treated called-versus-missing aliases as genotype conflicts. Detailed aggregate
inspection found 43 duplicate-locus groups in each file, 31 differing normalized
groups, and **zero disagreeing fully called genotype groups**. The resolver now
keeps an existing unambiguous complete call alongside a compatible missing alias,
logs the discarded observation, and counts the locus once. It never reconstructs
a genotype from partial calls. All-incomplete duplicates remain UNKNOWN; genuine
observed conflicts still reject. The optional UNKNOWN override was not needed.

`.venv/Scripts/python tools/validate_local_inputs.py C:/temp/Visual-phaser --build GRCh37
--output local-output/input-validation.json`: passed for all three files under
strict rejection. Each has approximately 605,800 retained markers, 43 collapsed
alias rows, zero unresolved conflicts and one available pinned reference marker
matching GRCh37 (the other reference marker is absent). Source files are unchanged.

The full local 22-autosome offline sibling run completed (66 comparisons,
294.75 seconds), followed by a new offline reference (83.57 seconds). Both are
retained under ignored local-output/. Source DNA hashes were rechecked unchanged.
Workbook ZIP and read-only reopen checks passed; offline geometry is UNVERIFIED.
No raw genotypes are written to tracked fixtures or sent externally.

## Original RP functionality restoration

The user reported excessive RP columns and requested the original RP/kit behavior.
The replacement segment-edge selection was too permissive and did not place kit
assignments on chromosome sheets. `recombination.py` now selects filtered HIR/FIR
bar transitions using upstream marker-bin resolution and strict ARP_TOLERANCE
suppression. Distinct contributing pairs vote for kits; tied votes retain the
original deterministic first-kit choice and explicitly record ambiguity.
Automatic assignments appear in the RP kit row and VP Candidates. Short evidence
remains in track diagnostics but does not generate automatic columns. Physical
BP coordinates remain explicit and are used by the shared rendering transform.
GENETICS_PRESET defaults to legacy again; improved genetics remain opt-in.
The restoration intentionally supersedes the implementation document's requirement
that nearby candidates never be suppressed, following the user's later instruction.
The retained track diagnostics remain available for independent review.

Regression tests extract the original functions from the pinned Git object and
compare actual bar detection and workbook assignment. Tests cover kit IDs with
hyphens, shared-kit voting, disabled assignment/detection, default upstream genetics,
and visible workbook kit labels. Excel COM is deferred per user instruction.

The restored full local run completed in 89.37 seconds under ignored
local-output/siblings-original-functionality/. All 66 comparisons completed with
OK status. The workbook has 253 selected interior RPs (275 intervals across 22
autosomes), each with a verified visible kit label. There are 81 tied assignments,
flagged for review while preserving the original deterministic first-kit choice.
ZIP validation, read-only workbook reopen, all assignment-cell checks and original
source-file SHA256 comparisons passed. Source DNA remains unchanged.
The preceding 1,839-interval reference is retained and superseded by this run.

## Wide continuous graphics and top scale

Per user instruction, chromosome graphics are now continuous: one two-band PNG
per comparison and one top Mb ruler when SCALE_ON is enabled. They share a
piecewise BP-to-column mapping, including any capped offline column widths.
RESOLUTION multiplies the base TRACK_WIDTH_PT and still controls original RP
marker bins. Root RESOLUTION is now 5, matching the user's active packaged
configuration. At the 750-point base this requests a 3,750-point chromosome.
Excel's 255-character per-column maximum can cap unusually wide intervals.
Manual independent column-width edits require graphics regeneration because
Excel cannot warp a single image's internal positions automatically.

A new reference under ignored local-output/siblings-wide-tracks contains 66 pair
images and 22 rulers across all autosomes. Every image spans H through the final
RP column. Five columns reached the Excel width maximum. Resolution-5 RP selection
produces 252 interior points. The earlier workbook remains untouched. The
reference notice explicitly says manual work remains in the source workbook.
ZIP/reopen checks, image counts/anchors and a rendered chromosome preview passed.
Full suite: 79 passed, 1 skipped (51.36 s); the skip is actual Excel integration.

## COM requirement removed

The user's later instruction supersedes all earlier COM-only update requirements.
Offline is now the default for creation, cousin append and realignment. The new
offline.py backend edits owned spreadsheet XML and graphics without resaving an
existing workbook through openpyxl. Unrelated package parts remain intact.
It reads reviewed BP mappings and candidate notes, preserves saved column widths
on append, rebuilds estimated geometry on realignment, and allocates cousin rows
after manual cell and drawing content. It retains manual formulas, comments,
styles, merges and drawings and supports transactional backups/rollback. Repeated
imports remain idempotent. Excel COM remains an explicitly selected optional backend;
pywin32 moved to requirements-excel.txt. Root configuration now defaults to offline.

Actual LibreOffice 26.2.2.2, build 1f77d10d6938fd34972958f64b2bcfa54f8b1ba5,
was exercised through an isolated headless profile with synthetic data only. Calc
saved a fixture, the fork appended cousin tracks and realigned offline, then Calc
opened/saved the updated result. Manual content, comments, formatting, merges,
images and metadata checks passed. A separate test preserves opaque package parts
and unselected chromosome XML byte-for-byte, and checks rollback on render failure.
With VP_TEST_LIBREOFFICE=1 the full suite passed: 85 passed, 1 skipped (30.15 s).
The skip is the optional actual-Excel test. Offline layout still uses estimated
dimensions; this is not precise Calc point-geometry certification. Details are in
LIBREOFFICE_VERIFICATION.md. No private workbook was modified for this verification.

## Matched legacy versus experimental genetics run

The earlier segment-edge RP replacement failed the user's evaluation of the
number and placement of RPs. Its replacement by the original selector was a
correction of that failure, not evidence that the experimental method worked.

A fresh pair of local runs now compares legacy and improved genetics with the
same inputs, sibling order, resolution 5, thresholds, map, layout and restored
upstream-filtered-bars RP selector. Both processed all 22 autosomes/66 comparisons.
Input hashes, non-preset parameters, comparison order, B:G widths and row-2
alignment were checked; original DNA hashes are unchanged. Private outputs and
the full comparison remain under ignored local-output/preset-comparison/.

| Metric | Legacy | Experimental improved |
|---|---:|---:|
| Selected RPs | 252 | 726 |
| Tied kit assignments | 80 | 610 |
| Reported HIR segments | 141 | 143 |
| Reported FIR segments | 148 | 808 |
| Repair changes | 230 | 195 |

The only raw classification changes on these inputs are 6,129 pair-marker
observations changing from fully matching to UNKNOWN, across 1,728,467 compared
pair-marker observations. The improved scanner terminates segments at UNKNOWN
calls, contributing to fragmentation and excessive RP suggestions. Repair and
endpoint rules also differ. One chr19 comparison has no reported segments in the
experimental run. More RPs or more segments do not establish greater correctness.
The improved preset is an experimental implementation, not a demonstrated
improvement in RP placement or a completed biological validation gate. Legacy
remains the default working baseline. No automated calibration was made to force
the experimental count to match the legacy result.

## UNKNOWN handling and segment palette corrected

Per user instruction, UNKNOWN calls are ignored by the experimental FIR/HIR
scanner rather than treated as segment breaks. They add no matching SNP support,
do not clear pending mismatches and cannot extend endpoints. FIR and HIR scanners
now give the same result as removing UNKNOWN rows at fixed known-marker positions.
Raw UNKNOWN observations remain recorded and missing coverage remains grey in
rendering, including when a supported segment continues across the missing span.
Segment colors are FIR orange / HIR blue / observed nonreported regions black.
The separate upper SNP-state palette is unchanged.

The original RP selector is unchanged and remains the baseline. Its sensible next
improvements are review-only diagnostics for transitions hidden by bins or
suppressed by tolerance, cross-pair support checks and informative-marker boundary
intervals. No such diagnostic event was automatically promoted into an extra RP.

Full suite with actual LibreOffice opted in: 93 passed, 1 skipped (42.34 s);
additional focused palette checks pass. A new 22-autosome local experimental run
produces 244 RPs instead of the failed 726, compared with 252 legacy RPs. Reported
FIR/HIR segment counts are now 149/107 versus 148/141 in legacy. Two experimental
comparisons report no qualifying segment; this does not prove no shared DNA.
210 selected BP coordinates are identical, with 42 legacy-only and 34 experimental-
only exact coordinates; possible coordinate shifts must be reviewed rather than
interpreted as confirmed missing/extra crossovers. The corrected experimental
preset is not independently certified to improve RP placement. Legacy remains
the default. Source DNA hashes and matched non-preset parameters were verified.
Private outputs remain under ignored local-output/preset-comparison/.
Both new workbooks were checked for one continuous image per comparison and the
requested lower-band palette across all autosomes. Earlier failed runs remain
available and were not overwritten.

## Paired conflicts blocking FIR repair

A user-reported chr6 RP at 91,563,006 was traced to two conflicting observations
35 green markers apart. Each blocked the other's single-call FIR repair window;
the filtered bars therefore created an RP within a surrounding FIR region.
The experimental repair now handles groups of exactly two conflicts within one
flank window, requiring full original informative FIR flanks outside both ends
and a combined span no greater than MM_DIST. UNKNOWN is ignored for support and
retained unchanged. Repairs use original evidence, never cascaded repaired calls,
and each correction is audited. Legacy behavior/default and the RP selector are
unchanged. Synthetic regressions cover removal of the false bar event, sustained
transitions, three-conflict groups, short flanks, sparse flanks and UNKNOWN.

Full suite: 98 passed, 2 skipped (optional Excel and LibreOffice integrations).
A new full 22-autosome experimental run removes the reported chr6 row-2 RP and
joins the surrounding FIR segment. Input hashes and all raw comparison states
are unchanged. The rule repairs 102 observations across the run. Total RPs change
from 244 to 245: the reported chr6 RP disappears, coordinates shift on chr3 and
chr9, and two boundaries appear around a newly reported FIR interval on chr9.
These other changes have not been independently established as biologically
correct. The complete coordinate differences and target repair evidence are in
the private ignored paired-repair-validation.json alongside the new workbook;
earlier workbooks are preserved. This resolves the reported example without
claiming a global improvement from the total RP count.

## Supported HIR recovery and physical event grouping

Following user review of chr6 near 32.66 Mb and chr8 near 139.88 Mb, the
experimental scanner clears an old pending mismatch once more than HIR_SNP_MIN
informative matches (at least two) establish recovery. It records the recovery
support in the inferred-bridge evidence. Dense conflicts still terminate at the
support before the first unresolved conflict; UNKNOWN does not establish recovery.
This replaces the earlier behavior that could discard over 1,000 matching
observations when two conflicts were less than MM_DIST apart.

The original grouping threshold comes from ARP_TOLERANCE * RESOLUTION: 5 * 5 =
25 marker bins in the earlier comparison runs. The user's final requirement is
RP accuracy independent of plot width/resolution, with tolerance in physical kb.
The user explicitly chose 250 kb. Detection now uses genomic marker positions
without plot-bin rounding; ARP_TOLERANCE = 250 is used directly as a distance in
kb, with strict less-than grouping. Neither RESOLUTION nor CHROM_TRUE_SIZE changes
selection in this mode. All three config copies now have RESOLUTION = 5 and
ARP_TOLERANCE = 250, including executable_py2exe/VP_configV1.py, which had remained
at resolution 1. Independent controls apply to both presets; legacy genetics
remain default. Compiled executables have not been rebuilt.

Each event belongs to one anchored physical group. Tied kit votes remain
unresolved instead of borrowing votes from a neighboring group or making an
arbitrary kit choice. There is no fictitious event at the plot origin suppressing
real early transitions. Candidate audit records physical tolerance units and all
contributing positions. Historical bin mode exists only for explicit regression
or inspection; it is not used by the normal Python runner. Intermediate blanket
100 kb/family-gated/fixed-bin experiments were superseded by the user's selected
physical policy. RP_MAX_GROUP_BP and RP_BIN_COUNT are not current config options.

A full 22-autosome genetic rerun followed by a new reference rebuild with the
final selection policy removes the chr6 false gap and its two RP columns, while
retaining the nearby supported switch at 32,900,642. Chr8 now has separate marker
boundaries at 139,879,572 and 140,272,411; both individual kit votes are tied and
explicitly unresolved. The earlier chr6 91.56 Mb artifact remains absent.
The new run selects 276 RPs versus the previous 245; this is not independent
validation of the other new/shifted calls. Source hashes and all raw comparison
states are unchanged. Private workbooks and full validation details remain in
ignored local-output; earlier workbooks are preserved.

Synthetic regressions cover strict recovery support, UNKNOWN exclusion, physical
distance including the exact threshold, independent votes, resolution invariance,
unrounded marker boundaries and early transitions near the origin. Pinned
upstream selection is tested in explicit historical bins mode.

Final verification: 103 passed, 2 optional office integrations skipped. Across
all 22 chromosomes, recomputing at display resolutions 1, 5 and 10 yields the
same complete boundary lists. Source hashes/raw states remain identical. The
current workbook is the private improved-physical-250kb reference, with its
hir-grouping-validation.json audit. GUI help/units and initial values match the
new 250 kb tolerance and resolution 5; packaged executables are not rebuilt.

## Authoritative development config and generated release defaults

The repository-root VP_configV1.py is now the authoritative development config.
Source GUI/processor defaults resolve beside their source entry point, independent
of the working directory. Frozen defaults resolve beside sys.executable, so the
editable release config is used rather than an embedded copy. Explicit CLI/GUI
config selection and VP_CONFIG_PATH support remain available.

tools/stage_release_config.py generates labeled release defaults from the root
config. Both setup.py and the PowerShell release builder call it after building;
the existing two packaging copies have been refreshed. Installed users may edit
their local release copy; developers regenerate copies instead of maintaining
three defaults. The build scripts now target the current V1.3.2 processor rather
than missing older entry paths. Only build entry points are unignored for version
control; generated executable/config trees stay ignored. Build script syntax and
Python compilation pass. Config staging, source/frozen path resolution and custom
CLI loading are covered by tests. Executables have not been rebuilt.
