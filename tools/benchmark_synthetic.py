"""Local synthetic performance check; no private kits or network access."""
import importlib.util
from importlib.abc import InspectLoader
import json
from pathlib import Path
import sys
import tempfile
import time
import tracemalloc

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from synthetic import make_project
from visual_phaser.runner import run


def main():
    spec = importlib.util.spec_from_file_location("vp_benchmark", ROOT / "Visual_Phaser.V1.3.2.py")
    if spec is None or not isinstance(spec.loader, InspectLoader):
        raise RuntimeError("Could not load the Visual Phaser engine")
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    with tempfile.TemporaryDirectory(prefix="vp-benchmark-") as folder:
        cfg = make_project(folder, chromosomes=range(1, 23))
        tracemalloc.start()
        started = time.perf_counter()
        run(cfg, engine)
        seconds = time.perf_counter()-started
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
    print(json.dumps({"seconds": seconds, "peak_parent_python_allocated_bytes": peak,
                      "fixture": "22 autosomes, 360 markers per kit/chromosome, three sibling pairs",
                      "scope": "synthetic only; parent Python allocations exclude worker processes and native allocations; not whole-genome capacity certification"}, indent=2))


if __name__ == "__main__":
    main()
