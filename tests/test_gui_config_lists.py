"""Headless checks of kit-list loading and config serialization in the GUI."""
import ast
from itertools import count
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
from typing import Any, Dict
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
    fork_controls: Dict[str, Any]
    numericPanel: Any
    numericGridSizer: Any
    _split_comma_list = VPConfigBoaFrame._split_comma_list
    _collect_control_value = VPConfigBoaFrame._collect_control_value
    _populate_control = VPConfigBoaFrame._populate_control
    _format_value = VPConfigBoaFrame._format_value
    _update_config_lines = VPConfigBoaFrame._update_config_lines
    LoadConfig = VPConfigBoaFrame.LoadConfig
    SaveConfig = VPConfigBoaFrame.SaveConfig
    _default_value_for_field = VPConfigBoaFrame._default_value_for_field
    _init_fork_algorithm_controls = VPConfigBoaFrame._init_fork_algorithm_controls
    _bind_dirty_events = VPConfigBoaFrame._bind_dirty_events
    _on_control_modified = VPConfigBoaFrame._on_control_modified
    _load_defaults_from_field_definitions = VPConfigBoaFrame._load_defaults_from_field_definitions

    def __init__(self, field, text):
        self.controls: Dict[str, Any] = {field: TextControl(text)}
        self.config_path = ""
        self._is_dirty = False
        self._loading_controls = False

    def _set_status(self, message):
        self.status = message

    def _validate_comma_only_fields(self):
        return True

    def _show_timed_message(self, message):
        self.message = message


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


@pytest.mark.parametrize("field,value", [
    ("WORKBOOK_BACKEND", "com"), ("TRACK_WIDTH_PT", 912.5),
    ("GENETICS_PRESET", "improved"), ("KIT_FILES", {"Moe": r"C:\kits\input.txt"}),
    ("VCF_SAMPLES", {"Moe": "sample_1"}), ("INPUT_BUILD", None),
    ("INPUT_BUILD", "GRCh37"), ("MAP_BUILD", "GRCh37"),
    ("BUILD_MARKERS", {"rsExample": (1, 12345)}), ("RP_MIN_SNPS", 100),
    ("DUPLICATE_POLICY", "unknown"), ("APPEND_POLICY", "replace"),
    ("MAX_DISPLAY_GAP_BP", 250000),
])
def test_fork_fields_preserve_value_types_when_loaded_and_saved(field, value):
    gui = ConfigControls(field, "")
    gui._populate_control(field, gui.controls[field], value)
    updated = gui._update_config_lines([f"{field} = None # retain this comment\n"])
    assignment = ast.parse("".join(updated)).body[0]
    assert isinstance(assignment, ast.Assign)
    restored = ast.literal_eval(assignment.value)
    assert restored == value
    assert type(restored) is type(value)
    assert "# retain this comment" in "".join(updated)


def test_fork_controls_are_created_with_defaults_and_dirty_events(monkeypatch):
    from VP_Config_Resources import FIELD_DEFINITIONS, FORK_FIELDS

    class Widget(TextControl):
        def __init__(self, parent, **options):
            super().__init__()
            self.options = options
            self.bindings = []

        def SetToolTip(self, text):
            self.tooltip = text

        def SetMinSize(self, size):
            self.minimum_size = size

        def Bind(self, event, handler):
            self.bindings.append((event, handler))

    class Text(Widget):
        pass

    class Choice(Widget):
        pass

    class Spin(Widget):
        pass

    toolkit = VPConfigBoaFrame._init_fork_algorithm_controls.__globals__["wx"]
    for name, value in dict(StaticText=Widget, TextCtrl=Text, ComboBox=Choice, SpinCtrl=Spin,
                            Size=lambda *args: args, ALL=1, ALIGN_CENTER_VERTICAL=2, EXPAND=4,
                            CB_READONLY=8, TE_MULTILINE=16, EVT_TEXT="text",
                            EVT_COMBOBOX="choice", EVT_SPINCTRL="spin").items():
        monkeypatch.setattr(toolkit, name, value, raising=False)
    events = []
    gui = ConfigControls("SIBLINGS", "")
    gui.numericPanel = SimpleNamespace(Layout=lambda: events.append("layout"),
                                       FitInside=lambda: events.append("fit"))
    gui.numericGridSizer = SimpleNamespace(Add=lambda *args: events.append(args))
    gui._init_fork_algorithm_controls()
    assert tuple(gui.fork_controls) == FORK_FIELDS
    gui.controls = gui.fork_controls
    gui._bind_dirty_events()
    for name, control in gui.controls.items():
        assert gui._collect_control_value(name, control) == FIELD_DEFINITIONS[name]["default"]
        assert len(control.bindings) == 1
        assert name in control.tooltip
    assert events[-2:] == ["layout", "fit"]
    gui.controls["WORKBOOK_BACKEND"].bindings[0][1](SimpleNamespace(Skip=lambda: None))
    assert gui._is_dirty
    gui._load_defaults_from_field_definitions()
    assert gui._is_dirty


def test_older_config_defaults_are_saved_and_multiline_values_remain_valid(tmp_path):
    from VP_Config_Resources import FORK_FIELDS

    gui = ConfigControls("KIT_FILES", "")
    gui.controls.update({name: TextControl() for name in FORK_FIELDS})
    gui.config_path = str(tmp_path / "config.py")
    source = "# header\nKIT_FILES = {\n    'old': 'old.txt',\n} # file lookup\nCUSTOM = 42\n"
    Path(gui.config_path).write_text(source)
    gui.LoadConfig()
    assert gui._is_dirty
    gui.controls["KIT_FILES"].SetValue("{'Moe': 'new.txt'}")
    assert gui.SaveConfig()
    assert not gui._is_dirty
    namespace = {}
    saved = Path(gui.config_path).read_text()
    exec(saved, {}, namespace)
    assert namespace["KIT_FILES"] == {"Moe": "new.txt"}
    assert namespace["CUSTOM"] == 42
    assert all(name in namespace for name in FORK_FIELDS)
    assert namespace["INPUT_BUILD"] is None
    assert "# header" in saved and "# file lookup" in saved
    gui.controls["TRACK_WIDTH_PT"].SetValue("999")
    gui.config_path = str(tmp_path / "older.py")
    Path(gui.config_path).write_text("CUSTOM = 10\n")
    gui.LoadConfig()
    assert gui._collect_control_value("TRACK_WIDTH_PT", gui.controls["TRACK_WIDTH_PT"]) == 750.0
    assert gui._collect_control_value("KIT_FILES", gui.controls["KIT_FILES"]) == {}


@pytest.mark.parametrize("field,text", [
    ("TRACK_WIDTH_PT", "nan"), ("TRACK_WIDTH_PT", "0"),
    ("RP_MIN_SNPS", "-1"), ("MAX_DISPLAY_GAP_BP", "-1"),
    ("KIT_FILES", "['not a dictionary']"), ("KIT_FILES", "{'Moe': 1}"),
    ("VCF_SAMPLES", "{'Moe': ''}"), ("BUILD_MARKERS", "{'rsExample': (24, 5)}"),
    ("BUILD_MARKERS", "{'rsExample': (1, 0)}"), ("GENETICS_PRESET", "typo"),
    ("INPUT_BUILD", "GRCh38"), ("APPEND_POLICY", "overwrite"),
    ("KIT_FILES", "__import__('os').getcwd()"),
])
def test_invalid_fork_values_block_save_without_changing_file(tmp_path, monkeypatch, field, text):
    toolkit = VPConfigBoaFrame.SaveConfig.__globals__["wx"]
    messages = []
    monkeypatch.setattr(toolkit, "MessageBox", lambda *args: messages.append(args), raising=False)
    monkeypatch.setattr(toolkit, "OK", 1, raising=False)
    monkeypatch.setattr(toolkit, "ICON_ERROR", 2, raising=False)
    gui = ConfigControls(field, text)
    gui.config_path = str(tmp_path / "config.py")
    original = b"# preserved\nCUSTOM = 42\n"
    Path(gui.config_path).write_bytes(original)
    gui._is_dirty = True
    assert not gui.SaveConfig()
    assert Path(gui.config_path).read_bytes() == original
    assert gui._is_dirty
    assert messages


def test_saving_unicode_assignments_preserves_trailing_comments():
    gui = ConfigControls("KIT_FILES", "{'Moe': 'new.txt'}")
    source = "KIT_FILES = {'M\u00f6e': 'old.txt'} # leave this \u03a9\nOTHER = 'unchanged'\n"
    saved = "".join(gui._update_config_lines(source.splitlines(keepends=True)))
    assert "# leave this \u03a9" in saved
    assert "OTHER = 'unchanged'" in saved
    assignment = ast.parse(saved).body[0]
    assert isinstance(assignment, ast.Assign)
    assert ast.literal_eval(assignment.value) == {"Moe": "new.txt"}
