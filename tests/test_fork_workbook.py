import json
import os
from pathlib import Path
import zipfile

import pytest
from openpyxl import load_workbook

from visual_phaser.coordinates import Axis, GRCH37_LENGTHS, piecewise_x, solve_columns
from visual_phaser.project import output_transaction, read_metadata
from visual_phaser.runner import run
from visual_phaser.workbook import snapshot_workbook
from synthetic import make_project


def test_workbook_has_no_per_run_tabs(tmp_path, vp):
    cfg = make_project(tmp_path)
    run(cfg, vp)
    path = Path(cfg.WORKING_DIRECTORY) / "synthetic.xlsx"
    wb = load_workbook(path)
    try:
        assert not any(name.startswith("VP Run ") for name in wb.sheetnames)
    finally:
        wb.close()


def test_original_table_widths_alignment_and_outlines(tmp_path, vp):
    from openpyxl import Workbook
    cfg = make_project(tmp_path)
    run(cfg, vp)
    expected = Workbook().active
    assert expected is not None
    vp.format_sheet(expected)
    wb = load_workbook(Path(cfg.WORKING_DIRECTORY)/"synthetic.xlsx")
    try:
        ws = wb["Chr1"]
        assert [ws.column_dimensions[c].width for c in "BCDEFG"] == [expected.column_dimensions[c].width for c in "BCDEFG"]
        checked = 0
        for row in ws.iter_rows(min_row=3, min_col=2, max_col=6):
            if row[1].value is not None:
                for cell in row:
                    assert cell.alignment.horizontal == "center"
                    assert all(getattr(cell.border, side).style == "thin" for side in ("left", "right", "top", "bottom"))
                checked += 1
        assert checked > 0
    finally:
        wb.close()


@pytest.mark.skipif(os.name != "nt", reason="Windows output ACL inheritance")
def test_published_output_inherits_destination_read_access(tmp_path):
    security = pytest.importorskip("win32security")
    import ntsecuritycon
    # A known read grant on the destination must reach the published file,
    # even though Python creates staging directories with a private ACL.
    reader = security.ConvertStringSidToSid("S-1-5-32-545")  # BUILTIN Users
    descriptor = security.GetFileSecurity(str(tmp_path), security.DACL_SECURITY_INFORMATION)
    acl = descriptor.GetSecurityDescriptorDacl()
    acl.AddAccessAllowedAceEx(security.ACL_REVISION,
                             security.OBJECT_INHERIT_ACE | security.CONTAINER_INHERIT_ACE,
                             ntsecuritycon.FILE_GENERIC_READ, reader)
    descriptor.SetSecurityDescriptorDacl(1, acl, 0)
    security.SetFileSecurity(str(tmp_path), security.DACL_SECURITY_INFORMATION, descriptor)
    with output_transaction(tmp_path) as stage:
        (stage / "readable.txt").write_text("result")
    acl = security.GetFileSecurity(str(tmp_path / "readable.txt"),
                                  security.DACL_SECURITY_INFORMATION).GetSecurityDescriptorDacl()
    assert any(ace[0][0] == security.ACCESS_ALLOWED_ACE_TYPE and ace[2] == reader
               and ace[1] & ntsecuritycon.FILE_GENERIC_READ == ntsecuritycon.FILE_GENERIC_READ
               for ace in (acl.GetAce(i) for i in range(acl.GetAceCount())))


def test_resolution_five_widens_columns_and_creates_one_image_per_pair_plus_scale(tmp_path, vp):
    from io import BytesIO
    from PIL import Image
    cfg = make_project(tmp_path)
    cfg.RESOLUTION = 5
    run(cfg, vp)
    path = Path(cfg.WORKING_DIRECTORY) / "synthetic.xlsx"
    project = read_metadata(path)
    assert project["track_width_pt"] == 3750
    data = project["chromosomes"]["1"]
    wb = load_workbook(path)
    try:
        ws = wb["Chr1"]
        tracks = list(data["tracks"].values())
        images = getattr(ws, "_images")
        assert len(images) == len(tracks)+1
        assert {im.anchor._from.row+1 for im in images} == {1} | {t["row"] for t in tracks}
        assert all(im.anchor._from.col == 7 and im.anchor.to.col == 7+len(data["boundaries"])-1 for im in images)
        for im in images:
            with Image.open(BytesIO(im._data())) as png:
                assert png.size == (round(data["offline_column_points"][-1]*96/72), 35)
        # A representable RP column is scaled from the configured width.
        expected = (data["boundaries"][1]/data["axis"]["end"])*3750/5.25
        assert ws.column_dimensions["H"].width == pytest.approx(max(.1, min(255, expected)))
    finally:
        wb.close()


def test_geometry_no_accumulated_rounding_at_50_boundaries():
    axis = Axis(1, GRCH37_LENGTHS[0])
    bounds = [round(i*axis.end/60) for i in range(61)]
    widths = [1.]*60
    def set_width(i, cw):
        widths[i] = round(cw*7/.75)*.75  # quantized fake Excel measurement
    points, errors = solve_columns(bounds, axis, 42., 750., set_width,
                                   lambda i: 42+sum(widths[:i+1]))
    assert len(errors["residuals_pt"]) == 60
    assert errors["max_pt"] <= .75
    assert points[-1] == pytest.approx(792, abs=.75)
    assert piecewise_x(bounds[20], bounds, points) == points[20]


def test_geometry_rejects_unrepresentable_close_events():
    axis = Axis(1, GRCH37_LENGTHS[0])
    widths = [1., 1.]
    def set_width(i, cw):
        widths[i] = max(2., round(cw*7))
    with pytest.raises(ValueError, match="cannot fit"):
        solve_columns([0, 1, axis.end], axis, 0, 750, set_width, lambda i: sum(widths[:i+1]))


def test_failure_preserves_original_and_unrelated_png(tmp_path):
    target = tmp_path / "manual.xlsx"
    target.write_bytes(b"original")
    photo = tmp_path / "photo.png"
    photo.write_bytes(b"unrelated")
    with pytest.raises(RuntimeError):
        with output_transaction(tmp_path) as stage:
            (stage / target.name).write_bytes(b"bad new content")
            raise RuntimeError("save failed")
    assert target.read_bytes() == b"original"
    assert photo.read_bytes() == b"unrelated"
    assert not list(tmp_path.glob(".vp-*"))


def test_publish_failure_rolls_back_earlier_replacements(tmp_path, monkeypatch):
    import visual_phaser.project as module
    (tmp_path / "a.csv").write_text("old-a")
    (tmp_path / "b.xlsx").write_text("old-b")
    replace = module.os.replace
    calls = []
    def fail_second(source, target):
        calls.append(str(source))
        if len(calls) == 2:
            raise PermissionError("locked")
        return replace(source, target)
    monkeypatch.setattr(module.os, "replace", fail_second)
    with pytest.raises(PermissionError):
        with output_transaction(tmp_path) as stage:
            (stage / "a.csv").write_text("new-a")
            (stage / "b.xlsx").write_text("new-b")
    assert (tmp_path / "a.csv").read_text() == "old-a"
    assert (tmp_path / "b.xlsx").read_text() == "old-b"
    assert len(list(tmp_path.glob("*.bak"))) == 1


def test_end_to_end_all_autosomes_resolution_invariance_and_exports(tmp_path, vp):
    cfg = make_project(tmp_path, chromosomes=range(1, 23))
    run(cfg, vp)
    target = Path(cfg.WORKING_DIRECTORY) / "synthetic.xlsx"
    project = read_metadata(target)
    assert sorted(map(int, project["chromosomes"])) == list(range(1, 23))
    assert all(d["axis"]["transform"] == "linear-bp" for d in project["chromosomes"].values())
    assert all(not d["layout_verified"] for d in project["chromosomes"].values())
    assert all(d["candidates"] for d in project["chromosomes"].values())
    with zipfile.ZipFile(target) as archive:
        drawings = [archive.read(p) for p in archive.namelist() if p.startswith("xl/drawings/drawing") and p.endswith(".xml")]
        assert drawings and all(b"VP_offline_" in d for d in drawings)
    snap = snapshot_workbook(target)
    assert snap["Chr1"]["freeze"] == "H1"
    assert snap["Chr1"]["images"] > 0
    report = json.loads(target.with_name("synthetic_segments.json").read_text())
    assert len(report["comparisons"]) == 66
    assert len(report["segment_rows"]) > 0
    cfg.EXCEL_FILE_NAME = "different_resolution"
    cfg.RESOLUTION = 10
    cfg.SCALE_FACTOR = 999
    run(cfg, vp)
    other = read_metadata(target.with_name("different_resolution.xlsx"))
    assert [d["candidates"] for d in project["chromosomes"].values()] == [d["candidates"] for d in other["chromosomes"].values()]
    assert not list(Path(cfg.WORKING_DIRECTORY).glob(".vp-*"))


def test_empty_outputs_and_no_stale_data(tmp_path, vp):
    cfg = make_project(tmp_path, chromosomes=(1,), count=2)
    cfg.COUSINS = []
    run(cfg, vp)
    root = Path(cfg.WORKING_DIRECTORY)
    report = json.loads((root / "synthetic_segments.json").read_text())
    assert report["segment_rows"] == []
    assert (root / "synthetic_segments.csv").read_text().count("\n") == 1
    before = (root / "synthetic.xlsx").read_bytes()
    with pytest.raises(FileExistsError):
        run(cfg, vp)
    assert (root / "synthetic.xlsx").read_bytes() == before


def test_offline_images_keep_distinct_chromosome_content(tmp_path, vp):
    from PIL import Image
    from io import BytesIO
    from visual_phaser.render import chromosome_image
    cfg = make_project(tmp_path, chromosomes=(1, 2))
    cfg.AUTO_REC_PNTS = False
    # Chr2 deliberately has a different state for every pair than chr1.
    path = Path(cfg.FILES_PATH) / "sib-B_raw_dna.txt"
    rows = path.read_text().splitlines()
    path.write_text("\n".join("\t".join(row.split("\t")[:3]+["C", "C"]) if row.startswith("rs2_") else row for row in rows)+"\n")
    run(cfg, vp)
    workbook = Path(cfg.WORKING_DIRECTORY) / "synthetic.xlsx"
    project = read_metadata(workbook)
    wb = load_workbook(workbook)
    try:
        for chrom in ("1", "2"):
            data = project["chromosomes"][chrom]
            images = {image.anchor._from.row+1: image for image in getattr(wb["Chr"+chrom], "_images")}
            for track in data["tracks"].values():
                actual = images[track["row"]]
                expected = tmp_path / "expected.png"
                chromosome_image(track, data["boundaries"], data["offline_column_points"], expected)
                with Image.open(BytesIO(actual._data())) as a, Image.open(expected) as b:
                    assert a.tobytes() == b.tobytes()
    finally:
        wb.close()


def test_legacy_migration_rejected(tmp_path):
    from openpyxl import Workbook
    path = tmp_path / "legacy.xlsx"
    Workbook().save(path)
    before = path.read_bytes()
    with pytest.raises(ValueError, match="Legacy workbook"):
        read_metadata(path)
    assert path.read_bytes() == before


def test_new_reference_preserves_source_manual_work(tmp_path, vp):
    import subprocess
    import sys
    cfg = make_project(tmp_path)
    run(cfg, vp)
    source = Path(cfg.WORKING_DIRECTORY) / "synthetic.xlsx"
    # Simulate a manual edit only in this synthetic test workbook.
    wb = load_workbook(source)
    wb["Chr1"]["A99"] = "manual annotation retained in source"
    wb.save(source)
    wb.close()
    before = source.read_bytes()
    target = tmp_path / "new-reference"
    root = Path(__file__).resolve().parents[1]
    completed = subprocess.run([sys.executable, str(root / "tools" / "rebuild_local_reference.py"),
                                str(source), "--output", str(target), "--map-file", str(Path(cfg.MAP_PATH) / "min_map.txt")], cwd=root,
                               text=True, capture_output=True, timeout=60)
    assert completed.returncode == 0, completed.stdout+completed.stderr
    assert source.read_bytes() == before
    old_project, new_project = read_metadata(source), read_metadata(target / source.name)
    assert new_project["reference_source_id"] == old_project["id"]
    assert new_project["id"] != old_project["id"]
    wb = load_workbook(target / source.name, read_only=True)
    try:
        assert "VP Reference" in wb.sheetnames
        assert wb["Chr1"]["A99"].value is None
    finally:
        wb.close()


def test_cousin_selection_and_idempotency_without_resave_existing(tmp_path, vp, monkeypatch):
    cfg = make_project(tmp_path, chromosomes=(1, 2))
    run(cfg, vp)
    import visual_phaser.runner as runner
    captured = []
    def fake_com(path, project, selected):
        # Assert the orchestration only selects requested chromosomes. This
        # fake does not certify Excel: actual COM tests are opt-in separately.
        captured.append((project, selected))
    monkeypatch.setattr(runner, "update_com", fake_com)
    monkeypatch.setattr(runner, "check_excel_backend", lambda: None)
    cfg.WORKBOOK_BACKEND = "com"
    cfg.COUSINS, cfg.CHROMOSOMES = ["cousin-X"], [2]
    runner.run(cfg, vp)
    project, selected = captured[-1]
    assert selected == ["2"]
    assert len(project["chromosomes"]["1"]["tracks"]) == 3
    assert len(project["chromosomes"]["2"]["tracks"]) == 6
    assert len(list(Path(cfg.WORKING_DIRECTORY).glob("synthetic_run_*_segments.json"))) == 1
    # Feed the first append's metadata back to simulate the COM save.
    monkeypatch.setattr(runner, "read_metadata", lambda path: project)
    runner.run(cfg, vp)
    assert len(project["chromosomes"]["2"]["tracks"]) == 6
    assert all(s["status"] == "ALREADY_IMPORTED" for s in project["runs"][-1]["statuses"])
