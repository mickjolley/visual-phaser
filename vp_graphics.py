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


def display_mode(selection):
    """Resolve the config without treating the nonempty string 'lmo' as True."""
    if selection is True:
        return 'cm'
    if selection is False:
        return 'bp'
    if selection == 'lmo':
        return 'lmo'
    raise ValueError("LINEAR_CHROMOSOME must be True, False or 'lmo'")


def coordinate(bp, layout):
    if layout['mode'] == 'cm':
        return np.interp(bp, layout['map_bp'], layout['map_cm'])
    if layout['mode'] == 'lmo':
        return np.interp(bp, layout['marker_bp'], np.arange(len(layout['marker_bp'])))
    return np.asarray(bp, dtype=float)


def inverse_coordinate(value, layout):
    if layout['mode'] == 'cm':
        return np.interp(value, layout['map_cm'], layout['map_bp'])
    if layout['mode'] == 'lmo':
        return np.interp(value, np.arange(len(layout['marker_bp'])), layout['marker_bp'])
    return np.asarray(value, dtype=float)


def display_position(bp, layout):
    value = float(coordinate(bp, layout)) if layout['mode'] == 'cm' else float(bp)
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


def make_layout(end, rp_bp, width, linear_cm, map_bp, map_cm, siblings, start=0,
                marker_positions=None):
    if end <= 0 or not math.isfinite(width) or width <= 0:
        raise ValueError('Chromosome length and display width must be positive')
    if not 0 <= start < end:
        raise ValueError('Graphic start must precede the chromosome end')
    mode = display_mode(linear_cm)
    bp, cm = np.asarray(map_bp), np.asarray(map_cm)
    if mode == 'cm' and (len(bp) < 2 or len(bp) != len(cm)
                      or not np.isfinite(bp).all() or not np.isfinite(cm).all()
                      or (np.diff(bp) <= 0).any() or (np.diff(cm) < 0).any()
                      or cm[-1] <= cm[0]):
        raise ValueError('cM-linear graphics require an increasing genetic map')
    layout = {'version': 1, 'mode': mode, 'start': int(start), 'end': int(end),
              'map_bp': bp.tolist() if mode == 'cm' else [],
              'map_cm': cm.tolist() if mode == 'cm' else [], 'siblings': list(siblings)}
    if mode == 'lmo':
        markers = np.asarray(marker_positions, dtype=float)
        if markers.ndim != 1 or not np.isfinite(markers).all():
            raise ValueError('Legacy marker-order graphics require finite marker positions')
        markers = np.unique(markers[(markers >= start) & (markers <= end)])
        if len(markers) < 2:
            raise ValueError('Legacy marker-order graphics require at least two distinct markers')
        # Every distinct master-table position occupies one step. Virtual end
        # boundaries occupy at most one additional step, rather than Mb of grey.
        layout['marker_bp'] = np.unique(np.r_[start, markers, end]).tolist()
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
            point = int(round(float(inverse_coordinate(value, layout))))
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
    bp = inverse_coordinate(ca+fraction*(cb-ca), layout)
    return np.where(cb > ca, np.clip(bp, a, b), a+fraction*(b-a))


def aggregate_snp_colors(positions, states, layout, sampled_colors):
    """Keep observed SNP evidence that falls between pixel-center samples.

    Geometry uses the selected BP/cM/marker axis. As in the original SNP-bin
    plot, an observed mismatch takes priority over matching calls in its bin.
    A red pixel is evidence of a mismatch, not a called NIR segment or RP.
    Pixel-center colors supply continuity only where no marker occupies a bin.
    """
    colors = np.asarray(sampled_colors, dtype=object).copy()
    positions, states = np.asarray(positions), np.asarray(states)
    inside = ((positions >= layout.get('start', 0)) & (positions < layout['end']))
    if not inside.any():
        return colors
    indices = np.floor(x_position(positions[inside], layout)).astype(np.int64)
    indices = np.clip(indices, 0, len(colors)-1)
    priority = {'grey': 0, 'limegreen': 1, 'yellow': 2, 'crimson': 3}
    values = np.array([priority.get(state, 0) for state in states[inside]], dtype=np.int8)
    maxima = np.full(len(colors), -1, dtype=np.int8)
    np.maximum.at(maxima, indices, values)
    for name, value in priority.items():
        colors[maxima == value] = name
    return colors


def paint_inferred_hir(image, layout, intervals):
    """Show inferred sharing in the lower band without erasing observed evidence.

    Only black lower-band pixels become blue. The SNP band, accepted FIR/HIR,
    and grey missing coverage stay unchanged. Callers select which inferred
    intervals have sufficiently unambiguous support for display.
    """
    output = np.asarray(image).copy()
    if (output.ndim != 3 or output.shape[0] <= 20 or output.shape[2] != 3
            or output.shape[1] != layout['pixels'][-1]):
        raise ValueError('Inferred HIR requires an RGB chromosome image matching the saved layout')
    for start, end in intervals:
        if not math.isfinite(start) or not math.isfinite(end) or end <= start:
            raise ValueError('Inferred HIR intervals must have finite increasing endpoints')
        if end <= layout.get('start', 0) or start >= layout['end']:
            continue
        a = max(0, min(output.shape[1], int(x_position(max(start, layout.get('start', 0)), layout))))
        b = max(a, min(output.shape[1], int(math.ceil(float(x_position(min(end, layout['end']), layout))))))
        band = output[20:, a:b]
        band[np.all(band == (0, 0, 0), axis=2)] = (0, 0, 255)
    return output


def render_inferred_band(image, layout, intervals, pair):
    """Render the whole lower band from one joint inheritance path.

    Keeping old blue/orange underneath new inferred states can create a joint
    state that neither source contains. All covered lower-band colors therefore
    come from the selected path. Observed SNP pixels and coverage grey survive.
    Pixel centers use a common genomic axis for every comparison.
    """
    from vp_recombination import inheritance_consistent
    output = np.asarray(image).copy()
    if (output.ndim != 3 or output.shape[0] <= 20 or output.shape[2] != 3
            or output.shape[1] != layout['pixels'][-1]):
        raise ValueError('Joint display requires an RGB image matching the saved layout')
    if not intervals:
        raise ValueError('Joint display requires an inheritance path')
    values = {'NIR': 0, 'HIR': 1, 'FIR': 2, 'UNKNOWN': None}
    colors = {'NIR': (0, 0, 0), 'HIR': (0, 0, 255),
              'FIR': (255, 165, 0), 'UNKNOWN': (128, 128, 128)}
    previous = None
    for interval in intervals:
        start, end = interval['start_bp'], interval['end_bp']
        if (not math.isfinite(start) or not math.isfinite(end) or end <= start
                or (previous is not None and start != previous)):
            raise ValueError('Joint display intervals must be ordered, contiguous and nonempty')
        previous = end
        observations = {tuple(name.split('-')): values[state]
                        for name, state in interval['pair_states'].items()}
        if not inheritance_consistent(observations, layout['siblings']):
            raise ValueError('Cannot display an inconsistent joint inheritance interval')
        if pair not in interval['pair_states']:
            raise ValueError('Joint inheritance path has no state for '+pair)
    points = pixel_positions(layout)
    index = np.searchsorted([row['start_bp'] for row in intervals], points, side='right')-1
    valid = (index >= 0) & (points < intervals[-1]['end_bp'])
    band = output[20:]
    covered = ~np.all(band == (128, 128, 128), axis=2)
    states = np.full(len(points), 'UNKNOWN', dtype=object)
    selected = np.array([row['pair_states'][pair] for row in intervals], dtype=object)
    states[valid] = selected[index[valid]]
    if np.any(np.any(covered, axis=0) & (states == 'UNKNOWN')):
        raise ValueError('Joint path does not explain all covered pixels; refusing to hide them as grey')
    for state, color in colors.items():
        band[covered & (states == state)[None, :]] = color
    return output


def audit_rendered_inheritance(images, layout):
    """Check every displayed lower-band pixel against full-sibling inheritance.

    This checks rendered RGB data, not the intended inference JSON. Coverage
    grey is unknown. Every sibling comparison must be present and aligned.
    """
    from itertools import combinations
    from vp_recombination import inheritance_consistent
    siblings = layout['siblings']
    pairs = [a+'-'+b for a, b in combinations(siblings, 2)]
    if set(images) != set(pairs):
        raise ValueError('Rendered joint audit requires every sibling comparison')
    colors = {(0, 0, 0): 0, (0, 0, 255): 1, (255, 165, 0): 2, (128, 128, 128): -1}
    states = []
    for pair in pairs:
        image = np.asarray(images[pair])
        if (image.ndim != 3 or image.shape[0] <= 20 or image.shape[2] != 3
                or image.shape[1] != layout['pixels'][-1]):
            raise ValueError('Rendered joint audit found misaligned graphics')
        if not np.all(image[20:] == image[20]):
            raise ValueError('Rendered segment band has inconsistent colors within a column')
        column_states = np.full(image.shape[1], -2, dtype=np.int8)
        for rgb, value in colors.items():
            column_states[np.all(image[20] == rgb, axis=1)] = value
        if np.any(column_states == -2):
            raise ValueError('Rendered segment band has an unrecognized color')
        states.append(column_states)
    columns = np.array(states).T
    patterns, counts = np.unique(columns, axis=0, return_counts=True)
    invalid = []
    for pattern, count in zip(patterns, counts):
        observations = {tuple(pair.split('-')): (int(value) if value >= 0 else None)
                        for pair, value in zip(pairs, pattern)}
        if not inheritance_consistent(observations, siblings):
            invalid.append(dict(pair_states={pair: ('UNKNOWN' if value < 0 else
                ('NIR', 'HIR', 'FIR')[value]) for pair, value in zip(pairs, pattern)}, pixels=int(count)))
    return dict(pixels_checked=len(columns), patterns_checked=len(patterns),
                inconsistent_pixels=sum(item['pixels'] for item in invalid),
                all_hir_pixels=int(np.count_nonzero(np.all(columns == 1, axis=1))) if len(siblings) >= 3 else 0,
                inconsistent_patterns=invalid)


def chromosome_image(positions, states, hir, fir, layout, path, coverage=None, inferred_hir=None):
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
    colors = aggregate_snp_colors(positions, states, layout, colors)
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
    if inferred_hir is not None:
        image = paint_inferred_hir(image, layout, inferred_hir)
    Image.fromarray(image).save(path)


def scale_image(layout, path):
    pixels = layout['pixels'][-1]
    image = Image.new('RGB', (pixels, 35), 'white')
    draw, font = ImageDraw.Draw(image), ImageFont.load_default()
    if layout['mode'] == 'lmo':
        # Tick positions follow marker order; their labels are physical Mb.
        # Unequal Mb increments expose the non-linear physical scale.
        draw.line((0, 32, pixels-1, 32), fill='black')
        for x in range(0, pixels, 20):
            major = x % 100 == 0
            draw.line((x, 24 if major else 29, x, 34), fill='black')
            if major:
                value = np.interp(x, layout['pixels'], coordinate(layout['boundaries'], layout))
                bp = float(inverse_coordinate(value, layout))
                label = '%g' % (bp/1000000)
                size = draw.textbbox((0, 0), label, font=font)[2]
                draw.text((max(0, min(pixels-size, x-size/2)), 4), label, fill='black', font=font)
        image.save(path)
        return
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
        if layout['mode'] == 'lmo':
            ws['G1'] = 'Scale (Mb, LMO)'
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
