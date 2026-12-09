from dataclasses import asdict
import copy

import pytest

from visual_phaser.coordinates import Axis, GRCH37_LENGTHS
from visual_phaser.workbook import apply_boundary_mapping


def project_data():
    return {"axis": asdict(Axis(1, GRCH37_LENGTHS[0])),
            "boundaries": [0, 1000000, GRCH37_LENGTHS[0]],
            "boundary_ids": ["start", "rp1", "end"]}


def test_linear_cm_axis_uses_genetic_map_fractions():
    axis = Axis(1, GRCH37_LENGTHS[0], transform="linear-cm",
                map_bp=(0, GRCH37_LENGTHS[0] // 2, GRCH37_LENGTHS[0]),
                map_cm=(0.0, 100.0, 300.0))
    assert axis.fraction(GRCH37_LENGTHS[0] // 2) == pytest.approx(100.0/300.0)
    assert axis.fraction(GRCH37_LENGTHS[0]) == pytest.approx(1.0)


def test_manual_split_and_merge_need_explicit_bp_column_mapping():
    data = project_data()
    split = [("start", 0, "H"), ("rp1", 1000000, "I"),
             ("manual-rp2", 2000000, "J"), ("end", GRCH37_LENGTHS[0], "K")]
    with pytest.raises(ValueError, match="run --realign"):
        apply_boundary_mapping(data, split)
    apply_boundary_mapping(data, split, allow_structure=True)
    assert data["boundary_ids"] == ["start", "rp1", "manual-rp2", "end"]
    assert len(data["boundary_history"]) == 1
    apply_boundary_mapping(data, [("start", 0, "H"), ("manual-rp2", 2000000, "I"),
                                  ("end", GRCH37_LENGTHS[0], "J")], allow_structure=True)
    assert data["boundary_ids"] == ["start", "manual-rp2", "end"]
    assert len(data["boundary_history"]) == 2


@pytest.mark.parametrize("mapping", [
    [("start", 0), ("new", 1), ("end", GRCH37_LENGTHS[0])],
    [("start", 0, "H"), ("new", 1, "J"), ("end", GRCH37_LENGTHS[0], "K")],
    [("different-start", 0, "H"), ("rp1", 1, "I"), ("end", GRCH37_LENGTHS[0], "J")],
    [("start", 0, "H"), ("new", 1, "I"), ("new", 2, "J"), ("end", GRCH37_LENGTHS[0], "K")],
    [("start", 0, "H"), (None, 1, "I"), ("end", GRCH37_LENGTHS[0], "J")],
])
def test_incomplete_or_ambiguous_mapping_rejected_without_mutation(mapping):
    data = project_data()
    before = copy.deepcopy(data)
    with pytest.raises(ValueError):
        apply_boundary_mapping(data, mapping, allow_structure=True)
    assert data == before


def test_legacy_four_column_table_still_accepts_bp_edits():
    data = project_data()
    apply_boundary_mapping(data, [("start", 0), ("rp1", 2000000), ("end", GRCH37_LENGTHS[0])])
    assert data["boundaries"][1] == 2000000
