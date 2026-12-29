# Bhérer et al. 2017 recombination maps

Reference data for recombination-point analysis. The opt-in improved RP rules
record sex-averaged genetic separations from this archive as diagnostic context
and use them in the multi-evidence suspect-cluster quality guard.
These files do not replace `../min_map.txt` or introduce a genetic-distance
grouping cutoff. Legacy mode does not load the archive.

## Source and attribution

Claude Bhérer, Christopher L. Campbell, and Adam Auton (2017).
*Refined genetic maps reveal sexual dimorphism in human meiotic recombination
at multiple scales*. Nature Communications 8, 14994.
[Paper and data availability](https://doi.org/10.1038/ncomms14994).

The authors describe the combined maps as derived from approximately 3.3 million
crossovers in 104,246 meioses. This copy is their combined refined dataset,
rather than the separate European-only or Icelandic datasets.

- [Authors' repository](https://github.com/cbherer/Bherer_etal_SexualDimorphismRecombination)
- Upstream commit: `0456f74ab8a2dce4d5172914bb799ff3d26d0b43`
- Retrieved: 2026-12-17
- Original archive: `Refined_genetic_map_b37.tar.gz` (41,278,300 bytes)
- SHA-256: `673e5efd83b18428ce97251d33c3a310e4711c471b3231d1eccf210075703943`
- `download.json` records the pinned download URL and checksum.
- `UPSTREAM_README.md` is the authors' original README.
- The archive and upstream README have not been modified.

The associated publication is copyright the authors, 2017, and published under
[Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/).
The upstream repository supplies no separate license file. Preserve the source
attribution and consult the publication's licensing statement when reusing the
associated data; no additional license is assigned here.

## Coverage and format

Coordinates use **GRCh37 / build 37**. The archive contains maps for autosomes
1–22 in three series:

| Archive filename | Parental transmission represented |
| --- | --- |
| `Refined_genetic_map_b37/female_chrN.txt` | Maternal meiosis |
| `Refined_genetic_map_b37/male_chrN.txt` | Paternal meiosis |
| `Refined_genetic_map_b37/sexavg_chrN.txt` | Sex-averaged map |

The relevant sex is that of the transmitting parent, not the child being tested.
The original archive also includes `female_chrX.txt`, a maternal X map. There
is no male X, sex-averaged X, Y, or mitochondrial map. X inheritance requires
separate interpretation from the full-sibling autosomal rules.

Each map is tab-separated, with a header:

| Column | Meaning | Unit |
| --- | --- | --- |
| `chr` | Chromosome, such as `chr1` | Identifier |
| `pos` | Physical coordinate | Base pairs |
| `rate` | Rate for the interval from this position to the next | cM/Mb |
| `cM` | Cumulative genetic position in this map | Centimorgans |

Maps do not cover every base or necessarily reach chromosome ends. Their cM
origin is map-specific. Use within-map differences rather than comparing
absolute cM values from different datasets. Tabulated spacing and interpolation
do not establish equivalent biological resolution.

`inventory.json` records each map's row count, first and last physical positions,
last cM value, and numerical rate-integration check. Validation checked archive
checksum, all 66 expected autosomal maps plus the female X map, chromosome labels, strictly increasing
physical positions, nondecreasing cumulative cM, finite nonnegative values, and
agreement between interval rates and cumulative cM differences.

## Reading without extracting

Python's standard library can read an individual map directly from the archive:

```python
import csv
import io
import tarfile
from pathlib import Path

archive_path = Path("minmap/bherer2017/Refined_genetic_map_b37.tar.gz")
with tarfile.open(archive_path, "r:gz") as archive:
    stream = archive.extractfile("Refined_genetic_map_b37/sexavg_chr1.txt")
    if stream is None:
        raise ValueError("Requested map is missing")
    with io.TextIOWrapper(stream, encoding="utf-8") as text:
        rows = list(csv.DictReader(text, delimiter="\t"))
```

## Current and future use

For endpoints A and B on one chromosome, interpolate cumulative cM within a
single map and calculate:

```text
genetic separation = cM(B) - cM(A)
mean local rate = genetic separation / ((B_bp - A_bp) / 1,000,000)
```

Use the maternal or paternal map when the transmission is known; otherwise,
the sex-averaged map provides a general reference. Require matching genome
builds. Treat positions outside the supplied range as unavailable rather than
silently clamping or extrapolating. Broad gaps and centromeric intervals require
caution when interpreting interpolated values.

Genetic separation can contribute to evaluating nearby candidate RPs, alongside
physical distance, informative SNPs, missing coverage, and compatible sibling
state changes. It does not by itself justify merging endpoints, establish an
exact crossover coordinate, or supply an endpoint confidence interval. No new
RP thresholds are introduced by including this dataset. See
[the implemented RP rules](../../RECOMBINATION_README.md#optional-rp-event-rules).

## Optional chromosome-wide transition scoring

The chromosome-wide inference engine can now use the female and male
series (or the sex-average control) as boundary-specific crossover costs.
The existing archive is sufficient; an optional European-only archive
or extracted directory is also supported. See
[the map-inference README](../../BHERER_INFERENCE_README.md).
