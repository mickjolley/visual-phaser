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

© 2026 Mick Jolley (mickj1948@gmail.com)

"""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""

# Path to DNA files.
FILES_PATH = 'C:\\temp\\Visual-phaser\\DNA'

# Path to .xlsx file.
WORKING_DIRECTORY = 'C:\\temp\\Visual-phaser\\clean_dev_rjs'

# Path to min_map.txt file.
MAP_PATH = 'C:\\Users\\rjs\\Documents\\GitHub\\visual-phaser\\minmap'

# SIBLINGS to be compared. Make sure that no two files share the same name.
SIBLINGS = ['Diane', 'Tom', 'Ray']

# Phased files to be compared to each other.
PHASED_FILES = []

# Evil Twin files to be compared to SIBLINGS.
EVIL_TWINS = []

# COUSINS to be compared with SIBLINGS in a pre-existing file.
COUSINS = []

# Chromosome selected. Leave empty to select all the chromosomes.
CHROMOSOMES = []

# Excel file name. Leave ".xlsx" out.
EXCEL_FILE_NAME = 'siblings_test_cM_1cM_75HIR'

# Suppress no-matches. Set to True if display of no-matches is desired.
SHOW_NO_MATCHES = True

# Chromosome true size. Set to False for normalized size.
CHROM_TRUE_SIZE = False

# Linearize the chromosome.
LINEAR_CHROMOSOME = 'lmo'

# Select merging of DNA files. Default = True
MERGE_FILES = True

# Display width multiplier only. RP detection uses genomic positions.
RESOLUTION = 5

# Set AUTO_REC_PNTS to True if calculation of RPs is desired. ARP is not
# activated in LINEAR_CHROMOSOME mode or when COUSINS is not empty.
AUTO_REC_PNTS = True

# Physical RP grouping tolerance in kb, independent of display RESOLUTION.
ARP_TOLERANCE = 750

# Set AUTO_RP_ASSIGN to True if automatic assignment of recombination points is
# desired.
AUTO_RP_ASSIGN = True

# Repair files. Converts isolated NIR and HIR SNPs to FIR. Converts isolated
# NIR SNPs to HIR.
REPAIR_FILES = True

# HIR Minimum segment length (cM). The default is 7.
HIR_CUTOFF = 1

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

# Opt in to UNKNOWN handling only; existing configs without this use 'legacy'.
UNKNOWN_SNPS = 'improved'

RP_SET_RULES = 'improved'

COUSIN_CONSTRAINTS = {
    "Emyrald": ["Schumacher"],
    "Lynz": [
        "Koran",
        "Schumacher",
        "Whalen",
        "Billson",
    ],
    "Wendy": ["Koran", "Schumacher"],
    "Sue": ["Koran", "Schumacher"],
    "LS": "Schumacher",
}

"""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""
You shouldn't have to change the parameters below.
"""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""

# Minimum number of HIR SNPs.
HIR_SNP_MIN = 75

# Minimum number of FIR SNPs.
FIR_SNP_MIN = 75

# Number of Kbs between mismatches to end segment.
MM_DIST = 1000

# Character assigned to no calls in phased files.
NO_CALL = 'X'
