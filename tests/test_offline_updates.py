from copy import deepcopy
from io import BytesIO
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

import pytest
from openpyxl import load_workbook
from openpyxl.comments import Comment
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import PatternFill
from PIL import Image

from synthetic import make_project
from visual_phaser.offline import NS, q, serialize, sheet_map
from visual_phaser.project import read_metadata
from visual_phaser.runner import run


def edited_project(tmp_path, vp):
    cfg = make_project(tmp_path, chromosomes=(1, 2))
    run(cfg, vp)
    path = Path(cfg.WORKING_DIRECTORY)/"synthetic.xlsx"
    wb = load_workbook(path)
    ws = wb["Chr1"]
    ws["H60"] = "=SUM(1,2)"
    ws["H60"].comment = Comment("manual comment", "tester")
    ws["H60"].fill = PatternFill("solid", fgColor="ABCDEF")
    ws.merge_cells("J61:K61"); ws["J61"] = "manual merged note"
    ws.row_dimensions[60].height = 31
    ws.column_dimensions["H"].width = 27
    wb["VP Boundaries"]["D2"] = "manual boundary note"
    wb["VP Candidates"]["K2"] = "reviewed by user"
    png = tmp_path/"manual.png"; Image.new("RGB", (8, 8), "purple").save(png)
    ws.add_image(XLImage(png), "L70")
    wb.save(path); wb.close()
    # openpyxl is used ONLY to construct this synthetic edited fixture. It
    # renames picture objects when saving; restore the known fork ownership.
    with zipfile.ZipFile(path) as z:
        parts = {i.filename: z.read(i.filename) for i in z.infolist()}
    for part in list(parts):
        if part.startswith("xl/drawings/drawing") and part.endswith(".xml"):
            root = ET.fromstring(parts[part])
            for i, anchor in enumerate(root):
                row = anchor.find("x:from/x:row", NS)
                if row is not None and row.text is not None and int(row.text) < 10:
                    properties = anchor.find(".//x:cNvPr", NS)
                    assert properties is not None
                    properties.set("name", "VP_fixture_"+str(i))
            parts[part] = serialize(root, parts[part])
    parts["customXml/user-data.xml"] = b"<user-data>preserve exactly</user-data>"
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for part, value in parts.items(): z.writestr(part, value)
    return cfg, path


def members(path):
    with zipfile.ZipFile(path) as z:
        return {i.filename: z.read(i.filename) for i in z.infolist()}


def assert_manual_content(path):
    wb = load_workbook(path)
    try:
        ws = wb["Chr1"]
        assert ws["H60"].value == "=SUM(1,2)"
        assert ws["H60"].comment is not None
        assert ws["H60"].comment.text == "manual comment"
        assert ws["H60"].fill.fgColor.rgb == "00ABCDEF"
        assert ws.row_dimensions[60].height == 31
        assert "J61:K61" in ws.merged_cells
        assert ws["J61"].value == "manual merged note"
        assert wb["VP Boundaries"]["D2"].value == "manual boundary note"
        assert wb["VP Candidates"]["K2"].value == "reviewed by user"
        assert any(im.anchor._from.row == 69 for im in getattr(ws, "_images"))
        assert all(c.alignment.horizontal == "left" for c in ws[2] if isinstance(c.value, int))
    finally: wb.close()
    assert members(path)["customXml/user-data.xml"] == b"<user-data>preserve exactly</user-data>"


def test_offline_append_preserves_manual_parts_and_repeated_import_is_idempotent(tmp_path, vp, monkeypatch):
    cfg, path = edited_project(tmp_path, vp)
    import visual_phaser.runner as runner
    monkeypatch.setattr(runner, "update_com", lambda *a, **k: pytest.fail("COM must not run"))
    before = members(path); sheets = sheet_map(before)
    cfg.COUSINS, cfg.CHROMOSOMES = ["cousin-X"], [1]
    run(cfg, vp)
    assert_manual_content(path)
    after = members(path)
    assert after[sheets["Chr2"]] == before[sheets["Chr2"]]
    for name, value in before.items():
        if "comment" in name.lower() or name.endswith(".vml"):
            assert after[name] == value
    project = read_metadata(path); data = project["chromosomes"]["1"]
    assert len(data["tracks"]) == 6
    assert all(t["row"] > 70 for t in data["tracks"].values() if "cousin-X" in t["pair"])
    assert data["geometry"]["manual_column_geometry"] is True
    wb = load_workbook(path)
    try:
        assert wb["Chr1"].column_dimensions["H"].width == 27
        assert len(getattr(wb["Chr1"], "_images")) == 8  # 6 pairs, ruler, manual image
    finally: wb.close()
    run(cfg, vp)
    project = read_metadata(path)
    assert len(project["chromosomes"]["1"]["tracks"]) == 6
    assert all(s["status"] == "ALREADY_IMPORTED" for s in project["runs"][-1]["statuses"])
    assert_manual_content(path)
    assert list(path.parent.glob("synthetic.xlsx.*.bak"))


def test_offline_realign_reads_bp_edits_preserves_manual_content_and_other_chromosomes(tmp_path, vp):
    cfg, path = edited_project(tmp_path, vp)
    # Change the explicit BP value directly, preserving all fixture features.
    before = members(path); sheets = sheet_map(before)
    boundary = ET.fromstring(before[sheets["VP Boundaries"]])
    boundary_value = boundary.find("s:sheetData/s:row[@r='3']/s:c[@r='C3']/s:v", NS)
    assert boundary_value is not None
    boundary_value.text = "2100000"
    before[sheets["VP Boundaries"]] = serialize(boundary, before[sheets["VP Boundaries"]])
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name, value in before.items(): z.writestr(name, value)
    run(cfg, vp, realign="1")
    assert_manual_content(path)
    project = read_metadata(path)
    assert project["chromosomes"]["1"]["boundaries"][1] == 2100000
    assert project["chromosomes"]["1"]["layout_verified"] is False
    assert members(path)[sheets["Chr2"]] == before[sheets["Chr2"]]


def test_offline_failure_rolls_back_existing_workbook(tmp_path, vp, monkeypatch):
    cfg = make_project(tmp_path); run(cfg, vp)
    path = Path(cfg.WORKING_DIRECTORY)/"synthetic.xlsx"; before = path.read_bytes()
    import visual_phaser.offline as offline
    monkeypatch.setattr(offline, "chromosome_image", lambda *a: (_ for _ in ()).throw(RuntimeError("render failed")))
    cfg.COUSINS = ["cousin-X"]
    with pytest.raises(RuntimeError, match="render failed"): run(cfg, vp)
    assert path.read_bytes() == before


@pytest.mark.parametrize("empty", [False, True])
def test_xml_namespace_prefix_values_remain_declared(empty):
    data = b'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:x14ac="http://schemas.microsoft.com/office/spreadsheetml/2009/9/ac" mc:Ignorable="x14ac"><sheetData/></worksheet>'
    if empty:
        data = data.replace(b"<sheetData/>", b"")
    result = serialize(ET.fromstring(data), data)
    assert b"xmlns:x14ac=" in result
    assert ET.fromstring(result).get("{http://schemas.openxmlformats.org/markup-compatibility/2006}Ignorable") == "x14ac"
