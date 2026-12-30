"""Synthetic checks for genomic graphics and transactional cousin appends."""
from io import BytesIO, StringIO
from itertools import product
import ast
import json
import os
from pathlib import Path
import subprocess
import sys
import re
from types import SimpleNamespace
from typing import Any
import zipfile

import numpy as np
import pandas as pd
import pytest
from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Font
from PIL import Image

from vp_graphics import make_layout, column_pixels, x_position, display_position, chromosome_image
from vp_workbook import read_layouts, append_workbook, serialize

ROOT = Path(__file__).resolve().parents[1]
from conftest import ENGINE_PATH
END = 249250621


@pytest.mark.parametrize('cm', [False, True])
def test_widths_and_graphic_positions_share_the_coordinate_axis(cm):
    layout = make_layout(END, [2000000, 4000000], 10000, cm,
                         [1, 2000000, 4000000, END], [0, 10, 70, 100], ['A', 'B', 'C'])
    assert all(0 < w <= 255 for w in layout['widths'])
    assert layout['pixels'][-1] == 10000
    assert sum(column_pixels(w) for w in layout['widths']) == 10000
    assert len(layout['boundaries']) > 4  # wide blocks have display-only subdivisions
    expected = 1000 if cm else 2000000/END*10000
    assert float(x_position(2000000, layout)) == pytest.approx(expected, abs=1)
    assert display_position(2000000, layout) == (10 if cm else 2)


def test_cm_plateaus_keep_increasing_worksheet_geometry():
    layout = make_layout(END, [1000, 2000, 1000000], 1000, True,
                         [5000, 1000000, END-5000], [0, 50, 100], ['A', 'B'])
    assert all(b > a for a, b in zip(layout['pixels'], layout['pixels'][1:]))
    assert np.isfinite(x_position(np.array([0, 1000, 2000, END]), layout)).all()
    with pytest.raises(ValueError, match='genetic map'):
        make_layout(END, [], 1000, True, [], [], [])


@pytest.mark.parametrize('cm', [False, True])
def test_lower_coverage_masks_segments_without_changing_upper_band(tmp_path, cm):
    positions = np.array([100000, 200000, 400000, 600000, 800000, 1000000,
                          1200000, 2400000, 2600000, 2800000, 2900000])
    states = np.full(len(positions), 'limegreen', dtype=object)
    observed = np.ones(len(positions), dtype=bool)
    observed[2] = False
    hir = pd.DataFrame({'Start Mb': [100000], 'Finish Mb': [2600000]})
    fir = pd.DataFrame({'Start Mb': [600000], 'Finish Mb': [1000000]})
    layout = make_layout(3000000, [], 1200, cm, [0, 1000000, 2000000, 3000000],
                         [0, 20, 80, 100], ['A', 'B'])
    before, after = tmp_path/'before.png', tmp_path/'after.png'
    chromosome_image(positions, states, hir, fir, layout, before)
    chromosome_image(positions, states, hir, fir, layout, after, coverage=(positions, observed))
    with Image.open(before) as baseline, Image.open(after) as shaded:
        assert np.array_equal(np.asarray(baseline)[:20], np.asarray(shaded)[:20])
        for bp, color in [(50000, (128, 128, 128)), (150000, (0, 0, 255)),
                          (300000, (128, 128, 128)), (500000, (128, 128, 128)),
                          (700000, (255, 165, 0)), (1100000, (0, 0, 255)),
                          (1800000, (128, 128, 128)), (2500000, (0, 0, 255)),
                          (2700000, (0, 0, 0)), (2950000, (128, 128, 128))]:
            assert shaded.getpixel((int(x_position(bp, layout)), 27)) == color


@pytest.mark.parametrize('cm', [False, True])
def test_coverage_origin_starts_column_h_without_changing_absolute_coordinates(tmp_path, cm):
    from vp_graphics import first_covered_position, set_columns, scale_image
    positions = np.arange(100_000, 800_000, 100_000)
    states = np.full(len(positions), 'limegreen', dtype=object)
    observed = np.array([False, False, True, True, False, True, True])
    coverage = (positions, observed)
    start = first_covered_position([('A-B', positions, states, None, None, coverage)])
    assert start == 300_000
    layout = make_layout(1_000_000, [350_000], 1000, cm,
                         [0, 500_000, 1_000_000], [0, 40, 100], ['A', 'B'], start=start)
    path = tmp_path/'leading.png'
    hir = pd.DataFrame({'Start Mb': [100_000], 'Finish Mb': [700_000]})
    chromosome_image(positions, states, hir, pd.DataFrame(), layout, path,
                     coverage=coverage)
    with Image.open(path) as graphic:
        assert graphic.size == (layout['pixels'][-1], 35)
        assert graphic.getpixel((0, 10)) == (50, 205, 50)
        assert graphic.getpixel((0, 27)) == (0, 0, 255)
        for bp, row, color in [
                               (350_000, 27, (0, 0, 255)),
                               (450_000, 27, (128, 128, 128)),
                               (650_000, 27, (0, 0, 255)),
                               (750_000, 27, (128, 128, 128))]:
            assert graphic.getpixel((int(x_position(bp, layout)), row)) == color
    assert layout['rps'] == [350_000]
    assert float(x_position(start, layout)) == 0
    assert layout['boundaries'][0] == start
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    set_columns(sheet, layout, True)
    assert sheet['H2'].value == display_position(start, layout)
    assert sheet['I2'].value == display_position(350_000, layout)
    scale_image(layout, tmp_path/'scale.png')
    workbook.close()


def test_gui_saving_legacy_config_removes_only_the_obsolete_scale_assignment():
    source = ast.parse((ROOT/'VP_Config_GUI.py').read_text(encoding='utf-8-sig'))
    frame = next(n for n in source.body if isinstance(n, ast.ClassDef) and n.name == 'VPConfigBoaFrame')
    method = next(n for n in frame.body if isinstance(n, ast.FunctionDef) and n.name == '_update_config_lines')
    namespace: dict[str, Any] = {'re': re}
    exec(compile(ast.Module(body=[method], type_ignores=[]), 'GUI config save', 'exec'), namespace)
    lines = ['# personal config\n', 'SCALE_FACTOR = 0.1355\n', 'LINEAR_CHROMOSOME = True\n']
    updated = namespace['_update_config_lines'](SimpleNamespace(controls={}), lines)
    assert updated == [lines[0], lines[2]]


def make_inputs(folder):
    inputs, output, maps = (folder/name for name in ('inputs', 'output', 'maps'))
    for path in (inputs, output, maps):
        path.mkdir()
    for kit in ('A', 'B', 'C', 'X'):
        rows = []
        for chrom in (1, 2):
            for i in range(600):
                genotype = ('AG' if i < 200 else 'AC' if i < 400 else 'CT') if kit == 'B' else 'AC' if kit == 'C' else 'AG'
                rows.append([f'rs{chrom}_{i}', chrom, 1000000+i*10000, *genotype])
        pd.DataFrame(rows, columns=['rsid', 'chromosome', 'position', 'allele1', 'allele2']).to_csv(
            inputs/(kit+'_raw_dna.txt'), sep='\t', index=False)
    pd.DataFrame([[c, bp, cm] for c in (1, 2) for bp, cm in
                  ((1, 0), (2000000, 10), (4000000, 70), (END, 100))],
                 columns=['Chromosome', 'Position', 'cM']).to_csv(maps/'min_map.txt', sep='\t', index=False)
    return inputs, output, maps


def run_engine(folder, inputs, output, maps, name, cm, cousins=False, chroms=(1, 2),
               resolution=1, tolerance_kb=750, unknown_snps=None, save_segments=False,
               show_no_matches=True, rp_set_rules=None, siblings=None):
    config = folder/(name+'_config.py')
    config.write_text('\n'.join([
        'from VP_configV1 import *',
        'del UNKNOWN_SNPS' if unknown_snps is None else 'UNKNOWN_SNPS = '+repr(unknown_snps),
        'del RP_SET_RULES' if rp_set_rules is None else 'RP_SET_RULES = '+repr(rp_set_rules),
        'FILES_PATH = '+repr(str(inputs)), 'WORKING_DIRECTORY = '+repr(str(output)),
        'MAP_PATH = '+repr(str(maps)), 'EXCEL_FILE_NAME = '+repr(name),
        'SIBLINGS = '+repr(['A', 'B', 'C'] if siblings is None else siblings),
        "COUSINS = ['X']" if cousins else 'COUSINS = []',
        'PHASED_FILES = []', 'EVIL_TWINS = []', 'CHROMOSOMES = '+repr(list(chroms)),
        'LINEAR_CHROMOSOME = '+repr(cm), 'CHROM_TRUE_SIZE = False',
        'RESOLUTION = '+repr(resolution), 'AUTO_REC_PNTS = True',
        'ARP_TOLERANCE = '+repr(tolerance_kb), 'AUTO_RP_ASSIGN = True',
        'HIR_CUTOFF = 1', 'FIR_CUTOFF = 1', 'HIR_SNP_MIN = 10', 'FIR_SNP_MIN = 10',
        'REPAIR_FILES = False', 'SHOW_NO_MATCHES = '+repr(show_no_matches),
        'SAVE_SEG_FILES = '+repr(save_segments),
    ]), encoding='utf-8')
    result = subprocess.run([sys.executable, str(ENGINE_PATH), str(config)],
                            cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout+'\n'+result.stderr
    return output/(name+'.xlsx')


def test_unknown_classifier_preserves_known_states_and_masks_every_partial_call(vp):
    alleles = np.array(list(product('ACGT', repeat=4))).T
    legacy = vp.apply_conditions_vectorized(*alleles, 'X')
    improved = vp.apply_conditions_vectorized(*alleles, 'X', 'improved')
    assert np.array_equal(legacy, improved)
    for missing in ['X', '-', '0', '']:
        partial = np.full((4, 4), 'A', dtype=object)
        for column in range(4):
            partial[column, column] = missing
        assert (vp.apply_conditions_vectorized(*partial, 'X', 'improved') == 'grey').all()
    # Preserve the historical first-allele no-call behavior in the default mode.
    arrays = [np.array([s]) for s in ['X', 'A', 'C', 'C']]
    assert vp.apply_conditions_vectorized(*arrays, 'X').tolist() == ['limegreen']


def test_unknown_scan_counts_only_support_and_keeps_supported_endpoints(vp):
    frame = pd.DataFrame({'position': [0, 1000000, 2000000, 3000000, 4000000],
                          'match': ['grey', 'limegreen', 'grey', 'limegreen', 'grey']})
    args = (1, 1, 1, 1, 1, 1000, np.array([0, 4000000]), np.array([0, 40]))
    hir, fir = vp.scan_genomes_optimized(frame, *args, unknown_snps='improved')
    for table in [hir, fir]:
        assert table['Start Mb'].tolist() == [1000000]
        assert table['Finish Mb'].tolist() == [3000000]
        assert table['No. SNPs'].tolist() == [2]
        assert table['Length (cM)'].tolist() == [20.0]
    # Two known markers do not pass a strict >2 support threshold.
    for table in vp.scan_genomes_optimized(frame, 1, 1, 1, 2, 2, 1000,
                                          np.array([0, 4000000]), np.array([0, 40]), 'improved'):
        assert table.empty
    for table in vp.scan_genomes_optimized(frame.assign(match='grey'), *args, unknown_snps='improved'):
        assert table.empty


def test_unknown_does_not_resolve_mismatches_or_get_repaired(vp):
    frame = pd.DataFrame({'position': [0, 100000, 200000, 250000, 300000, 400000, 500000],
                          'match': ['yellow', 'yellow', 'crimson', 'grey', 'crimson', 'yellow', 'yellow']})
    hir, _ = vp.scan_genomes_optimized(frame, 1, 0, 0, 1, 1, 1000,
                                      np.array([0, 500000]), np.array([0, 5]), 'improved')
    assert hir['Start Mb'].tolist() == [0, 400000]
    assert hir['Finish Mb'].tolist() == [100000, 500000]
    frame = pd.DataFrame({'position': np.arange(23)*10000, 'match': ['limegreen']*23})
    frame.loc[10, 'match'], frame.loc[11, 'match'] = 'grey', 'yellow'
    repaired = vp.repair_files_optimized(frame, 6, 1000, 'improved')
    assert repaired.loc[10, 'match'] == 'grey'
    assert repaired.loc[11, 'match'] == 'limegreen'


def test_unknown_mode_cli_changes_results_only_when_enabled(tmp_path):
    inputs, output, maps = make_inputs(tmp_path)
    path = inputs/'A_raw_dna.txt'
    a = pd.read_csv(path, sep='\t')
    a.loc[(a['chromosome'] == 1) & (a['position'] >= 2000000), 'allele1'] = 'X'
    a.to_csv(path, sep='\t', index=False)
    runs = {}
    for mode in [None, 'legacy', 'improved']:
        name = mode or 'old_config'
        run_engine(tmp_path, inputs, output, maps, name, True, chroms=(1,),
                   unknown_snps=mode, save_segments=True)
        runs[name] = json.loads((output/(name+'_segments.json')).read_text())
        assert runs[name]['parameters']['unknown_snps'] == (mode or 'legacy')
    assert runs['old_config']['segments'] == runs['legacy']['segments']
    legacy_fir = next(s for s in runs['legacy']['segments'] if s['Pair'] == 'A-B' and s['Type'] == 'FIR')
    improved_fir = next(s for s in runs['improved']['segments'] if s['Pair'] == 'A-B' and s['Type'] == 'FIR')
    assert improved_fir['End'] == 1990000
    assert improved_fir['SNPs'] == 100
    assert legacy_fir['End'] > improved_fir['End']
    assert legacy_fir['SNPs'] > improved_fir['SNPs']


def test_gui_can_add_unknown_option_to_an_older_config():
    source = ast.parse((ROOT/'VP_Config_GUI.py').read_text(encoding='utf-8-sig'))
    frame = next(n for n in source.body if isinstance(n, ast.ClassDef) and n.name == 'VPConfigBoaFrame')
    names = ['_update_config_lines', '_collect_control_value', '_format_value']
    methods: list[ast.stmt] = [n for n in frame.body if isinstance(n, ast.FunctionDef) and n.name in names]
    namespace: dict[str, Any] = {'re': re, 'RAW_STRING_FIELDS': (), 'LIST_FIELDS': (),
                                 'LINE_LIST_FIELDS': (), 'BOOLEAN_FIELDS': (), 'INTEGER_FIELDS': (),
                                 'FLOAT_FIELDS': ()}
    exec(compile(ast.Module(body=methods, type_ignores=[]), 'GUI config save', 'exec'), namespace)
    editor = SimpleNamespace(controls={'UNKNOWN_SNPS': SimpleNamespace(GetValue=lambda: 'improved')})
    editor._collect_control_value = lambda *args: namespace['_collect_control_value'](editor, *args)
    editor._format_value = lambda *args: namespace['_format_value'](editor, *args)
    update = lambda lines: namespace['_update_config_lines'](editor, lines)
    saved = update(['# Keep my settings\n', "NO_CALL = 'X'"])
    assert saved[-1] == "UNKNOWN_SNPS = 'improved'\n"
    assert update(saved) == saved
    editor.controls['UNKNOWN_SNPS'].GetValue = lambda: 'invalid'
    with pytest.raises(ValueError, match='UNKNOWN_SNPS'):
        update(saved)


@pytest.mark.parametrize('mode', ['improvd', True])
def test_invalid_unknown_mode_is_rejected_before_processing(tmp_path, mode):
    config = tmp_path/'invalid.py'
    config.write_text('UNKNOWN_SNPS = '+repr(mode), encoding='utf-8')
    result = subprocess.run([sys.executable, str(ROOT/'Visual_Phaser.V1.3.2.py'), str(config)],
                            cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert result.returncode != 0
    assert "UNKNOWN_SNPS must be 'legacy' or 'improved'" in result.stderr
    assert not list(tmp_path.glob('*.xlsx'))


@pytest.mark.parametrize('saved_cm', [False, True])
def test_cousin_scale_mismatch_exits_cleanly_before_loading_dna(tmp_path, saved_cm):
    inputs, output, maps = make_inputs(tmp_path)
    path = run_engine(tmp_path, inputs, output, maps, 'reference', saved_cm, chroms=(1,))
    before = path.read_bytes()
    config = tmp_path/'reference_config.py'
    text = config.read_text()
    text = text.replace('COUSINS = []', "COUSINS = ['X']")
    text = text.replace('LINEAR_CHROMOSOME = '+repr(saved_cm),
                        'LINEAR_CHROMOSOME = '+repr(not saved_cm))
    # If validation is late, this deliberately absent input directory would fail.
    text = text.replace('FILES_PATH = '+repr(str(inputs)),
                        'FILES_PATH = '+repr(str(tmp_path/'absent_inputs')))
    config.write_text(text, encoding='utf-8')
    result = subprocess.run([sys.executable, str(ROOT/'Visual_Phaser.V1.3.2.py'), str(config)],
                            cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert result.returncode == 2
    assert '[VP_CONFIG_ERROR]' in result.stdout
    assert 'Set LINEAR_CHROMOSOME = '+repr(saved_cm) in result.stdout
    assert str(path) in result.stdout
    assert 'new sibling reference' in result.stdout
    assert 'Traceback' not in result.stdout+result.stderr
    assert path.read_bytes() == before


def test_gui_shows_configuration_error_instead_of_generic_run_error():
    source = ast.parse((ROOT/'VP_Config_GUI.py').read_text(encoding='utf-8-sig'))
    frame = next(n for n in source.body if isinstance(n, ast.ClassDef) and n.name == 'VPConfigBoaFrame')
    methods: list[ast.stmt] = [n for n in frame.body if isinstance(n, ast.FunctionDef)
               and n.name in ('_stream_process_output', '_finish_run')]
    messages, output, statuses = [], [], []
    wx_stub = SimpleNamespace(OK=1, ICON_ERROR=2,
                              CallAfter=lambda function, *args: function(*args),
                              MessageBox=lambda *args: messages.append(args))
    namespace: dict[str, Any] = {'wx': wx_stub}
    exec(compile(ast.Module(body=methods, type_ignores=[]), 'GUI output handler', 'exec'), namespace)
    editor = SimpleNamespace(programOutputText=SimpleNamespace(AppendText=output.append),
                             _set_status=statuses.append, _stopping_process=None,
                             runButton=SimpleNamespace(Enable=lambda enabled: None),
                             closeButton=SimpleNamespace(Enable=lambda enabled: None))
    process = SimpleNamespace(stdout=StringIO(
        '[VP_CONFIG_ERROR] Reference uses cM; selected scale is base-pair.\n'
        '[VP_CONFIG_ERROR] Set LINEAR_CHROMOSOME = True, save it, and run again.\n'),
        wait=lambda: 2, poll=lambda: 2)
    editor._run_process = process
    editor._finish_run = lambda *args: namespace['_finish_run'](editor, *args)
    namespace['_stream_process_output'](editor, process, 'Visual_Phaser.py')
    assert len(messages) == 1
    assert messages[0][1] == 'Configuration Error'
    assert 'Set LINEAR_CHROMOSOME = True' in messages[0][0]
    assert '[VP_CONFIG_ERROR]' not in messages[0][0]
    assert statuses[-1] == 'Run stopped: configuration needs attention'
    assert process.stdout.closed


@pytest.mark.parametrize('answer', ['abort\n', ''])
def test_reference_overwrite_abort_or_eof_keeps_existing_file(tmp_path, answer):
    inputs, output, maps = make_inputs(tmp_path)
    path = run_engine(tmp_path, inputs, output, maps, 'reference', True, chroms=(1,))
    before = path.read_bytes()
    env = dict(os.environ, VP_GUI_RUN='1')
    result = subprocess.run([sys.executable, str(ROOT/'Visual_Phaser.V1.3.2.py'),
                             str(tmp_path/'reference_config.py')], cwd=ROOT, env=env,
                            input=answer, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0
    assert '[VP_OVERWRITE_REQUEST]' in result.stdout
    assert '[VP_RUN_ABORTED]' in result.stdout
    assert 'Loading DNA' not in result.stdout
    assert 'Traceback' not in result.stdout+result.stderr
    assert path.read_bytes() == before


def test_reference_overwrite_requires_confirmation_and_replaces_whole_workbook(tmp_path):
    inputs, output, maps = make_inputs(tmp_path)
    path = run_engine(tmp_path, inputs, output, maps, 'reference', True, chroms=(1,))
    wb = load_workbook(path)
    wb['Chr1']['H60'] = 'old manual edit'
    wb.save(path)
    wb.close()
    result = subprocess.run([sys.executable, str(ROOT/'Visual_Phaser.V1.3.2.py'),
                             str(tmp_path/'reference_config.py')], cwd=ROOT,
                            env=dict(os.environ, VP_GUI_RUN='1'), input='overwrite\n',
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout+result.stderr
    assert '[VP_RUN_ABORTED]' not in result.stdout
    wb = load_workbook(path, read_only=True)
    try:
        assert wb['Chr1']['H60'].value is None
        assert wb['Chr1']['G1'].value == 'Scale (cM)'
    finally:
        wb.close()


def test_failed_overwrite_generation_keeps_existing_workbook(tmp_path):
    inputs, output, maps = make_inputs(tmp_path)
    path = run_engine(tmp_path, inputs, output, maps, 'reference', True, chroms=(1,))
    before = path.read_bytes()
    config = tmp_path/'reference_config.py'
    config.write_text(config.read_text().replace("SIBLINGS = ['A', 'B', 'C']",
                                                 "SIBLINGS = ['missing_kit']"), encoding='utf-8')
    result = subprocess.run([sys.executable, str(ROOT/'Visual_Phaser.V1.3.2.py'), str(config)],
                            cwd=ROOT, env=dict(os.environ, VP_GUI_RUN='1'), input='overwrite\n',
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 2
    assert '[VP_INPUT_ERROR]' in result.stdout
    assert path.read_bytes() == before


@pytest.mark.parametrize('choice, reply', [(10, 'overwrite\n'), (20, 'abort\n'), (30, 'abort\n')])
def test_gui_overwrite_dialog_defaults_to_abort_and_sends_only_explicit_yes(choice, reply):
    source = ast.parse((ROOT/'VP_Config_GUI.py').read_text(encoding='utf-8-sig'))
    frame = next(n for n in source.body if isinstance(n, ast.ClassDef) and n.name == 'VPConfigBoaFrame')
    method = next(n for n in frame.body if isinstance(n, ast.FunctionDef) and n.name == '_confirm_workbook_overwrite')
    dialog = SimpleNamespace(SetYesNoLabels=lambda *labels: None,
                              ShowModal=lambda: choice, Destroy=lambda: None)
    dialogs = []
    def create_dialog(*args):
        dialogs.append(args)
        return dialog
    wx_stub = SimpleNamespace(MessageDialog=create_dialog, YES_NO=1, NO_DEFAULT=2, ICON_WARNING=4, ID_YES=10)
    namespace: dict[str, Any] = {'wx': wx_stub}
    exec(compile(ast.Module(body=[method], type_ignores=[]), 'overwrite dialog', 'exec'), namespace)
    process = SimpleNamespace(poll=lambda: None, stdin=StringIO())
    editor = SimpleNamespace(_set_status=lambda message: None)
    namespace['_confirm_workbook_overwrite'](editor, process, 'reference.xlsx')
    assert process.stdin.getvalue() == reply
    assert dialogs[0][-1] & wx_stub.NO_DEFAULT
    assert 'manual edits' in dialogs[0][1]


def test_gui_routes_overwrite_request_without_displaying_internal_protocol():
    source = ast.parse((ROOT/'VP_Config_GUI.py').read_text(encoding='utf-8-sig'))
    frame = next(n for n in source.body if isinstance(n, ast.ClassDef) and n.name == 'VPConfigBoaFrame')
    methods: list[ast.stmt] = [n for n in frame.body if isinstance(n, ast.FunctionDef)
               and n.name in ('_stream_process_output', '_finish_run')]
    requested, output, statuses, errors = [], [], [], []
    wx_stub = SimpleNamespace(OK=1, ICON_ERROR=2, CallAfter=lambda function, *args: function(*args),
                              MessageBox=lambda *args: errors.append(args))
    namespace: dict[str, Any] = {'wx': wx_stub, 'json': json}
    exec(compile(ast.Module(body=methods, type_ignores=[]), 'overwrite routing', 'exec'), namespace)
    process = SimpleNamespace(stdout=StringIO('[VP_OVERWRITE_REQUEST] '+json.dumps('reference.xlsx')+'\n'
                                               '[VP_RUN_ABORTED] Run aborted.\n'),
                              wait=lambda: 0, poll=lambda: 0, stdin=StringIO())
    editor = SimpleNamespace(programOutputText=SimpleNamespace(AppendText=output.append),
                             _set_status=statuses.append, _run_process=process, _stopping_process=None,
                             runButton=SimpleNamespace(Enable=lambda enabled: None),
                             closeButton=SimpleNamespace(Enable=lambda enabled: None),
                             _confirm_workbook_overwrite=lambda process, path: requested.append(path))
    editor._finish_run = lambda *args: namespace['_finish_run'](editor, *args)
    namespace['_stream_process_output'](editor, process, 'Visual_Phaser.py')
    assert requested == ['reference.xlsx']
    assert not any('[VP_OVERWRITE_REQUEST]' in text for text in output)
    assert statuses[-1] == 'Run aborted; existing workbook kept'
    assert not errors
    assert process.stdin.closed


def members(path):
    with zipfile.ZipFile(path) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def test_raw_missing_coverage_survives_loading_and_does_not_change_genetics(tmp_path, vp, monkeypatch):
    inputs, output, _ = make_inputs(tmp_path)
    a_path, b_path = inputs/'A_raw_dna.txt', inputs/'B_raw_dna.txt'
    a = pd.read_csv(a_path, sep='\t')
    a.loc[100, 'allele2'] = 'X'  # Partial no-call retained by the legacy loader.
    a.loc[110, ['allele1', 'allele2']] = '-'  # Filtered by that loader.
    a.to_csv(a_path, sep='\t', index=False)
    b = pd.read_csv(b_path, sep='\t').drop(index=120)  # A marker absent from one kit.
    b.to_csv(b_path, sep='\t', index=False)
    cache = {}
    for kit in ['A', 'B', 'C']:
        _, frame = vp.agnostic_load_individual_dna(kit, str(inputs), 'X')
        assert frame is not None
        cache[kit] = frame
    assert (1, 2100000) in cache['A'].attrs['missing_coverage']
    merged = pd.merge(cache['A'], cache['B'], on=['rsid', 'chromosome', 'position'],
                      suffixes=('_1', '_2'))
    positions, observed = vp.pair_visual_coverage(cache['A'], cache['B'], merged, 1)
    for bp in [2000000, 2100000]:
        assert not observed[np.searchsorted(positions, bp)]
    assert 2200000 not in positions  # Untyped in one kit, not an explicit no-call.
    assert observed[np.searchsorted(positions, 2300000)]

    monkeypatch.setattr(vp, 'worker_dna_cache', cache)
    config = dict(vars(vp._cfg))
    config.update(WORKING_DIRECTORY=str(output), REFERENCE_CM=100, LINEAR_CHROMOSOME=True,
                  CHROM_TRUE_SIZE=False, RESOLUTION=5, COUSINS=[], REPAIR_FILES=True,
                  HIR_CUTOFF=1, FIR_CUTOFF=1, HIR_SNP_MIN=10, FIR_SNP_MIN=10)
    pairs = [('A', 'B'), ('A', 'C'), ('B', 'C')]
    args = (1, pairs, ['A', 'B', 'C'], str(inputs), np.array([1, 2000000, 4000000, END]),
            np.array([0, 10, 70, 100]), END, ['A', 'B', 'C'], config)
    shaded = vp.thread_chromosome(*args)
    assert shaded is not None
    with Image.open(output/'A-B 1.png') as image:
        shaded_pixels = np.asarray(image).copy()
    monkeypatch.setattr(vp, 'pair_visual_coverage', lambda *args: None)
    baseline = vp.thread_chromosome(*args)
    assert baseline is not None
    with Image.open(output/'A-B 1.png') as image:
        baseline_pixels = np.asarray(image)
        assert np.array_equal(shaded_pixels[:20], baseline_pixels[:20])
        assert not np.array_equal(shaded_pixels[20:], baseline_pixels[20:])
    for key in ['layout', 'rp_labels', 'arp_info']:
        assert shaded[key] == baseline[key]
    for (pair, hir, fir), (old_pair, old_hir, old_fir) in zip(shaded['tables'], baseline['tables']):
        assert pair == old_pair
        pd.testing.assert_frame_equal(hir, old_hir)
        pd.testing.assert_frame_equal(fir, old_fir)


@pytest.mark.parametrize('cm', [False, True])
def test_cousin_hir_and_nonmatch_bands_survive_different_marker_sets(tmp_path, cm):
    inputs, output, maps = make_inputs(tmp_path)
    path = inputs/'A_raw_dna.txt'
    a = pd.read_csv(path, sep='\t')
    a['allele1'], a['allele2'] = 'A', 'A'
    a.to_csv(path, sep='\t', index=False)
    path = inputs/'X_raw_dna.txt'
    cousin = pd.read_csv(path, sep='\t')
    cousin['allele1'] = np.where(cousin['position'].between(3000000, 4999999), 'G', 'A')
    cousin['allele2'] = 'G'
    cousin = cousin.loc[(cousin['position']-1000000) % 20000 == 0].copy()
    extra = cousin.copy()
    extra['position'] += 5000
    extra['rsid'] += '_other_array'
    pd.concat([cousin, extra]).sort_values(['chromosome', 'position']).to_csv(path, sep='\t', index=False)

    path = run_engine(tmp_path, inputs, output, maps, 'reference', cm, chroms=(1,), resolution=5)
    run_engine(tmp_path, inputs, output, maps, 'reference', cm, cousins=True,
               chroms=(1,), resolution=5, save_segments=True)
    layout = read_layouts(path)[0]['Chr1']
    wb = load_workbook(path)
    try:
        ws = wb['Chr1']
        row = next(cell.row for cells in ws.iter_rows(min_col=7, max_col=7)
                   for cell in cells if cell.value == 'A-X')
        graphic = next(im for im in getattr(ws, '_images') if im.anchor._from.row+1 == row)
        with Image.open(BytesIO(graphic._data())) as image:
            assert image.getpixel((int(x_position(2000000, layout)), 27)) == (0, 0, 255)
            assert image.getpixel((int(x_position(4000000, layout)), 27)) == (0, 0, 0)
    finally:
        wb.close()
    segments = json.loads((output/'reference_segments.json').read_text())['segments']
    hir = [s for s in segments if s['Pair'] == 'A-X' and s['Type'] == 'HIR']
    assert any(s['Start'] <= 2000000 <= s['End'] for s in hir)
    assert not any(s['Start'] <= 4000000 <= s['End'] for s in hir)


def test_physical_rp_grouping_uses_bp_distances_and_labels_shared_kit(vp):
    positions = np.array([0, 1000000, 1100000, 2000000, 2100000, 3000000, 0])
    selected, labels = vp.select_rp_boundaries(
        [1, 2, 3, 4, 6], ['A-B', 'A-C', 'A-B', 'B-C', 'A-C'],
        positions, END, 750, True, ['A', 'B', 'C'])
    assert selected == [1050000, 2050000]
    assert labels == {1050000: 'A', 2050000: 'B'}
    # A zero tolerance still permits exact-coordinate votes.
    selected, labels = vp.select_rp_boundaries(
        [1, 1], ['A-B', 'B-C'], positions, END, 0, True, ['A', 'B', 'C'])
    assert selected == [1000000]
    assert labels == {1000000: 'B'}


def test_only_nir_hir_groups_are_centered_and_fir_boundaries_stay_fixed(vp):
    positions = np.array([3616601, 4328476, 25398545, 27398467])
    selected, labels = vp.select_rp_boundaries(
        [0, 1, 2, 3], ['Diane-Tom', 'Diane-Ray', 'Diane-Tom', 'Diane-Tom'],
        positions, END, 750, True, ['Diane', 'Tom', 'Ray'],
        ['nir_hir', 'nir_hir', 'fir', 'fir'])
    assert selected == [3972539, 25398545, 27398467]
    assert labels[3972539] == 'Diane'


def test_nearby_nir_hir_is_absorbed_by_fir_without_merging_same_pair_fir_boundaries(vp):
    positions = np.array([1000000, 1200000, 1400000, 1600000])
    selected, _ = vp.select_rp_boundaries(
        [0, 1, 2, 3], ['A-B', 'A-C', 'A-C', 'A-B'], positions, END, 750,
        True, ['A', 'B', 'C'], ['nir_hir', 'fir', 'fir', 'nir_hir'])
    assert selected == [1200000, 1400000]
    # Even a FIR near the chromosome origin is retained as a fixed boundary.
    selected, _ = vp.select_rp_boundaries(
        [0], ['A-B'], np.array([100000]), END, 750, False, ['A', 'B', 'C'], ['fir'])
    assert selected == [100000]


def test_close_fir_edges_from_two_ray_pairings_form_one_rp(vp):
    selected, labels = vp.select_rp_boundaries(
        [0, 1], ['Diane-Ray', 'Tom-Ray'], np.array([83482711, 83790596]),
        END, 750, True, ['Diane', 'Tom', 'Ray'], ['fir', 'fir'])
    assert selected == [83482711]
    assert labels == {83482711: 'Ray'}


def test_close_fir_edges_from_disjoint_pairings_stay_separate(vp):
    selected, _ = vp.select_rp_boundaries(
        [0, 1], ['A-B', 'C-D'], np.array([1000000, 1200000]),
        END, 750, True, ['A', 'B', 'C', 'D'], ['fir', 'fir'])
    assert selected == [1000000, 1200000]


def test_fir_group_requires_one_common_sibling_and_does_not_chain_beyond_tolerance(vp):
    selected, _ = vp.select_rp_boundaries(
        [0, 1, 2, 3], ['A-B', 'A-C', 'B-C', 'A-D'],
        np.array([1000000, 1100000, 1200000, 1800000]),
        END, 750, True, ['A', 'B', 'C', 'D'], ['fir']*4)
    assert selected == [1000000, 1200000, 1800000]


def test_centering_keeps_original_group_assignment_window(vp):
    positions = np.array([1000000, 1500000, 2000000])
    selected, labels = vp.select_rp_boundaries(
        [0, 1, 2], ['A-B', 'A-C', 'B-C'], positions, END, 750,
        True, ['A', 'B', 'C'], ['nir_hir', 'fir', 'nir_hir'])
    assert selected == [1500000]
    assert labels == {1500000: 'A'}


def test_worker_marks_orange_transitions_as_fixed_without_changing_segment_tables(tmp_path, vp, monkeypatch):
    inputs, output, _ = make_inputs(tmp_path)
    cache = {}
    for kit in ['A', 'B', 'C']:
        _, frame = vp.agnostic_load_individual_dna(kit, str(inputs), 'X')
        cache[kit] = frame
    monkeypatch.setattr(vp, 'worker_dna_cache', cache)
    captured = []
    select = vp.select_rp_boundaries
    def record(*args):
        captured.extend(kind for index, kind in zip(args[0], args[-1]) if args[2][index] > 0)
        return select(*args)
    monkeypatch.setattr(vp, 'select_rp_boundaries', record)
    config = dict(vars(vp._cfg))
    config.update(WORKING_DIRECTORY=str(output), REFERENCE_CM=100, LINEAR_CHROMOSOME=False,
                  CHROM_TRUE_SIZE=False, RESOLUTION=5, COUSINS=[], REPAIR_FILES=False,
                  HIR_CUTOFF=1, FIR_CUTOFF=1, HIR_SNP_MIN=10, FIR_SNP_MIN=10,
                  RP_SET_RULES='legacy')
    result = vp.thread_chromosome(1, [('A', 'B'), ('A', 'C'), ('B', 'C')],
                                  ['A', 'B', 'C'], str(inputs),
                                  np.array([1, 2000000, 4000000, END]), np.array([0, 10, 70, 100]),
                                  END, ['A', 'B', 'C'], config)
    assert result is not None
    assert captured and set(captured) == {'fir'}
    assert result['layout']['rps'] == [3000000, 5000000]
    # FIR table endpoints remain upstream marker positions, including the
    # last supporting marker before the detected display transition.
    fir_ab = next(fir for pair, _, fir in result['tables'] if pair == 'A-B')
    assert fir_ab['Finish Mb'].tolist() == [2990000]


@pytest.mark.parametrize('tolerance_kb', [250, 750])
def test_kb_tolerance_at_resolution_five_creates_columns_and_assignments(tmp_path, tolerance_kb):
    inputs, output, maps = make_inputs(tmp_path)
    for cm in (False, True):
        path = run_engine(tmp_path, inputs, output, maps, 'high_cm' if cm else 'high_bp',
                          cm, chroms=(1,), resolution=5, tolerance_kb=tolerance_kb)
        layouts, _ = read_layouts(path)
        layout = layouts['Chr1']
        assert len(layout['rps']) >= 2
        assert all(b-a >= tolerance_kb*1000 for a, b in zip(layout['rps'], layout['rps'][1:]))
        wb = load_workbook(path, read_only=True)
        try:
            ws = wb['Chr1']
            # Three pair tracks end at row 7; assignments are placed on row 10.
            for bp in layout['rps']:
                column = 7+layout['boundaries'].index(bp)
                assert ws.cell(10, column).value in ['A', 'B', 'C']
                assert ws.cell(2, column+1).value == display_position(bp, layout)
        finally:
            wb.close()


def test_cli_graphics_bp_and_cm_have_aligned_columns_and_preserve_rp_selection(tmp_path):
    inputs, output, maps = make_inputs(tmp_path)
    layouts = []
    pictures = []
    unrelated = output/'keep.png'
    unrelated.write_bytes(b'unrelated user image')
    for cm in (False, True):
        path = run_engine(tmp_path, inputs, output, maps, 'cm' if cm else 'bp', cm)
        saved, _ = read_layouts(path)
        layout = saved['Chr1']
        layouts.append(layout)
        wb = load_workbook(path)
        try:
            ws = wb['Chr1']
            assert ws['G1'].value == ('Scale (cM)' if cm else 'Scale (Mb)')
            assert ws['G2'].value == ('RP position (cM)' if cm else 'RP position (Mb)')
            images = {im.anchor._from.row+1: im for im in getattr(ws, '_images')}
            assert images[3].anchor.to.col == 7+len(layout['widths'])
            data = images[3]._data()
            pictures.append(data)
            with Image.open(BytesIO(data)) as image:
                assert image.width == layout['pixels'][-1]
                x = round(float(x_position(3000000, layout)))
                assert image.getpixel((x-2, 5)) == (50, 205, 50)
                assert image.getpixel((x+2, 5)) == (255, 255, 0)
            for bp in layout['rps']:
                col = 8+layout['boundaries'].index(bp)
                assert ws.cell(2, col).value == display_position(bp, layout)
        finally:
            wb.close()
    assert layouts[0]['rps'] == layouts[1]['rps']
    assert layouts[0]['widths'] != layouts[1]['widths']
    assert pictures[0] != pictures[1]
    assert unrelated.read_bytes() == b'unrelated user image'


def test_cousin_append_preserves_manual_cells_other_sheets_and_custom_parts(tmp_path):
    inputs, output, maps = make_inputs(tmp_path)
    path = run_engine(tmp_path, inputs, output, maps, 'reference', True)
    # openpyxl constructs this synthetic manual-edit fixture only.
    wb = load_workbook(path)
    ws = wb['Chr1']
    ws['H60'] = '=SUM(1,2)'
    ws['H60'].comment = Comment('manual note', 'synthetic tester')
    manual_image = tmp_path/'manual.png'
    Image.new('RGB', (80, 400), 'purple').save(manual_image)
    ws.add_image(XLImage(manual_image), 'H70')
    wb.save(path)
    wb.close()
    parts = members(path)
    parts['customXml/manual.xml'] = b'<manual>preserve byte for byte</manual>'
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for name, value in parts.items():
            archive.writestr(name, value)
    before = members(path)
    run_engine(tmp_path, inputs, output, maps, 'reference', True, cousins=True, chroms=(1,))
    after = members(path)
    for name, value in before.items():
        if name in ('xl/worksheets/sheet2.xml', 'xl/drawings/drawing2.xml', 'customXml/manual.xml') or 'comment' in name.lower() or name.endswith('.vml'):
            assert after[name] == value
    wb = load_workbook(path)
    try:
        assert wb['Chr1']['H60'].value == '=SUM(1,2)'
        assert wb['Chr1']['H60'].comment.text == 'manual note'
        rows = [im.anchor._from.row+1 for im in getattr(wb['Chr1'], '_images')]
        assert len(rows) == 8  # ruler + 3 siblings + manual picture + 3 cousins
        assert 70 in rows
        assert sum(row > 90 for row in rows) == 3
    finally:
        wb.close()


def test_cousin_graphics_follow_column_g_instead_of_long_left_tables(tmp_path):
    inputs, output, maps = make_inputs(tmp_path)
    path = run_engine(tmp_path, inputs, output, maps, 'reference', True, chroms=(1,))
    wb = load_workbook(path)
    ws = wb['Chr1']
    last_label = max(row[0].row for row in ws.iter_rows(min_col=7, max_col=7) if row[0].value is not None)
    first_row = last_label+3
    # Extend only the table area. Graphics should still start at the upstream row.
    ws['C120'] = 'manual table note'
    ws['C120'].comment = Comment('keep this table note', 'synthetic tester')
    old_cells = {(cell.row, cell.column): cell.value
                 for row in ws.iter_rows(max_col=6) for cell in row if cell.value is not None}
    wb.save(path)
    wb.close()
    run_engine(tmp_path, inputs, output, maps, 'reference', True, cousins=True, chroms=(1,))
    wb = load_workbook(path)
    try:
        ws = wb['Chr1']
        assert [ws.cell(first_row+2*i, 7).value for i in range(3)] == ['A-X', 'B-X', 'C-X']
        rows = [im.anchor._from.row+1 for im in getattr(ws, '_images')]
        assert rows[-3:] == [first_row, first_row+2, first_row+4]
        for (row, col), value in old_cells.items():
            assert ws.cell(row, col).value == value
        assert ws['C120'].comment.text == 'keep this table note'
    finally:
        wb.close()
    # A second append follows the last cousin label, with the same three-row gap.
    run_engine(tmp_path, inputs, output, maps, 'reference', True, cousins=True, chroms=(1,))
    wb = load_workbook(path)
    try:
        assert wb['Chr1'].cell(first_row+7, 7).value == 'A-X'
    finally:
        wb.close()


def test_hidden_no_match_tracks_do_not_leave_extra_graphic_rows(tmp_path):
    inputs, output, maps = make_inputs(tmp_path)
    for kit, genotype in [('B', 'G'), ('X', 'A')]:
        path = inputs/(kit+'_raw_dna.txt')
        frame = pd.read_csv(path, sep='\t')
        frame['allele1'], frame['allele2'] = genotype, genotype
        frame.to_csv(path, sep='\t', index=False)
    path = run_engine(tmp_path, inputs, output, maps, 'reference', False, chroms=(1,))
    run_engine(tmp_path, inputs, output, maps, 'reference', False, cousins=True,
               chroms=(1,), show_no_matches=False)
    wb = load_workbook(path)
    try:
        ws = wb['Chr1']
        matches = [(cell.row, cell.value) for row in ws.iter_rows(min_col=7, max_col=7)
                   for cell in row if isinstance(cell.value, str) and cell.value.endswith('-X')]
        assert [name for _, name in matches] == ['A-X', 'C-X']
        first, second = matches[0][0], matches[1][0]
        assert first is not None and second is not None
        assert second-first == 2
    finally:
        wb.close()


def test_cell_collision_rejects_append_without_modifying_workbook(tmp_path):
    old, addition = Workbook(), Workbook()
    ws, extra = old.active, addition.active
    assert ws is not None and extra is not None
    ws.title = extra.title = 'Chr1'
    ws['G22'], extra['G22'] = 'manual graphic note', 'new cousin'
    path = tmp_path/'collision.xlsx'
    old.save(path)
    before = path.read_bytes()
    with pytest.raises(ValueError, match='existing worksheet cell: G22'):
        append_workbook(path, addition)
    assert path.read_bytes() == before


def test_failed_append_is_transactional(tmp_path, monkeypatch):
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = 'Chr1'
    ws['A1'] = 'manual'
    path = tmp_path/'manual.xlsx'
    wb.save(path)
    original = path.read_bytes()
    addition = Workbook()
    sheet = addition.active
    assert sheet is not None
    sheet.title = 'Chr1'
    sheet['A2'] = 'new'
    import vp_workbook
    def fail(*args):
        raise PermissionError('synthetic commit failure')
    monkeypatch.setattr(vp_workbook.os, 'replace', fail)
    with pytest.raises(PermissionError):
        append_workbook(path, addition)
    assert path.read_bytes() == original


def test_append_preserves_custom_number_formats_and_maps_new_styles(tmp_path):
    old, new = Workbook(), Workbook()
    original, extra = old.active, new.active
    assert original is not None and extra is not None
    original.title = extra.title = 'Chr1'
    original['A1'] = 1.25
    original['A1'].number_format = '0.000000%'
    extra['A2'] = 1.25
    extra['A2'].number_format = '#,##0.000'
    extra['A2'].font = Font(color='FF0000', bold=True)
    path = tmp_path/'styles.xlsx'
    old.save(path)
    append_workbook(path, new)
    wb = load_workbook(path)
    try:
        assert wb['Chr1']['A1'].number_format == '0.000000%'
        assert wb['Chr1']['A2'].number_format == '#,##0.000'
        assert wb['Chr1']['A2'].font.bold is True
        assert wb['Chr1']['A2'].font.color.rgb == '00FF0000'
    finally:
        wb.close()


def test_xml_namespaces_used_in_compatibility_attributes_remain_declared():
    import xml.etree.ElementTree as ET
    data = b'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:x14ac="http://schemas.microsoft.com/office/spreadsheetml/2009/9/ac" mc:Ignorable="x14ac"><sheetData/></worksheet>'
    result = serialize(ET.fromstring(data), data)
    assert b'xmlns:x14ac=' in result
    assert ET.fromstring(result).get('{http://schemas.openxmlformats.org/markup-compatibility/2006}Ignorable') == 'x14ac'
