import json
import os
from pathlib import Path
import subprocess
import sys

import pandas as pd
import pytest

from synthetic import make_project
from visual_phaser.runner import compare_pair, main, run


def test_cli_existing_entrypoint_and_custom_configuration(tmp_path):
    cfg = make_project(tmp_path)
    root = Path(__file__).resolve().parents[1]
    path = tmp_path / "runtime.py"
    path.write_text("from VP_configV1 import *\n" + "\n".join("%s = %r" % item for item in vars(cfg).items()), encoding="utf-8")
    env = os.environ.copy()
    env.pop("VP_CONFIG_PATH", None)
    completed = subprocess.run([sys.executable, str(root / "Visual_Phaser.V1.3.2.py"), str(path)],
                               cwd=root, env=env, text=True, capture_output=True, timeout=60)
    assert completed.returncode == 0, completed.stdout+completed.stderr
    output = completed.stdout
    assert output.count("[VP_PROGRESS] Initializing Visual Phaser libraries...") == 1
    assert output.index("Loading configuration:") < output.index("Loading DNA kit 1/3")
    assert output.index("Loaded sib-A:") < output.index("Checking coordinate consistency")
    assert output.index("Checking coordinates:") < output.index("Loading and validating genetic map")
    assert output.index("Preparing worker input") < output.index("Chr1 sib-A-sib-B")
    assert (Path(cfg.WORKING_DIRECTORY) / "synthetic.xlsx").exists()


def test_missing_chromosome_only_skips_affected_pair(tmp_path, vp):
    cfg = make_project(tmp_path, chromosomes=(1, 2))
    path = Path(cfg.FILES_PATH) / "sib-C_raw_dna.txt"
    rows = path.read_text().splitlines()
    path.write_text("\n".join(row for row in rows if not row.startswith("rs2_"))+"\n")
    run(cfg, vp)
    report = json.loads((Path(cfg.WORKING_DIRECTORY) / "synthetic_segments.json").read_text())
    chr2 = [r for r in report["comparisons"] if r["chromosome"] == 2]
    assert len(chr2) == 3
    assert sum(r["status"] == "NO_DATA" for r in chr2) == 2
    assert any(r["status"] == "OK" for r in chr2)


def test_sparse_vendor_coordinate_differences_continue_with_exclusion_audit(tmp_path, vp, capsys):
    cfg = make_project(tmp_path)
    source = Path(cfg.FILES_PATH) / "sib-B_raw_dna.txt"
    rows = source.read_text().splitlines()
    for index, row in enumerate(rows):
        if row.startswith("rs1_20\t"):
            fields = row.split("\t")
            fields[2] = str(int(fields[2]) + 1)
            rows[index] = "\t".join(fields)
    source.write_text("\n".join(rows) + "\n")
    before = source.read_bytes()
    run(cfg, vp)
    report = json.loads((Path(cfg.WORKING_DIRECTORY) / "synthetic_segments.json").read_text())
    warnings = [entry for entry in report["warnings"] if "exact-coordinate" in entry]
    assert len(warnings) == 2
    assert "[VP_WARNING]" in capsys.readouterr().out
    for comparison in report["comparisons"]:
        assert comparison["overlap"] == (359 if "sib-B" in comparison["pair"] else 360)
        positions = {row[0] for row in comparison["raw_states"]}
        if "sib-B" in comparison["pair"]:
            assert 1200000 not in positions and 1200001 not in positions
        else:
            assert 1200000 in positions
    assert source.read_bytes() == before


def test_widespread_coordinate_mismatch_still_blocks_workbook_creation(tmp_path, vp, capsys, monkeypatch):
    cfg = make_project(tmp_path)
    source = Path(cfg.FILES_PATH) / "sib-B_raw_dna.txt"
    rows = source.read_text().splitlines()
    for index, row in enumerate(rows):
        if row.startswith("rs1_"):
            fields = row.split("\t")
            fields[2] = str(int(fields[2]) + 64620)
            rows[index] = "\t".join(fields)
    source.write_text("\n".join(rows) + "\n")
    monkeypatch.setattr(sys, "argv", ["Visual_Phaser.V1.3.2.py"])
    assert main(cfg, vp) == 2
    errors = capsys.readouterr().err.splitlines()
    assert len(errors) == 2
    assert all(line.startswith("[VP_ERROR] ") for line in errors)
    assert all("coordinate-disagreement limit" in line for line in errors)
    assert "sib-A and sib-B" in errors[0]
    assert "sib-B and sib-C" in errors[1]
    assert not list(Path(cfg.WORKING_DIRECTORY).glob("*.xlsx"))


def test_phased_evil_twin_and_x_modes_have_explicit_diploid_limits(tmp_path, vp):
    cfg = make_project(tmp_path, chromosomes=(23,))
    cfg.SIBLINGS = ["sib-A"]
    cfg.PHASED_FILES = ["sib-B", "sib-C"]
    cfg.EVIL_TWINS = ["cousin-X"]
    run(cfg, vp)
    report = json.loads((Path(cfg.WORKING_DIRECTORY) / "synthetic_segments.json").read_text())
    assert {tuple(r["pair"]) for r in report["comparisons"]} == {("sib-B", "sib-C"), ("sib-A", "cousin-X")}
    assert any("X sex/PAR/ploidy not modeled" in w for w in report["warnings"])


def test_plot_skipped_pairs_use_names_and_no_terminal_bin(vp):
    df = pd.DataFrame({"position": [100, 200, 300], "A-B": ["yellow"]*3,
                       "A-C": ["crimson"]*3})
    empty = pd.DataFrame()
    result, _, _ = vp.get_dplot_optimized(99, df, empty, empty, "A-C", False, 1, False, 1000, ["A", "B", "C"])
    assert len(result) == 3
    assert set(result["match"]) == {"crimson"}


def test_no_call_never_contributes_matching_count(tmp_path, vp):
    from visual_phaser.ingestion import load_kit
    cfg = make_project(tmp_path)
    a, _ = load_kit("sib-A", cfg.FILES_PATH)
    b = a.copy()
    b["allele2"] = "X"
    result = compare_pair(("sib-A", "sib-B"), 1, {"sib-A": a, "sib-B": b}, cfg, [0, 10000000], [0, 10], vp)
    assert result["observed_snps"] == 0
    assert not any(s["reported"] for s in result["segments"])


def test_existing_workbook_is_not_resaved_when_com_fails(tmp_path, vp, monkeypatch):
    cfg = make_project(tmp_path)
    run(cfg, vp)
    path = Path(cfg.WORKING_DIRECTORY) / "synthetic.xlsx"
    before = path.read_bytes()
    import visual_phaser.runner as runner
    def fail(*args, **kwargs):
        raise RuntimeError("Excel save failed")
    monkeypatch.setattr(runner, "update_com", fail)
    monkeypatch.setattr(runner, "check_excel_backend", lambda: None)
    cfg.WORKBOOK_BACKEND = "com"
    cfg.COUSINS = ["cousin-X"]
    with pytest.raises(RuntimeError, match="Excel save"):
        run(cfg, vp)
    assert path.read_bytes() == before
    assert not list(path.parent.glob("synthetic_run_*"))


def test_table_and_sibling_suggestion_flags_preserve_evidence(tmp_path, vp):
    from openpyxl import load_workbook
    from visual_phaser.project import read_metadata
    cfg = make_project(tmp_path)
    cfg.FIR_TABLES, cfg.AUTO_RP_ASSIGN = False, False
    run(cfg, vp)
    path = Path(cfg.WORKING_DIRECTORY) / "synthetic.xlsx"
    project = read_metadata(path)
    assert all(not c["candidate_siblings"] for c in project["chromosomes"]["1"]["candidates"])
    assert any(s["type"] == "FIR" and s["reported"] for t in project["chromosomes"]["1"]["tracks"].values() for s in t["segments"])
    wb = load_workbook(path, read_only=True)
    try:
        assert not any(isinstance(row[0], str) and row[0].endswith(" FIR")
                       for row in wb["Chr1"].iter_rows(min_col=2, max_col=2, values_only=True))
    finally:
        wb.close()
