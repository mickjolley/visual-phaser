"""Headless checks of kit-list loading and config serialization in the GUI."""
import ast
from itertools import count
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
from unittest.mock import patch

import pytest

# The conversions do not use wx widgets. Stub the toolkit during import so
# these tests work without wxPython or a desktop, and never open a window.
with patch.dict(sys.modules, {"wx": SimpleNamespace(Frame=object, App=object, NewIdRef=count().__next__)}):
    gui_module = runpy.run_path(str(Path(__file__).resolve().parents[1] / "VP_Config_GUI.py"))
KIT_LIST_FIELDS = gui_module["KIT_LIST_FIELDS"]
VPConfigBoaFrame = gui_module["VPConfigBoaFrame"]


class TextControl:
    def __init__(self, value=""):
        self.value = value

    def GetValue(self):
        return self.value

    def SetValue(self, value):
        self.value = value


class ConfigControls:
    """Exercise the GUI's load/save conversion without opening a native window."""
    _split_comma_list = VPConfigBoaFrame._split_comma_list
    _collect_control_value = VPConfigBoaFrame._collect_control_value
    _populate_control = VPConfigBoaFrame._populate_control
    _format_value = VPConfigBoaFrame._format_value
    _update_config_lines = VPConfigBoaFrame._update_config_lines
    LoadConfig = VPConfigBoaFrame.LoadConfig

    def __init__(self, field, text):
        self.controls = {field: TextControl(text)}
        self.config_path = ""
        self._is_dirty = False
        self._loading_controls = False

    def _set_status(self, message):
        self.status = message


@pytest.mark.parametrize("field", KIT_LIST_FIELDS)
@pytest.mark.parametrize("text,expected", [
    ("****, ****, ****", []),
    ("'****', \"****\", *", []),
    ("", []),
    ("sib-A, ****, sib-B, **", ["sib-A", "sib-B"]),
    (" kit-A, kit-a, O'Neil ", ["kit-A", "kit-a", "O'Neil"]),
])
def test_gui_save_ignores_placeholder_names(field, text, expected):
    gui = ConfigControls(field, text)
    lines = gui._update_config_lines([f"{field} = ['old']\n", "# keep this comment\n"])
    assert ast.literal_eval(lines[0].split("=", 1)[1].strip()) == expected
    assert lines[1] == "# keep this comment\n"


@pytest.mark.parametrize("field", KIT_LIST_FIELDS)
def test_gui_load_hides_template_placeholders(field):
    gui = ConfigControls(field, "")
    control = gui.controls[field]
    gui._populate_control(field, control, ["****", "sib-A", "****", "sib-B"])
    assert control.GetValue() == "sib-A, sib-B"
    gui._populate_control(field, control, ["****", "****", "****"])
    assert control.GetValue() == ""


def test_non_kit_fields_keep_their_existing_parsing():
    gui = ConfigControls("CHROMOSOMES", "1, 23")
    assert gui._collect_control_value("CHROMOSOMES", gui.controls["CHROMOSOMES"]) == ["1", "23"]
    assert gui._collect_control_value("FILES_PATH", TextControl("****")) == "****"


@pytest.mark.parametrize("placeholders", [False, True])
def test_loaded_config_requires_saving_when_placeholders_are_removed(tmp_path, placeholders):
    gui = ConfigControls("SIBLINGS", "")
    gui.controls.update({field: TextControl() for field in KIT_LIST_FIELDS})
    gui.config_path = str(tmp_path / "config.py")
    values = {field: ["****"] * 3 if placeholders else [] for field in KIT_LIST_FIELDS}
    values["SIBLINGS"] = ["sib-A", "sib-B"]
    text = "\n".join(f"{field} = {names!r}" for field, names in values.items()) + "\n"
    Path(gui.config_path).write_text(text)
    gui.LoadConfig()
    assert gui.controls["SIBLINGS"].GetValue() == "sib-A, sib-B"
    assert all(gui.controls[field].GetValue() == "" for field in KIT_LIST_FIELDS if field != "SIBLINGS")
    assert gui._is_dirty == placeholders
    assert not gui._loading_controls
    # Loading never edits the file; the existing save-before-run rule ensures
    # the engine cannot run with stale placeholders hidden by the controls.
    assert Path(gui.config_path).read_text() == text
