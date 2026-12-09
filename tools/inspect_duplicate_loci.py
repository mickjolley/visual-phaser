"""Report aggregate duplicate-locus categories without printing private calls."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from visual_phaser.ingestion import read_table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    for i, path in enumerate(sorted(args.folder.glob("*_raw_dna*.txt")), 1):
        data, _ = read_table(path)
        data["chromosome"] = pd.to_numeric(data.chromosome.str.upper().str.replace("CHR", "", regex=False).replace({"X": "23", "XY": "23"}), errors="coerce")
        data["position"] = pd.to_numeric(data.position, errors="coerce")
        data = data.loc[data.chromosome.between(1, 23) & (data.position > 0)]
        keys = ["chromosome", "position"]
        dup = data.loc[data.duplicated(subset=keys, keep=False)].copy()
        for column in ("allele1", "allele2"):
            dup[column] = dup[column].fillna("").str.strip().str.upper()
            dup.loc[~dup[column].isin(list("ACGT")), column] = "X"
        alleles = np.sort(dup.loc[:, ["allele1", "allele2"]].to_numpy(), axis=1)
        dup["call"] = pd.Series(alleles[:, 0], index=dup.index) + pd.Series(alleles[:, 1], index=dup.index)
        groups = dup.groupby(keys)
        conflicting = groups.call.nunique().gt(1)
        complete = dup.loc[(dup.allele1 != "X") & (dup.allele2 != "X")]
        observed_conflicts = complete.groupby(keys).call.nunique().gt(1)
        print(json.dumps({"kit": i, "duplicate_position_groups": len(groups),
                          "different_normalized_call_groups": int(conflicting.sum()),
                          "disagreeing_fully_called_groups": int(observed_conflicts.sum()),
                          "duplicate_rows_with_missing_or_unsupported_alleles": int((dup.call.str.contains("X")).sum()),
                          "all_duplicate_groups_have_distinct_ids": bool(groups.rsid.nunique().gt(1).all())}), flush=True)


if __name__ == "__main__":
    main()
