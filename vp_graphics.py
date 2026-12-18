"""Shared genomic geometry for worksheet columns, chromosome tracks and rulers.

Adapted from the continuous renderer in the Visual Phaser new_dev_rjs fork.
Uses the existing Pillow/openpyxl dependencies; no Excel automation is required.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from openpyxl.drawing.image import Image as XLImage
from openpyxl.comments import Comment
from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, TwoCellAnchor
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter


def coordinate(bp, layout):
    if layout['mode'] == 'cm':
        return np.interp(bp, layout['map_bp'], layout['map_cm'])
    return np.asarray(bp, dtype=float)


def display_position(bp, layout):
    value = float(coordinate(bp, layout))
    return round(value if layout['mode'] == 'cm' else value / 1000000, 6)


def column_pixels(width):
    """OOXML column width in pixels for the workbook's Calibri 11 Normal font."""
    return int((256 * width + 18) / 256 * 7)


def first_covered_position(tracks):
    """Shared display origin: earliest covered interval in any sibling track."""
    starts = []
    for _, positions, states, _, _, coverage in tracks:
        if coverage is None:
            positions = np.asarray(positions)
            observed = np.asarray(states) != 'grey'
        else:
            positions, observed = (np.asarray(values) for values in coverage)
        if len(positions) < 2:
            continue
        covered = (observed[:-1] & observed[1:] & (np.diff(positions) <= 1000000)
                   & (np.diff(positions) > 0))
        if covered.any():
            starts.append(int(positions[:-1][covered][0]))
    return min(starts) if starts else 0


def make_layout(end, rp_bp, width, linear_cm, map_bp, map_cm, siblings, start=0):
    if end <= 0 or not math.isfinite(width) or width <= 0:
        raise ValueError('Chromosome length and display width must be positive')
    if not 0 <= start < end:
        raise ValueError('Graphic start must precede the chromosome end')
    bp, cm = np.asarray(map_bp), np.asarray(map_cm)
    if linear_cm and (len(bp) < 2 or len(bp) != len(cm)
                      or not np.isfinite(bp).all() or not np.isfinite(cm).all()
                      or (np.diff(bp) <= 0).any() or (np.diff(cm) < 0).any()
                      or cm[-1] <= cm[0]):
        raise ValueError('cM-linear graphics require an increasing genetic map')
    layout = {'version': 1, 'mode': 'cm' if linear_cm else 'bp', 'start': int(start), 'end': int(end),
              'map_bp': bp.tolist() if linear_cm else [],
              'map_cm': cm.tolist() if linear_cm else [], 'siblings': list(siblings)}
    rps = sorted({int(p) for p in rp_bp if start < p < end})
    edges = [int(start)] + rps + [int(end)]
    lo, hi = float(coordinate(start, layout)), float(coordinate(end, layout))
    if hi <= lo:
        raise ValueError('Graphic interval must span a positive mapped distance')
    # Split very wide blocks to respect Excel's 255-character column limit.
    # The extra display columns do not create extra RP candidates or labels.
    boundaries = [int(start)]
    for a, b in zip(edges, edges[1:]):
        ca, cb = float(coordinate(a, layout)), float(coordinate(b, layout))
        count = max(1, math.ceil((cb-ca)/(hi-lo) * width / 1700))
        for value in np.linspace(ca, cb, count+1)[1:-1]:
            point = int(round(np.interp(value, cm, bp))) if linear_cm else int(round(value))
            if boundaries[-1] < point < b:
                boundaries.append(point)
        boundaries.append(b)
    if len(boundaries) > 16377:
        raise ValueError('Graphic layout exceeds the available Excel columns')
    widths, pixels = [], [0]
    for point in boundaries[1:]:
        target = round((float(coordinate(point, layout))-lo)/(hi-lo) * width)
        size = max(1, target-pixels[-1])
        units = max(1, math.ceil(size*256/7-18))
        value = units/256
        if value > 255:
            raise ValueError('Graphic column exceeds Excel width limit')
        widths.append(value)
        pixels.append(pixels[-1]+column_pixels(value))
    layout.update(boundaries=boundaries, widths=widths, pixels=pixels, rps=rps)
    return layout


def x_position(bp, layout):
    boundaries, points = np.asarray(layout['boundaries']), np.asarray(layout['pixels'])
    index = np.clip(np.searchsorted(boundaries, bp, side='right')-1, 0, len(boundaries)-2)
    a, b = boundaries[index], boundaries[index+1]
    ca, cb, value = coordinate(a, layout), coordinate(b, layout), coordinate(bp, layout)
    span = cb-ca
    fraction = np.divide(value-ca, span, out=np.asarray((bp-a)/(b-a), dtype=float), where=span > 0)
    return points[index]+fraction*(points[index+1]-points[index])


def pixel_positions(layout):
    points, boundaries = np.asarray(layout['pixels']), np.asarray(layout['boundaries'])
    x = np.arange(points[-1])+.5
    index = np.clip(np.searchsorted(points, x, side='right')-1, 0, len(boundaries)-2)
    fraction = (x-points[index])/(points[index+1]-points[index])
    a, b = boundaries[index], boundaries[index+1]
    if layout['mode'] == 'bp':
        return a+fraction*(b-a)
    ca, cb = coordinate(a, layout), coordinate(b, layout)
    bp = np.interp(ca+fraction*(cb-ca), layout['map_cm'], layout['map_bp'])
    return np.where(cb > ca, np.clip(bp, a, b), a+fraction*(b-a))


def chromosome_image(positions, states, hir, fir, layout, path, coverage=None):
    """Rasterize continuous intervals at display resolution, not one shape/SNP."""
    positions, states = np.asarray(positions), np.asarray(states)
    bp = pixel_positions(layout)
    colors = np.full(len(bp), 'grey', dtype=object)
    valid = np.zeros(len(bp), dtype=bool)
    if len(positions) > 1:
        index = np.clip(np.searchsorted(positions, bp, side='right')-1, 0, len(positions)-2)
        valid = ((bp >= positions[0]) & (bp < positions[-1])
                 & (positions[index+1]-positions[index] <= 1000000)
                 & (states[index] != 'grey') & (states[index+1] != 'grey'))
        colors[valid] = states[index[valid]]
    covered = valid.copy()
    if coverage is not None:
        raw_positions, observed = (np.asarray(values) for values in coverage)
        covered[:] = False
        if len(raw_positions) > 1:
            raw_index = np.clip(np.searchsorted(raw_positions, bp, side='right')-1,
                                0, len(raw_positions)-2)
            covered = (valid & (bp >= raw_positions[0]) & (bp < raw_positions[-1])
                       & (raw_positions[raw_index+1]-raw_positions[raw_index] <= 1000000)
                       & observed[raw_index] & observed[raw_index+1])
    palette = {'grey': (128, 128, 128), 'crimson': (220, 20, 60),
               'yellow': (255, 255, 0), 'limegreen': (50, 205, 50)}
    image = np.zeros((35, len(bp), 3), dtype=np.uint8)
    for name, rgb in palette.items():
        image[:20, colors == name] = rgb
    image[20:] = (128, 128, 128)
    image[20:, covered] = (0, 0, 0)
    for table, rgb in ((hir, (0, 0, 255)), (fir, (255, 165, 0))):
        if table.empty:
            continue
        for start, end in table.loc[:, ['Start Mb', 'Finish Mb']].itertuples(index=False, name=None):
            a = max(0, min(len(bp), int(x_position(start, layout))))
            b = max(a, min(len(bp), int(math.ceil(float(x_position(end, layout))))))
            image[20:, a:b] = rgb
    image[20:, ~covered] = (128, 128, 128)
    Image.fromarray(image).save(path)


def scale_image(layout, path):
    pixels = layout['pixels'][-1]
    image = Image.new('RGB', (pixels, 35), 'white')
    draw, font = ImageDraw.Draw(image), ImageFont.load_default()
    start = float(coordinate(layout['boundaries'][0], layout))
    end = float(coordinate(layout['end'], layout))
    target = (end-start)/max(2, pixels//100)
    power = 10**math.floor(math.log10(target))
    major = next(n*power for n in (1, 2, 5, 10) if n*power >= target)
    minor = major/5
    draw.line((0, 32, pixels-1, 32), fill='black')
    for i in range(math.ceil(start/minor), math.floor(end/minor)+1):
        value = i*minor
        bp = float(np.interp(value, layout['map_cm'], layout['map_bp'])) if layout['mode'] == 'cm' else value
        x = min(pixels-1, round(float(x_position(bp, layout))))
        is_major = i % 5 == 0
        draw.line((x, 24 if is_major else 29, x, 34), fill='black')
        if is_major:
            label = '%g' % (value if layout['mode'] == 'cm' else value/1000000)
            size = draw.textbbox((0, 0), label, font=font)[2]
            draw.text((max(0, min(pixels-size, x-size/2)), 4), label, fill='black', font=font)
    image.save(path)


def set_columns(ws, layout, scale_on):
    unit = 'cM' if layout['mode'] == 'cm' else 'Mb'
    for i, width in enumerate(layout['widths'], 8):
        ws.column_dimensions[get_column_letter(i)].width = width
    if scale_on:
        ws['G1'], ws['G2'] = 'Scale (%s)' % unit, 'RP position (%s)' % unit
        ws.column_dimensions['G'].width = max(ws.column_dimensions['G'].width, len(ws['G2'].value)+2)
        for bp in [layout['boundaries'][0]]+layout['rps']+[layout['end']]:
            col = 8+layout['boundaries'].index(bp)
            cell = ws.cell(2, col, display_position(bp, layout))
            cell.alignment = Alignment(horizontal='left')
    return 8+len(layout['widths'])


def add_image(ws, path, row, layout):
    ws.row_dimensions[row].height = 26.25
    image = XLImage(path)
    image.anchor = TwoCellAnchor(editAs='twoCell',
        _from=AnchorMarker(col=7, row=row-1),
        to=AnchorMarker(col=7+len(layout['widths']), row=row))
    ws.add_image(image)


def add_rp_labels(ws, layout, labels, siblings, decisions=None):
    # Preserve the upstream manual-row layout and RP label convention.
    row = max((r for r in range(1, ws.max_row+1) if ws.cell(r, 7).value is not None), default=0)+3
    width_row = row+len(siblings)*3
    ws.cell(width_row, 7, 'Column Width')
    for i, pixels in enumerate(np.diff(layout['pixels']), 8):
        ws.cell(width_row, i, int(pixels)).alignment = Alignment(horizontal='center')
    for bp, label in labels.items():
        if not label:
            continue
        col = 7+layout['boundaries'].index(bp)
        cell = ws.cell(row, col, label)
        cell.alignment, cell.font = Alignment(horizontal='right'), Font(bold=True)
        notes = [item for item in (decisions or [])
                 if item.get('status') == 'retained' and item['position_bp'] == bp]
        if notes:
            text = []
            for item in notes:
                text.append('Assignment basis: ' + item['assignment_basis'])
                text.extend(item['unresolved'])
            cell.comment = Comment('\n'.join(text), 'Visual Phaser')
