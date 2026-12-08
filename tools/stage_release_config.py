"""Generate editable release defaults from the authoritative repository config."""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADER = (
    b"# Generated release default from repository-root VP_configV1.py.\n"
    b"# Developers: edit the root config; packaging replaces this copy.\n"
    b"# Installed users: edit this local copy for your own project.\n"
)


def stage_config(output_dirs, source=ROOT / "VP_configV1.py"):
    source = Path(source).resolve()
    payload = HEADER + source.read_bytes()
    targets = [Path(folder).resolve() / source.name for folder in output_dirs]
    if any(target.resolve() == source for target in targets):
        raise ValueError("Release staging cannot overwrite the authoritative source config")
    for target in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() or target.read_bytes() != payload:
            target.write_bytes(payload)
    return targets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, action="append",
                        help="Release directory; repeat for multiple outputs")
    args = parser.parse_args()
    folders = args.output_dir or [ROOT / "executable_py2exe", ROOT / "executable_py2exe/VP_Config_GUI"]
    for target in stage_config(folders):
        print("Generated " + str(target))


if __name__ == "__main__":
    main()
