"""Deterministic diploid inheritance fixtures, with no real-person data."""
from pathlib import Path
from types import SimpleNamespace

import pandas as pd


def make_project(folder, chromosomes=(1,), count=360):
    folder = Path(folder)
    inputs, outputs, maps = (folder / name for name in ("inputs", "output", "map"))
    for path in (inputs, outputs, maps):
        path.mkdir(parents=True, exist_ok=True)
    for kit in ("sib-A", "sib-B", "sib-C", "cousin-X"):
        with (inputs / (kit + "_raw_dna.txt")).open("w", encoding="utf-8") as handle:
            handle.write("# genome build 37\nrsid\tchromosome\tposition\tallele1\tallele2\n")
            for chrom in chromosomes:
                for i in range(count):
                    # Two homozygous parental haplotypes; B changes one inherited
                    # haplotype, then both; C provides a third pair with ties.
                    geno = "AG"
                    if kit == "sib-B":
                        geno = "AG" if i < 120 else "AC" if i < 240 else "CT"
                    elif kit == "sib-C":
                        geno = "AC"
                    elif kit == "cousin-X":
                        if i % 2:
                            continue  # Different chip density.
                        geno = "AG" if i < 240 else "TT"
                    handle.write("rs%s_%s\t%s\t%s\t%s\t%s\n" % (chrom, i, chrom, 1000000+i*10000, *geno))
    pd.DataFrame([[c, p, cm] for c in chromosomes for p, cm in ((1, 0.), (10000000, 30.))],
                 columns=["Chromosome", "Position", "cM"]).to_csv(maps / "min_map.txt", sep="\t", index=False)
    return SimpleNamespace(
        FILES_PATH=str(inputs), WORKING_DIRECTORY=str(outputs), MAP_PATH=str(maps),
        EXCEL_FILE_NAME="synthetic", SIBLINGS=["sib-A", "sib-B", "sib-C"],
        PHASED_FILES=[], EVIL_TWINS=[], COUSINS=[], CHROMOSOMES=list(chromosomes),
        HIR_CUTOFF=1., FIR_CUTOFF=1., X_HIR_CUTOFF=15., X_FIR_CUTOFF=15.,
        HIR_SNP_MIN=10, FIR_SNP_MIN=10, MM_DIST=1000, NO_CALL="X", REPAIR_FILES=False,
        AUTO_REC_PNTS=True, SAVE_SEG_FILES=True, WORKBOOK_BACKEND="offline", MAP_BUILD="GRCh37",
        TRACK_WIDTH_PT=750., FREEZE_COLUMN="G", GENETICS_PRESET="improved")
