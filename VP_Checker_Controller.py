"""Headless run lifecycle for the checker GUI; reuses VP logging/cancellation."""
from dataclasses import dataclass
from pathlib import Path
import os
import re
import subprocess
import sys
import threading
import time
import uuid
import json
from typing import Any, Dict, Optional

from tools.checker_options import CheckerRunOptions, values_to_argv, comparison_directory
from vp_process_control import stop_process_tree
from vp_run_log import RunLog


ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class RunSpec:
    command: tuple
    cwd: Path
    report: Path
    workbook: Optional[Path]
    snp_map: Optional[Path]
    run_id: str
    comparison_dir: Optional[Path] = None


@dataclass(frozen=True)
class RunResult:
    token: int
    status: str
    returncode: Optional[int]
    spec: RunSpec
    report: Optional[Path] = None
    workbook: Optional[Path] = None
    log: Optional[Path] = None
    filled_cells: Optional[int] = None
    error: str = ''
    comparisons: tuple = ()


def prepare_run(options):
    args = options.resolved()
    args.run_id = uuid.uuid4().hex
    return RunSpec(tuple([sys.executable, '-u', str(ROOT / 'tools' / 'visual_phasing_checker.py')] +
                         values_to_argv(vars(args))), ROOT, args.log, args.output, args.write_snp_map, args.run_id,
                   comparison_directory(args.log) if args.comparison_workbooks else None)


def confirmed_comparisons(spec):
    if spec.comparison_dir is None:
        return ()
    with (spec.comparison_dir / 'manifest.json').open(encoding='utf-8') as stream:
        manifest = json.load(stream)
    if not isinstance(manifest, dict):
        raise ValueError('Invalid comparison workbook manifest')
    names = manifest.get('workbooks')
    if manifest.get('run_id') != spec.run_id or not isinstance(names, list):
        raise ValueError('Comparison manifest does not belong to the current run')
    if len(names) != len(set(names)) or any(not isinstance(n, str) or not re.fullmatch(
            r'Chr(?:[1-9]|1\d|2[0-2])_anchor_constrained_tabs\.xlsx', n) for n in names):
        raise ValueError('Invalid comparison workbook manifest')
    paths = tuple(spec.comparison_dir / name for name in names)
    if any(not path.is_file() for path in paths):
        raise ValueError('Checker did not produce all comparison workbooks')
    return paths


def classify_exit(returncode, cancelled=False):
    if cancelled:
        return 'cancelled'
    return {0: 'completed', 1: 'findings', 2: 'failed'}.get(returncode, 'failed')


class CheckerRunner:
    """Only dispatch callbacks for the active run; never update wx from workers."""

    def __init__(self, dispatch=None, on_cancel_error=None):
        self.dispatch = dispatch or (lambda fn, *args: fn(*args))
        self.on_cancel_error = on_cancel_error
        self.token = 0
        self.running = False
        self.process = None
        self.thread = None
        self.result = None
        self._cancel = threading.Event()
        self._lock = threading.Lock()
        self._active_log = None

    def _deliver(self, token, callback, *args):
        def guarded():
            if token == self.token:
                callback(*args)
        self.dispatch(guarded)

    def start(self, options, on_output, on_complete):
        spec = prepare_run(options)
        with self._lock:
            if self.running:
                raise ValueError('A checker run is already active')
            self.token += 1
            token = self.token
            self.running, self.result, self.process = True, None, None
            cancelled = self._cancel = threading.Event()
        self.thread = threading.Thread(target=self._work,
            args=(token, spec, cancelled, on_output, on_complete), daemon=True)
        self.thread.start()
        return spec

    def _work(self, token, spec, cancelled, on_output, on_complete):
        log, code, error = None, None, ''
        try:
            log = RunLog(spec.report, lambda text: self._deliver(token, on_output, text))
            self._active_log = log
            log.write('Command: {}\n'.format(subprocess.list2cmdline(spec.command)))
            if not cancelled.is_set():
                kwargs: Dict[str, Any] = dict(cwd=str(spec.cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, encoding='utf-8', errors='replace', bufsize=1,
                              shell=False, env=dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8'))
                if os.name == 'nt':
                    kwargs['creationflags'] = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
                else:
                    kwargs['start_new_session'] = True
                with self._lock:
                    if not cancelled.is_set():
                        self.process = process = subprocess.Popen(list(spec.command), **kwargs)
                    else:
                        process = None
                if process is not None:
                    pending, size, last = [], 0, time.monotonic()
                    assert process.stdout is not None
                    for text in process.stdout:
                        log.write(text)
                        pending.append(text)
                        size += len(text)
                        if size >= 16384 or time.monotonic() - last >= .1:
                            self._deliver(token, on_output, ''.join(pending))
                            pending, size, last = [], 0, time.monotonic()
                    if pending:
                        self._deliver(token, on_output, ''.join(pending))
                    code = process.wait()
                    process.stdout.close()
        except Exception as exc:
            error = '{}: {}'.format(type(exc).__name__, exc)
            if log:
                log.write('\nERROR: ' + error + '\n')
            self._deliver(token, on_output, '\nERROR: ' + error + '\n')
        status = classify_exit(code, cancelled.is_set())
        completed = status in ('completed', 'findings')
        # These paths did not exist when validated; failed/cancelled partial files
        # are never advertised as current results.
        report = spec.report if completed and spec.report.is_file() else None
        workbook = spec.workbook if completed and spec.workbook and spec.workbook.is_file() else None
        if completed and (report is None or (spec.workbook and workbook is None) or
                          (spec.snp_map and not spec.snp_map.is_file())):
            status, report, workbook = 'failed', None, None
            error = 'Checker did not produce all requested current-run outputs'
        count = None
        if report:
            try:
                text = report.read_text(encoding='utf-8', errors='replace')
                if 'Run ID: ' + spec.run_id not in text:
                    raise OSError('Report does not belong to the current run')
                match = re.search(r'(\d+) actually written\.', text)
                count = int(match.group(1)) if match else None
            except OSError as exc:
                error = 'Cannot read current report: ' + str(exc)
                status, report, workbook = 'failed', None, None
        comparisons = ()
        if status in ('completed', 'findings'):
            try:
                comparisons = confirmed_comparisons(spec)
            except (OSError, ValueError, TypeError) as exc:
                status, report, workbook = 'failed', None, None
                error = 'Cannot confirm current comparison outputs: ' + str(exc)
        result = RunResult(token, status, code, spec, report, workbook, log.path if log else None, count, error, comparisons)
        with self._lock:
            if token == self.token:
                self.result, self.running, self.process = result, False, None
        self._deliver(token, on_complete, result)

    def cancel(self):
        """Cancellation cannot block the UI while a process tree exits."""
        with self._lock:
            if not self.running or self._cancel.is_set():
                return
            self._cancel.set()
            process = self.process
        if process is not None:
            threading.Thread(target=self._stop, args=(process,), daemon=True).start()

    def _stop(self, process):
        try:
            stop_process_tree(process)
        except Exception as exc:
            with self._lock:
                if not self.running or self.process is not process:
                    return
                self._cancel.clear()
                token = self.token
                log = self._active_log
            if log:
                log.write('\nCould not stop checker: ' + str(exc) + '\n')
            if self.on_cancel_error:
                self._deliver(token, self.on_cancel_error, str(exc))


def open_path(path):
    """Use the registered application; launch only on an explicit GUI action."""
    path = Path(path).resolve()
    if not path.exists():
        raise ValueError('Result no longer exists: ' + str(path))
    if os.name == 'nt':
        os.startfile(str(path))
    else:
        subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', str(path)],
                         start_new_session=True)
