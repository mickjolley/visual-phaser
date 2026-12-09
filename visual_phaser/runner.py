"""Configuration/CLI adapter for the existing Visual Phaser entry point."""
from dataclasses import asdict
import hashlib
from itertools import combinations
import json
from pathlib import Path
from typing import Any
import shutil
import sys
import time
import os
from uuid import uuid4

import pandas as pd
import numpy as np
from openpyxl.utils import column_index_from_string, get_column_letter

from . import __version__
from .coordinates import Axis, GRCH37_LENGTHS
from .genetics import classify, genetic_position, pair_id, repair, scan, segment_candidates
from .ingestion import load_kit, merge_pair, sha256
from .project import output_transaction, read_metadata, validate_xlsx
from .render import state_intervals
from .recombination import select_recombination_points
from .workbook import initial_workbook, update_com, check_excel_backend
from .offline import update_offline
from .packed import PackedRows, write_json
from .parallel import comparison_pool, comparison_sequence

BUNDLED_MAP_HASH = "dca74d57b790302cd628e20b7c98ffecf0e6fda7a4094409e45ca600ef1d5f96"


def setting(cfg: object, key: str, default: Any = None) -> Any:
    """Read a dynamically typed setting from the user's Python configuration."""
    return getattr(cfg, key, default)


def progress(message):
    print("[VP_PROGRESS] " + message, flush=True)


def worker_count(cfg, task_count):
    requested = setting(cfg, "MAX_WORKERS", None)
    if requested is None:
        requested = max(1, (os.cpu_count() or 1)-2)
    if isinstance(requested, bool) or not isinstance(requested, int) or requested < 1:
        raise ValueError("MAX_WORKERS must be None (automatic) or a positive integer")
    if sys.platform == "win32":
        # CPython's ProcessPoolExecutor reserves two of Windows' 63 wait handles.
        requested = min(requested, 61)
    return min(requested, task_count)


def export_run(stage, name, project, run):
    rows = []
    for result in run["comparisons"]:
        for seg in result["segments"]:
            if seg["reported"]:
                rows.append({"Pair": result["label"], "Pair ID": result["pair_id"], "Type": seg["type"],
                             "Chr": result["chromosome"], "Start": seg["start"], "End": seg["end"],
                             "SNPs": seg["snps"], "cM": seg["cm"]})
    table = pd.DataFrame(rows, columns=["Pair", "Pair ID", "Type", "Chr", "Start", "End", "SNPs", "cM"])
    table = table.sort_values(["Pair ID", "Chr", "Type", "Start"])
    prefix = name + ("_run_" + run["id"] if run["mode"] == "cousins" else "")
    table.to_csv(stage / (prefix + "_segments.csv"), index=False)
    painter = table.loc[table.Type == "HIR", ["Chr", "Start", "End", "cM", "SNPs", "Pair"]].copy()
    painter.columns = ["Chr", "Start Position", "End Position", "cM", "SNPs", "Match"]
    painter.to_csv(stage / (prefix + "_dnapainter.csv"), index=False)
    payload = dict(run, project_id=project["id"], assembly="GRCh37", segment_rows=rows)
    if run["mode"] == "cousins":
        payload["comparisons"] = [{k: v for k, v in result.items() if k != "states"}
                                  for result in run["comparisons"]]
    with (stage / (prefix + "_segments.json")).open("w", encoding="utf-8") as stream:
        write_json(stream, payload)
    export_manifest(stage, name, project)


def export_manifest(stage, name, project):
    (stage / (name + "_manifest.json")).write_text(json.dumps({
        "project_id": project["id"], "schema": project["schema"], "runs": project["runs"],
        "reference_source_id": project.get("reference_source_id"),
        "kits": project["kits"], "map_sha256": project["map_sha256"],
        "layout": {c: d.get("geometry", {"verified": False}) for c, d in project["chromosomes"].items()},
    }, indent=2, allow_nan=False), encoding="utf-8")


def compare_pair(pair, chrom, dna, cfg, map_bp, map_cm, engine):
    graphics_only = bool(setting(cfg, "_GRAPHICS_ONLY", False))
    frame, status = merge_pair(dna[pair[0]], dna[pair[1]], chrom)
    result = {"pair": list(pair), "pair_id": pair_id(pair), "label": "-".join(pair),
              "chromosome": chrom, "status": status, "overlap": len(frame),
              "segments": [], "repair_log": [], "candidates": [], "states": []}
    if graphics_only:
        result["graphics_only"] = True
    if frame.empty:
        return result
    alleles = tuple(frame[k].to_numpy() for k in ("allele1_1", "allele2_1", "allele1_2", "allele2_2"))
    preset = setting(cfg, "GENETICS_PRESET", "legacy")
    if preset not in ("improved", "legacy"):
        raise ValueError("GENETICS_PRESET must be improved or legacy")
    a, b, c, d = alleles
    frame["match"] = (engine.legacy_classify if preset == "legacy" else classify)(a, b, c, d, setting(cfg, "NO_CALL", "X"))
    if not graphics_only:
        result["raw_states"] = PackedRows.markers(frame.position.to_numpy(), frame["match"].to_numpy())
    if setting(cfg, "REPAIR_FILES", True):
        if preset == "legacy":
            before = frame["match"].to_numpy(copy=True) if not graphics_only else None
            frame = engine.legacy_repair(frame, setting(cfg, "FIR_SNP_MIN", 75), setting(cfg, "MM_DIST", 1000))
            after, positions = frame["match"].to_numpy(), frame.position.to_numpy()
            if before is not None:
                result["repair_log"] = [{"bp": int(positions[i]), "before": str(before[i]),
                                         "after": str(after[i]), "rule": "legacy", "reason": "upstream compatibility"}
                                        for i in np.flatnonzero(before != after)]
        else:
            frame, result["repair_log"] = repair(frame, setting(cfg, "FIR_SNP_MIN", 75), setting(cfg, "MM_DIST", 1000), audit=not graphics_only)
    prefix = "X_" if chrom == 23 else ""
    hir_cut = setting(cfg, prefix+"HIR_CUTOFF", 15 if chrom == 23 else 7)
    fir_cut = setting(cfg, prefix+"FIR_CUTOFF", 15 if chrom == 23 else 1)
    args = (frame, chrom, hir_cut, fir_cut, setting(cfg, "HIR_SNP_MIN", 200),
            setting(cfg, "FIR_SNP_MIN", 75), setting(cfg, "MM_DIST", 1000), map_bp, map_cm)
    if preset == "legacy":
        hir, fir = engine.legacy_scan(*args)
        evidence = []
        for kind, table in (("HIR", hir), ("FIR", fir)):
            for _, s in table.iterrows():
                evidence.append({"type": kind, "chromosome": chrom, "start": int(s["Start Mb"]),
                                 "end": int(s["Finish Mb"]), "snps": int(s["No. SNPs"]),
                                 "cm": float(s["Length (cM)"]), "reported": True,
                                 "inferred_bridges": [], "provenance": "legacy scanner"})
    else:
        hir, fir, evidence = scan(*args)
        for s in evidence:
            cutoff, minimum = (hir_cut, setting(cfg, "HIR_SNP_MIN", 200)) if s["type"] == "HIR" else (fir_cut, setting(cfg, "FIR_SNP_MIN", 75))
            s["reported"] = s["cm"] is not None and s["cm"] > cutoff and s["snps"] > minimum
    observed = int((frame["match"] != "grey").sum())
    result["status"] = ("INSUFFICIENT_OVERLAP" if observed <= setting(cfg, "HIR_SNP_MIN", 200)
                        else "OK" if not hir.empty or not fir.empty else "NO_REPORTED_SEGMENT")
    result["segments"] = ([{key: segment[key] for key in
                            ("type", "chromosome", "start", "end", "snps", "cm", "reported")}
                           for segment in evidence if segment["reported"]]
                          if graphics_only else evidence)
    result["display"] = bool(setting(cfg, "SHOW_NO_MATCHES", True) or any(s["reported"] for s in evidence))
    for entry in result["repair_log"]:
        entry.update(pair_id=result["pair_id"], chromosome=chrom)
    result["states"] = PackedRows.intervals(state_intervals(frame, setting(cfg, "MAX_DISPLAY_GAP_BP", 1000000)))
    if graphics_only:
        result["states"] = result["states"].compressed()
    else:
        result["candidates"] = segment_candidates(frame, evidence, pair, chrom, map_bp, map_cm,
                                                   setting(cfg, "RP_MIN_SNPS", 75))
    result["observed_snps"] = observed
    return result


def run(cfg, engine, realign=None):
    started = time.perf_counter()
    directory = Path(cfg.WORKING_DIRECTORY).resolve()
    name = cfg.EXCEL_FILE_NAME
    if not name or Path(name).name != name or any(c in name for c in '<>:"/\\|?*'):
        raise ValueError("EXCEL_FILE_NAME must be a plain filename without extension")
    target = directory / (name + ".xlsx")
    backend = setting(cfg, "WORKBOOK_BACKEND", "offline")
    if backend not in ("offline", "com"):
        raise ValueError("WORKBOOK_BACKEND must be offline or com")
    progress("Preparing %s (%s workbook backend)" % (target.name, backend))
    if backend == "com":
        progress("Checking Microsoft Excel automation before loading DNA...")
        check_excel_backend()
    update = update_com if backend == "com" else update_offline
    if realign is not None:
        progress("Reading workbook metadata for realignment...")
        project = read_metadata(target)
        selected = list(project["chromosomes"]) if realign == "all" else [str(int(realign))]
        if any(c not in project["chromosomes"] for c in selected):
            raise ValueError("Requested chromosome absent from project")
        with output_transaction(directory) as stage:
            shutil.copy2(target, stage / target.name)
            update(stage / target.name, project, selected, realign=True)
            export_manifest(stage, name, project)
        print("Realigned " + ", ".join(selected), flush=True)
        return
    cousins = list(setting(cfg, "COUSINS", []))
    if cousins:
        progress("Reading sibling reference metadata...")
        project = read_metadata(target)
        siblings = project["siblings"]
    else:
        if target.exists():
            raise FileExistsError("Sibling output already exists. Choose a new EXCEL_FILE_NAME; use cousin append or --realign for existing projects.")
        siblings = list(setting(cfg, "SIBLINGS", []))
        project = {"schema": 1, "id": str(uuid4()), "version": __version__,
                   "upstream_sha": "9e00b0a05b3aef4c238ba7d679af901d4fb94713",
                   "siblings": siblings, "kits": {}, "chromosomes": {}, "runs": [],
                   "scale_on": bool(setting(cfg, "SCALE_ON", True)),
                   "linear_chromosome": bool(setting(cfg, "LINEAR_CHROMOSOME", True)),
                   "fir_tables": bool(setting(cfg, "FIR_TABLES", True)),
                   "auto_rp_assign": bool(setting(cfg, "AUTO_RP_ASSIGN", True)),
                   "display_resolution": float(setting(cfg, "RESOLUTION", 1)),
                   "track_width_pt": float(setting(cfg, "TRACK_WIDTH_PT", 750))*float(setting(cfg, "RESOLUTION", 1)),
                   "freeze_panes": get_column_letter(column_index_from_string(setting(cfg, "FREEZE_COLUMN", "A"))+1)+"1"}
    if len(set(siblings)) != len(siblings) or len(set(cousins)) != len(cousins):
        raise ValueError("Kit IDs must be unique within each list")
    phased, twins = list(setting(cfg, "PHASED_FILES", [])), list(setting(cfg, "EVIL_TWINS", []))
    pairs = ([(s, c) for s in siblings for c in cousins if s != c] if cousins else
             list(combinations(siblings, 2)) + list(combinations(phased, 2)) + [(s, t) for s in siblings for t in twins if s != t])
    pairs = list(dict.fromkeys(pairs))
    if not pairs:
        raise ValueError("Configure at least one comparison pair")
    ids = sorted(set(s for pair in pairs for s in pair))
    dna, kit_meta, paths = {}, {}, set()
    for index, kit in enumerate(ids, 1):
        progress("Loading DNA kit %s/%s: %s" % (index, len(ids), kit))
        load_started = time.perf_counter()
        explicit = setting(cfg, "KIT_FILES", {}).get(kit)
        from .ingestion import resolve_file
        resolved = resolve_file(kit, cfg.FILES_PATH, explicit).resolve()
        if resolved in paths:
            raise ValueError("A DNA file may belong to only one explicit kit ID")
        paths.add(resolved)
        frame, meta = load_kit(kit, cfg.FILES_PATH, setting(cfg, "NO_CALL", "X"), explicit,
                              setting(cfg, "VCF_SAMPLES", {}).get(kit), setting(cfg, "INPUT_BUILD", None),
                              setting(cfg, "BUILD_MARKERS", {}),
                              conflict_policy=setting(cfg, "DUPLICATE_POLICY", "reject"))
        if any((frame.loc[frame.chromosome == c, "position"] > GRCH37_LENGTHS[c-1]).any() for c in range(1, 24)):
            raise ValueError("Kit contains coordinates outside GRCh37 bounds")
        dna[kit], kit_meta[kit] = frame, meta
        progress("Loaded %s: %s markers (%.1f seconds)" % (kit, format(len(frame), ","), time.perf_counter()-load_started))
    del frame
    coordinate_warnings = []
    progress("Checking coordinate consistency across %s DNA kits..." % len(ids))
    problems = engine.check_coordinate_consistency(dna, min_shared=0, warnings=coordinate_warnings, progress=progress)
    if problems:
        raise ValueError("\n".join(problems))
    for warning in coordinate_warnings:
        print("[VP_WARNING] " + warning, flush=True)
    map_file = Path(cfg.MAP_PATH) / "min_map.txt"
    progress("Loading and validating genetic map...")
    map_hash = sha256(map_file)
    if map_hash != BUNDLED_MAP_HASH and setting(cfg, "MAP_BUILD", None) != "GRCh37":
        raise ValueError("Custom map requires explicitly verified MAP_BUILD='GRCh37'")
    if cousins and project["map_sha256"] != map_hash:
        raise ValueError("Cousin map hash differs from the project map")
    project["map_sha256"] = map_hash
    # Existing sibling provenance must never change under an existing manual phase.
    if cousins:
        for kit in siblings:
            if project["kits"][kit]["sha256"] != kit_meta[kit]["sha256"]:
                raise ValueError("Sibling kit changed; create a new aligned reference workbook")
    project["kits"].update(kit_meta)
    map_table = pd.read_csv(map_file, sep="\t")
    from .genetics import validate_map
    for _, group in map_table.groupby("Chromosome"):
        validate_map(group.Position.to_numpy(), group.cM.to_numpy())
    selected = [int(c) for c in setting(cfg, "CHROMOSOMES", [])] or (sorted(map(int, project["chromosomes"])) if cousins else list(range(1, 23)))
    if len(selected) != len(set(selected)) or any(not 1 <= c <= 23 for c in selected):
        raise ValueError("CHROMOSOMES must contain unique values 1–23")
    if cousins and any(str(c) not in project["chromosomes"] for c in selected):
        raise ValueError("Selected chromosome absent from sibling project")
    parameters = {key: setting(cfg, key) for key in (
        "HIR_CUTOFF", "FIR_CUTOFF", "X_HIR_CUTOFF", "X_FIR_CUTOFF", "HIR_SNP_MIN", "FIR_SNP_MIN",
        "MM_DIST", "REPAIR_FILES", "NO_CALL")}
    parameters["MAX_DISPLAY_GAP_BP"] = setting(cfg, "MAX_DISPLAY_GAP_BP", 1000000)
    parameters["SHOW_NO_MATCHES"] = setting(cfg, "SHOW_NO_MATCHES", True)
    parameters["DUPLICATE_POLICY"] = setting(cfg, "DUPLICATE_POLICY", "reject")
    parameters["RP_MIN_SNPS"] = setting(cfg, "RP_MIN_SNPS", 75)
    parameters["RP_SELECTION"] = "upstream-filtered-bars"
    for key, default in (("RESOLUTION", 1), ("ARP_TOLERANCE", 250), ("MERGE_FILES", True),
                         ("CHROM_TRUE_SIZE", False), ("LINEAR_CHROMOSOME", True)):
        parameters[key] = setting(cfg, key, default)
    linear_chromosome = bool(setting(cfg, "LINEAR_CHROMOSOME", True))
    project["linear_chromosome"] = linear_chromosome
    parameters["GENETICS_PRESET"] = setting(cfg, "GENETICS_PRESET", "legacy")
    parameters["ARP_TOLERANCE_UNITS"] = "kb"
    run = {"id": uuid4().hex[:12], "mode": "cousins" if cousins else "siblings", "parameters": parameters,
           "map_sha256": map_hash, "comparisons": [], "warnings": list(coordinate_warnings), "version": __version__}
    for kit, meta in kit_meta.items():
        if not meta["build"]["verified_markers"]:
            run["warnings"].append("%s: assembly based on metadata/explicit declaration; zero independently verified build markers" % kit)
    if phased or twins or 23 in selected:
        run["warnings"].append("Diploid IBS only; phased/evil-twin no-calls UNKNOWN in improved preset. X sex/PAR/ploidy not modeled; no parental naming.")
    workers = worker_count(cfg, len(pairs)*len(selected))
    # Preserve compare_pair's defaults when a custom config omits a setting.
    worker_parameters = {key: getattr(cfg, key) for key in parameters if hasattr(cfg, key)}
    worker_parameters["_GRAPHICS_ONLY"] = bool(cousins)
    run["worker_count"] = workers
    print("[VP_PROGRESS] Starting %s comparison worker processes" % workers, flush=True)
    with comparison_pool(dna, selected, engine, workers) as (pool, input_folder, kit_indices):
        results = comparison_sequence(pool, input_folder, kit_indices, pairs, selected,
                                      worker_parameters, map_table, workers)
        for chrom in selected:
            group = map_table[map_table.Chromosome == chrom]
            bp, cm = group.Position.to_numpy(), group.cM.to_numpy()
            if group.empty:
                run["warnings"].append("Chr%s: no map coverage; genetic lengths unknown" % chrom)
            map_bp = tuple(int(v) for v in bp)
            map_cm = tuple(float(v) for v in cm)
            transform = "linear-cm" if linear_chromosome and len(map_bp) >= 2 else "linear-bp"
            axis = Axis(chrom, GRCH37_LENGTHS[chrom-1], transform=transform,
                        map_bp=map_bp, map_cm=map_cm)
            data = project["chromosomes"].get(str(chrom))
            if data is None:
                data = {"axis": asdict(axis), "tracks": {},
                        "candidates": [], "boundaries": [], "boundary_ids": [], "layout_verified": False}
            else:
                data["axis"] = asdict(axis)
            chromosome_true = bool(setting(cfg, "CHROM_TRUE_SIZE", False))
            if chromosome_true:
                if transform == "linear-cm" and map_cm:
                    chromosome_cm = float(map_cm[-1]-map_cm[0])
                    chr1 = map_table[map_table.Chromosome == 1]
                    reference_cm = float(chr1.cM.to_numpy()[-1]-chr1.cM.to_numpy()[0]) if len(chr1) >= 2 else chromosome_cm
                    data["track_width_pt"] = project["track_width_pt"] * chromosome_cm/reference_cm
                else:
                    data["track_width_pt"] = project["track_width_pt"] * (GRCH37_LENGTHS[chrom-1]/GRCH37_LENGTHS[0])
            elif "track_width_pt" not in data:
                data["track_width_pt"] = project["track_width_pt"]
            data["manual_start"] = max([t["row"] for t in data["tracks"].values() if t.get("row") is not None] + [1]) + 3
            for _ in pairs:
                result = next(results)
                pair = tuple(result["pair"])
                key = pair_id(pair)
                fingerprint = hashlib.sha256(json.dumps([sorted((s, kit_meta[s]["sha256"]) for s in pair), parameters], sort_keys=True).encode()).hexdigest()
                old = data["tracks"].get(key)
                if old and old["fingerprint"] == fingerprint:
                    result["status"] = "ALREADY_IMPORTED"
                    run["comparisons"].append(result)
                    continue
                if old and setting(cfg, "APPEND_POLICY", "reject") != "replace":
                    raise ValueError("Changed pair already imported; set APPEND_POLICY='replace' explicitly")
                result["row"] = old["row"] if old else (None if cousins else max([t["row"] for t in data["tracks"].values()] + [1])+2)
                result["fingerprint"] = hashlib.sha256(json.dumps([sorted((s, kit_meta[s]["sha256"]) for s in pair), parameters], sort_keys=True).encode()).hexdigest()
                result["run_id"] = run["id"]
                data["tracks"][key] = result
                run["comparisons"].append(result)
                if not cousins and pair[0] in siblings and pair[1] in siblings:
                    data["candidates"].extend(result["candidates"])
                print("Chr%s %s: %s (%s overlapping markers)" % (chrom, result["label"], result["status"], result["overlap"]), flush=True)
            if not cousins:
                data["candidates"], boundaries = select_recombination_points(
                    data, siblings, bp, cm, resolution=parameters["RESOLUTION"],
                    tolerance=parameters["ARP_TOLERANCE"], merge_files=parameters["MERGE_FILES"],
                    true_size=parameters["CHROM_TRUE_SIZE"], assign=project.get("auto_rp_assign", True),
                    enabled=setting(cfg, "AUTO_REC_PNTS", True))
                data["rp_selection"] = "upstream-filtered-bars"
                data["rp_tolerance"] = parameters["ARP_TOLERANCE"]
                data["rp_tolerance_units"] = "kb"
                data["boundaries"] = boundaries
                if len(boundaries) > 16377:
                    raise ValueError("Candidate count exceeds Excel columns; review without pixel suppression")
                data["boundary_ids"] = [hashlib.sha256((str(chrom)+":"+str(b)).encode()).hexdigest()[:16] for b in boundaries]
            else:
                if not data.get("boundaries"):
                    data["boundaries"] = [0, GRCH37_LENGTHS[chrom-1]]
                    data["boundary_ids"] = [hashlib.sha256((str(chrom)+":"+str(b)).encode()).hexdigest()[:16] for b in data["boundaries"]]
            project["chromosomes"][str(chrom)] = data
    run["elapsed_seconds"] = time.perf_counter()-started
    project["runs"].append({"id": run["id"], "mode": run["mode"], "chromosomes": selected,
                            "statuses": [{"pair_id": c["pair_id"], "chromosome": c["chromosome"], "status": c["status"]} for c in run["comparisons"]]})
    print("[VP_PROGRESS] Comparisons complete; building workbook", flush=True)
    with output_transaction(directory) as stage:
        staged = stage / target.name
        if cousins:
            shutil.copy2(target, staged)
            update(staged, project, [str(c) for c in selected])
        else:
            initial_workbook(staged, project)
            if backend == "com":
                update_com(staged, project)
        print("[VP_PROGRESS] Validating workbook", flush=True)
        validate_xlsx(staged)
        if setting(cfg, "SAVE_SEG_FILES", True):
            print("[VP_PROGRESS] Exporting segment reports", flush=True)
            export_run(stage, name, project, run)
    print("Saved " + str(target), flush=True)


def main(cfg, engine):
    try:
        realign = None
        if "--realign" in sys.argv:
            index = sys.argv.index("--realign")
            realign = sys.argv[index+1] if len(sys.argv) > index+1 else "all"
        run(cfg, engine, realign)
        return 0
    except Exception as exc:
        for line in str(exc).splitlines() or [""]:
            print("[VP_ERROR] " + line, file=sys.stderr, flush=True)
        return 2
