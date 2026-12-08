"""Actual Excel only. Run separately on Excel 2010 and 2024; never simulated."""
import json
import os
from pathlib import Path

import pytest

from synthetic import make_project
from visual_phaser.coordinates import GRCH37_LENGTHS
from visual_phaser.project import read_metadata
from visual_phaser.runner import run
from visual_phaser.workbook import excel_session

pytestmark = [pytest.mark.excel, pytest.mark.skipif(os.environ.get("VP_TEST_EXCEL") != "1",
                                                  reason="Actual Excel not requested; set VP_TEST_EXCEL=1")]


def manual_snapshot(ws):
    cell = ws.Range("A80")
    shape = ws.Shapes("UserDrawing")
    return {"formula": str(cell.Formula), "color": int(cell.Interior.Color),
            "font": str(cell.Font.Name), "comment": str(cell.Comment.Text()),
            "merged": str(ws.Range("B80").MergeArea.Address),
            "row_height": float(ws.Rows(80).RowHeight),
            "manual_haplotype": str(ws.Range("H80").Value),
            "haplotype_color": int(ws.Range("H80").Interior.Color),
            "drawing": [float(shape.Left), float(shape.Top), float(shape.Width), float(shape.Height)]}


def test_actual_excel_preservation_append_realign_and_reopen(tmp_path, vp):
    cfg = make_project(tmp_path)
    # Offline creation then a real COM calibration with 60 distinct RP columns.
    run(cfg, vp)
    path = Path(cfg.WORKING_DIRECTORY) / "synthetic.xlsx"
    project = read_metadata(path)
    end = GRCH37_LENGTHS[0]
    with excel_session(path) as (app, wb):
        ws = wb.Worksheets("Chr1")
        boundary = wb.Worksheets("VP Boundaries")
        boundary.Cells.ClearContents()
        boundary.Cells(1, 1).Value = "Chr"
        # This fixture intentionally changes metadata and boundary table together
        # before any manual cells exist. It is not a migration implementation.
        data = project["chromosomes"]["1"]
        data["boundaries"] = [round(i*end/60) for i in range(61)]
        data["boundary_ids"] = ["test-boundary-%s" % i for i in range(61)]
        from visual_phaser.project import encode_metadata
        from visual_phaser.workbook import boundary_rows, _write_rows
        _write_rows(boundary, boundary_rows(project))
        meta = wb.Worksheets("_VP_Metadata")
        meta.Cells.ClearContents()
        _write_rows(meta, [[s] for s in encode_metadata(project)])
        wb.Save()
    run(cfg, vp, realign="all")
    with excel_session(path) as (app, wb):
        version, build = str(app.Version), str(app.Build)
        ws = wb.Worksheets("Chr1")
        ws.Range("A80").Formula = "=1+2"
        ws.Range("A80").Interior.Color = 123456
        ws.Range("A80").Font.Name = "Arial"
        ws.Range("A80").AddComment("Manual test comment")
        ws.Range("B80:C80").Merge()
        ws.Rows(80).RowHeight = 27
        ws.Range("H80").Value = "manual haplotype"
        ws.Range("H80").Interior.Color = 654321
        shape = ws.Shapes.AddShape(1, 10, 800, 20, 30)
        shape.Name = "UserDrawing"
        wb.Windows(1).FreezePanes = False
        ws.Activate()
        wb.Windows(1).SplitColumn = 7
        wb.Windows(1).FreezePanes = True
        before = manual_snapshot(ws)
        for zoom in (50, 100, 200):
            wb.Windows(1).Zoom = zoom
            assert abs(float(ws.Cells(2, 68).Left) - float(ws.Cells(2, 8).Left) - 750) <= .75
        wb.Save()
    # Explicit manual split/merge: Excel owns the user cell operations, while
    # the fork accepts only a complete BP/column mapping before realignment.
    import copy
    from visual_phaser.workbook import boundary_rows, _write_rows
    edited = copy.deepcopy(read_metadata(path))
    split = edited["chromosomes"]["1"]
    split["boundaries"].insert(2, (split["boundaries"][1]+split["boundaries"][2])//2)
    split["boundary_ids"].insert(2, "manual-split")
    with excel_session(path) as (_, wb):
        wb.Worksheets("Chr1").Columns(10).Insert()
        boundary = wb.Worksheets("VP Boundaries")
        boundary.Cells.ClearContents()
        _write_rows(boundary, boundary_rows(edited))
        wb.Save()
    run(cfg, vp, realign="all")
    assert read_metadata(path)["chromosomes"]["1"]["boundary_ids"][2] == "manual-split"
    edited = copy.deepcopy(read_metadata(path))
    merged = edited["chromosomes"]["1"]
    del merged["boundaries"][2]
    del merged["boundary_ids"][2]
    with excel_session(path) as (_, wb):
        wb.Worksheets("Chr1").Columns(10).Delete()
        boundary = wb.Worksheets("VP Boundaries")
        boundary.Cells.ClearContents()
        _write_rows(boundary, boundary_rows(edited))
        wb.Save()
    run(cfg, vp, realign="all")
    assert len(read_metadata(path)["chromosomes"]["1"]["boundary_history"]) == 2
    cfg.COUSINS = ["cousin-X"]
    run(cfg, vp)
    run(cfg, vp)  # Repeat must not duplicate owned tracks.
    run(cfg, vp, realign="all")
    project = read_metadata(path)
    assert len(project["chromosomes"]["1"]["tracks"]) == 6
    assert project["chromosomes"]["1"]["geometry"]["max_pt"] <= .75
    with excel_session(path) as (_, wb):
        assert manual_snapshot(wb.Worksheets("Chr1")) == before
        assert wb.Windows(1).FreezePanes
        shape = wb.Worksheets("Chr1").Shapes
        for i in range(1, shape.Count+1):
            item = shape(i)
            if str(item.Name).startswith("VP_"):
                assert float(item.Width) > 0
                assert int(item.Placement) == 1
    record = {"excel_version": version, "excel_build": build, "max_error_pt": project["chromosomes"]["1"]["geometry"]["max_pt"],
              "windows_dpi": "record manually for this run", "zoom": [50, 100, 200],
              "append_repeat_realign_reopen": "passed"}
    output = Path(os.environ.get("VP_EXCEL_REPORT", str(tmp_path / "excel-report.json")))
    output.write_text(json.dumps(record, indent=2), encoding="utf-8")
