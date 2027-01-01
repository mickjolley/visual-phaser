"""Run logs persist live output independently of GUI event delivery."""
import ast
import glob
import json
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Dict

from vp_run_log import RunLog
import vp_run_log


ROOT = Path(__file__).resolve().parents[1]


def gui_method(name: str, namespace: Dict[str, Any]) -> Callable[..., Any]:
    tree = ast.parse((ROOT / 'VP_Config_GUI.py').read_text(encoding='utf-8-sig'))
    frame = next(node for node in tree.body if isinstance(node, ast.ClassDef)
                 and node.name == 'VPConfigBoaFrame')
    method = next(node for node in frame.body if isinstance(node, ast.FunctionDef)
                  and node.name == name)
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(ROOT / 'VP_Config_GUI.py'),
                 'exec'), namespace)
    return namespace[name]


def test_run_logs_are_unique_and_persist_each_write(tmp_path, monkeypatch):
    monkeypatch.setattr(vp_run_log, 'datetime', SimpleNamespace(now=lambda: SimpleNamespace(
        strftime=lambda pattern: '20261228_120000_000000')))
    workbook = tmp_path / 'results' / 'family.xlsx'
    errors = []
    first = RunLog(workbook, errors.append)
    second = RunLog(workbook, errors.append)
    assert first.path.parent == workbook.parent
    assert first.path.name.startswith('family_') and first.path.suffix == '.log'
    assert first.path != second.path
    first.write('[VP_RP] Chr3: uncertainty\n')
    assert first.path.read_text(encoding='utf-8') == '[VP_RP] Chr3: uncertainty\n'
    first.write('Unicode: \u00e9\n')
    assert first.path.read_text(encoding='utf-8').endswith('Unicode: \u00e9\n')
    assert second.path.read_text(encoding='utf-8') == ''
    assert not errors


def test_logging_failure_is_reported_once_without_stopping_output(tmp_path, monkeypatch):
    errors = []
    log = RunLog(tmp_path / 'family.xlsx', errors.append)

    def fail(*args, **kwargs):
        raise OSError('disk full')

    monkeypatch.setattr(Path, 'open', fail)
    log.write('first\n')
    log.write('second\n')
    assert len(errors) == 1 and 'disk full' in errors[0]


def test_stream_logs_before_gui_callbacks_and_keeps_failed_run(tmp_path):
    queued, errors = [], []
    log = RunLog(tmp_path / 'family.xlsx', errors.append)
    lines = ['[VP_RP] Chr3: 23 local RP candidates\n',
             '[VP_RP_AUDIT] Chr3: 447 joint intervals checked\n',
             'Traceback: example failure\n']

    class LiveOutput:
        index = 0
        closed = False

        def readline(self):
            # Each previous line is already readable without processing GUI events.
            assert log.path.read_text(encoding='utf-8') == ''.join(lines[:self.index])
            if self.index == len(lines):
                return ''
            line = lines[self.index]
            self.index += 1
            return line

        def close(self):
            self.closed = True

    namespace = {'wx': SimpleNamespace(CallAfter=lambda *args: queued.append(args)),
                 'json': json}
    method = gui_method('_stream_process_output', namespace)
    editor = SimpleNamespace(programOutputText=SimpleNamespace(AppendText=lambda text: None),
                             _finish_run=lambda *args: None)
    process = SimpleNamespace(stdout=LiveOutput(), wait=lambda: 1,
                              vp_output_log=log)
    method(editor, process, 'Visual_Phaser.py')
    assert log.path.read_text(encoding='utf-8') == ''.join(lines)
    assert process.stdout.closed and not errors
    assert queued[-1][3] == 1


def test_launch_places_log_beside_workbook_relative_to_engine(tmp_path):
    queued, output, messages = [], [], []
    launched = {}

    def popen(command, **kwargs):
        launched.update(command=command, **kwargs)
        return SimpleNamespace(poll=lambda: None)

    namespace = dict(os=os, glob=glob, __file__=str(ROOT / 'VP_Config_GUI.py'),
        sys=SimpleNamespace(executable='python'), RunLog=RunLog, LoggedPopen=popen,
        platform=SimpleNamespace(system=lambda: 'Windows'),
        subprocess=SimpleNamespace(PIPE=-1, STDOUT=-2, Popen=popen),
        threading=SimpleNamespace(Thread=lambda **kwargs: SimpleNamespace(
            start=lambda: queued.append(kwargs))),
        wx=SimpleNamespace(OK=1, ICON_ERROR=2, ICON_WARNING=4,
            CallAfter=lambda function, *args: function(*args),
            MessageBox=lambda *args: messages.append(args)))
    editor = SimpleNamespace(_run_process=None, _is_dirty=False, config_path='',
        configBook=SimpleNamespace(SetSelection=lambda index: None),
        workingDirText=SimpleNamespace(GetValue=lambda: os.path.relpath(tmp_path, ROOT)),
        excelFileNameText=SimpleNamespace(GetValue=lambda: 'family'),
        programOutputText=SimpleNamespace(SetValue=lambda text: None, AppendText=output.append),
        runButton=SimpleNamespace(Enable=lambda enabled: None),
        closeButton=SimpleNamespace(Enable=lambda enabled: None),
        _stream_process_output=lambda *args: None, _set_status=lambda text: None)
    gui_method('OnRunButton', namespace)(editor, None)
    log = editor._run_process.vp_output_log
    assert log.path.parent.resolve() == tmp_path.resolve()
    assert log.path.read_text(encoding='utf-8') == ''.join(output)
    assert launched['env']['PYTHONUNBUFFERED'] == '1'
    assert len(queued) == 1 and not messages
