"""Anchor-safe comparison exports, aligned layouts and CLI publication."""
import hashlib
import json
from pathlib import Path

import pytest
from openpyxl import load_workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from tools.checker_comparison import make_comparison_workbook, write_comparison_workbooks
from tools.checker_options import CheckerRunOptions, comparison_directory, defaults, load_profile, save_profile
from tools.visual_phasing_checker import SNPCore, check_open_workbook, check_workbook
from test_workbook_refinement import make_book, MAPPING
from test_correction_hypotheses import assign
from test_cousin_constraints import isolated_book, add_table


def check(wb, **kwargs):
    return check_open_workbook(wb, snp_map=MAPPING, check_images=False,
                              refinement_transition_mode='fixed', comparison_workbooks=True, **kwargs)


def test_export_search_keeps_black_anchors_even_when_diagnostic_prefers_change():
    wb = make_book()
    assign(wb['Chr19'], 9, ('Billson','Koran','Whalen','Schumacher','Whalen','Koran'), black=True)
    result = check(wb, evaluate_hypotheses=True)
    ordinary = next(r for r in result.correction_reviews if r.column == 'I')
    assert ordinary.hypotheses[0].high_confidence
    constrained = next(r for r in result.comparison_sheets[0].reviews if r.column == 'I')
    assert len(constrained.hypotheses) == 1
    assert constrained.hypotheses[0].family.startswith('H0')
    assert constrained.hypotheses[0].metrics.fir_conflicts == 1
    assert all(not h.high_confidence for r in result.comparison_sheets[0].reviews for h in r.hypotheses)
    assert wb['Chr19']['I17'].value == 'Whalen' and not result.refinement_edits
    wb.close()


def test_per_chromosome_publication_is_separate_and_never_overwrites(tmp_path):
    wb = make_book()
    second = wb.copy_worksheet(wb['Chr19'])
    second.title = 'Chr20'
    second.cell(3, 2, 20)
    source = tmp_path / 'source.xlsx'
    wb.save(source)
    wb.close()
    original = hashlib.sha256(source.read_bytes()).digest()
    mapping = dict(MAPPING)
    mapping[20] = [SNPCore(20, c.column, c.start, c.end) for c in MAPPING[19]]
    result = check_workbook(source, snp_map=mapping, comparison_workbooks=True,
                            refinement_transition_mode='fixed', evaluate_hypotheses=False)
    assert not result.correction_reviews and not result.refinement_edits
    result.report_metadata['run_id'] = 'this-run'
    directory = tmp_path / 'outputs'
    paths = write_comparison_workbooks(result, directory)
    assert {p.name for p in paths} == {'Chr19_anchor_constrained_tabs.xlsx','Chr20_anchor_constrained_tabs.xlsx'}
    manifest = json.loads((directory/'manifest.json').read_text())
    assert manifest['run_id'] == 'this-run'
    assert set(manifest['workbooks']) == {p.name for p in paths}
    for path in paths:
        saved = load_workbook(path)
        assert any(s.startswith('Current Chr') for s in saved.sheetnames)
        assert 'Locked anchors' in saved.sheetnames
        saved.close()
    before = paths[0].read_bytes()
    with pytest.raises(FileExistsError):
        write_comparison_workbooks(result, directory)
    assert paths[0].read_bytes() == before
    assert hashlib.sha256(source.read_bytes()).digest() == original


def test_internal_switch_tabs_share_grid_and_keep_all_protected_labels(tmp_path):
    wb = isolated_book()
    ws = wb['Chr19']
    assign(ws,9,('Billson','Koran','Billson','Koran','Billson','Koran'))
    ws['I11'].font = Font(color='FF000000')
    ws['I12'].font = Font(color='FF000000')
    for a,b in ((2000000,2999999),(5000000,6000000)):
        add_table(ws,'Ray','Tom',start=a,finish=b,fir=True)
        add_table(ws,'Ray','Diane',start=a,finish=b,fir=True)
    raw = {n:[] for n in ('Diane','Tom','Ray')}
    for i,pos in enumerate(range(2100000,6000000,50000)):
        for name in raw:
            raw[name].append(('rs'+str(i),19,pos,'AG' if name=='Tom' and 3000000<=pos<5000000 else 'AA'))
    result = check(wb, raw_genotypes=raw)
    plan = result.comparison_sheets[0]
    target_review = next(r for r in plan.reviews if r.column == 'I')
    assert any(h.switches for h in target_review.hypotheses)
    output = make_comparison_workbook(plan, result.report_metadata)
    target = tmp_path/'comparison.xlsx'
    output.save(target)
    output.close()
    wb.close()
    saved = load_workbook(target)
    matrices = [s for s in saved if s.title.startswith(('Current ', 'Alt '))]
    current = matrices[0]
    matrix_columns = max(c.column for c in current[1] if c.value is not None)
    # Find actual original-block merged spans (not metadata columns below).
    current_spans = {(r.min_col,r.max_col) for r in current.merged_cells.ranges if r.min_row == 1}
    assert current_spans
    saw_red, saw_switch = False, False
    for sheet in matrices:
        assert [sheet.cell(r,1).value for r in range(3,9)] == ['Diane maternal','Diane paternal','Tom maternal','Tom paternal','Ray maternal','Ray paternal']
        assert sheet.sheet_view.zoomScale == current.sheet_view.zoomScale == 75
        assert sheet.sheet_view.pane is not None
        assert sheet.freeze_panes == 'B3' and sheet.sheet_view.pane.topLeftCell == 'B3'
        assert [sheet.row_dimensions[r].height for r in range(1,9)] == [30,30,46,46,46,46,46,46]
        assert {(r.min_col,r.max_col) for r in sheet.merged_cells.ranges if r.min_row == 1} == current_spans
        for col in range(1,matrix_columns+1):
            assert sheet.column_dimensions[get_column_letter(col)].width == current.column_dimensions[get_column_letter(col)].width
        for row in sheet.iter_rows(min_row=3,max_row=8):
            for cell in row:
                if cell.value is not None:
                    assert cell.font.name == 'Calibri' and cell.font.sz == 11
                    if cell.font.color.type == 'rgb' and cell.font.color.rgb[-6:] == 'C00000':
                        saw_red = True
                    original = current.cell(cell.row,cell.column)
                    if original.value is not None and original.font.bold:
                        assert cell.value == original.value
        if sheet.title.startswith('Alt '):
            text = ' '.join(str(c.value or '') for row in sheet for c in row)
            assert 'Local model score' in text and 'Minimum incompatible raw calls' in text
            if 'Internal RP candidate' in text:
                saw_switch = True
    assert saw_red and saw_switch
    saved.close()


def test_profile_checkbox_roundtrip_and_existing_export_directory(tmp_path):
    source = tmp_path/'source.xlsx'
    source.touch()
    values = dict(defaults(), input=str(source), log=str(tmp_path/'report.md'),
                  check_only=True, comparison_workbooks=True)
    comparison_directory(tmp_path/'report.md').mkdir()
    options = CheckerRunOptions(values)
    args = options.resolved()
    assert args.log.name == 'report_2.md'
    assert not comparison_directory(args.log).exists()
    profile = tmp_path/'profile.json'
    save_profile(profile, options)
    restored = load_profile(profile)
    assert restored.values['comparison_workbooks'] is True
    assert '--comparison-workbooks' in restored.argv()
    with pytest.raises(ValueError, match='assigned phase'):
        CheckerRunOptions(dict(values,unphased=True)).resolved()


def test_no_map_export_explains_why_no_candidates():
    wb = isolated_book()
    result = check_open_workbook(wb, comparison_workbooks=True, check_images=False,
                                refinement_transition_mode='fixed')
    plan = result.comparison_sheets[0]
    assert not plan.reviews and plan.notes
    out = make_comparison_workbook(plan,result.report_metadata)
    assert len(out['Alternatives']['A2'].value) > 0
    assert not any(s.title.startswith('Alt ') for s in out)
    out.close()
    wb.close()
