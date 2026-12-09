"""New OOXML workbooks and dedicated, owned Excel COM update sessions."""
from contextlib import contextmanager
from dataclasses import asdict
import json
from pathlib import Path
from typing import Any
import shutil
import tempfile
import zipfile
import xml.etree.ElementTree as ET

from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, TwoCellAnchor
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import column_index_from_string, get_column_letter

from .coordinates import Axis, solve_columns, validate_boundaries
from .project import METADATA_SHEET, decode_metadata, encode_metadata, validate_xlsx
from .render import chromosome_image, scale_image

BOUNDARY_SHEET = "VP Boundaries"
CANDIDATE_SHEET = "VP Candidates"
TABLE_COLUMN_WIDTHS = (5, 11, 12, 11, 13, 14)
TABLE_BORDER = Border(left=Side(style="thin"), right=Side(style="thin"),
                      top=Side(style="thin"), bottom=Side(style="thin"))


def boundary_rows(project):
    rows: list[list[Any]] = [["Chromosome", "RP ID", "BP (editable)", "Review / notes", "Worksheet boundary column"]]
    for chrom, data in sorted(project["chromosomes"].items(), key=lambda x: int(x[0])):
        for i, bp in enumerate(data["boundaries"]):
            rows.append([int(chrom), data["boundary_ids"][i], bp, "terminal" if i in (0, len(data["boundaries"])-1) else "unreviewed", get_column_letter(8+i)])
    return rows


def candidate_rows(project):
    rows = [["ID", "Chr", "Lower bp", "Upper bp", "Lower cM", "Upper cM", "Pair IDs", "Candidate siblings", "Evidence", "Ambiguity", "Review (editable)", "Assigned kit", "Kit votes"]]
    for data in project["chromosomes"].values():
        for c in data["candidates"]:
            rows.append([c["id"], c["chromosome"], c["lower_bp"], c["upper_bp"], c["lower_cm"], c["upper_cm"],
                         json.dumps(c["pair_ids"]), json.dumps(c["candidate_siblings"]),
                         json.dumps(c["evidence"]), c["ambiguity"], c["review"],
                         project.get("kit_labels", {}).get(c.get("assigned_kit"), c.get("assigned_kit")),
                         json.dumps(c.get("votes", {}))])
    return rows


def initial_workbook(path, project):
    """Only new files use openpyxl save. Offline geometry is explicitly unverified."""
    wb = Workbook()
    active = wb.active
    assert active is not None
    wb.remove(active)
    # openpyxl exposes the Normal style only through this internal collection.
    normal = getattr(wb, "_named_styles")["Normal"]
    normal.font = Font(name="Calibri", size=11)
    labels = project.get("kit_labels", {})
    for chrom, data in sorted(project["chromosomes"].items(), key=lambda x: int(x[0])):
        print("[VP_PROGRESS] Building Chr%s worksheet" % chrom, flush=True)
        ws = wb.create_sheet("Chr" + chrom)
        ws["G1"] = "Position (Mb)" if project.get("scale_on", True) else None
        ws["B1"] = "Layout UNVERIFIED"
        ws.column_dimensions["A"].width = 1
        for col, width in zip("BCDEFG", TABLE_COLUMN_WIDTHS):
            ws.column_dimensions[col].width = width
        ws.freeze_panes = project.get("freeze_panes", "H1")
        points = [0.]
        for i, bp in enumerate(data["boundaries"][:-1]):
            if project.get("scale_on", True):
                ws.cell(2, 8+i, bp).alignment = Alignment(horizontal="left")
            # Deterministic fallback only. No claim that Excel point widths match.
            fraction = (data["boundaries"][i+1]-bp)/data["axis"]["end"]
            ws.column_dimensions[get_column_letter(8+i)].width = max(.1, min(255, fraction*data.get("track_width_pt", project["track_width_pt"])/5.25))
            points.append(points[-1]+ws.column_dimensions[get_column_letter(8+i)].width*5.25)
        data["offline_column_points"] = points
        data["graphics"] = "continuous-pair-tracks"
        ws.row_dimensions[1].height = 26.25
        if project.get("scale_on", True):
            ws.cell(2, 7+len(data["boundaries"]), data["boundaries"][-1]).alignment = Alignment(horizontal="left")
        for track in data["tracks"].values():
            if not track.get("display", True):
                continue
            label = " - ".join(labels.get(k, k) for k in track["pair"])
            ws.cell(track["row"], 7, label)
            if len(label) > ws.column_dimensions["G"].width:
                ws.column_dimensions["G"].width = len(label)+2
            ws.row_dimensions[track["row"]].height = 26.25
            for i in range(len(data["boundaries"])-1):
                ws.cell(track["row"], 8+i).fill = PatternFill("solid", fgColor="808080")
        row = data["manual_start"]
        ws.cell(row-1, 7, "RP kit")
        assigned = {c.get("boundary_bp"): c.get("assigned_kit") for c in data["candidates"]}
        for i, bp in enumerate(data["boundaries"][1:-1]):
            if assigned.get(bp):
                cell = ws.cell(row-1, 8+i, labels.get(assigned[bp], assigned[bp]))
                cell.alignment = Alignment(horizontal="right")
                cell.font = Font(bold=True)
        for sibling in project["siblings"]:
            ws.cell(row, 7, labels.get(sibling, sibling))
            for j in range(8, 7+len(data["boundaries"])):
                ws.cell(row, j).fill = PatternFill("solid", fgColor="FF00FF")
                ws.cell(row+1, j).fill = PatternFill("solid", fgColor="98FF00")
            row += 3
        table_row = 3
        for track in data["tracks"].values():
            for kind in ("HIR", "FIR"):
                if kind == "FIR" and not project.get("fir_tables", True):
                    continue
                reported = [s for s in track["segments"] if s["type"] == kind and s["reported"]]
                if not reported:
                    continue
                ws.cell(table_row, 2, track["label"] + " " + kind)
                for j, label in enumerate(["Chr", "Start bp", "End bp", "SNPs", "cM"], 2):
                    ws.cell(table_row+1, j, label)
                    ws.cell(table_row+1, j).alignment = Alignment(horizontal="center")
                    ws.cell(table_row+1, j).border = TABLE_BORDER
                table_row += 2
                for s in reported:
                    for j, value in enumerate([int(chrom), s["start"], s["end"], s["snps"], s["cm"]], 2):
                        ws.cell(table_row, j, value)
                        ws.cell(table_row, j).alignment = Alignment(horizontal="center")
                        ws.cell(table_row, j).border = TABLE_BORDER
                    table_row += 1
                table_row += 1
    for name, rows in ((BOUNDARY_SHEET, boundary_rows(project)), (CANDIDATE_SHEET, candidate_rows(project))):
        ws = wb.create_sheet(name)
        for row in rows:
            ws.append(row)
        ws.freeze_panes = "A2"
    if project["runs"]:
        ws = wb.create_sheet("VP Run " + project["runs"][-1]["id"])
        ws.append(["Chr", "Pair ID", "Pair", "Status"])
        for status in project["runs"][-1]["statuses"]:
            track = project["chromosomes"][str(status["chromosome"])]["tracks"][status["pair_id"]]
            ws.append([status["chromosome"], status["pair_id"], track["label"], status["status"]])
    if project.get("reference_notice"):
        reference = wb.create_sheet("VP Reference")
        reference["A1"] = project["reference_notice"]
        reference["A2"] = "Source project: " + project["reference_source_id"]
    metadata = wb.create_sheet(METADATA_SHEET)
    metadata.sheet_state = "veryHidden"
    for chunk in encode_metadata(project):
        metadata.append([chunk])
    with tempfile.TemporaryDirectory(prefix=".vp-images-", dir=Path(path).parent) as temp:
        for chrom, data in project["chromosomes"].items():
            print("[VP_PROGRESS] Rendering Chr%s images" % chrom, flush=True)
            ws = wb["Chr"+chrom]
            count = len(data["boundaries"])-1
            def add_graphic(png, row):
                image = XLImage(png)
                image.anchor = TwoCellAnchor(editAs="twoCell",
                    _from=AnchorMarker(col=7, row=row-1),
                    to=AnchorMarker(col=7+count, row=row))
                ws.add_image(image)
            if project.get("scale_on", True):
                png = Path(temp) / (chrom+"-scale.png")
                scale_image(data["boundaries"], data["offline_column_points"], png)
                add_graphic(png, 1)
            for key, track in data["tracks"].items():
                if not track.get("display", True):
                    continue
                image_path = Path(temp) / (chrom + "-" + key + ".png")
                chromosome_image(track, data["boundaries"], data["offline_column_points"], image_path)
                add_graphic(image_path, track["row"])
        print("[VP_PROGRESS] Saving workbook", flush=True)
        wb.save(path)
    wb.close()
    # Assign ownership names only while creating a brand-new workbook. This
    # lets later COM updates preserve any user-added images, including on a
    # workbook initially generated offline.
    with tempfile.TemporaryDirectory(prefix=".vp-owned-", dir=Path(path).parent) as temp:
        owned = Path(temp) / "owned.xlsx"
        with zipfile.ZipFile(path) as source, zipfile.ZipFile(owned, "w", compression=zipfile.ZIP_DEFLATED) as output:
            for entry in source.infolist():
                if entry.filename.startswith("xl/drawings/drawing") and entry.filename.endswith(".xml"):
                    root = ET.fromstring(source.read(entry))
                    for node in root.iter():
                        if node.tag.endswith("}cNvPr"):
                            node.set("name", "VP_offline_" + node.get("id", "0"))
                    output.writestr(entry, ET.tostring(root, encoding="utf-8", xml_declaration=True))
                else:
                    with source.open(entry) as src, output.open(entry, "w") as dst:
                        shutil.copyfileobj(src, dst, length=1024*1024)
        shutil.move(str(owned), str(path))
    validate_xlsx(path)


@contextmanager
def excel_session(path=None):
    """DispatchEx owns a separate application; never attach to or kill user Excel."""
    try:
        import pythoncom
        import win32com.client
    except ImportError as error:
        raise RuntimeError("Excel COM backend requires pywin32 and desktop Microsoft Excel. "
                           "Select Workbook backend = offline in Algorithm Factors and save to run without Excel.") from error
    pythoncom.CoInitialize()
    app, wb, settings = None, None, {}
    try:
        try:
            app = win32com.client.DispatchEx("Excel.Application")
        except pythoncom.com_error as error:
            raise RuntimeError("Excel COM backend could not start Excel.Application: %s. "
                               "Select Workbook backend = offline in Algorithm Factors and save to run without Excel. "
                               "The com backend requires desktop Microsoft Excel registered for automation." % error) from error
        for name, value in (("DisplayAlerts", False), ("ScreenUpdating", False), ("EnableEvents", False), ("AutomationSecurity", 3)):
            settings[name] = getattr(app, name)
            setattr(app, name, value)
        if path is not None:
            wb = app.Workbooks.Open(str(Path(path).resolve()), UpdateLinks=0, ReadOnly=False)
            if wb.ReadOnly:
                raise PermissionError("Excel opened staged workbook read-only")
        yield app, wb
    finally:
        try:
            if wb is not None:
                wb.Close(SaveChanges=False)
        finally:
            try:
                if app is not None:
                    for name, value in settings.items():
                        try:
                            setattr(app, name, value)
                        except Exception:
                            pass
                    app.Quit()
            finally:
                pythoncom.CoUninitialize()


def check_excel_backend():
    """Opt-in COM preflight: own and close the probe instance before DNA work."""
    with excel_session() as (app, _):
        details = {"version": str(app.Version), "build": str(app.Build)}
        print("[VP_PROGRESS] Microsoft Excel version %s, build %s" %
              (details["version"], details["build"]), flush=True)
        return details


def _write_rows(ws, rows):
    if not rows:
        return
    columns = len(rows[0])
    ws.Range(ws.Cells(1, 1), ws.Cells(len(rows), columns)).Value = tuple(tuple(row) for row in rows)


def apply_boundary_mapping(data, edits, allow_structure=False):
    """Accept explicit reviewed mappings without inserting/deleting manual cells.

    Users split/merge their own manual columns in Excel, then supply the genomic
    mapping. The fork only rebuilds owned graphics and geometry against that map.
    """
    ids = [str(row[0]) if row[0] is not None else "" for row in edits]
    old_ids = data["boundary_ids"]
    if len(ids) < 2 or len(ids) > 16377 or len(set(ids)) != len(ids) or any(not i.strip() for i in ids):
        raise ValueError("Boundary IDs must be nonempty, unique, and fit Excel columns")
    structural = ids != old_ids
    if structural:
        if not allow_structure:
            raise ValueError("Boundary structure changed; provide explicit column mapping and run --realign")
        if ids[0] != old_ids[0] or ids[-1] != old_ids[-1]:
            raise ValueError("Retain stable chromosome terminal IDs")
        if [i for i in ids if i in old_ids] != [i for i in old_ids if i in ids]:
            raise ValueError("Retained RP IDs cannot be reordered")
    columns = []
    for i, row in enumerate(edits):
        mapping = row[2] if len(row) > 2 else None
        if mapping is None or str(mapping).strip() == "":
            if structural:
                raise ValueError("Split/merge requires an explicit worksheet column for every boundary")
            columns.append(8+i)  # Backward-compatible unchanged table structure.
        else:
            try:
                columns.append(column_index_from_string(str(mapping).strip().upper()))
            except ValueError:
                raise ValueError("Worksheet boundary columns must use Excel letters")
    if columns != list(range(8, 8+len(ids))):
        raise ValueError("Explicit boundary columns must be contiguous from H; review the split/merge mapping")
    values = [row[1] for row in edits]
    if any(isinstance(bp, bool) or not isinstance(bp, (int, float)) or int(bp) != bp for bp in values):
        raise ValueError("BP boundaries must be explicit integer values")
    boundaries = validate_boundaries(Axis(**data["axis"]), values)
    if structural:
        data.setdefault("boundary_history", []).append({
            "old_ids": list(old_ids), "old_bp": list(data["boundaries"]),
            "new_ids": ids, "new_bp": boundaries, "columns": columns,
            "source": "explicit user BP/column mapping; manual columns managed in Excel"})
    data["boundary_ids"], data["boundaries"] = ids, boundaries


def read_boundary_edits(wb, project, selected, allow_structure=False):
    ws = wb.Worksheets(BOUNDARY_SHEET)
    rows = ws.UsedRange.Value
    for row_index in range(2, len(rows)+1):
        if any(ws.Cells(row_index, col).HasFormula for col in (2, 3, 5)):
            raise ValueError("Boundary IDs/BP/column formulas are not permitted; enter explicit values")
    for chrom in selected:
        data = project["chromosomes"][chrom]
        edits = [(r[1], r[2], r[4] if len(r) > 4 else None)
                 for r in rows[1:] if r[0] is not None and int(r[0]) == int(chrom)]
        apply_boundary_mapping(data, edits, allow_structure)


def read_candidate_reviews(wb, project):
    ws = wb.Worksheets(CANDIDATE_SHEET)
    candidates = {c["id"]: c for d in project["chromosomes"].values() for c in d["candidates"]}
    rows = ws.UsedRange.Value
    if not rows:
        return
    for row_index, row in enumerate(rows[1:], 2):
        if row[0] is None or str(row[0]) not in candidates:
            continue
        if ws.Cells(row_index, 11).HasFormula:
            raise ValueError("Candidate review must be text, not a formula")
        candidates[str(row[0])]["review"] = str(row[10] or "unreviewed") if len(row) > 10 else "unreviewed"


def update_com(path, project, selected=None, realign=False):
    selected = list(selected or project["chromosomes"])
    with excel_session(path) as (app, wb):
        read_boundary_edits(wb, project, selected, allow_structure=realign)
        read_candidate_reviews(wb, project)
        with tempfile.TemporaryDirectory(prefix=".vp-images-", dir=Path(path).parent) as temp:
            for chrom in selected:
                data = project["chromosomes"][chrom]
                ws = wb.Worksheets("Chr" + chrom)
                axis = Axis(**data["axis"])
                count = len(data["boundaries"])-1
                if count > 16376:
                    raise ValueError("Too many distinct RPs for Excel; review candidates without discarding events")
                origin = float(ws.Cells(2, 8).Left)
                track_width = data.get("track_width_pt", project["track_width_pt"])
                if realign or not data.get("layout_verified"):
                    points, errors = solve_columns(data["boundaries"], axis, origin, track_width,
                        lambda i, width: setattr(ws.Columns(8+i), "ColumnWidth", width),
                        lambda i: float(ws.Cells(2, 9+i).Left))
                else:
                    # Append honors user-adjusted widths. Every evidence layer
                    # follows the same measured piecewise mapping.
                    points = [float(ws.Cells(2, 8+i).Left) for i in range(count+1)]
                    if any(b <= a for a, b in zip(points, points[1:])):
                        raise ValueError("Hidden/zero-width RP columns require explicit realignment")
                    residuals = [x-origin-axis.fraction(bp)*track_width for x, bp in zip(points[1:], data["boundaries"][1:])]
                    errors = {"residuals_pt": residuals, "max_pt": max(map(abs, residuals)),
                              "rms_pt": (sum(x*x for x in residuals)/len(residuals))**.5,
                              "manual_column_geometry": True}
                data["geometry"] = dict(errors, points=points, excel_version=str(app.Version),
                                        excel_build=str(app.Build), verified=True)
                # Only fork-owned graphics are touched. Original offline images
                # are present only on first COM calibration of a new workbook.
                for i in range(ws.Shapes.Count, 0, -1):
                    shape = ws.Shapes(i)
                    if str(shape.Name).startswith("VP_"):
                        shape.Delete()
                ws.Cells(1, 7).Value = "GRCh37 bp | Excel " + str(app.Version) + " | max error %.3f pt" % errors["max_pt"]
                for i, bp in enumerate(data["boundaries"][:-1]):
                    if project.get("scale_on", True):
                        ws.Cells(2, 8+i).Value = bp
                if project.get("scale_on", True):
                    ws.Cells(2, 8+count).Value = data["boundaries"][-1]
                    ws.Range(ws.Cells(2, 8), ws.Cells(2, 8+count)).HorizontalAlignment = -4131
                    ws.Rows(1).RowHeight = 26.25
                    png = Path(temp) / (chrom+"-scale.png")
                    scale_image(data["boundaries"], points, png)
                    shape = ws.Shapes.AddPicture(str(png.resolve()), False, True,
                        points[0], float(ws.Cells(1, 8).Top), points[-1]-points[0], 26.25)
                    shape.Name, shape.Placement = "VP_scale", 1
                for key, track in data["tracks"].items():
                    if track["row"] is None:
                        track["row"] = int(ws.UsedRange.Row + ws.UsedRange.Rows.Count) + 3
                    row = track["row"]
                    if not track.get("display", True):
                        ws.Cells(row, 7).ClearContents()
                        ws.Range(ws.Cells(row, 8), ws.Cells(row, 7+count)).Interior.Pattern = -4142
                        continue
                    ws.Cells(row, 7).Value = track["label"]
                    ws.Rows(row).RowHeight = 26.25
                    ws.Range(ws.Cells(row, 8), ws.Cells(row, 7+count)).Interior.Color = 8421504
                    png = Path(temp) / (chrom + "-" + key + ".png")
                    chromosome_image(track, data["boundaries"], points, png)
                    shape = ws.Shapes.AddPicture(str(png.resolve()), False, True,
                        points[0], float(ws.Cells(row, 8).Top), points[-1]-points[0], 26.25)
                    shape.Name = "VP_" + key
                    shape.Placement = 1
                data["layout_verified"] = True
            project["com_initialized"] = True
            # Each import has its own visible, owned report. No-match
            # suppression cannot erase completion/status evidence.
            if not realign and project["runs"]:
                run = project["runs"][-1]
                title = "VP Run " + run["id"]
                titles = [str(wb.Worksheets(i).Name) for i in range(1, wb.Worksheets.Count+1)]
                if title not in titles:
                    report = wb.Worksheets.Add(After=wb.Worksheets(wb.Worksheets.Count))
                    report.Name = title
                    rows: list[list[Any]] = [["Chr", "Pair ID", "Pair", "Status / Type", "Start bp", "End bp", "SNPs", "cM"]]
                    for status in run["statuses"]:
                        track = project["chromosomes"][str(status["chromosome"])]["tracks"].get(status["pair_id"])
                        rows.append([status["chromosome"], status["pair_id"], track["label"] if track else "",
                                     status["status"], None, None, None, None])
                        for s in track["segments"] if track else []:
                            if s["reported"] and (s["type"] != "FIR" or project.get("fir_tables", True)):
                                rows.append([status["chromosome"], status["pair_id"], track["label"], s["type"],
                                             s["start"], s["end"], s["snps"], s["cm"]])
                    _write_rows(report, rows)
            meta = wb.Worksheets(METADATA_SHEET)
            meta.Cells.ClearContents()
            _write_rows(meta, [[chunk] for chunk in encode_metadata(project)])
            meta.Visible = 2
            wb.Save()
    validate_xlsx(path)


def snapshot_workbook(path):
    """Structural test snapshot, never saved back into the source workbook."""
    wb = load_workbook(path, data_only=False)
    try:
        return {ws.title: {"cells": [(c.coordinate, c.value, c.style_id, c.comment.text if c.comment else None)
                                     for row in ws for c in row if c.value is not None or c.has_style],
                           "merged": sorted(str(x) for x in ws.merged_cells.ranges),
                           "freeze": ws.freeze_panes,
                           "widths": {k: v.width for k, v in ws.column_dimensions.items()},
                           "images": len(getattr(ws, "_images"))} for ws in wb}
    finally:
        wb.close()
