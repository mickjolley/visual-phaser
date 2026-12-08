import importlib.util
from importlib.abc import InspectLoader
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from visual_phaser.genetics import classify, group_candidates, repair, scan, segment_candidates, transitions, validate_map


def frame(states, positions=None):
    return pd.DataFrame({"match": states, "position": positions if positions is not None else np.arange(len(states))*10000+1000000})


def run_scan(df, minimum=0, cutoff=0, mm=1000, map_bp=(0, 10000000), map_cm=(0, 10)):
    return scan(df, 1, cutoff, cutoff, minimum, minimum, mm, np.array(map_bp), np.array(map_cm))


@pytest.mark.parametrize("left,right,expected", [
    ("AG", "CT", "crimson"), ("AA", "AC", "yellow"), ("AG", "GA", "limegreen"),
    ("AX", "AG", "grey"), ("XA", "AG", "grey"), ("AG", "GX", "grey"), ("AG", "XG", "grey"),
    ("AA", "CC", "crimson"), ("CC", "CC", "limegreen"), ("AC", "CG", "yellow")])
def test_ibs_multiset(left, right, expected):
    a, b, c, d = (np.array([x]) for x in left+right)
    assert classify(a, b, c, d)[0] == expected


def test_exact_cutoffs_terminal_and_map_precision():
    data = frame(["limegreen"]*3, [1000000, 2000000, 3000000])
    hir, fir, _ = run_scan(data, minimum=3)
    assert hir.empty and fir.empty  # strict > SNP count
    hir, fir, _ = run_scan(data, cutoff=2)
    assert hir.empty and fir.empty  # strict > cM
    hir, fir, _ = run_scan(data, map_cm=(0, 10.123456789))
    assert hir.iloc[0]["Finish Mb"] == 3000000
    assert fir.iloc[0]["Length (cM)"] == pytest.approx(2.0246913578)


def test_unknown_is_ignored_and_does_not_count():
    hir, fir, evidence = run_scan(frame(["limegreen", "grey", "limegreen"]))
    assert len(hir) == len(fir) == 1
    assert all(s["snps"] == 2 and s["start"] == 1000000 and s["end"] == 1020000 for s in evidence)
    hir, fir, _ = run_scan(frame(["limegreen", "grey", "limegreen"]), minimum=2)
    assert hir.empty and fir.empty  # UNKNOWN cannot help pass strict support cutoff.


@pytest.mark.parametrize("states", [
    ["grey"]*5,
    ["grey", "limegreen", "grey", "limegreen", "grey"],
    ["yellow", "yellow", "crimson", "grey", "yellow", "grey", "yellow"],
    ["yellow", "yellow", "crimson", "grey", "crimson", "grey"],
    ["yellow", "yellow", "crimson", "grey", "grey"],
    ["limegreen", "grey", "yellow", "grey", "limegreen"],
])
def test_scanner_matches_removing_unknown_calls_at_same_known_positions(states):
    data = frame(states)
    actual = run_scan(data)
    expected = run_scan(data[data["match"] != "grey"].reset_index(drop=True))
    pd.testing.assert_frame_equal(actual[0], expected[0])
    pd.testing.assert_frame_equal(actual[1], expected[1])
    assert actual[2] == expected[2]


def test_first_conflict_endpoint_and_exact_mm_distance():
    data = frame(["yellow", "yellow", "crimson", "yellow", "crimson"],
                 [1000000, 1100000, 1200000, 1500000, 2200000])
    hir, _, _ = run_scan(data)
    assert hir.iloc[0]["Finish Mb"] == 1100000
    assert hir.iloc[0]["No. SNPs"] == 2


@pytest.mark.parametrize("support,continues", [(200, False), (201, True)])
def test_hir_recovery_retains_supported_run_between_conflicts(support, continues):
    states = ["yellow"]*250 + ["crimson"] + ["yellow"]*support + ["crimson"] + ["yellow"]*250
    # Two conflicts within MM_DIST, but independent SNP support can establish recovery.
    data = frame(states, np.arange(len(states))*500 + 1000000)
    hir, _, evidence = scan(data, 1, 0, 0, 200, 75, 1000, np.array([0, 10000000]), np.array([0, 10]))
    if continues:
        assert len(hir) == 1
        assert hir.iloc[0]["No. SNPs"] == 500 + support
        assert hir.iloc[0]["Finish Mb"] == data.position.iloc[-1]
        bridges = next(s for s in evidence if s["type"] == "HIR")["inferred_bridges"]
        assert bridges[0]["recovery_support_snps"] == 201
    else:
        assert len(hir) == 2
        assert hir.iloc[0]["Finish Mb"] == data.position.iloc[249]


def test_unknown_cannot_establish_hir_recovery():
    data = frame(["yellow"]*250 + ["crimson"] + ["yellow"]*190 + ["grey"]*30 + ["crimson"] + ["yellow"]*250)
    hir, _, _ = scan(data, 1, 0, 0, 200, 75, 10000, np.array([0, 10000000]), np.array([0, 10]))
    assert len(hir) == 2
    assert hir.iloc[0]["Finish Mb"] == data.position.iloc[249]


def test_isolated_conflict_recovers_but_terminal_conflict_is_bounded():
    hir, _, evidence = run_scan(frame(["yellow", "yellow", "crimson", "yellow", "yellow"]))
    assert hir.iloc[0]["No. SNPs"] == 4
    assert len(next(s for s in evidence if s["type"] == "HIR")["inferred_bridges"]) == 1
    hir, _, _ = run_scan(frame(["yellow", "yellow", "crimson"]))
    assert hir.iloc[0]["Finish Mb"] == 1010000


@pytest.mark.parametrize("positions,cms", [([2, 1], [0, 1]), ([1, 1], [0, 1]), ([1, 2], [1, 0]), ([1, 2], [0, np.nan])])
def test_map_validation(positions, cms):
    with pytest.raises(ValueError):
        validate_map(positions, cms)


def test_partial_map_does_not_fabricate_length():
    hir, fir, evidence = run_scan(frame(["limegreen"]*3), map_bp=(1010000, 1100000))
    assert hir.empty and fir.empty
    assert any(s["cm"] is None for s in evidence)


def test_gap_diagnostics_include_physical_and_genetic_distance():
    _, _, evidence = run_scan(frame(["yellow"]*3, [1000000, 2000000, 4000000]))
    segment = next(s for s in evidence if s["type"] == "HIR")
    assert segment["max_gap_bp"] == 2000000
    assert segment["max_gap_cm"] == pytest.approx(2.)


def test_repair_symmetric_and_raw_retained():
    original = frame(["limegreen"]*2+["yellow"]+["limegreen"]*2)
    fixed, log = repair(original, 4, 1000)
    assert fixed["match"].tolist() == ["limegreen"]*5
    assert original["match"].iloc[2] == "yellow"
    assert fixed.raw_match.iloc[2] == "yellow"
    assert log[0]["rule"] == "symmetric-FIR-flanks"
    asymmetric = frame(["limegreen"]*2+["yellow", "limegreen", "grey"])
    assert repair(asymmetric, 4, 1000)[0]["match"].iloc[2] == "yellow"


def test_repair_does_not_bridge_sparse_flanks():
    original = frame(["limegreen", "yellow", "limegreen"], [1, 2000000, 4000000])
    assert repair(original, 2, 1000)[1] == []


def test_two_conflicts_do_not_create_a_false_fir_interruption():
    # Each conflict blocks the other's original 37-marker flank check.
    states = ["limegreen"]*100 + ["crimson"] + ["limegreen"]*35 + ["yellow"] + ["limegreen"]*100
    original = frame(states, np.arange(len(states))*3000 + 1000000)
    fixed, log = repair(original, 75, 1000)
    assert fixed["match"].tolist() == ["limegreen"]*len(states)
    assert fixed.raw_match.tolist() == original["match"].tolist() == states
    assert len(log) == 2
    assert {r["rule"] for r in log} == {"paired-conflicts-FIR-flanks"}
    _, fir, _ = run_scan(fixed, minimum=75)
    assert len(fir) == 1
    assert fir.iloc[0]["Start Mb"] == original.position.iloc[0]
    assert fir.iloc[0]["Finish Mb"] == original.position.iloc[-1]
    from visual_phaser.recombination import select_recombination_points
    def selected(data):
        _, _, evidence = run_scan(data, minimum=75)
        tracks = {}
        for pair in [("A", "B"), ("A", "C"), ("B", "C")]:
            segments = evidence if pair == ("A", "B") else run_scan(
                data.assign(match="limegreen"), minimum=75)[2]
            tracks[str(pair)] = {"pair": pair, "pair_id": str(pair),
                                 "raw_states": list(zip(data.position.tolist(), states)),
                                 "segments": [dict(s, reported=s["snps"] > 75) for s in segments]}
        return select_recombination_points(
            {"axis": {"chromosome": 1, "end": 10000000}, "tracks": tracks},
            ["A", "B", "C"], [0, 10000000], [0, 10])[0]
    assert selected(original)  # Original conflict pattern produces spurious bar edges.
    assert selected(fixed) == []


@pytest.mark.parametrize("case", ["three_conflicts", "short_outer_flank", "wide_gap", "transition"])
def test_paired_repair_preserves_insufficient_or_sustained_evidence(case):
    states = ["limegreen"]*40 + ["yellow"] + ["limegreen"]*10 + ["yellow"] + ["limegreen"]*40
    if case == "three_conflicts":
        states[45] = "yellow"
    elif case == "short_outer_flank":
        states = states[10:]
    elif case == "transition":
        states[-40:] = ["yellow"]*40
    data = frame(states, np.arange(len(states))*(30000 if case == "wide_gap" else 3000))
    fixed, log = repair(data, 75, 1000)
    assert fixed["match"].tolist() == states
    assert log == []


def test_paired_repair_ignores_unknown_without_repairing_or_counting_it():
    states = ["limegreen"]*40 + ["crimson"] + ["limegreen"]*10 + ["yellow"] + ["limegreen"]*40
    states.insert(20, "grey")
    states.insert(45, "grey")
    data = frame(states, np.arange(len(states))*3000)
    fixed, log = repair(data, 75, 1000)
    assert len(log) == 2
    assert fixed.loc[data["match"] == "grey", "match"].tolist() == ["grey", "grey"]
    assert set(fixed["match"]) == {"grey", "limegreen"}


def test_candidate_ties_close_events_and_pixel_independence():
    df = frame(["yellow", "limegreen", "yellow", "grey", "crimson"], [100, 101, 102, 103, 104])
    a = transitions(df, ("sib-with-hyphen", "B"), 1, [0, 1000], [0, 1])
    b = transitions(df, ("sib-with-hyphen", "C"), 1, [0, 1000], [0, 1])
    assert len(a) == 3
    assert a[-1]["ambiguity"] == "unknown gap"
    assert all(len(c["candidate_siblings"]) == 2 for c in group_candidates(a))
    grouped = group_candidates(a+b+a)
    assert len(grouped) == 3
    assert grouped[0]["candidate_siblings"] == ["sib-with-hyphen"]
    assert len(grouped[0]["pair_ids"]) == 2


def test_rp_candidates_use_supported_segments_not_each_ibs_fluctuation():
    data = frame(["yellow", "limegreen"]*50)
    _, _, evidence = run_scan(data)
    assert segment_candidates(data, evidence, ("A", "B"), 1, [0, 10000000], [0, 10]) == []
    stable = frame(["yellow"]*10+["limegreen"]*12+["yellow"]*10)
    hir, fir, evidence = run_scan(stable, cutoff=100)
    assert hir.empty and fir.empty
    candidates = segment_candidates(stable, evidence, ("A", "B"), 1, [0, 10000000], [0, 10], minimum_support=10)
    assert len(candidates) == 2


def test_unknown_gap_edges_are_informative_bounded_and_review_only():
    data = frame(["yellow"]*80+["grey"]*3+["limegreen"]*80+["grey"]*3+["yellow"]*80)
    _, _, evidence = run_scan(data)
    candidates = segment_candidates(data, evidence, ("A", "B"), 1, [0, 10000000], [0, 10])
    assert candidates
    assert all(not c["auto_boundary"] for c in candidates)
    unknown_bp = set(data.loc[data["match"] == "grey", "position"])
    assert all(c["lower_bp"] not in unknown_bp and c["upper_bp"] not in unknown_bp for c in candidates)
    assert all("unknown gap" in c["ambiguity"] for c in group_candidates(candidates))


def test_named_legacy_golden(vp):
    path = Path(__file__).parent / "fixtures" / "generate_baseline.py"
    spec = importlib.util.spec_from_file_location("generator", path)
    assert spec is not None and isinstance(spec.loader, InspectLoader)
    generator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generator)
    from types import SimpleNamespace
    expected = json.loads(path.with_name("legacy_golden.json").read_text())
    assert generator.snapshot(SimpleNamespace(scan_genomes_optimized=vp.legacy_scan)) == expected
