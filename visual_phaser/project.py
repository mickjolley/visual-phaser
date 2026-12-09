"""Project identity, provenance and rollback of local output transactions."""
from contextlib import contextmanager
from collections.abc import MutableMapping
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from uuid import uuid4
import zipfile
from .packed import PackedRows, CompressedRows, metadata_default, metadata_hook

METADATA_SHEET = "_VP_Metadata"
SCHEMA_VERSION = 1


class WorkbookParts(MutableMapping):
    """Read original ZIP members on demand; retain only changed members."""
    def __init__(self, path):
        self.path = path
        with zipfile.ZipFile(path) as archive:
            self.names = dict.fromkeys(archive.namelist())
        self.changed = {}

    def __getitem__(self, name):
        if name in self.changed:
            return self.changed[name]
        if name not in self.names:
            raise KeyError(name)
        with zipfile.ZipFile(self.path) as archive:
            return archive.read(name)

    def __setitem__(self, name, value):
        self.names[name] = None
        self.changed[name] = value

    def __delitem__(self, name):
        del self.names[name]
        self.changed.pop(name, None)

    def __iter__(self):
        return iter(self.names)

    def __len__(self):
        return len(self.names)

    def __contains__(self, name):
        return name in self.names

    def write(self, destination):
        with zipfile.ZipFile(self.path) as source:
            originals = {entry.filename: entry for entry in source.infolist()}
            for name in self:
                if name in self.changed:
                    destination.writestr(name, self.changed[name])
                else:
                    entry = originals[name]
                    with source.open(entry) as src, destination.open(entry, "w") as dst:
                        shutil.copyfileobj(src, dst, length=1024*1024)


def encode_metadata(project):
    buffer = ""
    count = 0
    encoder = json.JSONEncoder(ensure_ascii=True, allow_nan=False, separators=(",", ":"),
                               default=metadata_default)
    for piece in encoder.iterencode(project):
        offset = 0
        while offset < len(piece):
            take = min(30000-len(buffer), len(piece)-offset)
            buffer += piece[offset:offset+take]
            offset += take
            if len(buffer) == 30000:
                count += 1
                if count > 1048576:
                    raise ValueError("Project metadata exceeds Excel row capacity")
                yield buffer
                buffer = ""
    if buffer:
        if count >= 1048576:
            raise ValueError("Project metadata exceeds Excel row capacity")
        yield buffer


def decode_metadata(chunks):
    project = json.loads("".join(chunks), object_hook=metadata_hook)
    if project.get("schema") != SCHEMA_VERSION:
        raise ValueError("Unsupported project metadata; migration review required")
    # Older schema-1 files used millions of nested marker/interval lists.
    # Accept them and compact immediately, without altering genomic values.
    cousin_runs = {run["id"] for run in project.get("runs", []) if run.get("mode") == "cousins"}
    for data in project.get("chromosomes", {}).values():
        for track in data.get("tracks", {}).values():
            if track.get("graphics_only") or track.get("run_id") in cousin_runs:
                track["graphics_only"] = True
                track.pop("raw_states", None)
                track["candidates"], track["repair_log"] = [], []
            raw = track.get("raw_states")
            if raw and not isinstance(raw, PackedRows):
                track["raw_states"] = PackedRows.markers(
                    [row[0] for row in raw], [row[1] for row in raw])
            states = track.get("states")
            if states and not isinstance(states, CompressedRows):
                packed = states if isinstance(states, PackedRows) else PackedRows.intervals(states)
                track["states"] = packed.compressed()
    return project


def read_metadata(path):
    # Inspection only: never save an existing workbook through openpyxl.
    from openpyxl import load_workbook
    wb = load_workbook(path, read_only=True, data_only=False)
    try:
        if METADATA_SHEET not in wb.sheetnames:
            raise ValueError("Legacy workbook has no reliable axis. Create a new aligned reference and transfer manual work; original retained.")
        return decode_metadata([str(row[0]) for row in wb[METADATA_SHEET].iter_rows(values_only=True) if row[0] is not None])
    finally:
        wb.close()


def validate_xlsx(path):
    with zipfile.ZipFile(path) as archive:
        bad = archive.testzip()
        if bad or "xl/workbook.xml" not in archive.namelist():
            raise ValueError("Invalid staged XLSX: " + str(bad))


@contextmanager
def output_transaction(destination):
    """Stage on the destination volume. Back up all replaced files, rollback on failure.

    The yielded directory must contain only the completed outputs to publish.
    This is exception-atomic, not a multi-file filesystem crash transaction.
    """
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".vp-", dir=destination) as temp:
        stage = Path(temp)
        if os.name == "nt":
            # Python's private Windows temp-directory ACL otherwise travels with
            # published files and can exclude the interactive user's account.
            # Use the permissions the user chose for the output directory.
            subprocess.run(["icacls", str(stage), "/reset"], check=True,
                           capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        yield stage
        outputs = sorted(p for p in stage.iterdir() if p.is_file())
        backup_dir = stage / "rollback"
        backup_dir.mkdir()
        originals, replaced = {}, []
        # Complete backups before replacing any file.
        token = uuid4().hex[:12]
        for source in outputs:
            target = destination / source.name
            if target.exists():
                backup = backup_dir / source.name
                shutil.copy2(target, backup)
                originals[target] = backup
                if target.suffix.lower() == ".xlsx":
                    shutil.copy2(target, target.with_name(target.name + "." + token + ".bak"))
        try:
            for source in outputs:
                target = destination / source.name
                os.replace(source, target)
                replaced.append(target)
        except BaseException:
            for target in reversed(replaced):
                if target in originals:
                    os.replace(originals[target], target)
                else:
                    target.unlink()
            raise
