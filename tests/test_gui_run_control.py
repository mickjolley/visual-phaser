"""GUI run/stop state and termination of a real synthetic Windows process tree."""
import ctypes
from ctypes import wintypes
import io
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest

from test_gui_config_lists import VPConfigBoaFrame
from visual_phaser.process_control import stop_process_tree


class Button:
    def __init__(self, enabled):
        self.enabled = enabled

    def Enable(self, enabled):
        self.enabled = enabled


class Output:
    def __init__(self):
        self.text = ''

    def SetValue(self, text):
        self.text = text

    def AppendText(self, text):
        self.text += text


class Process:
    pid = 12345

    def __init__(self):
        self.code = None
        self.stdout = io.StringIO('synthetic progress\n')

    def poll(self):
        return self.code

    def wait(self, **kwargs):
        return self.code


class Controls:
    OnRunButton = VPConfigBoaFrame.OnRunButton
    OnStopButton = VPConfigBoaFrame.OnStopButton
    _stop_running_process = VPConfigBoaFrame._stop_running_process
    _finish_stop = VPConfigBoaFrame._finish_stop
    _finish_run = VPConfigBoaFrame._finish_run
    _stream_process_output = VPConfigBoaFrame._stream_process_output

    def __init__(self, config_path):
        self.config_path = str(config_path)
        self._is_dirty = False
        self._run_process = self._stopping_process = None
        self.runButton, self.closeButton = Button(True), Button(False)
        self.programOutputText = Output()
        self.configBook = SimpleNamespace(SetSelection=lambda value: None)

    def _set_status(self, text):
        self.status = text


@pytest.fixture
def controls(tmp_path, monkeypatch):
    context = VPConfigBoaFrame.OnRunButton.__globals__
    toolkit = context['wx']
    messages, threads, processes = [], [], []
    for name, value in dict(CallAfter=lambda fn, *args: fn(*args),
                            MessageBox=lambda *args: messages.append(args),
                            OK=1, ICON_ERROR=2, ICON_WARNING=4, ICON_INFORMATION=8).items():
        monkeypatch.setattr(toolkit, name, value, raising=False)
    class Thread:
        def __init__(self, target, args=(), daemon=False):
            self.target, self.args = target, args

        def start(self):
            threads.append(self)
    monkeypatch.setattr(context['threading'], 'Thread', Thread)
    def launch(*args, **kwargs):
        process = Process()
        processes.append(process)
        return process
    monkeypatch.setattr(context['subprocess'], 'Popen', launch)
    path = tmp_path / 'synthetic.py'
    path.write_text('# synthetic configuration\n')
    return Controls(path), processes, threads, messages


def test_run_disables_itself_and_repeated_click_cannot_launch_again(controls):
    gui, processes, threads, _ = controls
    gui.OnRunButton(None)
    assert not gui.runButton.enabled and gui.closeButton.enabled
    assert len(processes) == len(threads) == 1
    gui.OnRunButton(None)
    assert len(processes) == 1


@pytest.mark.parametrize('return_code', [0, 2])
def test_completion_restores_buttons(controls, return_code):
    gui, processes, threads, messages = controls
    gui.OnRunButton(None)
    processes[0].code = return_code
    threads[0].target(*threads[0].args)
    assert gui.runButton.enabled and not gui.closeButton.enabled
    assert gui._run_process is None
    assert bool(messages) == (return_code != 0)


def test_stop_waits_for_tree_termination_and_suppresses_exit_error(controls, monkeypatch):
    gui, processes, threads, messages = controls
    context = VPConfigBoaFrame._stop_running_process.__globals__
    calls = []
    def terminate(process):
        calls.append(process)
        process.code = 1
        # Simulate the output reader finishing while Stop is still active.
        gui._finish_run(process, 'synthetic', 1, [])
        assert not gui.runButton.enabled
    monkeypatch.setitem(context, 'stop_process_tree', terminate)
    gui.OnRunButton(None)
    gui.OnStopButton(None)
    assert not gui.runButton.enabled and not gui.closeButton.enabled
    gui.OnStopButton(None)
    assert len(threads) == 2
    threads[-1].target(*threads[-1].args)
    assert calls == processes
    assert gui.runButton.enabled and not gui.closeButton.enabled
    assert gui._run_process is None
    assert gui.status == 'Run stopped' and not messages
    # A queued callback from that stopped run cannot reset a new run's buttons.
    old = processes[0]
    gui.OnRunButton(None)
    gui._finish_run(old, 'old', 1, [])
    gui._finish_stop(old, None)
    assert gui._run_process is processes[1]
    assert not gui.runButton.enabled and gui.closeButton.enabled


def test_failed_stop_allows_retry_without_enabling_duplicate_run(controls, monkeypatch):
    gui, _, threads, _ = controls
    def fail(process):
        raise RuntimeError('synthetic stop failure')
    monkeypatch.setitem(VPConfigBoaFrame._stop_running_process.__globals__, 'stop_process_tree', fail)
    gui.OnRunButton(None)
    gui.OnStopButton(None)
    threads[-1].target(*threads[-1].args)
    assert not gui.runButton.enabled and gui.closeButton.enabled
    assert gui._stopping_process is None and gui._run_process is not None
    assert 'synthetic stop failure' in gui.status


def test_launch_failure_keeps_run_available(controls, monkeypatch):
    gui, _, _, _ = controls
    def fail(*args, **kwargs):
        raise OSError('synthetic launch failure')
    monkeypatch.setattr(VPConfigBoaFrame.OnRunButton.__globals__['subprocess'], 'Popen', fail)
    gui.OnRunButton(None)
    assert gui.runButton.enabled and not gui.closeButton.enabled
    assert gui._run_process is None


@pytest.mark.skipif(os.name != 'nt', reason='Windows taskkill process-tree integration')
def test_stop_terminates_spawned_parent_and_child(tmp_path):
    script = tmp_path / 'synthetic_process_tree.py'
    child_pid_path = tmp_path / 'child.pid'
    script.write_text("import subprocess, sys, time\nfrom pathlib import Path\n"
                      "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])\n"
                      "Path(sys.argv[1]).write_text(str(child.pid))\n"
                      "print('READY', flush=True)\ntime.sleep(120)\n")
    parent = subprocess.Popen([sys.executable, str(script), str(child_pid_path)],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                              creationflags=subprocess.CREATE_NO_WINDOW)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    child_handle = None
    child_pid = None
    assert parent.stdout is not None
    try:
        assert parent.stdout.readline().strip() == 'READY'
        child_pid = int(child_pid_path.read_text())
        child_handle = kernel.OpenProcess(0x00100000, False, child_pid)
        assert child_handle
        stop_process_tree(parent)
        assert parent.poll() is not None
        assert kernel.WaitForSingleObject(child_handle, 5000) == 0
    finally:
        if parent.poll() is None:
            stop_process_tree(parent)
        if child_handle:
            if kernel.WaitForSingleObject(child_handle, 0) != 0:
                subprocess.run(['taskkill', '/PID', str(child_pid), '/T', '/F'],
                               capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
            kernel.CloseHandle(child_handle)
        parent.stdout.close()
