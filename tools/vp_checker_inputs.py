"""Adapter to the existing Visual Phaser engine; no independent IBD caller.

Import lazily so workbook-only checks still need no NumPy/pandas/VP engine.
The configured generator's normalized raw files and MATCH/FIR scanner are
reused. Cousin scans never join the cousin onto the sibling marker axis.
"""
import importlib.util
import os
from pathlib import Path
import re
import sys


def load_engine(config_path=None):
    root = Path(__file__).resolve().parents[1]
    candidates = list(root.glob("Visual_Phaser.V*.py"))
    if not candidates:
        raise ValueError("No Visual Phaser engine found in {}".format(root))
    path = max(candidates, key=lambda p: tuple(map(int, re.findall(r"\d+", p.stem))))
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    old_argv = sys.argv
    old_config = os.environ.get("VP_CONFIG_PATH")
    try:
        # The engine treats argv[1] ending in .py as a configuration path.
        sys.argv = [str(path)]
        if config_path is not None:
            if not Path(config_path).is_file():
                raise ValueError("Visual Phaser configuration not found: {}".format(config_path))
            os.environ["VP_CONFIG_PATH"] = str(Path(config_path).resolve())
        spec = importlib.util.spec_from_file_location("vp_checker_engine", path)
        if spec is None or spec.loader is None:
            raise ValueError("Cannot load Visual Phaser engine: {}".format(path))
        engine = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(engine)
        return engine
    finally:
        sys.argv = old_argv
        if old_config is None:
            os.environ.pop("VP_CONFIG_PATH", None)
        else:
            os.environ["VP_CONFIG_PATH"] = old_config


def load_genotypes(engine, directory, siblings, cousins):
    """Use the VP loader with original <name>_raw_dna files, not XLSX exports."""
    directory = Path(directory)
    if not directory.is_dir():
        raise ValueError("Original DNA directory not found: {}".format(directory))
    records = {}
    missing = []
    files = [p for p in directory.iterdir() if p.is_file()]
    for name in list(siblings) + list(cousins):
        candidates = [p for p in files if "{}_raw_dna".format(name) in p.name]
        # The original loader picks the first matching filename. Do not
        # silently select between several exports or another person's name.
        if len(candidates) > 1:
            raise ValueError("Multiple raw DNA files for {!r}; retain one in the input directory".format(name))
        if not candidates:
            if name in siblings:
                raise ValueError("No original raw DNA file for sibling {!r}".format(name))
            missing.append(name)
            continue
        _, frame, error = engine.agnostic_load_individual_dna(
            name, str(directory), engine.NO_CALL, True)
        if frame is None or frame.empty:
            raise ValueError("Cannot load raw DNA for {!r}: {}".format(name, error))
        records[name] = frame
    problems = engine.check_coordinate_consistency({n: records[n] for n in siblings})
    if problems:
        raise ValueError("Sibling DNA coordinate check failed: " + "; ".join(problems))
    return records, missing


class CousinScanner:
    """Run the original VP matcher only for pairs with no saved comparison.

    Only normalized, called diploid SNPs are used for new cousin scans;
    missing/invalid/duplicate-conflicting loci must not create IBD evidence.
    """
    def __init__(self, engine, raw_genotypes, minimum_cm, minimum_snps, map_path=None):
        import pandas as pd
        self.engine = engine
        self.raw = {}
        for name, records in raw_genotypes.items():
            if hasattr(records, "columns"):
                frame = records[["rsid", "chromosome", "position", "allele1", "allele2"]]
            else:
                frame = pd.DataFrame(records, columns=["rsid", "chromosome", "position", "call"])
                frame["allele1"] = frame["call"].astype(str).str[0]
                frame["allele2"] = frame["call"].astype(str).str[1]
                frame = frame.drop(columns=["call"])
            # Four-tuple API records and normalized VP DataFrames share
            # the same build-37 coordinates. Keep the caller's frames intact.
            frame = frame.copy()
            frame["chromosome"] = pd.to_numeric(frame["chromosome"], errors="coerce")
            frame["position"] = pd.to_numeric(frame["position"], errors="coerce")
            frame = frame.dropna(subset=["chromosome", "position"])
            frame["allele1"] = frame["allele1"].astype(str).str.strip().str.upper()
            frame["allele2"] = frame["allele2"].astype(str).str.strip().str.upper()
            self.raw[" ".join(str(name).split()).casefold()] = frame
        # Default to VP's configured map; the repository ships Build 37.
        if map_path is None:
            configured = Path(engine.MAP_PATH) / "min_map.txt"
            map_path = configured if configured.is_file() else (
                Path(engine.__file__).resolve().parent / "min_map.txt")
        genetic_map = pd.read_csv(map_path, sep="\t")
        self.maps = {}
        for chrom, frame in genetic_map.groupby("Chromosome"):
            ordered = frame.sort_values("Position")
            self.maps[int(str(chrom))] = (ordered.Position.to_numpy(), ordered.cM.to_numpy())
        self.min_cm = max(float(engine.HIR_CUTOFF), minimum_cm)
        self.min_snps = max(int(engine.HIR_SNP_MIN), minimum_snps)
        self.validated = {}
        self.cleaned = {}
        self.map_path = str(map_path)

    def compare(self, sibling, cousin, chromosome):
        import pandas as pd
        engine = self.engine
        names = (sibling, cousin)
        keys = tuple(" ".join(n.split()).casefold() for n in names)
        if any(k not in self.raw for k in keys):
            return None, "original raw genotypes not available for both people"
        if keys not in self.validated:
            self.validated[keys] = engine.check_coordinate_consistency(
                dict(zip(names, (self.raw[k] for k in keys))))
        if self.validated[keys]:
            return None, "; ".join(self.validated[keys])
        if chromosome not in self.maps:
            return None, "genetic map has no chromosome coverage"

        frames = []
        for key in keys:
            cache_key = (key, chromosome)
            if cache_key not in self.cleaned:
                raw = self.raw[key]
                rows = raw.loc[raw.chromosome == chromosome].drop_duplicates()
                rows = rows.drop_duplicates(subset=["rsid", "chromosome", "position"], keep=False)
                rows = rows.loc[rows[["allele1", "allele2"]].isin(["A","C","G","T"]).all(axis=1)]
                self.cleaned[cache_key] = rows
            frames.append(self.cleaned[cache_key])
        dm = pd.merge(*frames, on=("rsid", "chromosome", "position"),
                      suffixes=("_1", "_2")).sort_values("position").reset_index(drop=True)
        if len(dm) <= self.min_snps:
            return None, "insufficient common called SNPs for the configured cousin cutoff"
        # Exactly the generator's matching, optional repair and segment scan.
        # Use observed-only no-call handling for newly computed cousin evidence.
        dm["match"] = engine.apply_conditions_vectorized(
            dm.allele1_1.to_numpy(), dm.allele2_1.to_numpy(),
            dm.allele1_2.to_numpy(), dm.allele2_2.to_numpy(),
            engine.NO_CALL, "improved")
        if engine.REPAIR_FILES:
            dm = engine.repair_files_optimized(dm, engine.FIR_SNP_MIN, engine.MM_DIST, "improved")
        bp, cm = self.maps[chromosome]
        dx, ds = engine.scan_genomes_optimized(
            dm, chromosome, self.min_cm, engine.FIR_CUTOFF, self.min_snps,
            engine.FIR_SNP_MIN, engine.MM_DIST, bp, cm, "improved")
        return (dx, ds), None
