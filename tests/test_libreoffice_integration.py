"""Real Calc round trip of a synthetic workbook; never opens private DNA."""
import os
from pathlib import Path
import subprocess

import pytest
from openpyxl import load_workbook

from test_offline_updates import edited_project
from visual_phaser.project import read_metadata
from visual_phaser.runner import run


@pytest.mark.libreoffice
@pytest.mark.skipif(os.environ.get("VP_TEST_LIBREOFFICE") != "1", reason="Set VP_TEST_LIBREOFFICE=1 for actual Calc")
def test_calc_round_trip_then_offline_append_and_realign(tmp_path, vp):
    executable = Path(os.environ.get("VP_LIBREOFFICE", r"C:\Program Files\LibreOffice\program\soffice.com"))
    assert executable.exists(), "Set VP_LIBREOFFICE to the LibreOffice executable"
    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    version = subprocess.run([str(executable), "--version"], capture_output=True, text=True, check=True, creationflags=creationflags)
    print("Actual office: "+version.stdout.strip())
    cfg, source = edited_project(tmp_path, vp)
    target = tmp_path/"calc-saved"; target.mkdir()
    profile = (tmp_path/"isolated-calc-profile").resolve().as_uri()
    result = subprocess.run([str(executable), "-env:UserInstallation="+profile,
                             "--headless", "--convert-to", "xlsx", "--outdir", str(target), str(source)],
                            capture_output=True, text=True, timeout=60, creationflags=creationflags)
    assert result.returncode == 0, result.stdout+result.stderr
    path = target/source.name
    assert path.exists(), result.stdout+result.stderr
    # The saved Calc file must retain the fork metadata and editable cells.
    assert read_metadata(path)["schema"] == 1
    cfg.WORKING_DIRECTORY = str(target)
    cfg.COUSINS, cfg.CHROMOSOMES = ["cousin-X"], [1]
    run(cfg, vp)
    run(cfg, vp, realign="1")
    reopened = tmp_path/"calc-reopened"; reopened.mkdir()
    result = subprocess.run([str(executable), "-env:UserInstallation="+profile,
                             "--headless", "--convert-to", "xlsx", "--outdir", str(reopened), str(path)],
                            capture_output=True, text=True, timeout=60, creationflags=creationflags)
    assert result.returncode == 0 and (reopened/path.name).exists(), result.stdout+result.stderr
    wb = load_workbook(reopened/path.name)
    try:
        ws = wb["Chr1"]
        assert ws["H60"].value == "=SUM(1,2)"
        assert ws["H60"].comment is not None
        assert ws["H60"].comment.text == "manual comment"
        assert ws["H60"].fill.fgColor.rgb[-6:] == "ABCDEF"
        assert "J61:K61" in ws.merged_cells
        assert len(getattr(ws, "_images")) == 8  # 6 pair images, scale, manual image
    finally: wb.close()
    assert len(read_metadata(path)["chromosomes"]["1"]["tracks"]) == 6
