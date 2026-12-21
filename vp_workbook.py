"""Save graphic geometry and append cousin rows without resaving existing XLSX.

Existing ZIP members unrelated to the append are copied byte for byte. The
staged archive replaces the original only after it passes the ZIP CRC check.
"""
from copy import deepcopy
from io import BytesIO
import json
import math
import os
from pathlib import Path
import posixpath
import re
import tempfile
from uuid import uuid4
import xml.etree.ElementTree as ET
import zipfile

from openpyxl import load_workbook
from openpyxl.styles import Font
from openpyxl.utils import column_index_from_string, get_column_letter

from vp_graphics import column_pixels

S = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
P = 'http://schemas.openxmlformats.org/package/2006/relationships'
D = 'http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing'
C = 'http://schemas.openxmlformats.org/package/2006/content-types'
META = '_VP_Graphics'


def q(name, namespace=S):
    return '{%s}%s' % (namespace, name)


def child(root, name):
    node = root.find(q(name))
    if node is None:
        raise ValueError('Workbook XML is missing '+name)
    return node


def attr(node, name):
    value = node.get(name)
    if value is None:
        raise ValueError('Workbook XML is missing attribute '+name)
    return value


def serialize(root, original=b''):
    # Preserve namespaces also used only in values such as mc:Ignorable.
    bindings = {}
    if original:
        for _, (prefix, uri) in ET.iterparse(BytesIO(original), events=['start-ns']):
            bindings[prefix] = uri
            if not (prefix.startswith('ns') and prefix[2:].isdigit()):
                ET.register_namespace(prefix, uri)
    data = ET.tostring(root, encoding='utf-8')
    for prefix, uri in bindings.items():
        key = ('xmlns:'+prefix) if prefix else 'xmlns'
        if (key+'=').encode() not in data:
            root.set(key, uri)
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


def relations(part):
    folder, name = posixpath.split(part)
    return posixpath.join(folder, '_rels', name+'.rels')


def resolve(part, target):
    return target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.join(posixpath.dirname(part), target))


def sheets(parts):
    rels = {r.get('Id'): r.get('Target') for r in ET.fromstring(parts['xl/_rels/workbook.xml.rels'])}
    return {s.get('name'): resolve('xl/workbook.xml', rels[s.get(q('id', R))])
            for s in child(ET.fromstring(parts['xl/workbook.xml']), 'sheets')}


def write_layouts(wb, layouts):
    # Column units use the same standard Normal font on every new workbook.
    getattr(wb, '_named_styles')['Normal'].font = Font(name='Calibri', size=11)
    ws = wb.create_sheet(META)
    text = json.dumps(layouts, separators=(',', ':'), allow_nan=False)
    for row, start in enumerate(range(0, len(text), 30000), 1):
        ws.cell(row, 1, text[start:start+30000])
    ws.sheet_state = 'veryHidden'


def _read_layout_details(path):
    wb = load_workbook(path, read_only=True)
    try:
        if META not in wb.sheetnames:
            raise ValueError('Existing workbook has no saved genomic graphic layout. Create a new sibling reference; legacy coordinates cannot be inferred.')
        layouts = json.loads(''.join(str(row[0]) for row in wb[META].iter_rows(values_only=True)))
        last_rows = {name: wb[name].max_row for name in layouts}
    finally:
        wb.close()
    with zipfile.ZipFile(path) as archive:
        parts = {name: archive.read(name) for name in archive.namelist()}
    mapping = sheets(parts)
    graphic_rows = {}
    for name, layout in layouts.items():
        if layout.get('version') != 1 or layout.get('mode') not in ('bp', 'cm', 'lmo'):
            raise ValueError('Unsupported saved graphic layout')
        if layout['mode'] == 'lmo':
            markers = layout.get('marker_bp', [])
            if (len(markers) < 2 or any(not isinstance(p, (int, float)) or not math.isfinite(p) for p in markers)
                    or any(b <= a for a, b in zip(markers, markers[1:]))
                    or markers[0] != layout['boundaries'][0] or markers[-1] != layout['end']):
                raise ValueError('Invalid saved legacy marker-order axis')
        root = ET.fromstring(parts[mapping[name]])
        graphic_rows[name] = 3
        for row in child(root, 'sheetData'):
            for cell in row:
                reference = attr(cell, 'r')
                col = column_index_from_string(re.sub(r'\d', '', reference))
                number = int(re.sub(r'\D', '', reference))
                if col >= 7:
                    # Labels/content get the upstream three-row separation.
                    # Empty styled cells still occupy space, but border-only
                    # rows below Column Width must not add another two rows.
                    padding = 3 if len(cell) else 1
                    graphic_rows[name] = max(graphic_rows[name], number+padding)
        merged = root.find(q('mergeCells'))
        if merged is not None:
            for region in merged:
                end = attr(region, 'ref').split(':')[-1]
                if column_index_from_string(re.sub(r'\d', '', end)) >= 7:
                    graphic_rows[name] = max(graphic_rows[name], int(re.sub(r'\D', '', end))+1)
        cols = root.find(q('cols'))
        widths = list(layout['widths'])
        if cols is not None:
            for col in cols:
                for i in range(max(8, int(attr(col, 'min'))), min(7+len(widths), int(attr(col, 'max')))+1):
                    if col.get('hidden') == '1':
                        raise ValueError('Unhide chromosome graphic columns before appending')
                    widths[i-8] = float(col.get('width', str(widths[i-8])))
        layout['widths'], layout['pixels'] = widths, [0]
        for width in widths:
            layout['pixels'].append(layout['pixels'][-1]+max(1, column_pixels(width)))
        drawing = root.find(q('drawing'))
        if drawing is not None:
            rels = ET.fromstring(parts[relations(mapping[name])])
            target = next(r.get('Target') for r in rels if r.get('Id') == drawing.get(q('id', R)))
            drawing_root = ET.fromstring(parts[resolve(mapping[name], target)])
            for row in drawing_root.iter(q('row', D)):
                last_rows[name] = max(last_rows[name], int(row.text or '0')+3)
                graphic_rows[name] = max(graphic_rows[name], int(row.text or '0')+3)
            # User pictures can have a one-cell anchor plus an explicit height.
            # Account for that height before choosing the first appended row.
            row_heights = {int(attr(row, 'r'))-1: float(row.get('ht', '15'))
                           for row in child(root, 'sheetData') if 'ht' in row.attrib}
            sheet_format = root.find(q('sheetFormatPr'))
            default_height = float(sheet_format.get('defaultRowHeight', '15')) if sheet_format is not None else 15.
            for anchor in drawing_root:
                extent = anchor.find(q('ext', D))
                if extent is None:
                    continue
                origin = anchor.find(q('from', D))
                if origin is not None:
                    row = int(origin.findtext(q('row', D), '0'))
                    height = int(origin.findtext(q('rowOff', D), '0'))/12700
                else:
                    row = 0
                    position = anchor.find(q('pos', D))
                    height = int(position.get('y', '0'))/12700 if position is not None else 0.
                height += int(extent.get('cy', '0'))/12700
                while height > 0 and row < 1048576:
                    height -= max(.1, row_heights.get(row, default_height))
                    row += 1
                last_rows[name] = max(last_rows[name], row+3)
                graphic_rows[name] = max(graphic_rows[name], row+3)
    return layouts, last_rows, graphic_rows


def read_layouts(path):
    layouts, last_rows, _ = _read_layout_details(path)
    return layouts, last_rows


def read_cousin_layouts(path):
    """Return separate table extents and first available graphic rows."""
    return _read_layout_details(path)


def merge_styles(old_data, new_data):
    old, new = ET.fromstring(old_data), ET.fromstring(new_data)
    maps = {}
    for kind in ('fonts', 'fills', 'borders'):
        dest, source = child(old, kind), child(new, kind)
        lookup = {ET.tostring(item): i for i, item in enumerate(dest)}
        maps[kind] = {}
        for i, item in enumerate(source):
            key = ET.tostring(item)
            if key not in lookup:
                lookup[key] = len(dest)
                dest.append(deepcopy(item))
            maps[kind][i] = lookup[key]
        dest.set('count', str(len(dest)))
    # Custom number formats are copied under fresh IDs when necessary.
    formats = old.find(q('numFmts'))
    if formats is None:
        formats = ET.Element(q('numFmts'), count='0')
        old.insert(0, formats)
    numbers = {int(attr(item, 'numFmtId')): int(attr(item, 'numFmtId')) for item in formats}
    source_formats = new.find(q('numFmts'))
    if source_formats is not None:
        for item in source_formats:
            identical = next((n for n in formats if n.get('formatCode') == item.get('formatCode')), None)
            number = int(attr(identical, 'numFmtId')) if identical is not None else max([163]+[int(attr(n, 'numFmtId')) for n in formats])+1
            numbers[int(attr(item, 'numFmtId'))] = number
            if identical is None:
                copied = deepcopy(item)
                copied.set('numFmtId', str(number))
                formats.append(copied)
    formats.set('count', str(len(formats)))
    dest, source = child(old, 'cellXfs'), child(new, 'cellXfs')
    styles = {}
    for i, item in enumerate(source):
        copied = deepcopy(item)
        for style_attr, kind in (('fontId', 'fonts'), ('fillId', 'fills'), ('borderId', 'borders')):
            copied.set(style_attr, str(maps[kind][int(copied.get(style_attr, '0'))]))
        num = int(copied.get('numFmtId', '0'))
        copied.set('numFmtId', str(numbers.get(num, num)))
        copied.set('xfId', '0')
        styles[i] = len(dest)
        dest.append(copied)
    dest.set('count', str(len(dest)))
    return serialize(old, old_data), styles


def append_workbook(path, additions):
    """Merge new cousin cells/images without resaving the original workbook."""
    source = BytesIO()
    additions.save(source)
    with zipfile.ZipFile(source) as archive:
        new = {name: archive.read(name) for name in archive.namelist()}
    with zipfile.ZipFile(path) as archive:
        old = {name: archive.read(name) for name in archive.namelist()}
    old['xl/styles.xml'], styles = merge_styles(old['xl/styles.xml'], new['xl/styles.xml'])
    old_sheets, new_sheets = sheets(old), sheets(new)
    content = ET.fromstring(old['[Content_Types].xml'])
    if not any(item.get('Extension') == 'png' for item in content):
        ET.SubElement(content, q('Default', C), Extension='png', ContentType='image/png')
    for name, part in new_sheets.items():
        target = old_sheets[name]
        root, extra = ET.fromstring(old[target]), ET.fromstring(new[part])
        data = child(root, 'sheetData')
        occupied = {row.get('r'): row for row in data}
        for row in child(extra, 'sheetData'):
            destination = occupied.get(row.get('r'))
            existing_cells = {cell.get('r') for cell in destination} if destination is not None else set()
            for cell in row:
                if cell.get('r') in existing_cells:
                    raise ValueError('Cousin append would overwrite an existing worksheet cell: '+attr(cell, 'r'))
                if 's' in cell.attrib:
                    cell.set('s', str(styles[int(attr(cell, 's'))]))
            if destination is None:
                data.append(deepcopy(row))
            else:
                for key, value in row.attrib.items():
                    if key not in destination.attrib:
                        destination.set(key, value)
                for cell in row:
                    destination.append(deepcopy(cell))
                destination[:] = sorted(destination, key=lambda c: column_index_from_string(re.sub(r'\d', '', attr(c, 'r'))))
        data[:] = sorted(data, key=lambda row: int(attr(row, 'r')))
        dimension = root.find(q('dimension'))
        if dimension is not None:
            # Preserve old extents; graphics may share rows with left-hand tables.
            old_end = attr(dimension, 'ref').split(':')[-1]
            new_end = attr(child(extra, 'dimension'), 'ref').split(':')[-1]
            col = max(column_index_from_string(re.sub(r'\d', '', x)) for x in (old_end, new_end))
            last = max(int(re.sub(r'\D', '', x)) for x in (old_end, new_end))
            dimension.set('ref', 'A1:%s%s' % (get_column_letter(col), last))
        extra_drawing = extra.find(q('drawing'))
        if extra_drawing is not None:
            new_rels = ET.fromstring(new[relations(part)])
            new_target = next(r.get('Target') for r in new_rels if r.get('Id') == extra_drawing.get(q('id', R)))
            src_drawing = resolve(part, new_target)
            src_rels = {r.get('Id'): resolve(src_drawing, r.get('Target'))
                        for r in ET.fromstring(new[relations(src_drawing)])}
            drawing = root.find(q('drawing'))
            sheet_rels = ET.fromstring(old[relations(target)]) if relations(target) in old else ET.Element(q('Relationships', P))
            if drawing is None:
                dest_drawing = 'xl/drawings/vp_%s.xml' % uuid4().hex
                rid = 'vp_'+uuid4().hex
                ET.SubElement(sheet_rels, q('Relationship', P), Id=rid, Type=R+'/drawing', Target='/'+dest_drawing)
                ET.SubElement(root, q('drawing'), {q('id', R): rid})
                dest_root, dest_rels = ET.Element(q('wsDr', D)), ET.Element(q('Relationships', P))
                ET.SubElement(content, q('Override', C), PartName='/'+dest_drawing,
                              ContentType='application/vnd.openxmlformats-officedocument.drawing+xml')
            else:
                dest_drawing = resolve(target, next(r.get('Target') for r in sheet_rels if r.get('Id') == drawing.get(q('id', R))))
                dest_root = ET.fromstring(old[dest_drawing])
                dest_rels = ET.fromstring(old[relations(dest_drawing)])
            for anchor in ET.fromstring(new[src_drawing]):
                for blip in anchor.iter('{http://schemas.openxmlformats.org/drawingml/2006/main}blip'):
                    original = src_rels[blip.get(q('embed', R))]
                    image = 'xl/media/vp_%s.png' % uuid4().hex
                    old[image] = new[original]
                    rid = 'vp_'+uuid4().hex
                    blip.set(q('embed', R), rid)
                    ET.SubElement(dest_rels, q('Relationship', P), Id=rid, Type=R+'/image', Target='/'+image)
                for properties in anchor.iter(q('cNvPr', D)):
                    properties.set('id', str(1+max([0]+[int(n.get('id', '0')) for n in dest_root.iter(q('cNvPr', D))])))
                dest_root.append(anchor)
            old[dest_drawing] = serialize(dest_root, old.get(dest_drawing, b''))
            old[relations(dest_drawing)] = serialize(dest_rels, old.get(relations(dest_drawing), b''))
            old[relations(target)] = serialize(sheet_rels, old.get(relations(target), b''))
        old[target] = serialize(root, old[target])
    old['[Content_Types].xml'] = serialize(content, old['[Content_Types].xml'])
    write_archive(path, old)


def write_archive(path, parts):
    path = Path(path)
    handle, staged = tempfile.mkstemp(prefix='.vp-', suffix='.xlsx', dir=path.parent)
    os.close(handle)
    try:
        with zipfile.ZipFile(staged, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for name, value in parts.items():
                archive.writestr(name, value)
        with zipfile.ZipFile(staged) as archive:
            if archive.testzip() is not None:
                raise ValueError('Staged workbook failed its ZIP integrity check')
        os.replace(staged, path)
    finally:
        if os.path.exists(staged):
            os.unlink(staged)
