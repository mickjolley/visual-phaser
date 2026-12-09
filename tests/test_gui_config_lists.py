"""Headless checks of kit-list loading and config serialization in the GUI."""
import ast
from itertools import count
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
from typing import Any, Callable, Dict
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
    mmDistSpin: Any
    SetTitle: Callable[[str], None]
    _split_comma_list = VPConfigBoaFrame._split_comma_list
    _collect_control_value = VPConfigBoaFrame._collect_control_value
    _populate_control = VPConfigBoaFrame._populate_control
    _format_value = VPConfigBoaFrame._format_value
    _update_config_lines = VPConfigBoaFrame._update_config_lines
    LoadConfig = VPConfigBoaFrame.LoadConfig
    SaveConfig = VPConfigBoaFrame.SaveConfig
    OnSaveAsButton = VPConfigBoaFrame.OnSaveAsButton
    _default_value_for_field = VPConfigBoaFrame._default_value_for_field
    _configure_fork_algorithm_controls = VPConfigBoaFrame._configure_fork_algorithm_controls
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
    ("MAX_WORKERS", None), ("MAX_WORKERS", 6),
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


@pytest.mark.parametrize("workers", [None, 5])
def test_new_gui_instance_reloads_all_saved_fork_fields(tmp_path, workers):
    from VP_Config_Resources import FIELD_DEFINITIONS, FORK_FIELDS
    values = {name: definition['default'] for name, definition in FIELD_DEFINITIONS.items()
              if name in FORK_FIELDS}
    values.update(WORKBOOK_BACKEND="com", MAX_WORKERS=workers, TRACK_WIDTH_PT=987.5,
                  GENETICS_PRESET="improved", KIT_FILES={"synthetic": "synthetic.txt"},
                  VCF_SAMPLES={"synthetic": "sample"}, INPUT_BUILD="GRCh37",
                  BUILD_MARKERS={"rsSynthetic": (1, 12345)}, RP_MIN_SNPS=123,
                  DUPLICATE_POLICY="unknown", APPEND_POLICY="replace", MAX_DISPLAY_GAP_BP=456789)
    path = tmp_path / "VP_configV1.py"
    path.write_text("# synthetic config\nCUSTOM = 123\n")
    first = ConfigControls("WORKBOOK_BACKEND", "")
    first.controls = {name: TextControl() for name in FORK_FIELDS}
    first.config_path = str(path)
    for name, value in values.items():
        first._populate_control(name, first.controls[name], value)
    assert first.SaveConfig()
    assert str(path) in first.status
    saved = {}
    exec(path.read_text(), {}, saved)
    assert all(saved[name] == value for name, value in values.items())
    assert saved["CUSTOM"] == 123
    second = ConfigControls("WORKBOOK_BACKEND", "")
    second.controls = {name: TextControl() for name in FORK_FIELDS}
    second.config_path = str(path)
    second.LoadConfig()
    assert not second._is_dirty and not second._loading_controls
    assert str(path) in second.status
    assert {name: second._collect_control_value(name, control)
            for name, control in second.controls.items()} == values
    assert second.SaveConfig()
    assert path.read_text().count("WORKBOOK_BACKEND =") == 1


def test_every_new_config_entry_has_a_gui_control():
    from VP_Config_Resources import FORK_FIELDS
    root = Path(__file__).resolve().parents[1]
    source = ast.parse((root / "VP_configV1.py").read_text(encoding="utf-8-sig"))
    assignments = {target.id for node in source.body if isinstance(node, ast.Assign)
                   for target in node.targets if isinstance(target, ast.Name)}
    original_fields = set(VPConfigBoaFrame._build_controls_map.__code__.co_consts)
    # The constants include one tuple containing the fixed control-map keys.
    original_fields.update(key for value in VPConfigBoaFrame._build_controls_map.__code__.co_consts
                           if isinstance(value, tuple) for key in value)
    assert assignments <= original_fields | set(FORK_FIELDS)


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

        def SetInitialSize(self, size):
            self.initial_size = size

        def Bind(self, event, handler):
            self.bindings.append((event, handler))

    class Text(Widget):
        pass

    class Choice(Widget):
        pass

    class Spin(Widget):
        pass

    toolkit = VPConfigBoaFrame._configure_fork_algorithm_controls.__globals__["wx"]
    for name, value in dict(StaticText=Widget, TextCtrl=Text, ComboBox=Choice, SpinCtrl=Spin,
                            Size=lambda *args: args, Point=lambda *args: args,
                            ALL=1, ALIGN_CENTER_VERTICAL=2, EXPAND=4,
                            CB_READONLY=8, TE_MULTILINE=16, EVT_TEXT="text",
                            EVT_COMBOBOX="choice", EVT_SPINCTRL="spin").items():
        monkeypatch.setattr(toolkit, name, value, raising=False)
    events = []
    gui = ConfigControls("SIBLINGS", "")
    gui.mmDistSpin = SimpleNamespace(GetSize=lambda: SimpleNamespace(width=100))
    gui.numericPanel = SimpleNamespace(SetScrollRate=lambda *args: events.append(("scroll", args)),
                                       Layout=lambda: events.append("layout"),
                                       FitInside=lambda: events.append("fit"))
    gui.numericGridSizer = SimpleNamespace(Add=lambda *args, **kwargs: events.append((args[0], args[1], kwargs['flag'])))
    # Execute the actual Designer declarations and sizer collection, then
    # configure the existing widgets as the frame constructor does at runtime.
    root = Path(__file__).resolve().parents[1]
    tree = ast.parse((root / "VP_Config_GUI.py").read_text(encoding="utf-8"))
    frame = next(node for node in tree.body if isinstance(node, ast.ClassDef)
                 and node.name == "VPConfigBoaFrame")
    init = next(node for node in frame.body if isinstance(node, ast.FunctionDef)
                and node.name == "_init_ctrls")
    configure = next(node for node in frame.body if isinstance(node, ast.FunctionDef)
                     and node.name == "_configure_fork_algorithm_controls")
    controls_map = next(node.value for node in ast.walk(configure)
                        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict))
    control_attrs = {node.attr for node in controls_map.values if isinstance(node, ast.Attribute)}
    assert len(control_attrs) == len(FORK_FIELDS)
    label_attrs = {name.removesuffix("Control") + "Label" for name in control_attrs}
    declarations = [node for node in init.body if isinstance(node, ast.Assign)
                    and isinstance(node.targets[0], ast.Attribute)
                    and node.targets[0].attr in control_attrs | label_attrs]
    assert len(declarations) == len(FORK_FIELDS) * 2
    for name, value in dict(DefaultPosition=(-1, -1), DefaultSize=(-1, -1),
                            SP_ARROW_KEYS=32).items():
        monkeypatch.setattr(toolkit, name, value, raising=False)
    context = dict(VPConfigBoaFrame._configure_fork_algorithm_controls.__globals__,
                   self=gui, int=int)
    for node in declarations:
        exec(compile(ast.Module(body=[node], type_ignores=[]), "<designer>", "exec"), context)
    collection = next(node for node in frame.body if isinstance(node, ast.FunctionDef)
                      and node.name == "_init_coll_numericGridSizer_Items")
    context["parent"] = gui.numericGridSizer
    for node in collection.body:
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            args = node.value.args
            if args and isinstance(args[0], ast.Attribute) and args[0].attr in control_attrs | label_attrs:
                exec(compile(ast.Module(body=[node], type_ignores=[]), "<designer>", "exec"), context)
    gui._configure_fork_algorithm_controls()
    assert tuple(gui.fork_controls) == FORK_FIELDS
    gui.controls = gui.fork_controls
    gui._bind_dirty_events()
    for name, control in gui.controls.items():
        assert gui._collect_control_value(name, control) == FIELD_DEFINITIONS[name]["default"]
        assert len(control.bindings) == 1
        assert name in control.tooltip
        if FIELD_DEFINITIONS[name]['type'] == 'mapping':
            assert control.options['size'] == (280, 75)
        else:
            assert control.initial_size == (100, -1)
        addition = next(item for item in events if isinstance(item, tuple) and item[0] is control)
        assert bool(addition[2] & toolkit.EXPAND) == (FIELD_DEFINITIONS[name]['type'] == 'mapping')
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
    ("MAX_WORKERS", "0"), ("MAX_WORKERS", "-2"), ("MAX_WORKERS", "1.5"),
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


def test_save_as_preserves_source_and_selects_new_file_for_later_saves(tmp_path):
    original = tmp_path / 'VP_configV1.py'
    source = "# retained comment\nWORKBOOK_BACKEND = 'offline'\nCUSTOM = 42\n"
    original.write_text(source)
    destination = tmp_path / 'alternate.py'
    gui = ConfigControls('WORKBOOK_BACKEND', 'com')
    gui.config_path = str(original)
    gui._is_dirty = True
    titles = []
    gui.SetTitle = titles.append
    assert gui.SaveConfig(str(destination))
    assert original.read_text() == source
    assert gui.config_path == str(destination)
    assert str(destination) in titles[-1]
    saved = {}
    exec(destination.read_text(), {}, saved)
    assert saved['WORKBOOK_BACKEND'] == 'com' and saved['CUSTOM'] == 42
    gui.controls['WORKBOOK_BACKEND'].SetValue('offline')
    assert gui.SaveConfig()
    assert original.read_text() == source
    assert "WORKBOOK_BACKEND = 'offline'" in destination.read_text()


@pytest.mark.parametrize('accepted,failed', [(True, False), (False, False), (True, True)])
def test_save_as_dialog_success_cancel_and_failure(tmp_path, monkeypatch, accepted, failed):
    toolkit = VPConfigBoaFrame.OnSaveAsButton.__globals__['wx']
    original = tmp_path / 'VP_configV1.py'
    original.write_text("WORKBOOK_BACKEND = 'offline'\n")
    before = original.read_bytes()
    destination = tmp_path / ('missing/alternate.py' if failed else 'alternate.py')
    events = []
    class Dialog:
        def __init__(self, parent, title, **options):
            assert options['defaultDir'] == str(tmp_path)
            assert options['defaultFile'] == 'VP_configV1.py'
            assert options['style'] == toolkit.FD_SAVE | toolkit.FD_OVERWRITE_PROMPT

        def ShowModal(self):
            return toolkit.ID_OK if accepted else 0

        def GetPath(self):
            return str(destination)

        def Destroy(self):
            events.append('destroyed')
    for name, value in dict(FileDialog=Dialog, FD_SAVE=1, FD_OVERWRITE_PROMPT=2,
                            ID_OK=3, OK=1, ICON_ERROR=2,
                            MessageBox=lambda *args: events.append('error')).items():
        monkeypatch.setattr(toolkit, name, value, raising=False)
    gui = ConfigControls('WORKBOOK_BACKEND', 'com')
    gui.config_path = str(original)
    gui._is_dirty = True
    assert gui.OnSaveAsButton(None) == (accepted and not failed)
    assert original.read_bytes() == before
    assert events[-1] == 'destroyed'
    if accepted and not failed:
        assert gui.config_path == str(destination) and not gui._is_dirty
    else:
        assert gui.config_path == str(original) and gui._is_dirty
        assert not destination.exists()


def test_boa_managed_methods_keep_runtime_logic_outside_designer():
    root = Path(__file__).resolve().parents[1]
    source = (root / "VP_Config_GUI.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    frame = next(node for node in tree.body if isinstance(node, ast.ClassDef)
                 and node.name == "VPConfigBoaFrame")
    managed = [node for node in frame.body if isinstance(node, ast.FunctionDef)
               and node.name.startswith("_init_")]
    # Boa parses every _init_* method and drops statements it cannot represent.
    for method in managed:
        if method.name.startswith("_init_coll_") and method.name.endswith("Sizer_Items"):
            # Boa splits collections at blank lines into setup, items and
            # teardown. An internal separator drops later sizer items on save.
            lines = source.splitlines()[method.body[0].lineno-1:method.body[-1].end_lineno]
            assert all(line.strip() for line in lines), method.name
        for node in method.body:
            assert isinstance(node, (ast.Assign, ast.Expr))
            value = node.value
            assert isinstance(value, ast.Call)
        assert not any(isinstance(node, ast.Attribute) and node.attr == "SetScrollRate"
                       for node in ast.walk(method))
    # The runtime helper must be called after the generated widget declarations.
    constructor = next(node for node in frame.body if isinstance(node, ast.FunctionDef)
                       and node.name == "__init__")
    calls = [node.value.func.attr for node in constructor.body
             if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
             and isinstance(node.value.func, ast.Attribute)]
    assert calls.index("_init_ctrls") < calls.index("_configure_fork_algorithm_controls")
