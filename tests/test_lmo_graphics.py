"""Marker-order geometry, GUI round trips and normal/cousin output."""
import ast
import json
from pathlib import Path
import re
import subprocess
import sys
from types import SimpleNamespace
from typing import Any
from zipfile import ZipFile

import numpy as np
from openpyxl import Workbook, load_workbook
from PIL import Image
import pytest

from test_graphics import make_inputs, run_engine
from conftest import ENGINE_PATH
from vp_graphics import (coordinate, display_mode, display_position, make_layout,
                         pixel_positions, scale_image, set_columns, x_position)
from vp_workbook import read_layouts, write_layouts

ROOT = Path(__file__).resolve().parents[1]


def test_marker_order_compresses_sparse_gaps_and_has_a_consistent_inverse(tmp_path):
    positions = [100, 200, 300, 800000, 900000]
    layout = make_layout(1000000, [300, 800000], 1000, 'lmo', [], [], ['A', 'B'],
                         start=100, marker_positions=positions)
    xs = x_position(np.array(positions), layout)
    assert np.diff(xs) == pytest.approx(np.full(4, 200), abs=1)
    assert layout['mode'] == 'lmo'
    assert float(coordinate(800000, layout)) == 3
    assert display_position(800000, layout) == 0.8
    assert x_position(1000000, layout) == 1000
    assert x_position(pixel_positions(layout), layout) == pytest.approx(np.arange(1000)+0.5)
    bp = make_layout(1000000, [], 1000, False, [], [], [], start=100)
    assert float(x_position(800000, bp)-x_position(300, bp)) > 799
    assert float(x_position(800000, layout)-x_position(300, layout)) == pytest.approx(200, abs=1)
    scale_image(layout, tmp_path/'ruler.png')
    with Image.open(tmp_path/'ruler.png') as ruler:
        assert ruler.size == (1000, 35)
        assert ruler.getpixel((600, 32)) == (0, 0, 0)
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = 'Chr1'
    set_columns(ws, layout, True)
    assert ws['G1'].value == 'Scale (Mb, LMO)'
    assert ws.cell(2, 8+layout['boundaries'].index(800000)).value == 0.8
    write_layouts(wb, {'Chr1': layout})
    path = tmp_path/'saved.xlsx'
    wb.save(path)
    wb.close()
    restored = read_layouts(path)[0]['Chr1']
    assert restored['marker_bp'] == layout['marker_bp']
    assert x_position(np.array(positions), restored) == pytest.approx(xs)


@pytest.mark.parametrize('selection,expected', [(True, 'cm'), (False, 'bp'), ('lmo', 'lmo')])
def test_gui_scale_selection_round_trips_without_boolean_coercion(selection, expected):
    source = ast.parse((ROOT/'VP_Config_GUI.py').read_text(encoding='utf-8-sig'))
    frame = next(n for n in source.body if isinstance(n, ast.ClassDef) and n.name == 'VPConfigBoaFrame')
    names = {'_format_value', '_collect_control_value', '_populate_control', '_update_config_lines'}
    methods: list[ast.stmt] = [n for n in frame.body if isinstance(n, ast.FunctionDef) and n.name in names]
    namespace: dict[str, Any] = {'re': re}
    exec(compile(ast.Module(body=methods, type_ignores=[]), 'GUI scale controls', 'exec'), namespace)
    control = SimpleNamespace(value=None)
    control.SetValue = lambda value: setattr(control, 'value', value)
    control.GetValue = lambda: control.value
    editor = SimpleNamespace(controls={'LINEAR_CHROMOSOME': control})
    editor._collect_control_value = lambda *args: namespace['_collect_control_value'](editor, *args)
    editor._format_value = lambda *args: namespace['_format_value'](editor, *args)
    namespace['_populate_control'](editor, 'LINEAR_CHROMOSOME', control, selection)
    assert control.value == str(selection)
    value = editor._collect_control_value('LINEAR_CHROMOSOME', control)
    assert type(value) is type(selection) and value == selection
    saved = namespace['_update_config_lines'](editor, ['LINEAR_CHROMOSOME = False\n'])
    assert ast.literal_eval(saved[0].split('=', 1)[1]) == selection
    assert display_mode(value) == expected


@pytest.mark.parametrize('selection', ['True', 'false', 'invalid', None, 1])
def test_invalid_display_modes_are_rejected(selection):
    with pytest.raises(ValueError, match='LINEAR_CHROMOSOME'):
        display_mode(selection)


def test_marker_axis_requires_real_markers_and_rejects_corrupt_saved_axis(tmp_path):
    for positions in (None, [3], [3, 3], [1, np.nan]):
        with pytest.raises(ValueError, match='marker'):
            make_layout(100, [], 1000, 'lmo', [], [], [], marker_positions=positions)
    layout = make_layout(100, [], 1000, 'lmo', [], [], [], marker_positions=[1, 20, 90])
    layout['marker_bp'][1] = -1
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = 'Chr1'
    write_layouts(wb, {'Chr1': layout})
    path = tmp_path/'bad.xlsx'
    wb.save(path)
    wb.close()
    with pytest.raises(ValueError, match='marker-order axis'):
        read_layouts(path)


def test_normal_lmo_workflow_preserves_inference_and_cousin_append_axis(tmp_path):
    inputs, output, maps = make_inputs(tmp_path)
    bp = run_engine(tmp_path, inputs, output, maps, 'physical', False, chroms=(1,),
                    rp_set_rules='improved', save_segments=True)
    lmo = run_engine(tmp_path, inputs, output, maps, 'marker', 'lmo', chroms=(1,),
                     rp_set_rules='improved', save_segments=True)
    before = read_layouts(lmo)[0]
    assert before['Chr1']['mode'] == 'lmo'
    bp_d = json.loads(bp.with_name(bp.stem+'_rp_decisions.json').read_text())
    lmo_d = json.loads(lmo.with_name(lmo.stem+'_rp_decisions.json').read_text())
    assert bp_d['chromosome_inferences']['1']['events'] == lmo_d['chromosome_inferences']['1']['events']
    assert bp.with_name(bp.stem+'_segments.csv').read_bytes() == lmo.with_name(lmo.stem+'_segments.csv').read_bytes()
    with ZipFile(lmo) as package:
        original_images = {n: package.read(n) for n in package.namelist() if n.startswith('xl/media/')}
    config_text = (tmp_path/'marker_config.py').read_text()
    mismatch = tmp_path/'mismatch_config.py'
    mismatch.write_text(config_text.replace("LINEAR_CHROMOSOME = 'lmo'", 'LINEAR_CHROMOSOME = True')
                        .replace('COUSINS = []', "COUSINS = ['X']")
                        .replace('FILES_PATH = '+repr(str(inputs)), 'FILES_PATH = '+repr(str(tmp_path/'absent'))))
    original = lmo.read_bytes()
    result = subprocess.run([sys.executable, str(ENGINE_PATH), str(mismatch)],
                            cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert result.returncode == 2
    assert "Set LINEAR_CHROMOSOME = 'lmo'" in result.stdout
    assert lmo.read_bytes() == original
    # Cousins need not share all reference markers. Their axis must still come
    # from the reference metadata rather than being rebuilt from cousin input.
    dna = inputs/'X_raw_dna.txt'
    lines = dna.read_text().splitlines()
    dna.write_text('\n'.join([lines[0]]+lines[1::2])+'\n')
    run_engine(tmp_path, inputs, output, maps, 'marker', 'lmo', cousins=True,
               chroms=(1,), rp_set_rules='improved')
    assert read_layouts(lmo)[0] == before
    with ZipFile(lmo) as package:
        assert all(package.read(n) == data for n, data in original_images.items())
    wb = load_workbook(lmo, read_only=True)
    assert wb['Chr1']['G1'].value == 'Scale (Mb, LMO)'
    assert wb['Chr1']['A4'].value == 4
    wb.close()
