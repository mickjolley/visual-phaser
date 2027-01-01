"""Application/GUI integration of the shared chromosome-wide inference path."""

import ast
from io import BytesIO
import glob
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from typing import Any

import numpy as np
import pandas as pd
from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet
from PIL import Image

from conftest import ENGINE_PATH
from test_graphics import make_inputs, run_engine
from vp_graphics import audit_rendered_inheritance
from vp_rp_pipeline import chromosome_genotypes, inferred_rp_labels
from vp_run_log import RunLog
from vp_workbook import read_layouts


ROOT = Path(__file__).resolve().parents[1]


def assert_inferred_workbook(path):
    diagnostics = json.loads(
        path.with_name(
            path.stem + '_rp_decisions.json'
        ).read_text()
    )

    assert diagnostics['algorithm'] == 'chromosome_wide_inference'
    assert set(diagnostics['chromosome_inferences']) == {'1', '2'}

    layouts, _ = read_layouts(path)
    wb = load_workbook(path)

    for chrom, result in diagnostics['chromosome_inferences'].items():
        ws = wb['Chr' + chrom]
        layout = layouts[ws.title]

        assert isinstance(ws, Worksheet)

        assert layout['rps'] == sorted({
            e['position_bp']
            for e in result['events']
        })

        labels, _ = inferred_rp_labels(result, True)

        for bp, label in labels.items():
            cell = ws.cell(
                10,
                7 + layout['boundaries'].index(bp),
            )

            assert cell.value == label
            assert cell.comment is not None
            assert 'chromosome_wide_inference' in cell.comment.text

        arrays = {
            ws.cell(im.anchor._from.row + 1, 7).value:
                np.array(Image.open(BytesIO(im._data())))
            for im in getattr(ws, '_images')
            if im.anchor._from.row in (2, 4, 6)
        }

        assert audit_rendered_inheritance(
            arrays,
            layout,
        )['inconsistent_pixels'] == 0

    wb.close()

    return diagnostics


def test_normal_engine_improved_uses_joint_path_and_serialized_graphics(
    tmp_path,
):
    inputs, output, maps = make_inputs(tmp_path)

    path = run_engine(
        tmp_path,
        inputs,
        output,
        maps,
        'joint',
        True,
        rp_set_rules='improved',
    )

    assert_inferred_workbook(path)


def test_auto_assignment_off_keeps_global_positions_but_omits_labels(
    tmp_path,
):
    inputs, output, maps = make_inputs(tmp_path)

    path = run_engine(
        tmp_path,
        inputs,
        output,
        maps,
        'joint',
        False,
        rp_set_rules='improved',
    )

    expected = read_layouts(path)[0]

    cfg = tmp_path / 'joint_config.py'

    text = cfg.read_text().replace(
        'AUTO_RP_ASSIGN = True',
        'AUTO_RP_ASSIGN = False',
    )

    text = text.replace(
        "EXCEL_FILE_NAME = 'joint'",
        "EXCEL_FILE_NAME = 'unlabelled'",
    )

    cfg.write_text(text)

    result = subprocess.run(
        [sys.executable, str(ENGINE_PATH), str(cfg)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert result.returncode == 0, result.stdout + result.stderr

    target = output / 'unlabelled.xlsx'

    layouts, _ = read_layouts(target)

    assert layouts == expected

    wb = load_workbook(target, read_only=True)

    for title, layout in layouts.items():
        assert all(
            wb[title].cell(
                10,
                7 + layout['boundaries'].index(bp),
            ).value is None
            for bp in layout['rps']
        )

    wb.close()


def test_cached_raw_genotypes_mask_duplicate_positions_without_editing_inputs():
    a = pd.DataFrame(dict(
        chromosome=[1, 1, 1, 2],
        position=[10, 10, 20, 10],
        allele1=['A', 'G', 'A', 'A'],
        allele2=['A', 'G', 'G', 'A'],
    ))

    b = pd.DataFrame(dict(
        chromosome=[1, 1],
        position=[10, 20],
        allele1=['A', 'G'],
        allele2=['A', 'G'],
    ))

    originals = [
        f.copy(deep=True)
        for f in (a, b)
    ]

    (positions, calls), duplicates = chromosome_genotypes(
        {'A': a, 'B': b},
        ['A', 'B'],
        1,
    )

    assert positions.tolist() == [10, 20]
    assert calls.tolist() == [[3, 2], [1, 2]]
    assert duplicates == {'A': 1, 'B': 0}

    pd.testing.assert_frame_equal(a, originals[0])
    pd.testing.assert_frame_equal(b, originals[1])


def test_gui_run_launches_latest_engine_with_saved_improved_config(
    tmp_path,
):
    inputs, output, maps = make_inputs(tmp_path)

    run_engine(
        tmp_path,
        inputs,
        output,
        maps,
        'seed',
        False,
        rp_set_rules='improved',
    )

    cfg = tmp_path / 'seed_config.py'

    cfg.write_text(
        cfg.read_text().replace(
            "EXCEL_FILE_NAME = 'seed'",
            "EXCEL_FILE_NAME = 'gui_run'",
        )
    )

    # Extract the actual GUI event handler without requiring wxPython
    # or opening a GUI window.

    tree = ast.parse(
        (ROOT / 'VP_Config_GUI.py').read_text(
            encoding='utf-8-sig'
        )
    )

    frame = next(
        n for n in tree.body
        if isinstance(n, ast.ClassDef)
        and n.name == 'VPConfigBoaFrame'
    )

    method = next(
        n for n in frame.body
        if isinstance(n, ast.FunctionDef)
        and n.name == 'OnRunButton'
    )

    messages = []

    # Supply the dependencies normally available within
    # VP_Config_GUI.py.

    namespace: dict[str, Any] = dict(
        __file__=str(ROOT / 'VP_Config_GUI.py'),
        os=os,
        sys=sys,
        glob=glob,
        subprocess=subprocess,
        RunLog=RunLog,
        LoggedPopen=subprocess.Popen,

        platform=SimpleNamespace(
            system=lambda: (
                'Windows' if os.name == 'nt' else 'Linux'
            )
        ),

        threading=SimpleNamespace(
            Thread=lambda **kwargs: SimpleNamespace(
                start=lambda: None
            )
        ),

        wx=SimpleNamespace(
            MessageBox=lambda *args: messages.append(args),
            CallAfter=lambda callback, *args: callback(*args),
            OK=1,
            ICON_ERROR=2,
            ICON_WARNING=4,
            ICON_INFORMATION=8,
        ),
    )

    exec(
        compile(
            ast.Module(
                body=[method],
                type_ignores=[],
            ),
            'GUI run handler',
            'exec',
        ),
        namespace,
    )

    # Simulate the GUI controls required by OnRunButton().

    editor = SimpleNamespace(
        _run_process=None,
        _is_dirty=False,
        config_path=str(cfg),

        workingDirText=SimpleNamespace(
            GetValue=lambda: str(output)
        ),

        excelFileNameText=SimpleNamespace(
            GetValue=lambda: 'gui_run'
        ),

        configBook=SimpleNamespace(
            SetSelection=lambda index: None
        ),

        programOutputText=SimpleNamespace(
            SetValue=lambda text: None,
            AppendText=lambda text: None,
        ),

        runButton=SimpleNamespace(
            Enable=lambda enabled: None
        ),

        closeButton=SimpleNamespace(
            Enable=lambda enabled: None
        ),

        _stream_process_output=lambda *args: None,
        _set_status=lambda text: None,
    )

    # Execute the actual GUI run handler.

    namespace['OnRunButton'](editor, None)

    assert not messages, messages

    process = editor._run_process

    assert process is not None

    # Verify that GUI run logging was initialized correctly.

    log_path = process.vp_output_log.path

    assert log_path.parent == output
    assert log_path.name.startswith('gui_run_')
    assert 'Starting ' in log_path.read_text(encoding='utf-8')

    # Wait for the actual Visual Phaser subprocess.

    stdout, stderr = process.communicate(
        '',
        timeout=60,
    )

    assert process.returncode == 0, stdout + str(stderr)
    assert '[VP_RP_INFERENCE]' in stdout

    assert_inferred_workbook(
        output / 'gui_run.xlsx'
    )


def test_improved_cousin_append_preserves_reference_rps_and_sibling_graphics(
    tmp_path,
):
    inputs, output, maps = make_inputs(tmp_path)

    path = run_engine(
        tmp_path,
        inputs,
        output,
        maps,
        'reference',
        True,
        rp_set_rules='improved',
    )

    layouts = read_layouts(path)[0]

    before = load_workbook(path)

    original = {
        ws.title: [
            im._data()
            for im in getattr(ws, '_images')
        ]
        for ws in before.worksheets
    }

    before.close()

    diagnostics = path.with_name(
        path.stem + '_rp_decisions.json'
    ).read_bytes()

    run_engine(
        tmp_path,
        inputs,
        output,
        maps,
        'reference',
        True,
        cousins=True,
        rp_set_rules='improved',
    )

    assert read_layouts(path)[0] == layouts

    assert path.with_name(
        path.stem + '_rp_decisions.json'
    ).read_bytes() == diagnostics

    after = load_workbook(path)

    for ws in after.worksheets:
        if not ws.title.startswith('Chr'):
            continue

        assert len(
            getattr(ws, '_images')
        ) > len(original[ws.title])

        assert [
            im._data()
            for im in getattr(
                ws,
                '_images',
            )[:len(original[ws.title])]
        ] == original[ws.title]

    after.close()


def test_automatic_rps_off_does_not_run_joint_inference(tmp_path):
    inputs, output, maps = make_inputs(tmp_path)

    run_engine(
        tmp_path,
        inputs,
        output,
        maps,
        'seed',
        False,
        rp_set_rules='improved',
    )

    cfg = tmp_path / 'seed_config.py'

    text = cfg.read_text().replace(
        'AUTO_REC_PNTS = True',
        'AUTO_REC_PNTS = False',
    )

    cfg.write_text(
        text.replace(
            "EXCEL_FILE_NAME = 'seed'",
            "EXCEL_FILE_NAME = 'manual'",
        )
    )

    result = subprocess.run(
        [sys.executable, str(ENGINE_PATH), str(cfg)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert result.returncode == 0, result.stdout + result.stderr

    assert '[VP_RP_INFERENCE]' not in result.stdout

    diagnostics = json.loads(
        (output / 'manual_rp_decisions.json').read_text()
    )

    assert 'chromosome_inferences' not in diagnostics

    assert all(
        not layout['rps']
        for layout in read_layouts(
            output / 'manual.xlsx'
        )[0].values()
    )
