# Optional Windows Excel backend verification

This applies only to the optional `WORKBOOK_BACKEND = 'com'` backend. The default
offline backend does not require Excel; see LIBREOFFICE_VERIFICATION.md.
Excel 2010 (14.0) is the optional Excel baseline. Excel 2024 uses 16.0 but so do other
releases; record product edition, full build and installation architecture in
addition to COM Version. LibreOffice is not an equivalent test.

Run against each licensed installation separately:

```powershell
$env:VP_TEST_EXCEL = '1'
$env:VP_EXCEL_REPORT = 'local-output/excel-report.json'
New-Item -ItemType Directory -Path local-output -Force
.\.venv\Scripts\python -m pytest -q -m excel
Remove-Item Env:VP_TEST_EXCEL
```

Setting the opt-in variable means a missing/broken Excel installation fails the
test; it is not silently skipped. Normal CI explicitly skips this test. The test
creates only synthetic files in pytest temporary storage, opens an owned Excel
instance, measures 60 boundaries, checks 50/100/200 percent zoom, records a formula,
cell color/font/comment, a merged area, row height, drawing and freeze panes,
performs explicit manual column split/merge with BP mapping, appends/repeats/realigns,
then saves/reopens and compares manual data. This test has not run locally because
Excel COM registration is unavailable.

Repeat at Windows display DPI 100/150/200 percent and with alternate existing
Normal fonts. Inspect workbook opening in visible desktop Excel for repair prompts;
the automation uses DisplayAlerts=False, so the test alone cannot certify that.
Also exercise a locked destination and a deliberate disk/save failure locally.
Pure tests cover simulated failures, not every Excel filesystem failure.

Record per installation:

| Field | Result |
|---|---|
| Product edition / COM version / build / 32 or 64 bit | NOT RUN |
| Windows version / DPI / Excel zoom / Normal font | NOT RUN |
| Boundary count; max/RMS and individual point residuals | NOT RUN |
| Sibling/cousin/ruler shared anchors and terminal bounds | NOT RUN |
| Append/repeat/realign/save/reopen manual snapshot | NOT RUN |
| User drawing and unsupported workbook feature preservation | NOT RUN |
| Locked destination / forced save failure / original retained | NOT RUN |
| Visible open without repair prompt | NOT RUN |
| Reviewer / date / report file | NOT RUN |

Geometry implementation follows Microsoft's distinction between character-unit
[ColumnWidth](https://learn.microsoft.com/en-us/office/vba/api/excel.range.columnwidth),
point-unit [Range.Width](https://learn.microsoft.com/en-us/office/vba/api/excel.range.width)
and [Shape.Left](https://learn.microsoft.com/en-us/office/vba/api/excel.shape.left).
Map interpolation context: [HAPI-DNA minimal maps](https://hapi-dna.org/2020/11/minimal-viable-genetic-maps/).
The bundled map hash is pinned; its original build provenance has not been
independently re-established from a map header.
