"""Analysis cancellation and completion races, without launching the GUI."""
import ast
from pathlib import Path
from types import MethodType, SimpleNamespace
from typing import Any

import pytest

import vp_process_control as control


ROOT = Path(__file__).resolve().parents[1]


def gui_methods() -> list[ast.stmt]:
    tree = ast.parse((ROOT/'VP_Config_GUI.py').read_text(encoding='utf-8-sig'))
    frame = next(node for node in tree.body if isinstance(node, ast.ClassDef)
                 and node.name == 'VPConfigBoaFrame')
    return [node for node in frame.body if isinstance(node, ast.FunctionDef)
            and node.name in ('OnStopButton', '_stop_running_process', '_finish_stop',
                             '_finish_run', 'OnRunButton')]


def make_editor():
    output, statuses, messages, queued = [], [], [], []
    namespace: dict[str, Any] = {
        'wx': SimpleNamespace(OK=1, ICON_ERROR=2,
            CallAfter=lambda function, *args: function(*args),
            MessageBox=lambda *args: messages.append(args)),
        'threading': SimpleNamespace(Thread=lambda **kwargs: SimpleNamespace(
            start=lambda: queued.append(kwargs))),
    }
    exec(compile(ast.Module(body=gui_methods(), type_ignores=[]), 'GUI run controls', 'exec'), namespace)
    buttons = {'run': False, 'stop': True}
    process = SimpleNamespace(poll=lambda: None)
    editor = SimpleNamespace(_run_process=process, _stopping_process=None,
        programOutputText=SimpleNamespace(AppendText=output.append),
        runButton=SimpleNamespace(Enable=lambda value: buttons.update(run=value)),
        closeButton=SimpleNamespace(Enable=lambda value: buttons.update(stop=value)),
        _set_status=statuses.append)
    for name, method in namespace.items():
        if callable(method):
            setattr(editor, name, MethodType(method, editor))
    return editor, namespace, process, buttons, output, statuses, messages, queued


def test_stop_is_nonblocking_and_ignores_repeated_clicks():
    editor, namespace, process, buttons, output, statuses, messages, queued = make_editor()
    stopped = []
    namespace['stop_process_tree'] = stopped.append
    editor.OnStopButton(None)
    editor.OnStopButton(None)
    assert len(queued) == 1 and not stopped
    assert editor._stopping_process is process and not buttons['stop']
    queued[0]['target'](*queued[0]['args'])
    assert stopped == [process]
    assert editor._run_process is None and editor._stopping_process is None
    assert buttons == {'run': True, 'stop': False}
    assert statuses[-1] == 'Run stopped' and '[VP_STOPPED]' in output[-1]
    assert not messages


def test_stop_failure_keeps_run_available_to_stop_again():
    editor, namespace, process, buttons, output, statuses, messages, queued = make_editor()
    def fail(process):
        raise RuntimeError('Access denied')
    namespace['stop_process_tree'] = fail
    editor.OnStopButton(None)
    queued[0]['target'](*queued[0]['args'])
    assert editor._run_process is process and editor._stopping_process is None
    assert buttons == {'run': False, 'stop': True}
    assert statuses[-1] == 'Could not stop run: Access denied'


@pytest.mark.parametrize('state', ['stopping', 'new_run'])
def test_cancelled_or_stale_completion_does_not_show_error_or_reset_controls(state):
    editor, _, process, buttons, output, statuses, messages, _ = make_editor()
    if state == 'stopping':
        editor._stopping_process = process
    else:
        editor._run_process = SimpleNamespace(poll=lambda: None)
    current = editor._run_process
    editor._finish_run(process, 'phaser.py', 1, [], [], False)
    assert editor._run_process is current and not messages and not statuses
    assert buttons == {'run': False, 'stop': True}


@pytest.mark.parametrize('return_code', [0, 2])
def test_normal_completion_reenables_run_and_disables_stop(return_code):
    editor, _, process, buttons, _, statuses, messages, _ = make_editor()
    process.poll = lambda: return_code
    editor._finish_run(process, 'phaser.py', return_code, [], [], False)
    assert editor._run_process is None
    assert buttons == {'run': True, 'stop': False}
    assert bool(messages) == (return_code != 0)


def test_start_and_stop_are_noops_when_not_applicable():
    editor, _, process, buttons, output, statuses, messages, queued = make_editor()
    editor.OnRunButton(None)  # Cannot launch while a run or cancellation owns the slot.
    editor._run_process = None
    editor.OnStopButton(None)
    assert not queued and not statuses and not messages


@pytest.mark.parametrize('return_code, parent_alive', [(0, True), (1, False), (1, True)])
def test_windows_stop_targets_only_owned_process_and_its_workers(monkeypatch, return_code, parent_alive):
    calls, waits = [], []
    def run(args, **kwargs):
        calls.append((args, kwargs))
        return SimpleNamespace(returncode=return_code, stderr='Cannot stop', stdout='')
    monkeypatch.setattr(control, 'os', SimpleNamespace(name='nt'))
    monkeypatch.setattr(control, 'subprocess', SimpleNamespace(run=run, CREATE_NO_WINDOW=123))
    process = SimpleNamespace(pid=4321, poll=lambda: None if parent_alive else 0,
                              wait=lambda **kwargs: waits.append(kwargs))
    if return_code and parent_alive:
        with pytest.raises(RuntimeError, match='Cannot stop'):
            control.stop_process_tree(process)
        assert not waits
    else:
        control.stop_process_tree(process)
        assert waits == [{'timeout': 10}]
    args, kwargs = calls[0]
    assert args == ['taskkill', '/PID', '4321', '/T', '/F']
    assert kwargs['creationflags'] == 123 and kwargs['timeout'] == 15
