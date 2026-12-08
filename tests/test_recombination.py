"""Regression against the pinned original bar detection and RP assignment."""
import ast
import json
from collections import Counter
from itertools import combinations
from pathlib import Path
from typing import Any
import subprocess

import numpy as np
import pandas as pd
import pytest
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

from visual_phaser.recombination import select_recombination_points
from visual_phaser.project import read_metadata
from visual_phaser.runner import compare_pair, run
from synthetic import make_project


def test_physical_tolerance_is_independent_of_resolution_and_does_not_share_votes():
    # Close marker-bin indices can be hundreds of kb apart in sparse regions.
    positions = np.arange(1, 30002)*4000
    tracks = {}
    for i, pair in enumerate([("A", "B"), ("A", "C")]):
        tracks[str(pair)] = dict(pair=list(pair), pair_id=str(pair),
            raw_states=list(zip(positions.tolist(), ["yellow"]*len(positions))),
            segments=[dict(type="HIR" if i == 0 else "FIR", start=int(positions[15000+i*102]),
                           end=int(positions[-1]), reported=True)])
    data = {"axis": {"chromosome": 1, "end": 130000000}, "tracks": tracks}
    def select(kb, resolution=5):
        return select_recombination_points(data, ["A", "B", "C"], [0, 130000000], [0, 130],
                                           resolution=resolution, tolerance=kb)[0]
    split = select(250)
    assert len(split) == 2
    assert [c["pair_ids"] for c in split] == [[str(("A", "B"))], [str(("A", "C"))]]
    assert all(c["assigned_kit"] is None and "unresolved" in c["ambiguity"] for c in split)
    assert all(len(c["grouped_event_bp"]) == 1 for c in split)
    assert [c["boundary_bp"] for c in split] == [int(positions[15000]), int(positions[15102])]
    for resolution in [1, 2, 10]:
        assert select(250, resolution) == split
    # Strict physical tolerance: events exactly 408 kb apart remain separate.
    assert len(select(408)) == 2
    assert len(select(408.001)) == 1
    # Missing observations do not change a distance or fabricate supporting votes.
    first = tracks[str(("A", "B"))]
    saved = first["raw_states"]
    first["raw_states"] = [(p, "grey" if positions[15000] < p < positions[15102] else s) for p, s in saved]
    assert select(250) == split
    first["raw_states"] = saved
    # The distance applies equally to FIR and HIR changes.
    tracks[str(("A", "B"))]["segments"][0]["type"] = "FIR"
    assert len(select(250)) == 2
    with pytest.raises(ValueError):
        select(-1)


def test_physical_selection_keeps_a_real_early_event_near_the_plot_origin():
    positions = np.arange(1, 101)*1000
    track = dict(pair=["A", "B"], pair_id="AB",
                 raw_states=list(zip(positions.tolist(), ["yellow"]*100)),
                 segments=[dict(type="HIR", start=11000, end=100000, reported=True)])
    data = {"axis": {"chromosome": 1, "end": 1000000}, "tracks": {"AB": track}}
    candidates, _ = select_recombination_points(data, ["A", "B", "C"], [], [], tolerance=250)
    assert [c["boundary_bp"] for c in candidates] == [11000]


@pytest.mark.parametrize("include_middle,expected", [(True, "A"), (False, "B")])
def test_filtered_bar_events_and_kit_vote_match_pinned_upstream(include_middle, expected):
    root = Path(__file__).resolve().parents[1]
    source = subprocess.check_output(["git", "show", "9e00b0a05b3aef4c238ba7d679af901d4fb94713:Visual_Phaser.V1.3.2.py"], cwd=root)
    tree = ast.parse(source)
    funcs: list[ast.stmt] = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in
             ("get_dplot_optimized", "do_arp_main", "find_next_line")]
    namespace: dict[str, Any] = dict(np=np, pd=pd, Counter=Counter, combinations=combinations,
                     cl=get_column_letter, Alignment=Alignment, Font=Font)
    exec(compile(ast.Module(body=funcs, type_ignores=[]), "pinned_upstream", "exec"), namespace)
    positions = np.arange(1, 1002)*10000
    tracks = []
    dtot = pd.DataFrame({"position": positions})
    tables = []
    siblings = ["A", "B", "C"]
    # Two nearby pair transitions identify B. A short unreported interval
    # must never become an automatic RP.
    for i, pair in enumerate(combinations(siblings, 2)):
        label = "-".join(pair)
        segments = [{"type": "HIR", "start": 10000, "end": (500+i)*10000,
                     "reported": include_middle or i != 1},
                    {"type": "FIR", "start": 7000000, "end": 7010000,
                     "reported": False}]
        tracks.append(dict(pair=list(pair), pair_id=label, raw_states=list(zip(positions.tolist(), ["yellow"]*len(positions))), segments=segments))
        dtot[label] = "yellow"
        if include_middle or i != 1:
            tables.append({"pair": label, "Start Mb": 10000, "Finish Mb": (500+i)*10000})
    data = {"axis": {"chromosome": 1, "end": 249250621}, "tracks": {t["pair_id"]: t for t in tracks}}
    candidates, bounds = select_recombination_points(data, siblings, [0, 249250621], [0, 250],
                                                    tolerance=5, tolerance_units="bins")
    rps, names = [], []
    for q, track in enumerate(tracks):
        plot, points, labels = namespace["get_dplot_optimized"](q, dtot, pd.DataFrame(tables), pd.DataFrame(), track["pair_id"], False, 1, False, 249250621, siblings)
        rps.extend(points)
        names.extend(labels)
    ws = Workbook().active
    assert ws is not None
    namespace["do_arp_main"](ws, rps, names, len(plot), siblings, True, 1, 1, 5)
    assert len(candidates) == 1
    assert bounds == [0, 5010000, 249250621]
    assert candidates[0]["assigned_kit"] == ws.cell(3, 8).value == expected
    assert ("tied vote" in candidates[0]["ambiguity"]) == include_middle


def test_distinct_pair_vote_names_with_hyphens_and_switches():
    pairs = [("kit-A", "kit-B"), ("kit-B", "kit-C")]
    tracks = {}
    for pair in pairs:
        tracks[str(pair)] = dict(pair=list(pair), pair_id=str(pair),
            raw_states=[[p, "yellow"] for p in range(1, 1002)],
            segments=[{"type": "HIR", "start": 1, "end": 500, "reported": True}])
    data = {"axis": {"chromosome": 1, "end": 249250621}, "tracks": tracks}
    candidates, bounds = select_recombination_points(data, ["kit-A", "kit-B", "kit-C"], [0, 249250621], [0, 250])
    assert candidates[0]["assigned_kit"] == "kit-B"
    assert candidates[0]["votes"]["kit-B"] == 2
    assert len(bounds) == 3
    assert select_recombination_points(data, ["kit-A", "kit-B", "kit-C"], [], [], enabled=False) == ([], [0, 249250621])
    assert select_recombination_points(data, ["kit-A", "kit-B", "kit-C"], [], [], assign=False)[0][0]["assigned_kit"] is None


def test_workbook_displays_one_kit_per_selected_rp(tmp_path, vp):
    cfg = make_project(tmp_path)
    run(cfg, vp)
    path = Path(cfg.WORKING_DIRECTORY) / "synthetic.xlsx"
    project = read_metadata(path)
    wb = load_workbook(path, read_only=True)
    try:
        count = 0
        for chrom, data in project["chromosomes"].items():
            assert data["rp_selection"] == "upstream-filtered-bars"
            by_bp = {c["boundary_bp"]: c for c in data["candidates"]}
            for i, bp in enumerate(data["boundaries"][1:-1]):
                assert wb["Chr"+chrom].cell(data["manual_start"]-1, 8+i).value == by_bp[bp]["assigned_kit"]
                count += 1
        assert count > 0
        assert wb["VP Candidates"].cell(1, 12).value == "Assigned kit"
    finally:
        wb.close()


def test_default_uses_original_genetics_and_records_kit_votes(tmp_path, vp):
    cfg = make_project(tmp_path, chromosomes=(1,))
    del cfg.GENETICS_PRESET
    run(cfg, vp)
    path = Path(cfg.WORKING_DIRECTORY) / "synthetic.xlsx"
    report = json.loads(path.with_name("synthetic_segments.json").read_text())
    assert report["parameters"]["GENETICS_PRESET"] == "legacy"
    for track in report["comparisons"]:
        assert all(s["provenance"] == "legacy scanner" for s in track["segments"])
    project = read_metadata(path)
    assert project["chromosomes"]["1"]["candidates"]
    assert report["parameters"]["ARP_TOLERANCE_UNITS"] == "kb"
    for c in project["chromosomes"]["1"]["candidates"]:
        if len(c["candidate_siblings"]) > 1:
            assert c["assigned_kit"] is None and "unresolved" in c["ambiguity"]
        else:
            assert c["assigned_kit"] in cfg.SIBLINGS


def test_legacy_repair_audit_matches_original_without_running_improved_scanner(tmp_path, vp, monkeypatch):
    import visual_phaser.runner as runner
    cfg = make_project(tmp_path)
    cfg.GENETICS_PRESET, cfg.REPAIR_FILES = "legacy", True
    a = pd.DataFrame({"rsid": ["rs"+str(i) for i in range(100)], "chromosome": 1,
                      "position": np.arange(100)*10000+1000000, "allele1": "A", "allele2": "A"})
    b = a.copy()
    b.loc[50, ["allele1", "allele2"]] = "G"
    def unused(*args):
        raise AssertionError("Legacy mode must not run the improved scanner")
    monkeypatch.setattr(runner, "scan", unused)
    result = compare_pair(("A", "B"), 1, {"A": a, "B": b}, cfg,
                          np.array([0, 249250621]), np.array([0, 250]), vp)
    assert len(result["repair_log"]) == 1
    assert result["repair_log"][0]["bp"] == 1500000
    assert result["repair_log"][0]["before"] == "crimson"
    assert result["repair_log"][0]["after"] == "limegreen"
