"""Canonical development config and independently editable release defaults."""
import sys
from pathlib import Path

import pytest

from tools.stage_release_config import HEADER, stage_config
from visual_phaser.config_paths import default_config_path


def test_packaging_regenerates_defaults_without_modifying_source(tmp_path):
    source = tmp_path / "VP_configV1.py"
    original = b"RESOLUTION = 5\r\nARP_TOLERANCE = 250\r\n"
    source.write_bytes(original)
    folders = [tmp_path / "processor", tmp_path / "gui"]
    targets = stage_config(folders, source)
    assert source.read_bytes() == original
    assert all(target.read_bytes() == HEADER + original for target in targets)
    targets[0].write_bytes(b"RESOLUTION = 1\n")
    stage_config(folders, source)
    assert targets[0].read_bytes() == HEADER + original
    with pytest.raises(ValueError, match="authoritative"):
        stage_config([source.parent], source)
    assert source.read_bytes() == original


def test_source_default_ignores_other_configs_in_working_directory(tmp_path, monkeypatch):
    root = tmp_path / "source"
    root.mkdir()
    (tmp_path / "VP_configV1.py").write_text("RESOLUTION = 1")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delattr(sys, "frozen", raising=False)
    assert default_config_path(root / "VP_Config_GUI.py") == root / "VP_configV1.py"


def test_frozen_default_uses_external_config_beside_executable(tmp_path, monkeypatch):
    executable = tmp_path / "release" / "VP_Config_GUI.exe"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(executable))
    assert default_config_path(tmp_path / "_internal" / "VP_Config_GUI.py") == executable.parent / "VP_configV1.py"
