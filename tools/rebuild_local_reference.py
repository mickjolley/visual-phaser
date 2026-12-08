"""Create a NEW offline reference from stored evidence; retain the source workbook."""
import argparse
import hashlib
import json
import re
from itertools import combinations
from pathlib import Path
import sys
import shutil
import time
from uuid import uuid4

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from visual_phaser.genetics import pair_id, segment_candidates
from visual_phaser.ingestion import sha256
from visual_phaser.project import output_transaction, read_metadata
from visual_phaser.runner import export_manifest
from visual_phaser.workbook import initial_workbook
from visual_phaser.recombination import select_recombination_points


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--rp-min-snps", type=int, default=75)
    parser.add_argument("--arp-tolerance", type=float, default=250, help="Physical RP grouping distance in kb")
    parser.add_argument("--tolerance-units", choices=["kb", "bins"], default="kb")
    parser.add_argument("--resolution", type=int, default=1)
    parser.add_argument("--track-width-pt", type=float, default=750., help="Base track width at resolution 1")
    parser.add_argument("--siblings", nargs="+", help="Existing kit IDs in the desired comparison order")
    parser.add_argument("--map-file", type=Path, default=ROOT / "min_map.txt")
    args = parser.parse_args()
    start = time.perf_counter()
    target = args.output / args.source.name
    if target.resolve() == args.source.resolve() or target.exists():
        parser.error("Choose a new reference output path; source/manual work must remain intact")
    project = read_metadata(args.source)
    if args.siblings:
        if len(args.siblings) != len(project["siblings"]) or set(args.siblings) != set(project["siblings"]):
            parser.error("--siblings must name every existing sibling exactly once")
        project["siblings"] = args.siblings
    old_width = project["track_width_pt"]
    project["display_resolution"] = args.resolution
    project["track_width_pt"] = args.track_width_pt*args.resolution
    mapping = args.source.parent / "kit-file-map.json"
    if mapping.exists():
        project["kit_labels"] = {kit: re.sub(r"_raw_dna$", "", re.sub(r"^MyHeritage_", "", Path(filename).stem))
                                 for kit, filename in json.loads(mapping.read_text(encoding="utf-8")).items()}
    project["reference_source_id"] = project["id"]
    project["id"] = str(uuid4())
    project["com_initialized"] = False
    project["reference_notice"] = "New reference only. Manual annotations remain in the original workbook for reviewed transfer."
    project["render_source_sha256"] = {name: sha256(ROOT / "visual_phaser" / name)
                                        for name in ("genetics.py", "coordinates.py", "render.py", "workbook.py")}
    map_file = args.map_file
    if sha256(map_file) != project["map_sha256"]:
        raise ValueError("Reference map hash differs from stored evidence")
    maps = pd.read_csv(map_file, sep="\t")
    counts = {}
    for chrom, data in project["chromosomes"].items():
        data["track_width_pt"] = data.get("track_width_pt", old_width)/old_width*project["track_width_pt"]
        group = maps[maps.Chromosome == int(chrom)]
        bp, cm = group.Position.to_numpy(), group.cM.to_numpy()
        candidates = []
        for track in data["tracks"].values():
            frame = pd.DataFrame(track.get("raw_states", []), columns=["position", "match"])
            if frame.empty:
                track["candidates"] = []
                continue
            # Repairs never change UNKNOWN in improved mode, so original
            # informative positions plus stored repaired segments suffice.
            track["candidates"] = segment_candidates(frame, track["segments"], tuple(track["pair"]),
                                                        int(chrom), bp, cm, args.rp_min_snps)
            if all(kit in project["siblings"] for kit in track["pair"]):
                candidates.extend(track["candidates"])
        data["candidates"], data["boundaries"] = select_recombination_points(
            data, project["siblings"], bp, cm, resolution=args.resolution,
            tolerance=args.arp_tolerance, assign=project.get("auto_rp_assign", True),
            tolerance_units=args.tolerance_units)
        data["rp_tolerance"] = args.arp_tolerance
        data["rp_tolerance_units"] = args.tolerance_units
        for obsolete in ("rp_bin_count", "rp_max_group_bp", "rp_group_min_snps"):
            data.pop(obsolete, None)
        data["rp_selection"] = "upstream-filtered-bars"
        if args.siblings:
            # Change presentation after RP selection so tied kit assignments
            # retain the source traversal order rather than changing silently.
            desired = list(combinations(project["siblings"], 2))
            keys = [pair_id(pair) for pair in desired if pair_id(pair) in data["tracks"]]
            keys += [key for key in data["tracks"] if key not in keys]
            rows = sorted(track["row"] for track in data["tracks"].values())
            data["tracks"] = {key: data["tracks"][key] for key in keys}
            orientation = {pair_id(pair): list(pair) for pair in desired}
            for row, (key, track) in zip(rows, data["tracks"].items()):
                track["row"] = row
                track["pair"] = orientation.get(key, track["pair"])
                track["label"] = "-".join(track["pair"])
        data["boundary_ids"] = [hashlib.sha256((chrom+":"+str(b)).encode()).hexdigest()[:16] for b in data["boundaries"]]
        data["layout_verified"] = False
        data.pop("geometry", None)
        data.pop("boundary_history", None)  # This is a new reference, not a manual migration.
        counts[chrom] = {"candidates": len(data["candidates"]), "rp_columns": len(data["boundaries"])-1}
    with output_transaction(args.output) as stage:
        initial_workbook(stage / target.name, project)
        export_manifest(stage, target.stem, project)
        mapping = args.source.parent / "kit-file-map.json"
        if mapping.exists():
            shutil.copy2(mapping, stage / mapping.name)
        (stage / "reference-validation.json").write_text(json.dumps({
            "source_project": project["reference_source_id"], "reference_project": project["id"],
            "elapsed_seconds": time.perf_counter()-start, "rp_min_snps": args.rp_min_snps,
            "rp_selection": "upstream-filtered-bars", "arp_tolerance": args.arp_tolerance,
            "arp_tolerance_units": args.tolerance_units,
            "resolution": args.resolution,
            "chromosomes": counts, "layout_verified": False,
            "note": project["reference_notice"]}, indent=2), encoding="utf-8")
    print("Saved new unverified reference: " + str(target), flush=True)
    print(json.dumps({"seconds": time.perf_counter()-start, "chromosomes": len(counts),
                      "total_rp_columns": sum(c["rp_columns"] for c in counts.values())}), flush=True)


if __name__ == "__main__":
    main()
