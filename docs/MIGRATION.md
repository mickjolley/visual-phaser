# Migration and manual work

Keep the original workbook and private input files. New sibling runs refuse to
overwrite an existing filename. The fork never guesses marker-rank coordinates
from an old screenshot or image width.

An upstream workbook without `_VP_Metadata` is rejected for cousin append and
realignment. Generate a new aligned sibling reference with a different output
name, inspect the genomic anchors, then transfer manual haplotype work yourself.
Automatic migration is unavailable because upstream files do not persist an exact
coordinate transform. Original workbooks remain intact.

Fork projects store immutable chromosome axes, project/kit IDs, input/map hashes,
repair evidence, pair IDs, RP IDs and track rows in a dedicated hidden sheet.
`VP Boundaries` is the visible BP mapping. Edit BP values, retain terminal bounds
and ID order, save/close Calc or Excel, and invoke `--realign 1` or `--realign all`.
Noninteger/formula BP values, collapsed boundaries and guessed remapping fail.
The Normal style is Calibri 11 only in new workbooks; existing fonts are retained.

Changing column widths in Calc or Excel changes the display mapping. Cousin append
reads saved widths and aligns all evidence layers to estimated geometry in the
default offline backend, or measured geometry with optional Excel COM. Realignment
instead restores the configured logical track width against explicit BP mappings.
Manual cell values and styles remain in their columns. Genetic candidate intervals
remain unchanged. A manual split/merge is supported through an explicit mapping:

1. Manage the affected manual haplotype values and column insert/delete operation
   yourself in Calc or Excel. The fork does not choose how to combine manual annotations.
2. Add/remove the corresponding rows on `VP Boundaries`, with unique stable IDs
   for new RPs. Keep chromosome start/end IDs and the order of retained IDs.
3. Supply every boundary's integer BP and `Worksheet boundary column` letter:
   H, I, J, ... including the terminal boundary one column beyond the last track.
   Older four-column tables can add this fifth column for structural changes.
4. Save/close Calc or Excel and run `--realign` for that chromosome or `all`.

The explicit BP/column mapping is authoritative. Incomplete mappings, reordered
retained IDs and changing terminals are rejected. Cousin append requires a prior
realignment if boundary structure changed. The mapping history is stored in
metadata. Candidate review notes on `VP Candidates` are persisted during offline
and optional COM updates. Offline edits preserve unrelated workbook ZIP parts;
existing workbooks are never saved through openpyxl. Actual Excel preservation
with the optional COM backend remains an integration gate.

Offline updates require no running office application. Optional COM uses an owned
Excel instance and a staged copy. Only graphics whose names
begin `VP_` are regenerated; reserve that prefix for the fork. New cousin tracks
are allocated after used worksheet rows and anchored drawings to avoid manual additions.
Each run has its own report sheet and export files. Existing workbooks receive a
uniquely named `.xlsx.<token>.bak` before replacement. Keep these backups until
you have reviewed and reopened the resulting workbook.

The transaction restores replaced outputs on ordinary exceptions. Multiple file
replacement is not atomic across a power failure; backups support manual recovery.
Private sibling inputs were used for new offline references only; existing-workbook
migration and manual preservation have not been certified on actual Excel.
