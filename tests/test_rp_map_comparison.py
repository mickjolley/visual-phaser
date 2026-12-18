"""Synthetic checks for the diagnostic map comparison, independent of real DNA."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest


spec = importlib.util.spec_from_file_location(
    'compare_rp_maps', Path(__file__).resolve().parents[1] / 'tools' / 'compare_rp_maps.py')
assert spec is not None and spec.loader is not None
comparison = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comparison)


def test_mapped_distance_interpolates_and_does_not_clamp():
    bp = np.array([1_000_000, 2_000_000, 3_000_000])
    cm = np.array([0.0, 0.5, 2.5])
    assert comparison.mapped_distance(1_500_000, 2_500_000, bp, cm) == pytest.approx(1.25)
    assert comparison.mapped_distance(999_999, 2_000_000, bp, cm) is None
    assert comparison.mapped_distance(2_000_000, 3_000_001, bp, cm) is None


def test_genetic_gate_splits_cross_pair_fir_evidence():
    candidates = [(1_000_000, 'A-B', 'fir'), (1_400_000, 'A-C', 'fir')]
    distance = lambda a, b: abs(b-a)/500_000
    fixed, _ = comparison.select(candidates, 5_000_000, 750_000, ['A', 'B', 'C'], True, distance)
    mapped, _ = comparison.select(candidates, 5_000_000, 750_000, ['A', 'B', 'C'], True, distance, 0.5)
    assert fixed == [(1_000_000, 'A')]
    assert mapped == [(1_000_000, 'A'), (1_400_000, 'A')]


def test_unmapped_endpoints_fall_back_and_are_counted():
    candidates = [(1_000_000, 'A-B', 'nir_hir'), (1_400_000, 'A-C', 'nir_hir')]
    selected, fallback = comparison.select(
        candidates, 5_000_000, 750_000, ['A', 'B', 'C'], True, lambda a, b: None, 0.5)
    assert selected == [(1_200_000, 'A')]
    assert fallback == {(1_000_000, 1_400_000)}


def test_genetic_gate_cannot_expand_physical_ceiling_or_merge_same_pair_fir():
    for separation in (400_000, 800_000):
        candidates = [(1_000_000, 'A-B', 'fir'), (1_000_000+separation, 'A-B', 'fir')]
        selected, _ = comparison.select(
            candidates, 5_000_000, 750_000, ['A', 'B', 'C'], True, lambda a, b: 0, 1)
        assert [bp for bp, _ in selected] == [1_000_000, 1_000_000+separation]
    candidates = [(1_000_000, 'A-B', 'nir_hir'), (1_800_000, 'A-C', 'nir_hir')]
    selected, _ = comparison.select(
        candidates, 5_000_000, 750_000, ['A', 'B', 'C'], True, lambda a, b: 0, 1)
    assert [bp for bp, _ in selected] == [1_000_000, 1_800_000]
