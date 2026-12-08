"""Default configuration locations, independent of the working directory."""
from pathlib import Path
import sys


def default_config_path(source_file):
    base = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(source_file).resolve().parent
    return base / "VP_configV1.py"
