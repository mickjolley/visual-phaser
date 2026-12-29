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
Leave empty for all chromosomes.

EXCEL_FILE_NAME: Name of the .xlsx file. Do not include the ".xlsx", This is
added automatically.

SHOW_NO_MATCHES: Set to False if the display of match pairs with no matching
segments is not desired. This is the recommended default value for cousin
matches. If only siblings are being compared set this to True.

CHROM_TRUE_SIZE: Set to True for true size. Set to False for normalized size.

LINEAR_CHROMOSOME: True uses a linear genetic-distance (cM) scale; False uses
a linear base-pair scale; 'lmo' uses legacy marker order (equal spacing per
distinct master-table marker, sparse regions compressed, ruler labels in Mb).
Graphics, ruler and worksheet columns share this axis. RP inference is unchanged.

MERGE_FILES: Set to True if merging of DNA files is desired. If it is desired
to treat match pairs separately, set to False. This is useful if one of the
files is missing a lot of SNPs or if LINEAR_CHROMOSOME is set to True. Missing
SNPs are shown in gray. Default = True.

RESOLUTION: Display width multiplier in all modes; 1 is about 1000 pixels.
For normalized size it is advised to keep it under 10.

AUTO_REC_PNTS: Calculate RPs in cM, base-pair or legacy marker-order mode. Cousin appends
preserve the reference workbook's RP columns and saved genomic layout.

ARP_TOLERANCE: Grouping distance for approximate NIR/HIR RP transitions in kb.
Default = 750. Independent of RESOLUTION and cM/base-pair display mode.
Grouped NIR/HIR transitions use their BP midpoint. Nearby FIR transitions from
different pairings with a common sibling use one RP at the first FIR coordinate.
FIR edges from the same pairing stay separate; all segment graphics stay unchanged.
With RP_SET_RULES = 'improved', this is an association allowance: directed
transitions and intervening evidence can require distinct RPs within that distance.

RP_SET_RULES: 'legacy' keeps the existing RP selector (default if omitted).
'improved' uses chromosome-wide inheritance inference for three or more full siblings
on autosomes, including uncertain NIR/HIR midpoints and FIR repair/density checks.
Final lower bands follow the selected path; scanner tables retain their original
values with FIR provenance comments. Search is exact through six siblings and
approximate for larger sets. The method remains experimental. X uses legacy rules;
cousin appends preserve the saved reference layout and existing comparison method.

AUTO_RP_ASSIGN: Set AUTO_RP_ASSIGN to True if automatic assignment of
recombination points is desired.

REPAIR_FILES: Converts isolated NIR and HIR SNPs to FIR. Converts isolated
NIR SNPs to HIR. Default = True.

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

UNKNOWN_SNPS: 'legacy' preserves upstream no-call handling (default).
'improved' treats any partial no-call as UNKNOWN, excludes it from repair and
segment support, and skips it without splitting segments or extending endpoints.
This changes UNKNOWN handling only, not the full new_dev_rjs genetics preset.

© 2026 Mick Jolley (mickj1948@gmail.com)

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

# True: linear cM; False: linear base pairs; 'lmo': legacy marker order (Mb labels).
LINEAR_CHROMOSOME = False

# Select merging of DNA files. Default = True
MERGE_FILES = True

# Display width multiplier in either mode. Default = 1 (about 1000 pixels).
RESOLUTION = 1

# Calculate RPs in either display mode. Cousin appends keep the saved columns.
AUTO_REC_PNTS = True

# RP association distance in kb; improved evidence can keep nearby events separate.
ARP_TOLERANCE = 750

# Set AUTO_RP_ASSIGN to True if automatic assignment of recombination points is
# desired.
AUTO_RP_ASSIGN = True

# Repair files. Converts isolated NIR and HIR SNPs to FIR. Converts isolated
# NIR SNPs to HIR.
REPAIR_FILES = True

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

# Opt in to UNKNOWN handling only; existing configs without this use 'legacy'.
UNKNOWN_SNPS = 'legacy'  # Choose 'improved' to test; segment/RP results may change.

# Opt-in modular RP event rules for three or more full siblings on autosomes.
# Missing setting uses legacy. Improved selects chromosome-wide RPs and lower bands.
# SNP classification and scanner tables keep the selected UNKNOWN_SNPS behavior.
# ARP_TOLERANCE is an association distance, never an automatic merge rule.
RP_SET_RULES = 'legacy'  # 'improved' selects chromosome-wide RP inference; independent of UNKNOWN_SNPS.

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


# Optional chromosome-wide transition prior (improved RP mode, autosomes only).
# fixed preserves the current crossover cost; bherer_sex_specific uses separate
# female/male maps; bherer_sex_average is the control using one sex-average map.
RP_TRANSITION_MODE = 'fixed'
# Empty means the combined refined archive already in minmap/bherer2017.
# For the European-only map, give an archive or extracted map directory.
RP_BHERER_MAP_PATH = ''
# Provisional scale: cost at this distance equals the legacy crossover cost.
RP_MAP_REFERENCE_CM = 0.01
RP_MAP_MIN_CM = 0.000001
# 0 = fixed costs, 1 = full normalized map weighting (not calibrated).
RP_MAP_STRENGTH = 1.0
