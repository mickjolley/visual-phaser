"""Run consented local sibling inputs without modifying or uploading source DNA."""
import argparse
import importlib.util
from importlib.abc import InspectLoader
import json
import re
from pathlib import Path
import sys
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from visual_phaser.runner import run
import VP_configV1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--build", choices=["GRCh37"], required=True)
    parser.add_argument("--chromosomes", nargs="+", type=int, default=list(range(1, 23)))
    parser.add_argument("--backend", choices=["com", "offline"], default="offline")
    parser.add_argument("--genetics-preset", choices=["legacy", "improved"], default="legacy")
    parser.add_argument("--siblings", nargs="+", help="Kit names in the desired comparison order")
    args = parser.parse_args()
    files = sorted(args.folder.glob("*_raw_dna*.txt"))
    if len(files) < 2:
        parser.error("At least two sibling files required")
    cfg = SimpleNamespace(**{k: v for k, v in vars(VP_configV1).items() if k.isupper()})
    cfg.FILES_PATH = str(args.folder.resolve())
    cfg.WORKING_DIRECTORY = str(args.output.resolve())
    cfg.MAP_PATH = str(ROOT)
    cfg.EXCEL_FILE_NAME = "local_siblings_reference"
    labels = [re.sub(r"_raw_dna.*$", "", re.sub(r"^MyHeritage_", "", p.stem)) for p in files]
    if len(set(labels)) != len(labels):
        parser.error("File-derived kit names are ambiguous")
    cfg.KIT_FILES = {label: str(p.resolve()) for label, p in zip(labels, files)}
    order = args.siblings or (cfg.SIBLINGS if set(cfg.SIBLINGS) == set(labels) else labels)
    if len(order) != len(labels) or set(order) != set(labels):
        parser.error("--siblings must name every discovered kit exactly once")
    cfg.SIBLINGS = list(order)
    cfg.COUSINS, cfg.PHASED_FILES, cfg.EVIL_TWINS = [], [], []
    cfg.CHROMOSOMES = args.chromosomes
    cfg.INPUT_BUILD, cfg.WORKBOOK_BACKEND = args.build, args.backend
    cfg.GENETICS_PRESET = args.genetics_preset
    spec = importlib.util.spec_from_file_location("vp_local_validation", ROOT / "Visual_Phaser.V1.3.2.py")
    if spec is None or not isinstance(spec.loader, InspectLoader):
        raise RuntimeError("Could not load the Visual Phaser engine")
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    start = time.perf_counter()
    run(cfg, engine)
    (args.output / "kit-file-map.json").write_text(json.dumps({kit: Path(path).name for kit, path in cfg.KIT_FILES.items()}, indent=2), encoding="utf-8")
    record = {"elapsed_seconds": time.perf_counter()-start, "chromosomes": args.chromosomes,
              "backend": args.backend, "genetics_preset": args.genetics_preset,
              "dna_uploaded": False, "source_files_modified": False,
              "scientific_truth_certification": False, "excel_layout_certification": False}
    (args.output / "validation-run.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()
