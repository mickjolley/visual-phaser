"""Optional native-wx smoke test. Actual Boa save/round-trip remains manual."""
import importlib.util
import os

import pytest


@pytest.mark.skipif(importlib.util.find_spec('wx') is None or (os.name != 'nt' and not os.environ.get('DISPLAY')),
                    reason='wxPython and an interactive display are required')
def test_frame_constructs_and_control_options_match_parser(tmp_path):
    import wx
    from VP_Checker_GUI import VPCheckerBoaFrame
    from tools.checker_options import defaults
    from test_workbook_refinement import make_book
    app = wx.App.Get() or wx.App(False)
    frame = VPCheckerBoaFrame(None)
    try:
        source = tmp_path / 'family ü.xlsx'
        wb = make_book()
        wb.save(source)
        wb.close()
        frame.inputText.SetValue(str(source))
        assert frame.checkerBook.GetPageCount() == 5
        assert isinstance(frame.layoutPanel, wx.ScrolledWindow)
        assert frame.layoutPanel.GetVirtualSize().height >= frame.layoutSizer.GetMinSize().height
        opts = frame._read_options().resolved()
        assert opts.input == source and opts.output != source
        assert opts.refine_transition_mode == defaults()['refine_transition_mode']
        assert not frame.stopButton.IsEnabled() and not frame.openReportButton.IsEnabled()
        assert not frame.comparisonCheck.GetValue()
        frame.comparisonCheck.SetValue(True)
        assert frame._read_options().resolved().comparison_workbooks
        assert len(frame.comparisonCheck.GetToolTipText().splitlines()) >= 3
        frame._refresh_paths()
        assert 'Chromosome comparisons:' in frame.pathsText.GetValue()
        frame.operationChoice.SetSelection(2)
        frame._refresh_paths()
        assert not frame.comparisonCheck.IsEnabled() and not frame.comparisonCheck.GetValue()
        frame.operationChoice.SetSelection(1)
        frame._refresh_paths()
        assert frame.comparisonCheck.IsEnabled()
        assert frame._read_options().resolved().output is None
        frame.configText.SetValue(str(tmp_path / 'trusted.py'))
        assert frame._read_options().values['config_only'] is True
        frame.nameColumnText.SetValue('AA')
        frame.OnRestoreDefaults(None)
        assert frame.nameColumnText.GetValue() == '' and frame.inputText.GetValue() == str(source)
    finally:
        frame.Destroy()
        app.ProcessPendingEvents()
