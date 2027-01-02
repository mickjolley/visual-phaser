"""Priority reports consume real producer evidence without changing inference."""
from dataclasses import replace
import hashlib

from openpyxl.styles import Font, PatternFill

from tools.checker_report import build_report_actions, location_order, visible_correction_hypotheses
from tools.visual_phasing_checker import check_open_workbook, check_workbook, format_check_report, write_check_report, Issue
from test_workbook_refinement import make_book, MAPPING, COLORS
from test_correction_hypotheses import assign, review


def check(wb, **kwargs):
    return check_open_workbook(wb, snp_map=MAPPING, check_images=False,
        refinement_transition_mode='fixed', **kwargs)


def test_report_only_suggestions_match_copy_plan_and_preserve_source(tmp_path):
    path = tmp_path / 'synthetic.xlsx'
    wb = make_book()
    wb.save(path)
    wb.close()
    before = hashlib.sha256(path.read_bytes()).digest()
    options = dict(snp_map=MAPPING, check_images=False, refinement_transition_mode='fixed')
    report_only = check_workbook(path, plan_suggestions=True, **options)
    copied = check_workbook(path, refine=True, **options)
    assert report_only.refinement_edits == []
    assert report_only.completion_suggestions == copied.refinement_edits
    assert [(f.address, f.label) for f in copied.refinement_edits] == [('I17', 'Billson')]
    assert hashlib.sha256(path.read_bytes()).digest() == before
    assert list(tmp_path.glob('*.xlsx')) == [path]
    text = format_check_report(report_only, 'markdown')
    assert 'planned blank fill; not written' in text
    assert 'probability not estimated' in text
    assert str(path.resolve()) in text
    assert [text.index('## ' + str(i) + '.') for i in range(1, 6)] == sorted(text.index('## ' + str(i) + '.') for i in range(1, 6))


def test_contradiction_is_once_and_factual_anchor_is_separate():
    wb = make_book()
    ws = wb['Chr19']
    wb.copy_worksheet(ws).title = 'Chr1'
    wb.copy_worksheet(ws).title = 'Chr2'
    ws['I11'] = 'Whalen (verified note)'
    ws['I11'].font = Font(color='FFFFFFFF')
    ws['H11'] = 'Whalen (anchor note)'
    result = check(wb)
    actions, consumed = build_report_actions(result)
    ordinary = [a for a in actions if a.category == 'correct']
    assert any(a.location == 'I11' and 'either may be wrong' in a.proposal for a in ordinary)
    assert all(a.location != 'H11' for a in ordinary)
    assert any(a.location == 'H11' and a.category == 'anchor' for a in actions)
    report = format_check_report(result, 'markdown')
    issue = next(i for i in result.issues if i.code == 'COLOR_TEXT_MISMATCH' and i.location == 'I11')
    assert report.count(issue.message) == 1
    assert ws['H11'].value == 'Whalen (anchor note)'
    assert result.errors and consumed
    wb.close()


def test_blank_rp_at_existing_boundary_and_trust():
    wb = make_book()
    ws = wb['Chr19']
    ws['I17'] = 'Billson'
    ws['I17'].fill = PatternFill('solid', fgColor=COLORS['Billson'])
    ws['I17'].font = Font(color='FF000000')
    ws['H9'] = None
    result = check(wb)
    actions, _ = build_report_actions(result)
    action = next(a for a in actions if 'UNMARKED_SWITCH' in a.codes)
    assert action.category == 'missing' and action.location == 'H9'
    assert 'Ray' in action.proposal and 'no new phase block' in action.proposal
    ws['H9'] = 'Tom'
    result = check(wb)
    assert next(a for a in build_report_actions(result)[0] if 'RP_WRONG_SIBLING' in a.codes).category == 'correct'
    ws['I17'].font = Font(color='FFFFFFFF')
    result = check(wb)
    assert next(a for a in build_report_actions(result)[0] if 'RP_WRONG_SIBLING' in a.codes).category == 'rp'
    wb.close()


def test_ignore_and_unknown_fonts_do_not_create_trusted_switches():
    wb = make_book(ambiguous=True)
    result = check(wb, plan_suggestions=True)
    assert result.ignored_boundaries == [('Chr19', 'H9', 8)]
    assert all('UNMARKED_SWITCH' not in a.codes for a in build_report_actions(result)[0])
    assert 'Ignored boundary scope' in format_check_report(result, 'markdown')
    assert Issue('INFO', 'OLD', '', '', 'legacy positional construction').evidence == {}
    wb.close()


def test_inferior_and_anchor_hypotheses_filtered_but_audit_retained():
    wb = make_book()
    assign(wb['Chr19'], 9, ('Billson', 'Koran', 'Whalen', 'Schumacher', 'Whalen', 'Koran'))
    result, r = review(wb)
    base = next(h for h in r.hypotheses if h.family.startswith('H0'))
    other = next(h for h in r.hypotheses if not h.family.startswith('H0'))
    bad = replace(other, family='H99 inferior', metrics=replace(other.metrics, cost=base.metrics.cost + 19.25), high_confidence=False)
    tie = replace(other, family='H98 tied', metrics=replace(other.metrics, cost=base.metrics.cost), high_confidence=False)
    anchor = replace(other, family='H97 anchor', metrics=replace(other.metrics, cost=base.metrics.cost - 1), high_confidence=True)
    r = replace(r, hypotheses=(base, bad, tie, anchor))
    result.correction_reviews = [r]
    assert visible_correction_hypotheses(r) == (base, tie)
    rendered = format_check_report(result, 'markdown')
    alternatives = rendered.split('## 4.')[1].split('## 5.')[0]
    assert 'H99' not in alternatives and 'H97' not in alternatives and 'H98 tied' in alternatives
    assert len(result.correction_reviews[0].hypotheses) == 4
    assert 'H99' in format_check_report(result, 'legacy-text')
    wb.close()


def test_numeric_sort_and_no_phantom_review_locations():
    assert sorted(['Chr22', 'Chr10', 'Chr2', 'Chr19', 'Chr1'], key=location_order) == ['Chr1', 'Chr2', 'Chr10', 'Chr19', 'Chr22']
    assert location_order('Chr19', 'Z11') < location_order('Chr19', 'AA11')
    assert location_order('Chr19', 'I', 1000000) < location_order('Chr19', 'Z')
    wb = make_book()
    result, r = review(wb)
    result.correction_reviews = [replace(r, column='L')]
    assert '### Chr19 L' not in format_check_report(result, 'markdown')
    wb.close()


def test_adjacent_unresolved_blanks_coalesce_without_fake_values():
    wb = make_book(ambiguous=True)
    ws = wb['Chr19']
    for row in (11, 12, 14, 15, 17, 18):
        ws.cell(row, 10)._style = ws.cell(row, 9)._style
    result = check(wb)
    actions, _ = build_report_actions(result)
    missing = [a for a in actions if a.category == 'missing']
    assert len(missing) == 6
    assert {a.location for a in missing} == {'I11:J11', 'I12:J12', 'I14:J14', 'I15:J15', 'I17:J17', 'I18:J18'}
    assert all('Unresolved' in a.proposal for a in missing)
    wb.close()


def test_report_writer_protects_source_and_prior_reports(tmp_path):
    import pytest
    source = tmp_path / 'family.xlsx'
    wb = make_book()
    wb.save(source)
    wb.close()
    result = check_workbook(source, check_images=False)
    original = source.read_bytes()
    with pytest.raises(ValueError):
        write_check_report(result, log=source)
    report = tmp_path / 'review.md'
    write_check_report(result, log=report)
    first = report.read_bytes()
    write_check_report(result, log=report)
    assert report.read_bytes() == first
    assert (tmp_path / 'review_2.md').is_file()
    assert source.read_bytes() == original


def test_ambiguous_palette_withholds_definite_assignment_repairs():
    wb = make_book(ambiguous=True)
    ws = wb['Chr19']
    for row in (11, 12, 14, 15, 17, 18):
        ws.cell(row, 8).value = None
    result = check(wb, phase_assigned=False)
    actions, _ = build_report_actions(result)
    assert all(a.category == 'missing' for a in actions)
    assert all('Unresolved' in a.proposal for a in actions)
    wb.close()
