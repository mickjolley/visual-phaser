"""Update owned XLSX content without Excel or an openpyxl workbook save."""
from copy import deepcopy
from decimal import Decimal
from io import BytesIO
import math
import os
from pathlib import Path
import posixpath
import re
import tempfile
from typing import Dict, Sequence, Tuple
from uuid import uuid4
import xml.etree.ElementTree as ET
import zipfile

from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string, get_column_letter
from openpyxl.utils.cell import coordinate_from_string

from .project import METADATA_SHEET, encode_metadata, validate_xlsx
from .render import chromosome_image, scale_image
from .workbook import BOUNDARY_SHEET, CANDIDATE_SHEET, apply_boundary_mapping, boundary_rows, candidate_rows

S = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
P = "http://schemas.openxmlformats.org/package/2006/relationships"
X = "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
C = "http://schemas.openxmlformats.org/package/2006/content-types"
NS = {"s": S, "r": R, "x": X, "a": A}


def q(name, namespace=S):
    return "{"+namespace+"}"+name


def require_child(root: ET.Element, path: str) -> ET.Element:
    """Reject malformed OOXML instead of assuming a required element exists."""
    child = root.find(path)
    if child is None:
        raise ValueError("Workbook is missing required XML element: " + path)
    return child


def serialize(root, original=None):
    """Retain namespace declarations also used in mc:Ignorable/prefix values."""
    declarations = dict(value for _, value in ET.iterparse(BytesIO(original), events=["start-ns"])) if original else {}
    for prefix, uri in declarations.items():
        if not re.fullmatch(r"ns\d+", prefix):
            ET.register_namespace(prefix, uri)
    result = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    for prefix, uri in declarations.items():
        if prefix and ("xmlns:"+prefix+"=").encode() not in result:
            # ElementTree omits declarations referenced only by attribute values.
            escaped = uri.replace("&", "&amp;").replace('"', "&quot;")
            offset = result.index(b">", result.index(b"?>")+2)
            if result[offset-1:offset] == b"/":
                offset -= 1
            result = result[:offset]+(' xmlns:'+prefix+'="'+escaped+'"').encode()+result[offset:]
    return result


def resolve(part, target):
    return target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join(posixpath.dirname(part), target))


def relpart(part):
    return posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part)+".rels")


def sheet_map(parts):
    relations = {r.get("Id"): resolve("xl/workbook.xml", r.get("Target"))
                 for r in ET.fromstring(parts["xl/_rels/workbook.xml.rels"])}
    return {sheet.get("name"): relations[sheet.get(q("id", R))]
            for sheet in require_child(ET.fromstring(parts["xl/workbook.xml"]), q("sheets"))}


def insert_sheet_child(root, child):
    order = "sheetPr dimension sheetViews sheetFormatPr cols sheetData sheetCalcPr sheetProtection protectedRanges scenarios autoFilter sortState dataConsolidate customSheetViews mergeCells phoneticPr conditionalFormatting dataValidations hyperlinks printOptions pageMargins pageSetup headerFooter rowBreaks colBreaks customProperties cellWatches ignoredErrors smartTags drawing legacyDrawing legacyDrawingHF picture oleObjects controls webPublishItems tableParts extLst".split()
    rank = {name: i for i, name in enumerate(order)}
    target = rank[child.tag.split("}")[-1]]
    for i, old in enumerate(root):
        if rank.get(old.tag.split("}")[-1], len(order)) > target:
            root.insert(i, child)
            return
    root.append(child)


def row_node(root, row):
    data = root.find(q("sheetData"))
    if data is None:
        data = ET.Element(q("sheetData"))
        insert_sheet_child(root, data)
    existing = data.find("s:row[@r='%s']" % row, NS)
    if existing is None:
        existing = ET.Element(q("row"), r=str(row))
        offset = next((i for i, node in enumerate(data) if int(node.attrib["r"]) > row), len(data))
        data.insert(offset, existing)
    return existing


def set_cell(root, row, col, value, style=None):
    parent = row_node(root, row)
    address = get_column_letter(col)+str(row)
    cell = parent.find("s:c[@r='%s']" % address, NS)
    if cell is None:
        cell = ET.Element(q("c"), r=address)
        offset = next((i for i, node in enumerate(parent) if node.tag == q("c") and
                       column_index_from_string(re.sub(r"\d", "", node.attrib["r"])) > col), len(parent))
        parent.insert(offset, cell)
    for child in list(cell):
        if child.tag in (q("v"), q("f"), q("is")):
            cell.remove(child)
    cell.attrib.pop("t", None)
    if style is not None:
        cell.set("s", str(style))
    if value is None:
        return
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        ET.SubElement(cell, q("v")).text = str(value)
    else:
        cell.set("t", "inlineStr")
        text = ET.SubElement(ET.SubElement(cell, q("is")), q("t"))
        text.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        text.text = str(value)


def update_table(root, rows, width):
    data = root.find(q("sheetData"))
    if data is not None:
        for row in data:
            for cell in list(row):
                if cell.tag == q("c") and column_index_from_string(re.sub(r"\d", "", cell.get("r"))) <= width:
                    # Keep existing cell styles/comments and unrelated columns.
                    set_cell(root, int(row.get("r")), column_index_from_string(re.sub(r"\d", "", cell.get("r"))), None)
    for i, row in enumerate(rows, 1):
        for j, value in enumerate(row, 1):
            set_cell(root, i, j, value)
    update_dimension(root)


def update_dimension(root):
    cells = root.findall("s:sheetData/s:row/s:c", NS)
    if not cells:
        return
    maxrow = max(coordinate_from_string(c.attrib["r"])[1] for c in cells)
    maxcol = max(column_index_from_string(re.sub(r"\d", "", c.get("r"))) for c in cells)
    dimension = root.find(q("dimension"))
    if dimension is not None:
        dimension.set("ref", "A1:"+get_column_letter(maxcol)+str(maxrow))


def column_widths(root, count):
    format_node = root.find(q("sheetFormatPr"))
    default = float(format_node.get("defaultColWidth", "8.43")) if format_node is not None else 8.43
    widths = [default]*count
    for col in root.findall("s:cols/s:col", NS):
        for i in range(max(8, int(col.attrib["min"])), min(7+count, int(col.attrib["max"]))+1):
            if col.get("hidden") in ("1", "true"):
                raise ValueError("Hidden RP columns cannot be aligned; unhide them first")
            widths[i-8] = float(col.get("width", str(default)))
    if any(not math.isfinite(w) or w <= 0 for w in widths):
        raise ValueError("RP columns must have positive finite widths")
    return widths


def set_widths(root, widths):
    cols = root.find(q("cols"))
    if cols is None:
        cols = ET.Element(q("cols"))
        insert_sheet_child(root, cols)
    attributes = [{} for _ in widths]
    for col in list(cols):
        lo, hi = int(col.attrib["min"]), int(col.attrib["max"])
        if hi < 8 or lo > 7+len(widths):
            continue
        for index in range(max(lo, 8), min(hi, 7+len(widths))+1):
            attributes[index-8] = dict(col.attrib)
        cols.remove(col)
        if lo < 8:
            left = deepcopy(col); left.set("max", "7"); cols.append(left)
        if hi > 7+len(widths):
            right = deepcopy(col); right.set("min", str(8+len(widths))); cols.append(right)
    for i, width in enumerate(widths, 8):
        attrs = dict(attributes[i-8], min=str(i), max=str(i), width=str(width), customWidth="1")
        cols.append(ET.Element(q("col"), attrs))
    cols[:] = sorted(cols, key=lambda col: int(col.attrib["min"]))


def read_edits(path, project, selected, realign):
    wb = load_workbook(path, read_only=True, data_only=False)
    try:
        boundary_values = list(wb[BOUNDARY_SHEET].values)
        for row in boundary_values[1:]:
            if any(isinstance(value, str) and value.startswith("=")
                   for i, value in enumerate(row) if i in (1, 2, 4)):
                raise ValueError("Boundary IDs/BP/column formulas are not permitted; enter explicit values")
        for chrom in selected:
            edits = []
            for row in boundary_values[1:]:
                chromosome = row[0]
                if chromosome is None:
                    continue
                if not isinstance(chromosome, (int, float, str, Decimal)):
                    raise ValueError("Boundary chromosome must be a number or numeric text")
                if int(chromosome) == int(chrom):
                    edits.append((row[1], row[2], row[4] if len(row) > 4 else None))
            apply_boundary_mapping(project["chromosomes"][chrom], edits, realign)
        notes = {str(row[1]): row[3] for row in boundary_values[1:] if row[1] is not None}
        candidates = {c["id"]: c for d in project["chromosomes"].values() for c in d["candidates"]}
        for row in list(wb[CANDIDATE_SHEET].values)[1:]:
            if not row:
                continue
            candidate_id = row[0]
            if candidate_id not in candidates:
                continue
            value = row[10] if len(row) > 10 else None
            if isinstance(value, str) and value.startswith("="):
                raise ValueError("Candidate review must be text, not a formula")
            candidates[candidate_id]["review"] = str(value or "unreviewed")
        return notes
    finally:
        wb.close()


def replace_graphics(parts: Dict[str, bytes], sheet_part: str, root: ET.Element,
                     pictures: Sequence[Tuple[str, int, int, Path]]) -> str:
    rels_part = relpart(sheet_part)
    rels = ET.fromstring(parts[rels_part]) if rels_part in parts else ET.Element(q("Relationships", P))
    drawing_node = root.find(q("drawing"))
    if drawing_node is not None:
        rel = next(r for r in rels if r.get("Id") == drawing_node.get(q("id", R)))
        drawing_part = resolve(sheet_part, rel.get("Target"))
        original = parts[drawing_part]
        drawing = ET.fromstring(original)
    else:
        drawing_part = "xl/drawings/vp_"+uuid4().hex+".xml"
        original = None
        drawing = ET.Element(q("wsDr", X))
        relid = "rIdVP"+uuid4().hex
        ET.SubElement(rels, q("Relationship", P), Id=relid, Type=R+"/drawing",
                      Target=posixpath.relpath(drawing_part, posixpath.dirname(sheet_part)))
        drawing_node = ET.Element(q("drawing"), {q("id", R): relid})
        insert_sheet_child(root, drawing_node)
    removed_ids = set()
    for anchor in list(drawing):
        names = anchor.findall(".//x:cNvPr", NS)
        if any(node.get("name", "").startswith("VP_") for node in names):
            removed_ids.update(node.get(q("embed", R)) for node in anchor.findall(".//a:blip", NS))
            drawing.remove(anchor)
    drawing_rels_part = relpart(drawing_part)
    drawing_rels = ET.fromstring(parts[drawing_rels_part]) if drawing_rels_part in parts else ET.Element(q("Relationships", P))
    retained_ids = {n.get(q("embed", R)) for n in drawing.findall(".//a:blip", NS)}
    for relation in list(drawing_rels):
        if relation.get("Id") in removed_ids-retained_ids:
            drawing_rels.remove(relation)
    maxid = max([int(n.get("id", "0")) for n in drawing.findall(".//x:cNvPr", NS)] + [0])
    for number, (name, row, count, png) in enumerate(pictures, maxid+1):
        image_part = "xl/media/vp_"+Path(drawing_part).stem+"_"+name+".png"
        relid = "rIdVP_"+name
        # A user may have copied a fork image and renamed the copy. Retain the
        # media it still references rather than changing that user's drawing.
        if image_part in {resolve(drawing_part, rel.get("Target")) for rel in drawing_rels
                          if rel.get("TargetMode") != "External"}:
            image_part = image_part[:-4]+"_"+uuid4().hex+".png"
        if relid in {rel.get("Id") for rel in drawing_rels}:
            relid += uuid4().hex
        parts[image_part] = Path(png).read_bytes()
        ET.SubElement(drawing_rels, q("Relationship", P), Id=relid, Type=R+"/image", Target="../media/"+posixpath.basename(image_part))
        anchor = ET.SubElement(drawing, q("twoCellAnchor", X), editAs="twoCell")
        for marker, col, r in (("from", 7, row-1), ("to", 7+count, row)):
            node = ET.SubElement(anchor, q(marker, X))
            for key, value in (("col", col), ("colOff", 0), ("row", r), ("rowOff", 0)):
                ET.SubElement(node, q(key, X)).text = str(value)
        pic = ET.SubElement(anchor, q("pic", X))
        nv = ET.SubElement(pic, q("nvPicPr", X))
        ET.SubElement(nv, q("cNvPr", X), id=str(number), name=name)
        ET.SubElement(nv, q("cNvPicPr", X))
        fill = ET.SubElement(pic, q("blipFill", X))
        ET.SubElement(fill, q("blip", A), {q("embed", R): relid})
        ET.SubElement(ET.SubElement(fill, q("stretch", A)), q("fillRect", A))
        shape = ET.SubElement(pic, q("spPr", X))
        ET.SubElement(ET.SubElement(shape, q("prstGeom", A), prst="rect"), q("avLst", A))
        ET.SubElement(anchor, q("clientData", X))
    parts[drawing_part] = serialize(drawing, original)
    parts[drawing_rels_part] = serialize(drawing_rels, parts.get(drawing_rels_part))
    parts[rels_part] = serialize(rels, parts.get(rels_part))
    return drawing_part


def update_offline(path, project, selected=None, realign=False):
    """Update a staged workbook, preserving unrelated ZIP members byte for byte."""
    path = Path(path)
    selected = list(selected or project["chromosomes"])
    notes = read_edits(path, project, selected, realign)
    with zipfile.ZipFile(path) as archive:
        parts = {entry.filename: archive.read(entry.filename) for entry in archive.infolist()}
    sheets = sheet_map(parts)
    styles = ET.fromstring(parts["xl/styles.xml"])
    formats = require_child(styles, q("cellXfs")); alignment_styles = {}
    def left_style(old):
        old = int(old)
        previous = formats[old].find(q("alignment"))
        if previous is not None and previous.get("horizontal") == "left":
            return old
        if old not in alignment_styles:
            fmt = deepcopy(formats[old]); alignment = fmt.find(q("alignment"))
            if alignment is None:
                alignment = ET.SubElement(fmt, q("alignment"))
            alignment.set("horizontal", "left"); fmt.set("applyAlignment", "1")
            alignment_styles[old] = len(formats); formats.append(fmt)
        return alignment_styles[old]
    drawings = []
    with tempfile.TemporaryDirectory(prefix=".vp-images-", dir=path.parent) as temp:
        for chrom in selected:
            data = project["chromosomes"][chrom]
            part = sheets["Chr"+chrom]; root = ET.fromstring(parts[part])
            count = len(data["boundaries"])-1
            widths = column_widths(root, count)
            if realign:
                width = data.get("track_width_pt", project["track_width_pt"])
                widths = [max(.1, min(255., (b-a)/data["axis"]["end"]*width/5.25))
                          for a, b in zip(data["boundaries"], data["boundaries"][1:])]
                set_widths(root, widths)
            points = [0.]
            for width in widths:
                points.append(points[-1]+width*5.25)
            data["offline_column_points"] = points
            data["graphics"] = "continuous-pair-tracks"
            data["layout_verified"] = False
            data["geometry"] = {"verified": False, "backend": "offline", "points": points,
                                "manual_column_geometry": not realign}
            pictures = []
            if project.get("scale_on", True):
                for i, bp in enumerate(data["boundaries"], 8):
                    existing = row_node(root, 2).find("s:c[@r='%s2']" % get_column_letter(i), NS)
                    set_cell(root, 2, i, bp, left_style(existing.get("s", "0") if existing is not None else 0))
                row_node(root, 1).set("ht", "26.25"); row_node(root, 1).set("customHeight", "1")
                png = Path(temp)/(chrom+"-scale.png")
                scale_image(data["boundaries"], points, png)
                pictures.append(("VP_scale", 1, count, png))
            lastrow = max([int(r.attrib["r"]) for r in root.findall("s:sheetData/s:row", NS)] + [0])
            drawing_node = root.find(q("drawing"))
            if drawing_node is not None:
                relations = ET.fromstring(parts[relpart(part)])
                relation = next(r for r in relations if r.get("Id") == drawing_node.get(q("id", R)))
                drawing = ET.fromstring(parts[resolve(part, relation.get("Target"))])
                lastrow = max([lastrow]+[int(r.text or "")+1 for anchor in drawing
                              for marker in ("from", "to") for r in anchor.findall("x:"+marker+"/x:row", NS)])
            for key, track in data["tracks"].items():
                if track["row"] is None:
                    track["row"] = lastrow+3; lastrow = track["row"]
                row = track["row"]
                if not track.get("display", True):
                    set_cell(root, row, 7, None)
                    continue
                set_cell(root, row, 7, " - ".join(project.get("kit_labels", {}).get(k, k) for k in track["pair"]))
                row_node(root, row).set("ht", "26.25"); row_node(root, row).set("customHeight", "1")
                png = Path(temp)/(chrom+"-"+key+".png")
                chromosome_image(track, data["boundaries"], points, png)
                pictures.append(("VP_"+key, row, count, png))
            drawings.append(replace_graphics(parts, part, root, pictures))
            update_dimension(root)
            parts[part] = serialize(root, parts[part])
    rows = boundary_rows(project)
    for row in rows[1:]:
        row[3] = notes.get(row[1], row[3])
    for title, values, width in ((BOUNDARY_SHEET, rows, 5), (CANDIDATE_SHEET, candidate_rows(project), 13),
                                 (METADATA_SHEET, [[chunk] for chunk in encode_metadata(project)], 1)):
        part = sheets[title]; root = ET.fromstring(parts[part])
        update_table(root, values, width); parts[part] = serialize(root, parts[part])
    content_types = ET.fromstring(parts["[Content_Types].xml"])
    if not any(n.get("Extension") == "png" for n in content_types):
        ET.SubElement(content_types, q("Default", C), Extension="png", ContentType="image/png")
    for drawing in drawings:
        if not any(n.get("PartName") == "/"+drawing for n in content_types):
            ET.SubElement(content_types, q("Override", C), PartName="/"+drawing,
                          ContentType="application/vnd.openxmlformats-officedocument.drawing+xml")
    if not realign and project["runs"]:
        run = project["runs"][-1]; title = "VP Run "+run["id"]
        if title not in sheets:
            part = "xl/worksheets/vp_"+run["id"]+".xml"
            root = ET.Element(q("worksheet"))
            values = [["Chr", "Pair ID", "Pair", "Status"]]
            for status in run["statuses"]:
                track = project["chromosomes"][str(status["chromosome"])]["tracks"][status["pair_id"]]
                values.append([status["chromosome"], status["pair_id"], track["label"], status["status"]])
            update_table(root, values, 4); parts[part] = serialize(root)
            workbook = ET.fromstring(parts["xl/workbook.xml"]); nodes = require_child(workbook, q("sheets"))
            relid = "rIdVP"+run["id"]
            ET.SubElement(nodes, q("sheet"), {"name": title, "sheetId": str(max(int(n.attrib["sheetId"]) for n in nodes)+1), q("id", R): relid})
            parts["xl/workbook.xml"] = serialize(workbook, parts["xl/workbook.xml"])
            relations = ET.fromstring(parts["xl/_rels/workbook.xml.rels"])
            ET.SubElement(relations, q("Relationship", P), Id=relid, Type=R+"/worksheet", Target="/"+part)
            parts["xl/_rels/workbook.xml.rels"] = serialize(relations, parts["xl/_rels/workbook.xml.rels"])
            ET.SubElement(content_types, q("Override", C), PartName="/"+part,
                          ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml")
    formats.set("count", str(len(formats)))
    parts["xl/styles.xml"] = serialize(styles, parts["xl/styles.xml"])
    parts["[Content_Types].xml"] = serialize(content_types, parts["[Content_Types].xml"])
    temporary = path.with_name(path.name+"."+uuid4().hex+".tmp")
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name, value in parts.items():
                archive.writestr(name, value)
        validate_xlsx(temporary)
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()
