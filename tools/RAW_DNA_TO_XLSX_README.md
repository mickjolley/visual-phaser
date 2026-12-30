# Raw DNA chromosome workbooks

From the repository root, run:

```powershell
python tools/raw_dna_to_xlsx.py "C:\temp\Visual-phaser"
```

Requires `openpyxl` (`python -m pip install openpyxl` if needed).

The script reads all `*raw_dna*.txt` and `*raw_dna*.csv` files directly in the
input directory. It creates `raw_dna chr1.xlsx`, `raw_dna chr2.xlsx`, etc. in
`C:\temp\Visual-phaser\raw_dna_by_chromosome`. Existing files are preserved
unless `--overwrite` is supplied. The original raw files and example workbook
are left intact.

Progress messages are flushed immediately to the console, with elapsed time,
file and workbook numbers, and worksheet row counts. During long operations,
including XLSX compression, the current stage is reported every five seconds.

Each workbook has one worksheet per source file/person, named from the filename
(for example, `Ancestry_Sue_raw_dna.txt` becomes `Sue`). Duplicate names receive
a numeric suffix. A person without records on a chromosome has a header-only tab.

All worksheets have these columns:

```text
RSID    CHROMOSOME    POSITION    RESULT
```

Ancestry `allele1` and `allele2` are concatenated in their original order into
`RESULT`. Existing `RESULT` values are preserved. CSV quotes, blank lines, and
`#` comment lines are omitted. Chromosomes and positions are numeric cells where
possible; results remain text, including no-call values such as `00` and `--`.
Chromosome codes such as `23`, `24`, and `25` retain their source meaning; the
script does not relabel them as X, Y, or XY. SNP order within each person's
chromosome is preserved; the script does not align or filter SNPs across people.

To export only chromosome 1 or choose an output directory:

```powershell
python tools/raw_dna_to_xlsx.py "C:\temp\Visual-phaser" --chromosomes 1
python tools/raw_dna_to_xlsx.py "C:\temp\Visual-phaser" --output-dir "C:\temp\Visual-phaser\chromosomes"
```

Parsing uses temporary disk files and streaming Excel writes to keep memory
use bounded. Malformed rows produce a filename and line-number error before
workbooks are published. Worksheets exceeding Excel's row limit are rejected.
