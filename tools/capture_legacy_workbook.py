"""Reproduce a synthetic workbook snapshot from the pinned upstream Git object."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from synthetic import make_project
from visual_phaser.workbook import snapshot_workbook

UPSTREAM = "9e00b0a05b3aef4c238ba7d679af901d4fb94713"


def main():
    source = subprocess.check_output(["git", "show", UPSTREAM+":Visual_Phaser.V1.3.2.py"], cwd=ROOT)
    with tempfile.TemporaryDirectory(prefix="vp-upstream-baseline-") as folder:
        folder = Path(folder)
        engine = folder / "upstream_engine.py"
        engine.write_bytes(source)
        cfg = make_project(folder)
        # Upstream cannot parse hyphens in display names. Keep that regression
        # in the fork tests and use simple synthetic labels for this snapshot.
        import shutil
        labels = ["Alice", "Bob", "Carol"]
        for old, new in zip(cfg.SIBLINGS, labels):
            shutil.copy2(Path(cfg.FILES_PATH) / (old+"_raw_dna.txt"), Path(cfg.FILES_PATH) / (new+"_raw_dna.txt"))
        cfg.SIBLINGS = labels
        config = folder / "baseline_config.py"
        config.write_text("from VP_configV1 import *\n" + "\n".join("%s = %r" % item for item in vars(cfg).items()), encoding="utf-8")
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
        completed = subprocess.run([sys.executable, str(engine), str(config)], cwd=ROOT,
                                   env=env, capture_output=True, text=True, timeout=120)
        if completed.returncode:
            raise RuntimeError(completed.stdout+completed.stderr)
        snapshot = snapshot_workbook(Path(cfg.WORKING_DIRECTORY) / "synthetic.xlsx")
    artifact = ROOT / "tests" / "fixtures" / "legacy_workbook_structure.json"
    artifact.write_bytes((json.dumps({"source_sha": UPSTREAM, "synthetic": True, "snapshot": snapshot}, indent=2)+"\n").encode())
    print("Captured " + str(artifact))


if __name__ == "__main__":
    main()
