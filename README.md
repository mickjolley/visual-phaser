# visual-phaser

Local development fork of Mick Jolley's Visual Phaser, based on
`9e00b0a05b3aef4c238ba7d679af901d4fb94713`. GPL v3 and upstream attribution remain
in [LICENSE.txt](LICENSE.txt). The user-assisted sibling/cousin Excel workflow
remains the purpose of this project.

The fork uses fixed GRCh37 physical coordinates, an editable genomic boundary
table, genomic crossover candidates, raw/repaired IBS evidence, and staged
workbook updates. It does not name grandparents or prove triangulation.
**Offline creation, cousin imports and realignment work without Microsoft Excel.**
Optional Excel COM integration remains uncertified on Excel 2010/2024.

Install in a local virtual environment (Python >=3.8,<3.14; locally tested on
3.12.10):

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python Visual_Phaser.V1.3.2.py VP_configV1.py
```

The existing `VP_Config_GUI.py` remains the configuration editor (requires
wxPython separately). Additional fork assignments are preserved when it saves.

During development, the repository-root `VP_configV1.py` is authoritative. Both
Python entry points default to that file regardless of the working directory;
an explicitly selected config still takes precedence. The config files under
`executable_py2exe` are generated release defaults, marked with a header, and
should not be maintained separately. `setup.py` and
`executable_py2exe/build_vp_config_gui_release.ps1` generate release configs from
the root source during packaging. Packaged apps use the editable config beside
their executable. To refresh just the existing release defaults:

```powershell
.\.venv\Scripts\python tools/stage_release_config.py
```

Set paths and comparison lists as before. Use `KIT_FILES = {'stable-ID': 'file.csv'}`
to separate IDs from filenames. Each ID must resolve to exactly one distinct file.
Files must declare GRCh37, or be independently verified before explicitly
setting `INPUT_BUILD = 'GRCh37'`. Two pinned build markers provide an independent
sanity check when present; extend them with trusted `BUILD_MARKERS`. VCF needs sample GT; multi-sample files
need `VCF_SAMPLES`. No strand flip is inferred.

Agreeing vendor marker aliases at one position collapse deterministically.
An unambiguous complete SNP call can be retained alongside a compatible missing
duplicate, with the discarded duplicate logged; partial calls never reconstruct
a genotype. This adds no matching evidence for the missing observation.
Conflicting calls fail by default (`DUPLICATE_POLICY = 'reject'`). An explicit
`'unknown'` policy rejects every conflicting observation at that locus and retains
an audit entry; it never chooses one genotype. Original source files stay intact.

`WORKBOOK_BACKEND = 'offline'` is the default for new workbooks, cousin append
and realignment. It requires neither Microsoft Excel nor pywin32. LibreOffice
Calc can open and save the generated XLSX files. New
workbooks use Calibri 11; `TRACK_WIDTH_PT * RESOLUTION` controls logical track width.
The default `RESOLUTION = 5` requests five times the width at resolution 1.
Excel's 255-character per-column limit can cap unusually wide intervals.
Each comparison has one continuous image with SNP and segment bands, plus one
top Mb ruler when `SCALE_ON = True`. Columns H onward follow the same geometry.
The offline backend uses estimated column dimensions and preserves unrelated
XLSX package parts during updates; layout remains labeled UNVERIFIED rather than
claiming exact application measurements. Append honors saved column widths;
realignment redraws against the explicit BP boundary map. Keep the workbook closed
while the program updates it. An existing sibling filename
is protected against accidental regeneration; choose a new name for a new run.

Excel COM is optional: install `requirements-excel.txt` and explicitly select
`WORKBOOK_BACKEND = 'com'` to measure desktop Excel point geometry. LibreOffice
uses the offline backend, not the Excel automation interface.

`VP Boundaries` stores stable RP IDs and editable integer BP coordinates. Save
explicit BP edits before running:

```powershell
.\.venv\Scripts\python Visual_Phaser.V1.3.2.py VP_configV1.py --realign 1
.\.venv\Scripts\python Visual_Phaser.V1.3.2.py VP_configV1.py --realign all
```

Realignment rebuilds fork-owned continuous graphics and aligns RP columns while
preserving manual haplotype cell contents. Each evidence layer uses the same
piecewise transform. Append follows actual user-adjusted column widths. Very
close genuine boundaries may be impossible at the requested track width; the
transaction stops and reports the boundary instead of silently discarding it.
After changing individual column widths, rebuild the continuous graphics to
restore internal alignment; Excel can stretch a whole image but cannot warp its
internal positions to follow independent column edits automatically.
For manual split/merge, manage the affected manual columns in Calc or Excel first, then
provide explicit BP values, stable IDs and contiguous worksheet-column letters
on `VP Boundaries`, and run realignment. The fork does not insert/delete manual
cells. Missing or ambiguous mappings are rejected. Candidate review annotations
on `VP Candidates` are retained in metadata; no parental assignment is made.

Automatic RP columns now follow the original filtered HIR/FIR bar changes.
RP selection uses genomic marker positions, without plot-bin rounding.
`RESOLUTION` controls only display width. `ARP_TOLERANCE = 250` groups transitions
less than 250 kb apart, without a resolution multiplier.
Each RP has a kit label in the **RP kit** row
above the manual haplotype rows. Distinct contributing pairs vote for their shared
kit; tied votes remain unassigned and are flagged on **VP Candidates**,
which also records the assignment and votes. These are suggestions for review.
`AUTO_REC_PNTS` disables automatic columns; `AUTO_RP_ASSIGN` disables kit labels.
`RP_MIN_SNPS` controls retained segment-edge diagnostics, not automatic RP grouping.
Short, unreported segments remain in diagnostics without generating RP columns.
The genomic rendering axis remains independent of the marker-bin selection.

Each event votes in one physical group, so separated events cannot borrow
votes from each other. The 250 kb tolerance is user-selected, not a validated
biological crossover distance. Stored candidate intervals and contributing
positions describe observed transition evidence, not exact crossover locations.
Experimental HIR scanning clears an old pending conflict after more than
`HIR_SNP_MIN` informative matching calls establish recovery, preserving that
supported interval when a later conflict occurs.

By default all **22 autosomes** are processed. Select `23` explicitly for the
diploid X compatibility mode; sex/PAR/ploidy are not modeled. Phased/evil-twin
comparison lists remain available; improved mode treats every partial no-call
as UNKNOWN. `GENETICS_PRESET = 'legacy'` is the default and retains upstream
classifier, repair and scanner behavior on normalized inputs, including its historical
no-call assumptions. It never enables unsafe workbook updates. Genetic thresholds
use strict `>`; MM_DIST is kb and improved mismatch clustering uses `<=`.
In improved mode, UNKNOWN calls are ignored by both FIR and HIR scanning: they
do not split a segment, count as support, resolve a mismatch or extend endpoints.
Missing coverage remains grey in the graphics. The lower segment band uses
orange for FIR, blue for HIR and black for observed regions without a reported
FIR/HIR segment. The upper SNP-state band retains its original colors.

Sibling exports retain the original three filename conventions. Cousin runs
produce separate `_run_<id>_segments.csv/json` and DNA Painter exports plus a
cumulative `_manifest.json`. Empty runs produce explicit empty files. Repeated
imports are identified by stable pair/chromosome/input/parameter keys. Changed
imports require `APPEND_POLICY = 'replace'`. Sibling kit changes require a new
reference workbook. Raw classifications, repairs, inferred bridges, map hashes,
candidate intervals and statuses are retained in project metadata and reports.

See [implementation status](docs/IMPLEMENTATION_STATUS.md),
[migration](docs/MIGRATION.md), [troubleshooting](docs/TROUBLESHOOTING.md), and
[Excel verification](docs/EXCEL_VERIFICATION.md). Keep private data and outputs in
ignored `local-data/` and `local-output/` folders. Synthetic fixtures only are used
in tests and CI.

The following is the historical upstream README for reference. The fork behavior
and compatibility differences above take precedence, particularly for scaling,
default chromosome selection, unknown calls, and workbook updates.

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
           V1.3.1 checks DNA file build and warns when SNPs are outside the Genetic Map.
   - Chromosomes:
           V1.3.2 skips siblings and cousins when their DNA files is missing a chromosome.

  Project Structure
   - Visual_Phaser.V1.3.2.py: The main execution engine.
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
   - SCALE_FACTOR: This depends on the display reso;ution. Adjusts the column width
     in Excel to ensure visual blocks align with data. Manual adjust to line up
     recombination points correctly. This only has to be done once.
   - CHROM_TRUE_SIZE: If True, visual blocks are proportional to the physical length
     of the chromosome.
   - LINEAR_CHROMOSOME: If True, a linear chromosome is displayed. Regions where
     there is no data are shown in grey.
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

  Data Tables
  
  Tables list each segment's start and end positions (Mb), the number of SNPs in the
  segment, and the genetic length (cM).

  Recombination Points (ARP)
  
  If AUTO_REC_PNTS is enabled, the bottom of each sheet will display Column Width
  data. These represent segments of DNA between crossover points. The AUTO_RP_ASSIGN
  feature attempts to attribute these segments to specific siblings based on matching
  patterns.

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














