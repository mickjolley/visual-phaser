# -*- coding: utf-8 -*-
"""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""
VP_configV1.py is the configuration file for Visual_Phaser.V1.*.py.

FILES_PATH: Path to folder where the DNA files are stored.

WORKING_DIRECTORY: Folder where the .xlsx and .py files will be stored.

MAP_PATH: Path to folder containing min_map.txt.

SIBLINGS: Two minimum. Files must contain "_raw_dna" after the name.

PHASED_FILES: Enter comma-separated names of the individuals in phased files to
be compared to each other. They will not be compared to siblings. The default
assignment for no-calls is "X".

EVIL_TWINS: Enter comma-separated names of the individuals in evil-twin files
to be compared to SIBLINGS.

COUSINS: Enter comma-separated names of the individuals to be compared with all SIBLINGS in a
pre-existing file. Leave blank ([]) when creating a new file.

CHROMOSOMES: Chromosome selected (1-23). More than one chromosome may be entered.
Leave empty for all 22 autosomes. Select 23 explicitly for diploid X compatibility.

EXCEL_FILE_NAME: Name of the .xlsx file. Do not include the ".xlsx", This is
added automatically.

SHOW_NO_MATCHES: Set to False if the display of match pairs with no matching
segments is not desired. This is the recommended default value for cousin
matches. If only siblings are being compared set this to True.

CHROM_TRUE_SIZE: Set to True for true size. Set to False for normalized size.

LINEAR_CHROMOSOME: Legacy compatibility flag. New fork workbooks always use a
persisted linear physical axis shared by every evidence layer.

MERGE_FILES: Legacy compatibility flag. The fork always retains pair-specific
overlap, so a sparse third kit cannot remove evidence from another pair.

RESOLUTION: Display width multiplier; independent of RP selection and tolerance.
At 5, chromosome tracks are five times wider than resolution 1.
TRACK_WIDTH_PT is the base width in points at resolution 1.

AUTO_REC_PNTS: Set automatic RP columns at filtered HIR/FIR bar changes.

ARP_TOLERANCE: Physical RP grouping distance in kb, independent of plot width
and RESOLUTION. Current value: 250 kb.

AUTO_RP_ASSIGN: Label each RP with the most-supported kit on the chromosome sheet.
Distinct pairs vote; tied votes remain unresolved and are flagged for review. These suggestions do not establish parental side or grandparent.

REPAIR_FILES: Converts isolated NIR and HIR SNPs to FIR. Converts isolated
NIR SNPs to HIR. Default = True.

SCALE_FACTOR: Deprecated GUI/config compatibility only. New workbooks use
TRACK_WIDTH_PT and saved column geometry. Offline layouts use estimated dimensions;
Excel COM measurement is optional.

HIR_CUTOFF: Default value = 7 cM

FIR_CUTOFF: Default value = 1 cM.

X_HIR_CUTOFF: X chromosome cutoff (cM). The default is 15.

X_FIR_CUTOFF: X chromosome FIR cutoff (cM). The default 15.

FIR_TABLES: Set to True if display of FIR tables is desired.

SCALE_ON: Turn scale on and off. Set to False if not required. Default = True

FREEZE_COLUMN: Set to "A" if freezing not desired. Default = "A".

LINUX_FONT_STRING: Linux users only. Enter the path to your font. If you don't
know it, set SCALE_ON to False.

SAVE_SEG_FILES: Save segment files. Default = True

HIR_SNP_MIN: Minimum number of HIR SNPs. Default value = 200

FIR_SNP_MIN: Minimum number of FIR SNPs. Default value = 75

MM_DIST: Number of Kbs between mismatches to end segment. Default = 1000.

NO_CALL: Character assigned to a no-call IN PHASED FILES.

ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â© 2026 Mick Jolley (mickj1948@gmail.com)

"""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""

# Path to DNA files.
FILES_PATH = r'*********'

# Path to .xlsx file.
WORKING_DIRECTORY = r'*********'

# Path to min_map.txt file.
MAP_PATH = r'********'

# SIBLINGS to be compared. Make sure that no two files share the same name.
SIBLINGS = ['****','****','****']

# Phased files to be compared to each other.
PHASED_FILES = ['****','****','****']

# Evil Twin files to be compared to SIBLINGS.
EVIL_TWINS = ['****','****','****']

# COUSINS to be compared with SIBLINGS in a pre-existing file.
COUSINS = ['****','****','****']

# Chromosome selected. Leave empty to select all the chromosomes.
CHROMOSOMES = []

# Excel file name. Leave ".xlsx" out.
EXCEL_FILE_NAME = ''

# Suppress no-matches. Set to True if display of no-matches is desired.
SHOW_NO_MATCHES = True

# Chromosome true size. Set to False for normalized size.
CHROM_TRUE_SIZE = False

# Linearize the chromosome in cM. Set False for linear base-pair display.
LINEAR_CHROMOSOME = True

# Select merging of DNA files. Default = True
MERGE_FILES = True

# Display width multiplier only. RP detection uses genomic positions.
RESOLUTION = 1

# Set AUTO_REC_PNTS to True if calculation of RPs is desired. ARP is not
# activated in LINEAR_CHROMOSOME mode or when COUSINS is not empty.
AUTO_REC_PNTS = True

# Physical RP grouping tolerance in kb, independent of display RESOLUTION.
ARP_TOLERANCE = 250

# Set AUTO_RP_ASSIGN to True if automatic assignment of recombination points is
# desired.
AUTO_RP_ASSIGN = True

# Repair files. Converts isolated NIR and HIR SNPs to FIR. Converts isolated
# NIR SNPs to HIR.
REPAIR_FILES = True

# Deprecated compatibility field; new layout uses measured points.
SCALE_FACTOR = 0.1355  # Deprecated GUI compatibility only; unused by fork layout.

# Fork options. Existing GUI preserves these additional assignments on save.
# Offline creation, cousin append and realignment work without Excel/COM.
# Layout uses estimated column dimensions; "com" optionally measures Excel.
WORKBOOK_BACKEND = 'offline'
# Spawned comparison processes. Each reads only its current pair/chromosome.
MAX_WORKERS = None  # Automatic: max(1, hardware threads - 2), capped by task count.
TRACK_WIDTH_PT = 750.0
GENETICS_PRESET = 'improved'  # Original classifier/repair/scanner; 'improved' is opt-in.
KIT_FILES = {}  # Stable kit ID -> filename (relative to FILES_PATH) or full path.
VCF_SAMPLES = {}  # Kit ID -> explicit VCF sample name for multi-sample files.
INPUT_BUILD = 'GRCh37'  # Set 'GRCh37' only after verifying files without build metadata.
MAP_BUILD = 'GRCh37'  # Verify custom maps independently before changing MAP_PATH.
BUILD_MARKERS = {}  # Independently verified rsID -> (GRCh37 chromosome, bp).
RP_MIN_SNPS = 75  # Diagnostic segment-edge support; not the automatic RP grouping tolerance.
DUPLICATE_POLICY = 'reject'  # 'unknown' explicitly masks conflicting loci and logs them.
APPEND_POLICY = 'reject'  # 'replace' explicitly replaces changed owned cousin tracks.
MAX_DISPLAY_GAP_BP = 1000000  # Unobserved gaps remain grey in evidence tracks.

# HIR Minimum segment length (cM). The default is 7.
HIR_CUTOFF = 7

# FIR cutoff. FIRs less than 1cM in length are probably not significant.
FIR_CUTOFF = 1

# X chromosome HIR Minimum segment length (cM). The default is 15.
X_HIR_CUTOFF = 15

# X chromosome FIR cutoff. FIRs less than 15cM in length are probably not significant.
X_FIR_CUTOFF = 15

# Display Fir tables.
FIR_TABLES = True

# Turn scale on and off. Set to False if not required.
SCALE_ON = True

# Column to freeze. Set to "A" if freezing not required.
FREEZE_COLUMN = 'A'

# Linux font string. An alternative is:
# "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
LINUX_FONT_STRING = '*/fonts/truetype/family/DejaVuSerif-Bold.ttf'

# Save segment files.
SAVE_SEG_FILES = True

"""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""
You shouldn't have to change the parameters below.
"""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""

# Minimum number of HIR SNPs.
HIR_SNP_MIN = 200

# Minimum number of FIR SNPs.
FIR_SNP_MIN = 75

# Number of Kbs between mismatches to end segment.
MM_DIST = 1000

# Character assigned to no calls in phased files.
NO_CALL = 'X'

