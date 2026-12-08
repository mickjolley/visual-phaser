# Visual Phaser local fork

Preserve the upstream entry point, configuration GUI, GPL license and attribution.
Use synthetic DNA in tests; never commit private kits or generated workbooks.
Use only `C:/Users/rjs/AppData/Local/Programs/Python/Python312/python.exe`; do not
create or use a virtual environment. Run that interpreter with `-m pytest -q`
after code changes; README-only changes do not require tests. Excel COM integration is
opt-in and must report the actual Excel version; offline tests do not certify
Excel 2010 or 2024. Existing workbooks must be modified transactionally, preserving
unrelated OOXML parts and manual cells. Never resave them through openpyxl or
infer a legacy genomic transform. Offline append/realign is the default; Excel
COM is optional, per the user's instruction to remove the requirement.
