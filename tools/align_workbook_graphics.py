"""Align the four top Visual Phaser pictures to the final row-11 column.

Uses only the Python standard library. Edits drawing anchors directly inside
the XLSX package, preserving cells, styles, image bytes and other drawings.
Run with --help for output-copy, in-place/backup and sheet selection options.
"""
from __future__ import annotations

import argparse
from copy import copy
from datetime import datetime
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import posixpath
import re
import shutil
import tempfile
from zipfile import BadZipFile, ZipFile
import xml.etree.ElementTree as ET


NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
      'd': 'http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing',
      'a': 'http://schemas.openxmlformats.org/drawingml/2006/main'}
RID = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
EMU_PER_POINT = 12700
EMU_PER_PIXEL = 9525
ANCHORS = re.compile(
    r'<(?P<p>(?:[\w.-]+:)?)(?P<kind>oneCellAnchor|twoCellAnchor)\b[^>]*>'
    r'.*?</(?P=p)(?P=kind)\s*>', re.S)


def element(parent: ET.Element, path: str) -> ET.Element:
    found = parent.find(path, NS)
    if found is None:
        raise ValueError(f'Missing workbook XML element: {path}')
    return found


def text_value(parent: ET.Element, path: str) -> str:
    value = element(parent, path).text
    if value is None:
        raise ValueError(f'Empty workbook XML element: {path}')
    return value


def resolve_part(base, target):
    return target.lstrip('/') if target.startswith('/') else posixpath.normpath(
        posixpath.dirname(base)+'/'+target)


def column_number(cell):
    letters = re.match(r'[A-Z]+', cell)
    if letters is None:
        raise ValueError(f'Invalid cell reference: {cell}')
    number = 0
    for letter in letters[0]:
        number = number*26 + ord(letter)-64
    return number


def row_heights(sheet):
    fmt = sheet.find('m:sheetFormatPr', NS)
    default = round(float(fmt.get('defaultRowHeight', 15) if fmt is not None else 15)*EMU_PER_POINT)
    heights = {int(row.get('r'))-1:
               (0 if row.get('hidden') == '1' else round(float(row.get('ht', default/EMU_PER_POINT))*EMU_PER_POINT))
               for row in sheet.findall('m:sheetData/m:row', NS)}
    if default <= 0:
        raise ValueError('Default row height must be positive')
    return default, heights


def ending_row(sheet, row, offset, height):
    default, heights = row_heights(sheet)
    remaining = offset+height
    while row < 1048576:
        size = heights.get(row, default)
        if remaining < size:
            return row, remaining
        remaining -= size
        row += 1
    raise ValueError('Picture extends beyond the worksheet')


def column_width(sheet, index):
    col = next((c for c in sheet.findall('m:cols/m:col', NS)
                if int(c.get('min')) <= index <= int(c.get('max'))), None)
    if col is not None and col.get('hidden') == '1':
        return 0
    fmt = sheet.find('m:sheetFormatPr', NS)
    default = fmt.get('defaultColWidth', 8.43) if fmt is not None else 8.43
    width = float(col.get('width', default) if col is not None else default)
    # Cached transform estimate for Calibri 11. Cell anchors, rather than this
    # estimate, establish the right endpoint in Excel and LibreOffice.
    return math.floor(((256*width + math.floor(128/7))/256)*7)*EMU_PER_PIXEL


def prepare_drawing(data, sheet, reference_row):
    text = data.decode('utf-8')
    root = ET.fromstring(text)
    anchors = [a for a in root if a.tag in (f"{{{NS['d']}}}oneCellAnchor", f"{{{NS['d']}}}twoCellAnchor")]
    blocks = list(ANCHORS.finditer(text))
    if len(anchors) != len(blocks):
        raise ValueError('Unsupported drawing XML anchor layout')
    selected = [(a, b) for a, b in zip(anchors, blocks)
                if a.find('d:pic', NS) is not None
                and int(text_value(a, 'd:from/d:row')) < 8
                and int(text_value(a, 'd:from/d:col')) >= 7]
    if not selected:
        return data, None
    if len(selected) != 4:
        raise ValueError(f'Expected four top pictures starting at column H or later; found {len(selected)}')
    row = next((r for r in sheet.findall('m:sheetData/m:row', NS)
                if int(r.get('r')) == reference_row), None)
    populated = [] if row is None else [c for c in row if column_number(c.get('r')) >= 8
        and any(c.find('m:'+tag, NS) is not None for tag in ('v', 'is', 'f'))]
    if not populated:
        raise ValueError(f'No populated graphic-band cell in row {reference_row}, column H onward')
    final_cell = max(populated, key=lambda c: column_number(c.get('r')))
    last = column_number(final_cell.get('r'))
    patches = []
    for anchor, block in selected:
        start = element(anchor, 'd:from')
        start_col = int(text_value(start, 'd:col'))
        offset = int(text_value(start, 'd:colOff'))
        width = sum(column_width(sheet, c) for c in range(start_col+1, last+1))-offset
        if width <= 0:
            raise ValueError('Reference endpoint is not to the right of a selected picture')
        prefix = block['p']
        q = re.escape(prefix)
        body = block[0]
        if anchor.tag.endswith('}oneCellAnchor'):
            extent = element(anchor, 'd:ext')
            end_row, end_offset = ending_row(sheet,
                int(text_value(start, 'd:row')),
                int(text_value(start, 'd:rowOff')), int(extent.attrib['cy']))
            body = re.sub(r'^<'+q+r'oneCellAnchor\b[^>]*>',
                          f'<{prefix}twoCellAnchor editAs="twoCell">', body, count=1)
            body = re.sub(r'</'+q+r'oneCellAnchor\s*>$', f'</{prefix}twoCellAnchor>', body)
            location = r'<'+q+r'ext\b[^>]*/>'
        else:
            end_row = int(text_value(anchor, 'd:to/d:row'))
            end_offset = int(text_value(anchor, 'd:to/d:rowOff'))
            body = re.sub(r'^<'+q+r'twoCellAnchor\b[^>]*>',
                          f'<{prefix}twoCellAnchor editAs="twoCell">', body, count=1)
            location = r'<'+q+r'to\b[^>]*>.*?</'+q+r'to\s*>'
        to = (f'<{prefix}to><{prefix}col>{last}</{prefix}col><{prefix}colOff>0</{prefix}colOff>'
              f'<{prefix}row>{end_row}</{prefix}row><{prefix}rowOff>{end_offset}</{prefix}rowOff></{prefix}to>')
        body, count = re.subn(location, lambda _: to, body, count=1, flags=re.S)
        if count != 1:
            raise ValueError('Cannot replace picture endpoint')
        # Update an optional cached shape width, preserving its height. Locate
        # it by its namespace-qualified element, independent of prefix spelling.
        xfrm = anchor.find('d:pic/d:spPr/a:xfrm', NS)
        if xfrm is not None:
            transform = re.search(r'<(?P<a>(?:[\w.-]+:)?)xfrm\b[^>]*>.*?</(?P=a)xfrm\s*>', body, re.S)
            if transform is None:
                raise ValueError('Cannot locate cached picture transform')
            transform_text, count = re.subn(r'(\bcx\s*=\s*[\'"])[0-9]+([\'"])',
                lambda m: m[1]+str(width)+m[2], transform[0], count=1)
            if count:
                body = body[:transform.start()]+transform_text+body[transform.end():]
        patches.append((block.start(), block.end(), body))
    for lo, hi, replacement in reversed(patches):
        text = text[:lo]+replacement+text[hi:]
    ET.fromstring(text)
    return text.encode('utf-8'), {'reference_cell': final_cell.get('r'), 'pictures': 4}


def align_workbook(source_path, output_path=None, *, in_place=False, reference_row=11, sheets=None, dry_run=False):
    source_path = Path(source_path).resolve()
    if in_place and output_path is not None:
        raise ValueError('Choose either --output or --in-place')
    if not 1 <= reference_row <= 1048576:
        raise ValueError('Reference row is outside the worksheet')
    output_path = source_path if in_place else Path(output_path).resolve() if output_path else source_path.with_name(source_path.stem+'_aligned.xlsx')
    if not in_place and (output_path == source_path or output_path.exists()):
        raise FileExistsError('Output already exists or is the input; choose a new output or --in-place')
    fingerprint = sha256(source_path.read_bytes()).hexdigest()
    changes, results = {}, []
    with ZipFile(source_path) as source:
        wb = ET.fromstring(source.read('xl/workbook.xml'))
        rels = {r.get('Id'): r.get('Target') for r in ET.fromstring(source.read('xl/_rels/workbook.xml.rels'))}
        names = {s.attrib['name'] for s in element(wb, 'm:sheets')}
        if sheets and set(sheets)-names:
            raise ValueError('Unknown sheets: '+', '.join(sorted(set(sheets)-names)))
        for sh in element(wb, 'm:sheets'):
            name = sh.get('name')
            if sheets and name not in sheets:
                continue
            sheet_path = resolve_part('xl/workbook.xml', rels[sh.get(RID)])
            sheet = ET.fromstring(source.read(sheet_path))
            drawing = sheet.find('m:drawing', NS)
            if drawing is None:
                continue
            rel_path = posixpath.dirname(sheet_path)+'/_rels/'+posixpath.basename(sheet_path)+'.rels'
            target = next(r.get('Target') for r in ET.fromstring(source.read(rel_path)) if r.get('Id') == drawing.get(RID))
            drawing_path = resolve_part(sheet_path, target)
            if drawing_path in changes:
                raise ValueError('A drawing is shared by multiple selected sheets')
            updated, result = prepare_drawing(source.read(drawing_path), sheet, reference_row)
            if result:
                changes[drawing_path] = updated
                results.append({'sheet': name, **result})
        if not results:
            raise ValueError('No sheets with the four top Visual Phaser pictures found')
        report = {'source': str(source_path), 'output': str(output_path),
                  'pictures_aligned': sum(r['pictures'] for r in results), 'sheets': results,
                  'source_sha256': fingerprint, 'dry_run': dry_run}
        if dry_run:
            return report
        fd, tmp_name = tempfile.mkstemp(prefix='.align-graphics-', suffix='.xlsx', dir=output_path.parent)
        os.close(fd)
        temporary = Path(tmp_name)
        try:
            with ZipFile(temporary, 'w') as saved:
                saved.comment = source.comment
                for member in source.infolist():
                    # ZipFile mutates ZipInfo offsets while writing. Copy the
                    # metadata so verification can still read the original ZIP.
                    saved.writestr(copy(member), changes.get(member.filename, source.read(member.filename)))
            with ZipFile(temporary) as saved:
                if saved.testzip() is not None or saved.namelist() != source.namelist():
                    raise ValueError('Saved workbook package failed verification')
                for member in source.namelist():
                    expected = changes.get(member, source.read(member))
                    if saved.read(member) != expected:
                        raise ValueError(f'Saved workbook verification failed: {member}')
            if sha256(source_path.read_bytes()).hexdigest() != fingerprint:
                raise ValueError('Source changed during processing; output was not published')
            if not in_place:
                # Exclusive creation prevents overwriting another file even if
                # it appeared after the initial existence check.
                with output_path.open('xb') as dest, temporary.open('rb') as src:
                    try:
                        shutil.copyfileobj(src, dest)
                    except BaseException:
                        dest.close()
                        output_path.unlink(missing_ok=True)
                        raise
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
        finally:
            if not in_place:
                temporary.unlink(missing_ok=True)
    if in_place:
        # Close the input ZIP before replacing it on Windows. Retain the exact
        # original bytes in a uniquely named backup before publishing the result.
        try:
            if sha256(source_path.read_bytes()).hexdigest() != fingerprint:
                raise ValueError('Source changed before replacement')
            backup = source_path.with_name(source_path.stem+'.backup-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+source_path.suffix)
            with backup.open('xb') as dest, source_path.open('rb') as src:
                shutil.copyfileobj(src, dest)
            os.replace(temporary, source_path)
            report['backup'] = str(backup)
        finally:
            temporary.unlink(missing_ok=True)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workbook', type=Path)
    output = parser.add_mutually_exclusive_group()
    output.add_argument('-o', '--output', type=Path, help='New workbook path; default: INPUT_aligned.xlsx')
    output.add_argument('--in-place', action='store_true', help='Replace input after making a timestamped backup')
    parser.add_argument('--reference-row', type=int, default=11, help='Row containing the target final populated column (default: 11)')
    parser.add_argument('--sheet', action='append', help='Only process this sheet; repeat for multiple sheets')
    parser.add_argument('--dry-run', action='store_true', help='Show detected sheets/endpoints without writing')
    args = parser.parse_args(argv)
    try:
        result = align_workbook(args.workbook, args.output, in_place=args.in_place,
                                reference_row=args.reference_row, sheets=args.sheet, dry_run=args.dry_run)
    except (OSError, ValueError, KeyError, StopIteration, BadZipFile, ET.ParseError) as exc:
        parser.exit(1, f'Could not align graphics: {exc}\n')
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
