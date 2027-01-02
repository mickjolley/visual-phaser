"""Review-only chromosome XLSX exports using the existing correction evaluator."""
from dataclasses import dataclass, field
from pathlib import Path
import json
import re

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

try:
    from .workbook_refinement import CorrectionHypothesisEvaluator, font_confidence
except ImportError:
    from workbook_refinement import CorrectionHypothesisEvaluator, font_confidence


@dataclass
class ComparisonPlan:
    sheet: str
    tracks: tuple
    columns: list
    colors: dict
    reviews: list = field(default_factory=list)
    notes: list = field(default_factory=list)


def plan_comparison(view, layout, end, palette, cores, tables, markers, states,
                    result, prior, *, coordinate_review=False,
                    cousin_evidence=None, relative_evidence=None):
    """Capture display data and hard-anchor-constrained local search; no file I/O.

    Does not replace or change the normal diagnostic search, which may test
    anchor changes for review. Export scenarios always preserve black labels.
    """
    columns = []
    for col in range(layout.first_col, end + 1):
        cells = []
        for name, side, row in layout.tracks:
            cell = view.cell(row, col)
            cells.append(dict(value=cell.value, color=view.color(row, col),
                              anchor=bool(cell.value) and font_confidence(cell, view.theme) == 'high',
                              address='{}{}'.format(get_column_letter(col), row)))
        columns.append(dict(column=get_column_letter(col), rp=view.ws.cell(layout.rp_row, col).value, cells=cells))
    colors = ({palette.originals[label]: color for color, label in palette.labels.items()}
              if palette is not None else {})
    plan = ComparisonPlan(view.ws.title, tuple(layout.tracks), columns, colors)
    unsafe = {'LAYOUT_FALLBACK', 'SIBLING_SET_MISMATCH', 'SIBLING_LABEL_MISMATCH',
              'VERTICAL_PHASE_MERGE', 'PALETTE_LOW_CONFIDENCE', 'PALETTE_AMBIGUOUS',
              'COLOR_TEXT_MISMATCH', 'WRONG_PARENTAL_SIDE'}
    if palette is None or any(i.code in unsafe and i.sheet in ('', view.ws.title) for i in result.issues):
        plan.notes.append('Current assignments only: verify layout, palette and assignment text/fills before comparing named alternatives.')
    elif not 2 <= len(layout.names) <= CorrectionHypothesisEvaluator.MAX_SIBLINGS:
        plan.notes.append('Current assignments only: exact local comparison supports 2–6 siblings.')
    elif tables.problems:
        plan.notes.append('Current assignments only: numeric tables are malformed; repair them before comparison.')
    elif not cores:
        plan.notes.append('Current assignments only: no usable coordinate cores; supply or verify the coordinate map.')
    else:
        evaluator = CorrectionHypothesisEvaluator(view, layout, palette, cores, tables, markers,
                    states, result, prior, coordinate_review=coordinate_review,
                    cousin_evidence=cousin_evidence, relative_evidence=relative_evidence)
        for core in cores:
            try:
                review = evaluator.evaluate(core, ('comparison export',), lock_anchors=True)
            except ValueError as exc:
                plan.notes.append('{}: comparison skipped: {}'.format(get_column_letter(core.column), exc))
                continue
            # Verify every protected cell, including cells whose unresolved
            # text could not safely be interpreted as a named state.
            column = next(c for c in columns if c['column'] == review.column)
            for hypothesis in review.hypotheses:
                for state in hypothesis.states:
                    for i, cell in enumerate(column['cells']):
                        if cell['anchor'] and ((state >> i) & 1) != review.current[i]:
                            raise ValueError('Comparison would alter black anchor ' + cell['address'])
            plan.reviews.append(review)
    return plan


def _base(review):
    return next(h for h in review.hypotheses if h.family.startswith('H0'))


def _candidates(plan):
    candidates = [(r, h) for r in plan.reviews for h in r.hypotheses
                  if not h.family.startswith('H0') or h.changes]
    return sorted(candidates, key=lambda item: (item[1].metrics.cost - _base(item[0]).metrics.cost,
                                                item[0].start, item[1].family))


def _filter_candidates(candidates):
    """Limit worse-scoring display examples per chromosome, relative to H0."""
    increases = [h.metrics.cost - _base(r).metrics.cost for r, h in candidates]
    cutoff = 2 if any(delta < -1e-8 for delta in increases) else 5
    return [item for item, delta in zip(candidates, increases) if delta <= cutoff + 1e-8], cutoff


def _grid(plan, candidates):
    """One shared schematic grid, including every displayed internal switch."""
    by_column = {r.column: r for r in plan.reviews}
    cuts = {r.column: {r.start, r.end + 1} for r in plan.reviews}
    for review, hypothesis in candidates:
        for j in range(1, len(hypothesis.states)):
            if hypothesis.states[j] != hypothesis.states[j-1]:
                cuts[review.column].add(review.intervals[j][0])
    grid = []
    for column in plan.columns:
        review = by_column.get(column['column'])
        if review is None:
            intervals = [(None, None)]
        else:
            points = sorted(cuts[review.column])
            intervals = [(a, b-1) for a, b in zip(points, points[1:])]
        grid.append((column, intervals))
    return grid


def _put(sheet, row, column, value):
    cell = sheet.cell(row, column, value)
    if isinstance(value, str):
        cell.data_type = 's'
    return cell


def _span(sheet, row, start, end, value, *, color=None, anchor=False, changed=False):
    cell = _put(sheet, row, start, value)
    if start < end:
        sheet.merge_cells(start_row=row, start_column=start, end_row=row, end_column=end)
    cell.font = Font(name='Calibri', size=11, bold=bool(anchor or changed),
                     color='000000' if anchor else ('C00000' if changed else '1856A0'))
    cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    if color and re.fullmatch(r'(?:[0-9A-Fa-f]{2})?[0-9A-Fa-f]{6}', str(color)):
        cell.fill = PatternFill('solid', fgColor=str(color)[-6:])
    if changed:
        edge = Side(style='medium', color='D66A00')
        cell.border = Border(left=edge, right=edge, top=edge, bottom=edge)
    return cell


def _matrix(wb, plan, grid, title, scenario=None):
    sheet = wb.create_sheet(title)
    track_end = 2 + len(plan.tracks)
    sheet.freeze_panes = 'B3'
    sheet.sheet_view.zoomScale = 75
    sheet.sheet_view.zoomScaleNormal = 75
    sheet.sheet_view.topLeftCell = 'A1'
    sheet.sheet_view.showGridLines = True
    sheet.sheet_view.pane.topLeftCell = 'B3'
    sheet.column_dimensions['A'].width = 32
    for row in range(1, track_end + 1):
        sheet.row_dimensions[row].height = 30 if row <= 2 else 46
    _span(sheet, 1, 1, 1, 'Sibling / track')
    _span(sheet, 2, 1, 1, 'RP at RIGHT edge')
    for i, (name, side, _) in enumerate(plan.tracks):
        _span(sheet, 3+i, 1, 1, '{} {}'.format(name, side))
    out = 2
    for column, intervals in grid:
        start = out
        end = start + len(intervals) - 1
        for c in range(start, end+1):
            sheet.column_dimensions[get_column_letter(c)].width = 24
        header = _span(sheet, 1, start, end, column['column'])
        header.comment = Comment('Schematic widths, not genomic scale. Original workbook block {}.'.format(column['column']), 'Checker')
        review, hypothesis = scenario if scenario and scenario[0].column == column['column'] else (None, None)
        values = []
        for a, b in intervals:
            state = None
            if review is not None:
                assert hypothesis is not None
                j = next(j for j, (lo, hi) in enumerate(review.intervals) if lo <= a <= hi)
                state = hypothesis.states[j]
            row_values = []
            for i, original in enumerate(column['cells']):
                changed = False
                value = original['value']
                if state is not None:
                    assert review is not None
                    changed = ((state >> i) & 1) != review.current[i]
                    if changed:
                        value = review.labels[i][(state >> i) & 1]
                if changed and original['anchor']:
                    raise ValueError('Cannot export a change to ' + original['address'])
                color = plan.colors.get(value) if changed else original['color']
                row_values.append((value, color, original['anchor'], changed))
            values.append(row_values)
        # Merge unchanged runs so each sibling still has precisely two rows,
        # while an internal-switch alternative can show its sub-block labels.
        for i in range(len(plan.tracks)):
            run = 0
            for j in range(1, len(intervals)+1):
                if j < len(intervals) and values[j][i] == values[run][i]:
                    continue
                value, color, anchor, changed = values[run][i]
                _span(sheet, 3+i, start+run, start+j-1, value, color=color, anchor=anchor, changed=changed)
                run = j
        boundary_labels = []
        for j, (a, b) in enumerate(intervals):
            if j == len(intervals)-1:
                boundary_labels.append((column['rp'], False))
            elif review is not None and values[j] != values[j+1]:
                names = sorted({plan.tracks[i][0] for i in range(len(plan.tracks))
                                if values[j][i][0] != values[j+1][i][0]})
                boundary_labels.append(('Proposed: ' + ', '.join(names), True))
            else:
                boundary_labels.append(('', False))
        if not any(changed for _, changed in boundary_labels):
            _span(sheet, 2, start, end, column['rp'])
        else:
            for j, (value, changed) in enumerate(boundary_labels):
                _span(sheet, 2, start+j, start+j, value, changed=changed)
        out = end+1
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.page_setup.orientation = 'landscape'
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0
    sheet.print_title_rows = '1:{}'.format(track_end)
    sheet.print_options.horizontalCentered = True
    return sheet


def _heading(sheet, row, title):
    cell = _put(sheet, row, 1, title)
    sheet.merge_cells(start_row=row, start_column=1, end_row=row, end_column=7)
    cell.font = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
    cell.fill = PatternFill('solid', fgColor='25476A')
    cell.alignment = Alignment(wrap_text=True)
    sheet.row_dimensions[row].height = 30


def _status(review, hypothesis):
    delta = hypothesis.metrics.cost - _base(review).metrics.cost
    return 'Better model score; review only' if delta < -1e-8 else ('Worse model score; comparison only' if delta > 1e-8 else 'Equal model score; unresolved alternative')


def _metrics(sheet, plan, review, hypothesis):
    row = len(plan.tracks)+4
    _heading(sheet, row, _status(review, hypothesis))
    notes = [
        'Only block {} changes. Adjacent mapped workbook assignments remain fixed for local scoring.'.format(review.column),
        'Bold black = locked anchor; red + border = proposed change; blue = provisional. Source workbook unchanged.',
        'Current score is H0 retain/best completion; blank cells can have several completions. Scores are not probabilities.',
        'Display columns are schematic. Internal RP positions are candidate-grid cuts, not exact or validated crossovers.',
    ]
    for text in notes:
        row += 1
        _put(sheet, row, 1, text)
        sheet.merge_cells(start_row=row, start_column=1, end_row=row, end_column=8)
        sheet.cell(row, 1).alignment = Alignment(wrap_text=True)
        sheet.row_dimensions[row].height = 30
    row += 2
    for c, value in enumerate(('Metric (changed block only)', 'Current / H0', 'Alternative', 'Alternative minus H0'), 1):
        _put(sheet, row, c, value).font = Font(bold=True)
    base = _base(review).metrics
    alt = hypothesis.metrics
    metrics = [('Local model score', base.cost, alt.cost), ('Common raw loci', review.marker_count, review.marker_count)]
    for label, key in [('Minimum incompatible raw calls', 'raw_calls'), ('Positive FIR conflicts', 'fir_conflicts'),
                       ('Positive MATCH conflicts', 'match_conflicts'), ('Weak HIR conflicts', 'weak_hir_conflicts'),
                       ('Absent-match conflicts (weak)', 'no_match_conflicts'), ('Absolute cousin conflicts', 'absolute_conflicts'),
                       ('Shared-side relative conflicts', 'relative_conflicts'), ('Raw evidence cost', 'raw_cost'),
                       ('Table evidence cost', 'table_cost'), ('Assignment cost', 'assignment_cost'),
                       ('Transition cost', 'transition_cost'), ('RP-label cost', 'rp_label_cost'),
                       ('This path sensitivity score', 'sensitivity_cost')]:
        metrics.append((label, getattr(base, key), getattr(alt, key)))
    for label, a, b in metrics:
        row += 1
        for c, value in enumerate((label, a, b, b-a), 1):
            cell = _put(sheet, row, c, value)
            cell.alignment = Alignment(wrap_text=True)
            if isinstance(value, float):
                cell.number_format = '0.000000'
        sheet.row_dimensions[row].height = 30
    details = ['Family: {}; equally scoring family paths: {} (one representative shown).'.format(hypothesis.family, hypothesis.tied_paths),
               'Every black anchor retained. Map review: {}; omitted candidate cuts: {}.'.format(review.coordinate_review, review.omitted_cuts),
               'Neighbor context: left {}; right {}.'.format(review.left_context, review.right_context)]
    if not review.marker_count:
        details.append('Raw genotype evidence unavailable in this mapped core; zero raw conflicts does not establish agreement.')
    details += ['{}: {:,}–{:,} bp; {} → {}'.format(*edit) for edit in hypothesis.changes]
    details += ['{}: {:,}–{:,} bp marker bracket; {}'.format('Internal RP candidate', lo, hi, ', '.join(names))
                for cut, lo, hi, names in hypothesis.switches]
    details += ['{} {}: {} → {}; boundary window {:,}–{:,} bp (review only).'.format(*b) for b in hypothesis.boundary_reviews]
    for text in details:
        row += 1
        _put(sheet, row, 1, text)
        sheet.merge_cells(start_row=row, start_column=1, end_row=row, end_column=8)
        sheet.cell(row, 1).alignment = Alignment(wrap_text=True)
        sheet.row_dimensions[row].height = 32
    row += 2
    _put(sheet, row, 1, 'Back to alternative index').hyperlink = "#'Alternatives'!A1"
    sheet.cell(row, 1).style = 'Hyperlink'
    sheet.print_area = 'A1:{}{}'.format(get_column_letter(max(8, sheet.max_column)), row)


def make_comparison_workbook(plan, metadata):
    """Render current/alternative tabs on the same grid without source edits."""
    wb = Workbook()
    guide = wb.worksheets[0]
    guide.title = 'Read me'
    all_candidates = _candidates(plan)
    candidates, cutoff = _filter_candidates(all_candidates)
    grid = _grid(plan, candidates)
    anchors = sum(c['anchor'] for col in plan.columns for c in col['cells'])
    notes = ['{}: anchor-constrained comparison'.format(plan.sheet),
             'Source: ' + str(metadata.get('source', '<programmatic workbook>')),
             'Run ID: ' + str(metadata.get('run_id') or 'programmatic export'),
             '{} original black-label cells locked; {} mapped block reviews; {} local family examples shown; {} hidden by score cutoff.'.format(anchors, len(plan.reviews), len(candidates), len(all_candidates)-len(candidates)),
             'Display cutoff: score increase over each block H0 <= +{}. Use +5 normally, or +2 if this chromosome has any negative increase. All improvements and ties are retained; scores are not probabilities.'.format(cutoff),
             'One tab per retained local family optimum. These are competing local scenarios; do not combine them without a joint check.',
             'Black labels are treated as hard constraints. Their known-relative evidence / Q-Scores are not independently reverified by reading the font.',
             'Each scenario changes one mapped block; adjacent mapped current assignments are fixed. This export does not perform a joint whole-chromosome optimization.',
             'Existing evidence, transition priors, finite candidate grid and 0/1/2 internal-change search are reused. Scores are not confidence probabilities.',
             'Current and alternatives share row heights, Calibri 11, schematic column widths, zoom and frozen panes for blink comparison.',
             'An internal-switch scenario displays sub-blocks; unchanged cells are merged across the shared sub-block grid. RP labels and source files are never edited.',
             'Numeric/raw/cousin evidence uses only the inputs selected for this run. Missing raw/cousin inputs are not evidence of agreement.',
             'Only one representative of each equally scoring family is displayed; the tie count is shown below its matrix.',
             'Review coordinate mapping, omitted cuts and competing evidence before considering a change. A lower score alone is not permission to edit.']
    notes.extend(plan.notes)
    for text in notes:
        guide.append([text])
        guide.cell(guide.max_row, 1).data_type = 's'
        guide.cell(guide.max_row, 1).alignment = Alignment(wrap_text=True)
        guide.row_dimensions[guide.max_row].height = 42
    guide.column_dimensions['A'].width = 130
    current = _matrix(wb, plan, grid, 'Current ' + plan.sheet)
    start_row = len(plan.tracks)+4
    _heading(current, start_row, 'Current assignments — evidence by mapped block (H0 best completion where blanks exist)')
    headers = ('Block', 'H0 local score', 'Common loci', 'Raw incompatible', 'FIR conflicts', 'MATCH conflicts', 'Map review / omitted cuts')
    for c, value in enumerate(headers, 1):
        _put(current, start_row+1, c, value).alignment = Alignment(wrap_text=True)
    for row, review in enumerate(plan.reviews, start_row+2):
        m = _base(review).metrics
        for c, value in enumerate((review.column, m.cost, review.marker_count, m.raw_calls,
                                  m.fir_conflicts, m.match_conflicts, '{} / {}'.format(review.coordinate_review, review.omitted_cuts)), 1):
            _put(current, row, c, value)
        current.cell(row, 2).number_format = '0.000000'
    index = wb.create_sheet('Alternatives')
    index.append(['Tab (click)', 'Block', 'Family', 'Score increase vs H0', 'Raw H0', 'Raw alternative', 'Status'])
    for number, (review, hypothesis) in enumerate(candidates, 1):
        suffix = 'complete' if hypothesis.family.startswith('H0') else hypothesis.family.split()[0]
        title = 'Alt {:02d} {} {}'.format(number, review.column, suffix)
        sheet = _matrix(wb, plan, grid, title, (review, hypothesis))
        sheet.sheet_properties.tabColor = 'D66A00'
        _metrics(sheet, plan, review, hypothesis)
        index.append([title, review.column, hypothesis.family, hypothesis.metrics.cost-_base(review).metrics.cost,
                      _base(review).metrics.raw_calls, hypothesis.metrics.raw_calls, _status(review, hypothesis)])
        index.cell(index.max_row, 1).hyperlink = "#'{}'!A1".format(title)
        index.cell(index.max_row, 1).style = 'Hyperlink'
    if not candidates:
        if all_candidates:
            index.append(['No alternatives within the +{} score cutoff; {} examples hidden. See Read me.'.format(cutoff, len(all_candidates))])
        else:
            index.append(['No permitted alternative family in the evaluated state space. See Read me for skipped comparisons.'])
    for c, width in enumerate((28, 14, 36, 26, 18, 18, 44), 1):
        index.column_dimensions[get_column_letter(c)].width = width
    index.auto_filter.ref = index.dimensions
    index.freeze_panes = 'B2'
    locks = wb.create_sheet('Locked anchors')
    locks.append(['Address', 'Sibling', 'Side', 'Original validated label'])
    for col in plan.columns:
        for i, cell in enumerate(col['cells']):
            if cell['anchor']:
                locks.append([cell['address'], *plan.tracks[i][:2], str(cell['value'])])
                locks.cell(locks.max_row, 4).data_type = 's'
    for c in 'ABCD':
        locks.column_dimensions[c].width = 30
    locks.freeze_panes = 'B2'
    wb.active = wb.sheetnames.index(current.title)
    return wb


def write_comparison_workbooks(result, directory):
    """Publish new files and a last-written manifest; never overwrite inputs."""
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=False)
    paths = []
    for plan in result.comparison_sheets:
        # Worksheet names are validated autosomes by the caller; use a stable
        # numeric filename rather than arbitrary workbook text as a path.
        number = re.search(r'\d+', plan.sheet)
        if number is None:
            raise ValueError('Comparison worksheet has no chromosome number')
        path = directory / ('Chr{}_anchor_constrained_tabs.xlsx'.format(int(number.group())))
        workbook = make_comparison_workbook(plan, result.report_metadata)
        try:
            with path.open('xb') as stream:
                workbook.save(stream)
        finally:
            workbook.close()
        paths.append(path)
    manifest = dict(run_id=result.report_metadata.get('run_id'), source=result.report_metadata.get('source'),
                    workbooks=[path.name for path in paths])
    with (directory / 'manifest.json').open('x', encoding='utf-8') as stream:
        json.dump(manifest, stream, indent=2, ensure_ascii=False)
    return paths
