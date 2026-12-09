"""Offline COM error/preflight tests using synthetic automation objects only."""
import sys
from types import ModuleType, SimpleNamespace

import pytest

from synthetic import make_project
from visual_phaser.runner import run
from visual_phaser.workbook import check_excel_backend, excel_session


@pytest.fixture
def automation(monkeypatch):
    calls = []
    pythoncom = ModuleType('pythoncom')
    class ComError(Exception):
        pass
    pythoncom.__dict__.update(CoInitialize=lambda: calls.append('initialize'),
                              CoUninitialize=lambda: calls.append('uninitialize'),
                              com_error=ComError)
    client = ModuleType('win32com.client')
    package = ModuleType('win32com')
    package.__dict__['client'] = client
    for name, module in [('pythoncom', pythoncom), ('win32com', package), ('win32com.client', client)]:
        monkeypatch.setitem(sys.modules, name, module)
    return pythoncom, client, calls


def test_unregistered_excel_reports_offline_remedy_and_releases_com(automation):
    pythoncom, client, calls = automation
    def fail(name):
        assert name == 'Excel.Application'
        raise pythoncom.com_error(-2147221005, 'Invalid class string', None, None)
    client.DispatchEx = fail
    with pytest.raises(RuntimeError, match='Workbook backend = offline') as error:
        with excel_session():
            pytest.fail('Unregistered Excel must not create a session')
    assert 'Excel.Application' in str(error.value) and 'Invalid class string' in str(error.value)
    assert calls == ['initialize', 'uninitialize']


def test_preflight_reports_version_and_closes_its_owned_instance(automation, capsys):
    _, client, calls = automation
    app = SimpleNamespace(DisplayAlerts=True, ScreenUpdating=True, EnableEvents=True,
                          AutomationSecurity=1, Version='synthetic-version', Build='synthetic-build',
                          Quit=lambda: calls.append('quit'))
    client.DispatchEx = lambda name: app
    assert check_excel_backend() == {'version': 'synthetic-version', 'build': 'synthetic-build'}
    assert 'Microsoft Excel version synthetic-version, build synthetic-build' in capsys.readouterr().out
    assert calls == ['initialize', 'quit', 'uninitialize']
    assert app.DisplayAlerts and app.ScreenUpdating and app.EnableEvents
    assert app.AutomationSecurity == 1


def test_unavailable_com_fails_before_any_dna_loading(tmp_path, vp, monkeypatch):
    cfg = make_project(tmp_path)
    cfg.WORKBOOK_BACKEND = 'com'
    def fail():
        raise RuntimeError('Select Workbook backend = offline')
    monkeypatch.setattr('visual_phaser.runner.check_excel_backend', fail)
    monkeypatch.setattr('visual_phaser.runner.load_kit', lambda *a, **k: pytest.fail('DNA must not be loaded'))
    with pytest.raises(RuntimeError, match='offline'):
        run(cfg, vp)
    assert not list(tmp_path.rglob('*.xlsx'))
