"""Headless process lifecycle, real CLI execution, and static Boa contracts."""
import ast
import io
from pathlib import Path
import threading
from types import SimpleNamespace

import pytest

import VP_Checker_Controller as controller
from tools.checker_options import CheckerRunOptions, defaults
from test_workbook_refinement import make_book


ROOT = Path(__file__).resolve().parents[1]


def selected(tmp_path, **kwargs):
    source = tmp_path / 'phase ü with spaces.xlsx'
    wb = make_book()
    wb.save(source)
    wb.close()
    values = defaults()
    values.update(input=str(source), log=str(tmp_path / 'result.md'),
                  refine_transition_mode='fixed', no_images=True, no_hypotheses=True)
    values.update(kwargs)
    return CheckerRunOptions(values)


def test_real_cli_run_and_report_only(tmp_path):
    output, results = [], []
    runner = controller.CheckerRunner()
    options = selected(tmp_path, check_only=True)
    source = Path(options.values['input'])
    original = source.read_bytes()
    spec = runner.start(options, output.append, results.append)
    assert runner.thread is not None
    runner.thread.join(30)
    assert not runner.running
    assert results[0].status in ('completed', 'findings')
    assert results[0].report == spec.report and results[0].workbook is None
    assert results[0].log.is_file()
    assert '## 1. Correct these first' in ''.join(output)
    assert source.read_bytes() == original
    assert not list(tmp_path.glob('*refined*.xlsx'))
    # New run must use unique output paths and snapshot its own inputs.
    options.values['check_only'] = False
    spec2 = runner.start(options, output.append, results.append)
    assert runner.thread is not None
    runner.thread.join(30)
    assert len(results) == 2 and results[1].workbook == spec2.workbook
    assert results[1].report != results[0].report
    assert results[1].workbook.is_file() and results[1].filled_cells is not None
    assert source.read_bytes() == original


def test_real_cli_exports_comparisons_in_report_only_mode(tmp_path):
    results = []
    runner = controller.CheckerRunner()
    spec = runner.start(selected(tmp_path, check_only=True, comparison_workbooks=True),
                        lambda text: None, results.append)
    assert runner.thread is not None
    runner.thread.join(30)
    assert not runner.running and len(results) == 1
    result = results[0]
    assert result.status in ('completed', 'findings'), result.error
    assert result.report is not None
    assert result.workbook is None and result.comparisons
    assert spec.comparison_dir == result.comparisons[0].parent
    assert 'Chromosome comparison workbooks' in result.report.read_text(encoding='utf-8')
    assert controller.confirmed_comparisons(spec) == result.comparisons
    result.comparisons[0].unlink()
    with pytest.raises(ValueError, match='all comparison'):
        controller.confirmed_comparisons(spec)


def test_unconfirmed_comparison_manifest_is_not_a_completed_result(tmp_path, monkeypatch):
    def popen(command, **kwargs):
        report = Path(command[command.index('--report')+1])
        report.write_text('Run ID: '+command[command.index('--run-id')+1])
        directory = controller.comparison_directory(report)
        directory.mkdir()
        (directory/'manifest.json').write_text('{"run_id":"old-run","workbooks":[]}')
        return SimpleNamespace(stdout=io.StringIO(''), wait=lambda: 0)
    monkeypatch.setattr(controller.subprocess, 'Popen', popen)
    runner = controller.CheckerRunner()
    results = []
    runner.start(selected(tmp_path,check_only=True,comparison_workbooks=True), lambda text: None, results.append)
    assert runner.thread is not None
    runner.thread.join(5)
    assert results[0].status == 'failed'
    assert results[0].comparisons == () and results[0].report is None
    assert 'current comparison outputs' in results[0].error


@pytest.mark.parametrize('code,status', [(0, 'completed'), (1, 'findings'), (2, 'failed'), (-9, 'failed')])
def test_exit_status_and_no_stale_failed_results(tmp_path, monkeypatch, code, status):
    options = selected(tmp_path)
    def popen(command, **kwargs):
        assert kwargs['shell'] is False and kwargs['cwd'] == str(ROOT)
        report = Path(command[command.index('--report') + 1])
        report.write_text('Run ID: ' + command[command.index('--run-id') + 1] + '\n0 actually written.')
        output = Path(command[command.index('--output') + 1])
        output.write_bytes(b'partial or completed file')
        return SimpleNamespace(stdout=io.StringIO('progress\n'), wait=lambda: code)
    monkeypatch.setattr(controller.subprocess, 'Popen', popen)
    runner = controller.CheckerRunner()
    results = []
    runner.start(options, lambda text: None, results.append)
    assert runner.thread is not None
    runner.thread.join(5)
    assert results[0].status == status
    assert bool(results[0].report) == (code in (0, 1))
    assert bool(results[0].workbook) == (code in (0, 1))


def test_stale_callbacks_and_cancel_use_existing_process_helper(tmp_path, monkeypatch):
    started, stopped = threading.Event(), threading.Event()
    callbacks, results, output = [], [], []
    process = SimpleNamespace(pid=123, stdout=io.StringIO('line\n'))
    def wait():
        started.set()
        stopped.wait(5)
        return -1
    process.wait = wait
    monkeypatch.setattr(controller.subprocess, 'Popen', lambda *a, **kw: process)
    monkeypatch.setattr(controller, 'stop_process_tree', lambda p: stopped.set())
    runner = controller.CheckerRunner(dispatch=lambda fn: callbacks.append(fn))
    runner.start(selected(tmp_path), output.append, results.append)
    assert started.wait(5)
    runner.cancel()
    assert runner.thread is not None
    runner.thread.join(5)
    assert runner.result is not None and runner.result.status == 'cancelled'
    assert runner.result.report is None and runner.result.workbook is None
    runner.token += 1
    for callback in callbacks:
        callback()
    assert output == [] and results == []


def test_boa_static_ids_and_generated_methods():
    source = (ROOT / 'VP_Checker_GUI.py').read_text(encoding='utf-8-sig')
    assert source.startswith('#Boa:Frame:VPCheckerBoaFrame\n# -*- coding: utf-8 -*-')
    tree = ast.parse(source)
    ids = next(n for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.value, ast.ListComp))
    assert isinstance(ids.targets[0], ast.List) and isinstance(ids.value, ast.ListComp)
    names = []
    for node in ids.targets[0].elts:
        assert isinstance(node, ast.Name)
        names.append(node.id)
    call = ids.value.generators[0].iter
    assert isinstance(call, ast.Call) and isinstance(call.args[0], ast.Constant)
    assert len(names) == len(set(names)) == call.args[0].value
    frame = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'VPCheckerBoaFrame')
    generated = [n for n in frame.body if isinstance(n, ast.FunctionDef) and n.name.startswith('_init_')]
    assert {'_init_ctrls', '_init_utils', '_init_sizers', '_init_coll_checkerBook_Pages'} <= {n.name for n in generated}
    for method in generated:
        segment = ast.get_source_segment(source, method)
        assert segment is not None
        assert "\n        # generated method, don't edit\n" in segment
        assert not any(isinstance(n, (ast.For, ast.While, ast.ListComp, ast.If, ast.Try)) for n in ast.walk(method))
    # Import-time executable statements must not create an app/frame/process.
    assert all(not isinstance(n, ast.Expr) or not isinstance(n.value, ast.Call) for n in tree.body)


def test_config_only_does_not_load_implicit_dna(tmp_path):
    from unittest.mock import patch
    from tools.visual_phasing_checker import check_workbook
    config = tmp_path / 'trusted.py'
    config.write_text('# fake config, engine supplied by test\n')
    options = selected(tmp_path)
    engine = SimpleNamespace(_cfg=SimpleNamespace(COUSIN_CONSTRAINTS={}), FILES_PATH=tmp_path / 'missing DNA')
    with patch('tools.vp_checker_inputs.load_engine', return_value=engine), patch('tools.vp_checker_inputs.load_genotypes') as load:
        check_workbook(options.values['input'], vp_config=config, config_only=True)
        load.assert_not_called()


def test_success_code_without_current_outputs_is_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(controller.subprocess, 'Popen', lambda *args, **kwargs:
        SimpleNamespace(stdout=io.StringIO(''), wait=lambda: 0))
    runner = controller.CheckerRunner()
    results = []
    runner.start(selected(tmp_path), lambda text: None, results.append)
    assert runner.thread is not None
    runner.thread.join(5)
    assert results[0].status == 'failed'
    assert results[0].report is None and results[0].workbook is None


def test_stop_failure_notifies_gui_and_allows_retry(tmp_path, monkeypatch):
    started, finished, notified = threading.Event(), threading.Event(), threading.Event()
    process = SimpleNamespace(stdout=io.StringIO(''), pid=123)
    def wait():
        started.set()
        finished.wait(5)
        return -1
    process.wait = wait
    def cannot_stop(proc):
        raise RuntimeError('denied')
    monkeypatch.setattr(controller.subprocess, 'Popen', lambda *args, **kwargs: process)
    monkeypatch.setattr(controller, 'stop_process_tree', cannot_stop)
    errors = []
    def on_error(error):
        errors.append(error)
        notified.set()
    runner = controller.CheckerRunner(on_cancel_error=on_error)
    runner.start(selected(tmp_path), lambda text: None, lambda result: None)
    assert started.wait(5)
    runner.cancel()
    assert notified.wait(5)
    assert errors == ['denied'] and runner.running and not runner._cancel.is_set()
    monkeypatch.setattr(controller, 'stop_process_tree', lambda proc: finished.set())
    runner.cancel()
    assert runner.thread is not None
    runner.thread.join(5)
    assert runner.result is not None and runner.result.status == 'cancelled'
