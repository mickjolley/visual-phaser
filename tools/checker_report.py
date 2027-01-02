"""Presentation of existing checker evidence. No workbook I/O or inference."""
from dataclasses import dataclass
from html import escape
import re
from typing import Optional, Tuple


@dataclass
class ReportAction:
    action_id: str
    category: str
    sheet: str
    location: str
    current: str = ''
    proposal: str = ''
    reason: str = ''
    confidence: str = 'Review; probability not estimated'
    start_bp: Optional[int] = None
    end_bp: Optional[int] = None
    anchor_conflict: bool = False
    evidence_ids: Tuple[str, ...] = ()
    codes: tuple = ()


def location_order(sheet: str, location: str = '', start: Optional[int] = None) -> Tuple[Tuple[int, str], int, int, int, str]:
    match = re.fullmatch(r'chr(?:omosome)?\s*(\d+)', sheet, re.I)
    chrom = (int(match.group(1)), '') if match else (999, sheet)
    cell = re.match(r'\$?([A-Z]+)\$?(\d*)', location)
    column = 0
    if cell:
        for letter in cell.group(1):
            column = column * 26 + ord(letter) - 64
    # Use the same Excel-column axis for mapped and unmapped findings; mixing
    # base-pair numbers with column numbers would place Z before an earlier I.
    return chrom, column, start if start is not None else 0, int(cell.group(2) or 0) if cell else 0, location


def visible_correction_hypotheses(review):
    """Keep H0 and admissible improvements/ties; full audit data stays intact."""
    base = next(h for h in review.hypotheses if h.family.startswith('H0'))
    return tuple(h for h in review.hypotheses if h is base or
                 (not h.high_confidence and h.metrics.cost <= base.metrics.cost + 1e-8))


def _valid_review(result, review):
    layouts = result.report_metadata.get('layouts', {})
    if not layouts:
        return True  # Older programmatic producers remain supported.
    layout = layouts.get(review.sheet)
    if not layout:
        return False
    column = location_order(review.sheet, review.column)[1]
    return layout['first'] <= column <= layout['end'] and review.start <= review.end


def _evidence_change(review, base, candidate):
    m, n = base.metrics, candidate.metrics
    raw = 'raw {} → {} / {:,} loci'.format(m.raw_calls, n.raw_calls, review.marker_count) if review.marker_count else 'raw not supplied'
    return (raw + '; FIR {} → {}; MATCH {} → {}; '
            'absolute cousin {} → {}; shared-side {} → {}').format(
        m.fir_conflicts, n.fir_conflicts, m.match_conflicts, n.match_conflicts, m.absolute_conflicts, n.absolute_conflicts,
        m.relative_conflicts, n.relative_conflicts)


def _observed_gain(base, candidate):
    def observed(h):
        m = h.metrics
        return m.raw_cost + m.table_cost + m.absolute_cost + m.relative_cost
    return observed(candidate) < observed(base) - 1e-8


def build_report_actions(result):
    """Classify producer metadata, never recover biological claims from prose."""
    actions = []
    taken = set()
    unsafe_palette = any(i.code == 'PALETTE_LOW_CONFIDENCE' for i in result.issues)
    suggestions = {(f.sheet, f.address): f for f in
                   (result.completion_suggestions or result.refinement_edits)}
    direct = {'COLOR_TEXT_MISMATCH', 'WRONG_PARENTAL_SIDE', 'INVALID_RP', 'PALETTE_AMBIGUOUS', 'PALETTE_LOW_CONFIDENCE',
              'VERTICAL_PHASE_MERGE'}
    missing = {'MISSING_GP_TEXT', 'MISSING_FILL', 'UNKNOWN_FILL', 'REFINE_AMBIGUOUS', 'REFINE_FILL', 'UNRECOGNIZED_GP_TEXT'}
    grouped = {}
    for index, issue in enumerate(result.issues, 1):
        facts = issue.evidence
        location = facts.get('boundary_cell', issue.location)
        category = None
        proposal = ''
        if issue.code in direct:
            category = 'correct'
            proposal = ('Make text and fill agree after verifying the assignment; either may be wrong.'
                        if issue.code == 'COLOR_TEXT_MISMATCH' else 'Verify and repair this entry or layout.')
        elif issue.code == 'RP_WRONG_SIBLING':
            category = 'correct' if facts.get('trusted') and len(facts.get('owners', ())) == 1 else 'rp'
            proposal = ('Verify RP owner: ' + ', '.join(facts['owners']) if category == 'correct'
                        else 'RP and assignments disagree; verify phase and ownership before editing.')
        elif issue.code == 'UNMARKED_SWITCH':
            category = 'missing'
            proposal = ('Review owner ' + ', '.join(facts['owners']) if facts.get('trusted') and not facts.get('incomplete')
                        else 'Owner unresolved; verify the changing tracks.')
            proposal += ' at the existing boundary (right edge); no new phase block is implied.'
        elif issue.code in missing:
            if issue.code == 'UNKNOWN_FILL' and facts.get('current') and not facts.get('blank'):
                category, proposal = 'correct', 'Verify the recognized label and its grandparent fill.'
            else:
                category, proposal = 'missing', 'Unresolved; insufficient evidence for a unique completion.'
        elif issue.code == 'REFINE_HIGH_REVIEW':
            category, proposal = 'anchor', 'Verify factual anchor against independent evidence; retain the original cell.'
        elif issue.code in {'REFINE_RP_REVIEW', 'REFINE_RAW_RP_CANDIDATE', 'REFINE_COUSIN_RP_CANDIDATE',
                            'REFINE_INTERVAL_REVIEW', 'RP_WITHOUT_SWITCH', 'MULTIPLE_SWITCHES', 'SNP_SPLIT_RP'}:
            category, proposal = 'rp', 'Inspect mapped pairwise/raw intervals; placement and ownership require review.'
        if category is None:
            continue
        if unsafe_palette and issue.code == 'RP_WRONG_SIBLING':
            category, proposal = 'rp', 'Verify palette and phase before attributing this RP.'
        if unsafe_palette and issue.code == 'UNMARKED_SWITCH':
            proposal = 'Existing boundary has no RP label; owner unresolved until palette/phase are verified.'
        if unsafe_palette and issue.code in {'WRONG_PARENTAL_SIDE', 'COLOR_TEXT_MISMATCH', 'UNKNOWN_FILL'}:
            continue
        if facts.get('anchor') and category in {'correct', 'missing'}:
            category, proposal = 'anchor', 'Verify factual anchor; label or fill may contain a typo. Existing cell retained.'
        fill = suggestions.get((issue.sheet, location))
        confidence = 'Review; probability not estimated'
        if fill and category == 'missing':
            applied = bool(result.report_metadata.get('applied_fills'))
            proposal = '{} — {}'.format(fill.label, 'written to new copy' if applied else 'planned blank fill; not written')
            confidence = 'Unique under conservative model and sensitivity checks; probability not estimated'
        elif category == 'missing' and unsafe_palette:
            proposal = 'Unresolved; verify the workbook palette before naming this assignment.'
        elif category == 'missing' and facts.get('alternatives'):
            proposal += ' Alternatives: ' + ' or '.join(facts['alternatives']) + '.'
        key = (category, issue.sheet, location)
        evidence_id = 'I{:04d}'.format(index)
        if key in grouped:
            action = grouped[key]
            action.evidence_ids += (evidence_id,)
            action.codes += (issue.code,)
            if fill:
                action.proposal, action.confidence = proposal, confidence
        else:
            action = ReportAction('', category, issue.sheet, location, facts.get('current', ''),
                                  proposal, issue.message, confidence, anchor_conflict=category == 'anchor',
                                  evidence_ids=(evidence_id,), codes=(issue.code,))
            actions.append(action)
            grouped[key] = action
        taken.add(index)
    # Producer-supplied blank cells include those with no individual warning.
    for key, facts in result.report_cells.items():
        if not facts['blank'] or ('missing', *key) in grouped:
            continue
        fill = suggestions.get(key)
        actions.append(ReportAction('', 'missing', *key,
            proposal=fill.label if fill else (' or '.join(facts['alternatives']) or 'Unresolved; named palette unavailable'),
            reason='Blank {} track for {}.'.format(facts['side'], facts['sibling']),
            confidence='Conservative planned fill; probability not estimated' if fill else 'Unresolved; probability not estimated'))
    anchors = {(a.sheet, a.location): a for a in actions if a.category == 'anchor'}
    for review in result.correction_reviews:
        if not _valid_review(result, review):
            continue
        base = next(h for h in review.hypotheses if h.family.startswith('H0'))
        for h in review.hypotheses:
            if h is base or h.metrics.cost > base.metrics.cost + 1e-8 or not _observed_gain(base, h):
                continue
            if h.high_confidence:
                addresses = {address for address, *_ in h.changes
                             if result.report_cells.get((review.sheet, address), {}).get('anchor')}
                if not addresses:
                    addresses = {address for address, *_ in h.changes} or {review.column}
                for address in sorted(addresses):
                    key = (review.sheet, address)
                    if key in anchors:
                        if h.family not in anchors[key].codes:
                            anchors[key].codes += (h.family,)
                        continue
                    action = ReportAction('', 'anchor', review.sheet, address,
                        proposal='Verify factual anchor using independent evidence; black-font anchor would change in diagnostic search. Retain original.',
                        reason=_evidence_change(review, base, h), start_bp=review.start, end_bp=review.end,
                        anchor_conflict=True, codes=(h.family,))
                    anchors[key] = action
                    actions.append(action)
                continue
            if not (h.switches or h.boundary_reviews):
                continue
            windows = ['{}: {:,}–{:,} bp ({})'.format('internal candidate', lo, hi, ', '.join(tracks))
                       for _, lo, hi, tracks in h.switches]
            windows += ['{} {}: {} → {}; current boundary window {:,}–{:,} bp'.format(*b) for b in h.boundary_reviews]
            actions.append(ReportAction('', 'rp', review.sheet, review.column,
                proposal='; '.join(windows), reason=_evidence_change(review, base, h),
                confidence=('Candidate grid; {} event(s); {} tied path(s); map review {}; omitted cuts {}; '
                            'probability not estimated').format(len(h.switches), h.tied_paths, review.coordinate_review, review.omitted_cuts),
                start_bp=review.start, end_bp=review.end, codes=(h.family,)))
    # Coalesce adjacent equivalent unresolved blanks on the same track.
    actions.sort(key=lambda a: (a.category, a.sheet,
        result.report_cells.get((a.sheet, a.location), {}).get('row', -1) if a.category == 'missing' else -1,
        a.proposal if a.category == 'missing' else '', location_order(a.sheet, a.location, a.start_bp)))
    merged = []
    for action in actions:
        if merged:
            prev = merged[-1]
            p = result.report_cells.get((prev.sheet, prev.location.split(':')[0]), {})
            f = result.report_cells.get((action.sheet, action.location), {})
            last = location_order(prev.sheet, prev.location.split(':')[-1])[1]
            if (action.category == prev.category == 'missing' and action.sheet == prev.sheet and
                    f.get('blank') and p.get('blank') and f.get('row') == p.get('row') and
                    f.get('column') == last + 1 and action.proposal == prev.proposal and
                    action.confidence == prev.confidence and not action.proposal.startswith('Review owner')):
                prev.location = prev.location.split(':')[0] + ':' + action.location
                prev.evidence_ids += action.evidence_ids
                prev.codes += action.codes
                continue
        merged.append(action)
    merged.sort(key=lambda a: (a.category, location_order(a.sheet, a.location, a.start_bp)))
    for index, action in enumerate(merged, 1):
        action.action_id = 'A{:03d}'.format(index)
    return merged, taken


def _t(value):
    return escape(str(value), quote=False).replace('|', '&#124;').replace('\n', ' ')


def render_report(result, plain=False):
    try:
        from .workbook_refinement import _review_status
    except ImportError:
        from workbook_refinement import _review_status
    actions, consumed = build_report_actions(result)
    meta = result.report_metadata
    lines = ['# Visual phasing — prioritized correction report', '',
             '**Source:** ' + _t(meta.get('source', '<programmatic result>')),
             '**Operation:** {} · **Output:** {}'.format(_t(meta.get('operation', 'analysis')), _t(meta.get('output') or 'report only / not written')),
             '**Report:** ' + _t(meta.get('report', 'not written by library API')),
             '**Evidence:** ' + _t(meta.get('evidence', 'See input notes')),
             '**Checker:** report schema 1; installed checkout (commit not recorded)', '',
             '{} chromosomes; {} obvious/structural entries; {} missing items; {} RP reviews; {} remaining diagnostics.'.format(
                 len(result.stats), sum(a.category == 'correct' for a in actions), sum(a.category == 'missing' for a in actions),
                 sum(a.category == 'rp' for a in actions), len(result.issues) - len(consumed)), '',
             'Input retained. Populated assignments, factual anchors and RP boundaries are never automatically changed. '
             'Scores and margins are not probabilities. A contradiction under trusted inputs still requires verification of those inputs.', '']
    if meta.get('run_id'):
        lines.extend(['Run ID: ' + _t(meta['run_id']), ''])
    if meta.get('comparison_workbooks'):
        lines.extend(['**Chromosome comparison workbooks:**'] +
                     ['- ' + _t(path) for path in meta['comparison_workbooks']] + [''])
    sections = [('correct', '1. Correct these first'), ('missing', '2. Fill missing information'),
                ('rp', '3. Suggested RP placement refinements')]
    for category, title in sections:
        lines.extend(['## ' + title, ''])
        rows = [a for a in actions if a.category == category]
        if rows:
            lines.extend(['| ID / location | Problem / missing item | Action / proposed value | Confidence / probability |', '|---|---|---|---|'])
            for a in rows:
                location = '{} {} {}'.format(a.action_id, a.sheet, a.location)
                if a.start_bp is not None:
                    location += ' ({:,}–{:,} bp)'.format(a.start_bp, a.end_bp)
                lines.append('| {} | {} | {} | {} |'.format(_t(location), _t(a.reason), _t(a.proposal), _t(a.confidence)))
        else:
            lines.append('No supported actions in this category.')
        if category == 'correct':
            lines.extend(['', '### Verify factual anchor', ''])
            anchors = [a for a in actions if a.category == 'anchor']
            lines.extend('- **{} {} {}:** {} Evidence: {}'.format(a.action_id, _t(a.sheet), _t(a.location), _t(a.proposal), _t(a.reason)) for a in anchors)
            if not anchors:
                lines.append('No factual-anchor conflict identified.')
        if category == 'missing':
            lines.extend(['', '{} permitted blank fills {}; {} actually written. Missing RP labels remain review-only.'.format(
                len(result.completion_suggestions or result.refinement_edits), 'planned', meta.get('applied_fills', 0))])
        if category == 'rp':
            lines.extend(['', 'RP labels belong to the right edge of the labeled block. Candidate marker brackets are evidence windows, '
                          'not exact crossover coordinates or confidence intervals. Inspect the named pairwise regions/raw calls; '
                          'a short segment, cousin endpoint or absent accepted match alone does not prove a missing boundary. '
                          'Factual anchors retained; one/two-event proposals remain review-only. Transition mode: ' + _t(meta.get('transition_mode', 'see notes'))])
        lines.append('')
    lines.extend(['## 4. Alternative hypotheses', '', '### Correction hypotheses by interval', '',
                  'H0 retains existing assignments and completes unknowns. Ties are ambiguity; prior-driven gains do not establish corrections. '
                  'Inferior and protected-anchor-changing paths remain available in the raw API and explicit legacy reports.'])
    for r in sorted(result.correction_reviews, key=lambda r: location_order(r.sheet, r.column, r.start)):
        if not _valid_review(result, r):
            continue
        base = next(h for h in r.hypotheses if h.family.startswith('H0'))
        status = _review_status(r)[0]
        lines.extend(['', '### {} {} — {:,}–{:,} bp'.format(_t(r.sheet), r.column, r.start, r.end), '',
                      'Model review status: ' + _t(status),
                      'Related actions: ' + (', '.join(a.action_id for a in actions if a.sheet == r.sheet and
                          (a.location.startswith(r.column) or any(addr == a.location for _, _, addr in r.tracks))) or 'none'),
                      'Context: left {}; right {}. Map review: {}; omitted cuts: {}.'.format(_t(r.left_context), _t(r.right_context), r.coordinate_review, r.omitted_cuts)])
        if r.anonymous:
            lines.append('Grandparent names unavailable: arbitrary relative labels; do not copy as named assignments.')
        lines.extend(['', '| Hypothesis | Cost | Gain vs H0 | Observed evidence | Caveats |', '|---|---:|---:|---|---|'])
        for h in visible_correction_hypotheses(r):
            caveat = 'H0 comparator' if h is base else 'Prior-driven / ambiguous; inspect only' if not _observed_gain(base, h) else 'Review only'
            lines.append('| {} | {:.3f} | {:+.3f} | {} | {}; {} tied paths; sensitivity {:.3f}; probability not estimated |'.format(
                _t(h.family), h.metrics.cost, base.metrics.cost-h.metrics.cost, _t(_evidence_change(r, base, h)), caveat, h.tied_paths, h.metrics.sensitivity_cost))
            if h is not base:
                for address, a, b, old, new in h.changes:
                    lines.append('\n- {}: {:,}–{:,} bp; {} → {} (review only).'.format(address, a, b, _t(old), _t(new)))
                pair_names = sorted({' / '.join(pair) for _, pair, _, _ in r.pair_evidence})
                lines.append('\nSibling comparisons changed: inspect {} over the proposal intervals.'.format(_t(', '.join(pair_names) or 'available pairwise evidence')))
        lines.append('\nSensitivity family minima: ' + _t(r.sensitivity_best) + '. Search covers only the tested candidate grid.')
    lines.extend(['', '## 5. Remaining findings and technical details', '',
                  '### Chromosome coverage', '', '| Sheet | Blocks | Boundaries | Ignored | Incomplete | Numeric / image / SNP checks |', '|---|---:|---:|---:|---:|---|'])
    for s in sorted(result.stats, key=lambda s: location_order(s.name)):
        lines.append('| {} | {} | {} | {} | {} | {} / {} / {} |'.format(_t(s.name), s.blocks, s.boundaries, s.ignored, s.incomplete, s.table_tests, s.pair_tests, s.snp_tests))
    lines.extend(['', '**Ignored boundary scope:** ' + _t(result.ignored_boundaries or 'none recorded'), '',
                  '### Remaining diagnostics', ''])
    for index, issue in sorted(enumerate(result.issues, 1), key=lambda row: location_order(row[1].sheet, row[1].location)):
        if index not in consumed:
            lines.append('- I{:04d} {} {} **{}**: {}'.format(index, _t(issue.sheet), _t(issue.location), _t(issue.code), _t(issue.message)))
    lines.extend(['', '### Input, thresholds, coverage and inference notes', '', '~~~text',
                  'Selected thresholds: ' + str(meta.get('thresholds', 'see notes')),
                  'Transition map archive: ' + str(meta.get('map_archive', 'see notes')),
                  *[str(n).replace('~~~', '~ ~ ~') for n in result.notes], '~~~', ''])
    text = '\n'.join(lines)
    if plain:
        text = re.sub(r'^#+ ', '', text, flags=re.M).replace('**', '').replace('~~~text', '').replace('~~~', '')
    return text
