# Align Visual Phaser workbook graphics

`align_workbook_graphics.py` aligns the four top pictures (ruler and three sibling
comparisons) on each applicable sheet with the right edge of the final populated
cell in row 11. It addresses fixed-width images that no longer line up with
worksheet columns after moving between Excel and LibreOffice Calc.

The script uses only Python's standard library. Run it from the repository root:

```powershell
python tools/align_workbook_graphics.py "C:\temp\Visual-phaser\clean_dev_rjs\siblings 6.xlsx"
```

This creates `siblings 6_aligned.xlsx` beside the input. It refuses to overwrite
an existing output. To choose another output:

```powershell
python tools/align_workbook_graphics.py "C:\path\siblings 6.xlsx" --output "C:\path\siblings aligned.xlsx"
```

To update the input itself and retain an exact timestamped backup:

```powershell
python tools/align_workbook_graphics.py "C:\path\siblings 6.xlsx" --in-place
```

Close the workbook before using `--in-place`, then reopen it to see the result.

Optional controls:

- `--dry-run`: list the detected sheets and endpoints without writing.
- `--sheet Chr1 --sheet Chr2`: process only named sheets.
- `--reference-row 11`: choose another row containing the inheritance band.
- `--help`: show the complete command syntax.

The script selects exactly four pictures starting before row 9 at column H or
later. Sheets without these pictures are skipped; an unexpected picture count
or missing target cell stops the operation. The endpoint is the last cell with
a value, inline string or formula in the reference row, from column H onward;
empty formatting-only cells are excluded. Remove unrelated notes to the right
of the inheritance band before running the script.

Pictures are converted to two-cell anchors so their right edge follows the
actual column boundary. This is more precise than a uniform 5.74% multiplier
and works separately for each sheet. Existing two-cell anchors are supported,
so the script can be rerun without repeatedly enlarging the pictures. Heights
and left positions are retained; subsequent column/row changes can resize the
cell-anchored pictures.

Only the selected anchors and optional cached picture widths change. Other
drawing objects, embedded image bytes, cells, styles, comments, column widths
and all other workbook package members are preserved. The output package is
checked before publication. It does not recalculate RPs or alter DNA analysis.

Automated checks: `python -m pytest -q tests/test_align_workbook_graphics.py`.
