"""Project identity, provenance and rollback of local output transactions."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from uuid import uuid4
import zipfile

METADATA_SHEET = "_VP_Metadata"
SCHEMA_VERSION = 1


def encode_metadata(project):
    text = json.dumps(project, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    chunks = [text[i:i+30000] for i in range(0, len(text), 30000)]
    if len(chunks) > 1048576:
        raise ValueError("Project metadata exceeds Excel row capacity")
    return chunks


def decode_metadata(chunks):
    project = json.loads("".join(chunks))
    if project.get("schema") != SCHEMA_VERSION:
        raise ValueError("Unsupported project metadata; migration review required")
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
