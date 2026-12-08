# Offline updates and LibreOffice

Use `WORKBOOK_BACKEND = 'offline'` (the default). New workbooks, cousin imports
and `--realign 1` / `--realign all` require neither Excel nor pywin32. Close the
workbook in Calc before updating it. Outputs are staged, backed up and published
transactionally. Original upstream workbooks without fork metadata still require
a new reference because the genomic mapping cannot be inferred reliably.

The updater changes owned data and graphics directly within the XLSX package.
It never saves an existing workbook through openpyxl. Unrelated package parts,
manual cells, formulas, comments, formatting, merges and user drawings are
retained. Graphics names beginning `VP_` are reserved for the fork.
Append reads saved column widths; realignment rebuilds widths from the explicit
BP boundary table. Native split/merge still requires a complete BP/column mapping.
Column dimensions are estimated, not measured through Calc, so the layout remains
unverified for precise point accuracy. Workbook rendering and genetic evidence
are separate checks.

Actual locally tested version: **LibreOffice 26.2.2.2**, build
`1f77d10d6938fd34972958f64b2bcfa54f8b1ba5` on Windows. The opt-in integration
test converts a synthetic edited workbook through a dedicated headless Calc
profile, performs offline cousin append and realignment, then converts the updated
workbook through Calc again. It checks preserved formulas, comments, fills,
merges, metadata and exactly one manual image plus the expected pair/ruler images.
It does not attach to a user's LibreOffice instance or open private DNA.

```powershell
$env:VP_TEST_LIBREOFFICE = '1'
.\.venv\Scripts\python -m pytest -q -s -m libreoffice
Remove-Item Env:VP_TEST_LIBREOFFICE
```

Set `VP_LIBREOFFICE` to a different executable path if necessary. The default is
`C:\Program Files\LibreOffice\program\soffice.com`. This verifies this specific
workflow, not every office feature or exact on-screen alignment.
