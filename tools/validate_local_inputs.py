"""Validate private files locally; print aggregate diagnostics, never genotypes."""
import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from visual_phaser.ingestion import BUILD37_MARKERS, load_kit, validate_build


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--build", choices=["GRCh37", "GRCh38"])
    parser.add_argument("--output", type=Path)
    parser.add_argument("--duplicate-policy", choices=["reject", "unknown"], default="reject")
    args = parser.parse_args()
    results = []
    for index, path in enumerate(sorted(args.folder.glob("*_raw_dna*.txt")), 1):
        start = time.perf_counter()
        kit = "local-kit-%s" % index
        try:
            frame, meta = load_kit(kit, args.folder, explicit=path.name, require_build=False,
                                  conflict_policy=args.duplicate_policy)
            # Inspect only metadata comments here; do not materialize the raw
            # table a second time for a whole-genome input.
            comments = []
            with path.open(encoding="utf-8-sig") as stream:
                for line in stream:
                    if line.startswith("#"):
                        comments.append(line.strip())
                    elif line.strip():
                        break
            anchors = {}
            for marker, (chrom, bp) in BUILD37_MARKERS.items():
                subset = frame[frame.rsid == marker]
                anchors[marker] = "absent" if subset.empty else "matches GRCh37" if ((subset.chromosome == chrom) & (subset.position == bp)).all() else "MISMATCH"
            try:
                build = validate_build(comments, frame, args.build)
            except ValueError as exc:
                build = {"status": "unverified", "reason": str(exc)}
            result = {"kit": kit, "markers": len(frame), "sha256": meta["sha256"],
                      "alias_rows_collapsed": meta["alias_rows_collapsed"],
                      "conflicted_loci_rejected": len(meta["duplicate_conflicts"]),
                      "chromosome_counts": {str(c): int(n) for c, n in frame.groupby("chromosome").size().items()},
                      "unknown_calls": int((~frame.allele1.isin(list("ACGT")) | ~frame.allele2.isin(list("ACGT"))).sum()),
                      "build": build, "reference_anchors": anchors,
                      "seconds": time.perf_counter()-start}
            del frame
        except Exception as exc:
            result = {"kit": kit, "error": str(exc), "seconds": time.perf_counter()-start}
        results.append(result)
        print(json.dumps(result), flush=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return 1 if any("error" in r for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
