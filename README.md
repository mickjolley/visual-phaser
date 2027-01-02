# visual-phaser

[Workbook checker GUI and prioritized reports](tools/visual_phasing_checker.md):
run `python VP_Checker_GUI.py`, select a previously generated XLSX workbook,
and check/refine a separate copy. Original DNA and known-cousin inputs are optional.
The optional **Export aligned alternative tabs** checkbox creates one review XLSX
per chromosome, with matching current/alternative layouts, metrics below, and
black-label anchors preserved. It also works without creating a refined copy.

`pyrightconfig.json` keeps Pylance/Pyright basic type checking enabled for the
application, tools, and tests. Generated files and scratch scripts in
`local-output/` are excluded from workspace analysis. Run `pyright` from the
repository root to check the same project scope.

`LINEAR_CHROMOSOME` accepts `True` (linear cM), `False` (linear base pairs),
or `'lmo'` (legacy marker-order spacing with Mb labels). The GUI offers all three;
see [display modes](IMPROVED_MODE_README.md#legacy-marker-order-display).

[Workbook graphic alignment utility](tools/ALIGN_WORKBOOK_GRAPHICS_README.md)
repairs the top-picture alignment when moving a workbook between Excel and Calc.

See the [comprehensive improved-mode guide](IMPROVED_MODE_README.md) for the
inheritance model, analysis order, modules, configuration rationale, literature
and validation results.

V1.3.3 is an **experimental revision**, with preserved crimson SNP evidence and
an improved RP evidence path independent of image bins. It has not yet passed
the curated-workbook acceptance comparison. See [revision notes](REVISION_1_3_3.md).
`Visual_Phaser.V1.3.2.py` remains available for comparison; the GUI selects the
newest engine filename. Missing `RP_SET_RULES` still selects the legacy method.

[Chromosome-wide inference](JOINT_INFERENCE_README.md) is now selected by
`RP_SET_RULES = 'improved'` in the GUI/config workflow. It includes uncertain
NIR/HIR midpoint placement, FIR provenance/density checks and consistent inferred
lower bands. Reference acceptance remains incomplete; the method is experimental.

RP selection has an optional `RP_SET_RULES = 'improved'` mode for three or more full
siblings on autosomes. The default, `'legacy'`, preserves the existing selector.
The shared workflow is in `vp_rp_pipeline.py`; the earlier local rules propose
candidates and the chromosome-wide pass chooses final events and assignments. See
[RP rules and limitations](RECOMBINATION_README.md#optional-rp-event-rules).

1. Introduction

  Visual_Phaser.V*.py is a specialized bioinformatics application designed for
  genetic genealogy. It analyzes raw autosomal DNA files to identify and visualize
  shared segments (Half-Identical Regions (HIRs), Fully-Identical Regions
  (FIRs) and Non-Identical regions (NIRs)) between siblings, cousins, and other relatives.

  The software produces a comprehensive Excel (.xlsx) workbook featuring color-coded
  chromosomal maps and detailed segment data tables.

  ---

2. System Requirements & Installation

  Prerequisites
   - Python >=3.8, <3.14
   - Required Libraries:
           numpy pandas pillow openpyxl.
   - DNA Files:
           Build 37 files only.
           V1.3.1 checks DNA file build. Out-of-map SNP warnings are currently
           suppressed; see minmap/README.md for the coverage and cM limitations.
   - Chromosomes:
           V1.3.2 skips siblings and cousins when their DNA files is missing a chromosome.

  Project Structure
   - Visual_Phaser.V1.3.3.py: The current experimental execution engine.
   - Visual_Phaser.V1.3.2.py: The previous engine, retained for comparison.
   - VP_configV1.py: The configuration and parameter file.
   - min_map.txt: (Required) A genetic map file mapping physical positions (Mb) to
     genetic distances (cM).

  ---

3. Data Preparation

 Tab-delimited .txt files and comma-sparated .csv files may be used.
   - Rename file, placing "_raw_dna" immediately after the name.
     Example "37_H_Fred_Chrom_Autoso_2024477.csv" is renamed "37_H_Fred_raw_dnaChrom_Autoso_2024477.csv".
     In the Input Files tab enter the siblings (or cousins) as Fred, Joe, Susan.
   - Supported Sources: Specifically optimized for AncestryDNA , 23andMe and other
      non- Ancestry exports.

  Genetic Map (min_map.txt)
  Place this file in your designated MAP_PATH. This is used to accurately calculate
  the length of shared segments in centiMorgans.

  ---

4. Configuration Guide

  All settings are managed within VP_configV1.py.

  Primary Paths
   - FILES_PATH: The folder containing your raw DNA .txt files.
   - WORKING_DIRECTORY: The folder where the Excel report and temporary images will be
     saved.
   - MAP_PATH: The folder containing min_map.txt.

  Comparison Lists
   - SIBLINGS: Comma-separated list of individuals to be compared against one another.
   - PHASED_FILES: Comma-separated names of the individuals in phased files (usually derived from
     parent/child comparisons).
   - COUSINS: Comma-separated names of the individuals to be compared against the sibling list in an existing
     project.
   - EVIL_TWINS: Comma-separated names of the individuals representing the non-matching side of a
     phased individual.

  Genetic Cutoffs
   - HIR_CUTOFF: Minimum segment length (in cM) for Half-Identical segments (Default:
     7 cM).
   - FIR_CUTOFF: Minimum segment length (in cM) for Fully-Identical segments (Default:
     1 cM).
   - REPAIR_FILES: (True/False) Enables smoothing logic to bridge small gaps caused by
     bad SNPs.

  Display & Scaling
   - RESOLUTION: Scaling factor for the visual plot. 1 is default. It is recommended that RESOLUTION should
     be kept below 10.
   - Column widths are computed from the genomic axis. The tracks and ruler are
     drawn through that same geometry and anchored to the column boundaries;
     SCALE_FACTOR is no longer required. Standard Calibri 11 column units are
     used offline; these checks do not certify a particular Excel version.
   - CHROM_TRUE_SIZE: If True, chromosome widths are proportional to their length
     in the selected units; otherwise all chromosomes have the same base width.
   - LINEAR_CHROMOSOME: True selects a linear cM scale; False selects a linear
     base-pair scale; 'lmo' selects legacy marker order with Mb labels.
     Row 2 and the ruler share units (cM or Mb). Unobserved regions remain grey;
     their width follows the selected axis. RPs work in all three modes.
   - New references save their genomic layout for offline cousin appends.
     Appends preserve existing manual cells and unrelated workbook parts.
     Cousin graphics follow the existing column-G labels with the upstream
     three-row gap, then two-row spacing between visible comparisons. Long tables
     on the left do not move the graphics down; manual content or pictures in the
     graphic area are avoided. New segment tables append below existing data.
     Legacy workbooks without this layout require a new sibling reference;
     their genomic transform is never guessed. When creating a reference with an
     existing filename, the GUI offers Overwrite or Abort (default). Overwrite
     replaces the entire workbook, including manual edits and cousin additions,
     only after the replacement is generated and its staged archive is validated.
     Abort keeps the file unchanged. Console runs require typing OVERWRITE;
     blank input or EOF aborts. Use a new EXCEL_FILE_NAME to keep both versions.
  ---

5. Software Operation

  Execution Phases
   1. DNA Loading: The system scans your FILES_PATH and loads data for all listed
      individuals using multithreading.
   2. Genetic Analysis: Chromosomes are distributed across CPU cores
      (multiprocessing). The system identifies matches and calculates cM lengths.
   3. Image Generation: PNG images are created for each match pair.
   4. Excel Merging: Data and images are compiled into a final workbook.

  ---

6. Understanding the Output

  The output is an Excel file named according to your EXCEL_FILE_NAME setting. Each
  chromosome (1–23/X) has its own tab.

   Graphical Plot (The Image)
   - Top Half (SNP Details):
       - Yellow: Half-match (One chromosome matches).
       - Limegreen: Full-match (Both chromosomes match).
       - Crimson: No match.
       - Grey: No data.
   - Bottom Half (Segment Blocks):
       - Blue Bar: Confirmed HIR segment.
       - Orange Bar: Confirmed FIR segment.
       - Black: Observed coverage without a reported HIR/FIR segment.
       - Grey: Missing pair coverage, including partial no-calls, filtered invalid
         calls, and gaps over 1 Mb between shared markers. A SNP typed in only one
         kit does not by itself create a grey gap. Intervals adjacent to an explicit
         missing call are grey; very short gaps may be below display resolution.

  New sibling sheets start column H at the earliest covered interval across the
  sibling comparisons, omitting the leading unobserved chromosome span. Scale
  values retain their absolute Mb/cM coordinates, and RP columns use the same
  origin. Internal and trailing gaps remain grey. Cousin append uses the saved
  reference origin, including zero-origin layouts from older workbooks.

  Lower-band coverage is captured before classification and repair. Grey takes
  precedence over blue/orange shading without changing the upper SNP-state band,
  segment tables, RP positions or assignments. A reported segment can therefore
  span a grey interruption. The 1 Mb gap rule is a display assumption, not proof
  that every intervening base lacks coverage.

  UNKNOWN_SNPS = 'legacy' is the default, including for configs without this
  setting. Choose 'improved' to test UNKNOWN handling in the genetic analysis:
  any partial no-call becomes UNKNOWN, remains unmodified by repair, and is
  skipped by HIR/FIR scanning. UNKNOWN observations do not count toward SNP
  support, split segments, resolve mismatches or extend endpoints. The existing
  repair and scanner rules still apply to observed markers; this does not import
  the abandoned branch's full improved genetics preset. Results can change:
  segment support may decrease, endpoints may move inward, segments may fall
  below cutoffs, and RP positions/assignments may change. Select UNKNOWN_SNPS in
  the GUI's Generation Options tab and use separate output filenames for comparisons.

  Data Tables

  Tables list each segment's start and end positions (Mb), the number of SNPs in the
  segment, and the genetic length (cM).

  Recombination Points (ARP)

  If AUTO_REC_PNTS is enabled, the bottom of each sheet will display Column Width
  data. These represent segments of DNA between crossover points. The AUTO_RP_ASSIGN
  feature attempts to attribute these segments to specific siblings based on matching
  patterns.

  ARP_TOLERANCE sets the grouping distance for approximate NIR/HIR transitions
  in kb (default 750), independently of RESOLUTION and cM/base-pair display mode.
  Each approximate group spans less than this distance from its first transition;
  its RP column uses the BP midpoint of the first and last transitions, rounded
  to the nearest base (half bases round up). A lone transition stays in place.
  FIR transitions from different pairings sharing one common sibling are grouped
  within the same tolerance, using the first detected FIR coordinate as the RP
  anchor rather than their midpoint. Two distinct FIR edges from the same pairing
  are retained, even when close together. Pairings without a common sibling are
  not grouped as one FIR event. Nearby approximate transitions are absorbed by
  the FIR group. All FIR segment edges remain unchanged in the graphics and tables.
  This changes RP
  placement and column widths only: SNP classification, repair, HIR/FIR segment
  endpoints and tables are unchanged. Cousin comparisons do not contribute RP
  candidates, and cousin appends keep the reference's existing RP columns.
  Configs from upstream that specify a pixel tolerance should be updated to the
  desired kb value. AUTO_RP_ASSIGN requires AUTO_REC_PNTS and at least three siblings.

  Data Export

  When SAVE_SEG_FILES is set to True, V1.3 writes three files alongside the .xlsx file:

  name_segments.csv (every segment, long format (Pair/Type/Chr/Start/End/SNPs/cM)),
  name_dnapainter.csv (DNA Painter import layout (Chr/Start/End/cM/SNPs/Match)) and
  name_segments.json (the same data plus the parameters of the run).

  Only HIR goes to the DNA Painter file: that tool paints DNA shared with a
  match, whereas an FIR region is a property of a sibling pair rather than a
  segment to paint. The full CSV and JSON carry both.

  ---

7. Technical Architecture

  For developers and power users:
   - Hybrid Concurrent Architecture:
     - multiprocessing: Used for heavy genetic number-crunching on a
       per-chromosome basis.
     - ThreadPoolExecutor: Used for I/O operations (reading files from disk) and
       concurrent image generation using the Pillow library.
   - Vectorization: Uses NumPy and Pandas for rapid allele comparison across millions
     of rows, significantly outperforming standard Python loops.

  ---
  © 2026 Mick Jolley | Support: mickj1948@gmail.com














