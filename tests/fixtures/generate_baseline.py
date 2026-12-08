"""Deterministic upstream snapshot. Run before changing legacy functions."""
import hashlib
import importlib.util
from importlib.abc import InspectLoader
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def fixtures():
    return {
        "fir": (["limegreen"] * 301, np.arange(301) * 10000 + 1000000),
        "hir": (["yellow"] * 301, np.arange(301) * 10000 + 1000000),
        "empty": ([], []),
        "mixed_density": (["yellow"] * 100 + ["crimson"] * 2 + ["limegreen"] * 100,
                          list(range(1000000, 2000000, 10000)) + [2100000, 2200000]
                          + list(range(3000000, 23000000, 200000))),
    }


def snapshot(engine):
    result = {}
    scanner = getattr(engine, "legacy_scan", engine.scan_genomes_optimized)
    for name, (states, positions) in fixtures().items():
        dm = pd.DataFrame({"match": states, "position": positions})
        hir, fir = scanner(
            dm, 1, 1, 1, 10, 10, 1000, np.array([0, 25000000]), np.array([0., 25.]))
        result[name] = {"HIR": hir.to_dict("records"), "FIR": fir.to_dict("records")}
    return result


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("baseline", ROOT / "Visual_Phaser.V1.3.2.py")
    if spec is None or not isinstance(spec.loader, InspectLoader):
        raise RuntimeError("Could not load the Visual Phaser engine")
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    data = snapshot(engine)
    text = json.dumps(data, indent=2) + "\n"
    Path(__file__).with_name("legacy_golden.json").write_bytes(text.encode("utf-8"))
    print(hashlib.sha256(text.encode()).hexdigest())
