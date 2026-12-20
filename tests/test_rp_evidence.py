"""RP candidate evidence is genomic, independent of raster resolution."""
import numpy as np
import pandas as pd
import pytest

from vp_rp_evidence import mismatch_intervals, genomic_pair_evidence
from vp_recombination import collect_evidence


def track(name='A-B'):
    points = np.array([100_000, 1_000_000, 1_000_022, 1_000_294,
                       1_026_046, 1_027_230, 1_028_560, 1_097_017,
                       1_099_460, 1_500_000])
    states = np.full(len(points), 'limegreen', dtype=object)
    states[[2, 5, 7]] = 'crimson'
    hir = pd.DataFrame({'Start Mb': [100_000, 1_028_560],
                        'Finish Mb': [1_026_046, 1_500_000]})
    return (name, points, states, hir, pd.DataFrame(),
            (points, np.ones(len(points), dtype=bool)))


def test_mismatch_cluster_survives_short_hir_gap():
    item = track()
    plots, reviews = genomic_pair_evidence([item], 2_000_000, 1000)
    _, transitions = collect_evidence(plots, ['A', 'B'], 2_000_000, True)
    assert [(t.bp, t.before, t.after) for t in transitions] == [
        (1_000_022, 1, 0), (1_097_017, 0, 1)]
    assert reviews[0]['opposite_homozygous_snps'] == 3
    assert reviews[0]['overlaps_reported_hir']
    # Candidate extraction never changes the classifier or saved tables.
    assert list(item[3]['Finish Mb']) == [1_026_046, 1_500_000]
    assert sum(item[2] == 'crimson') == 3


def test_exact_fir_endpoints_are_retained():
    item = list(track())
    item[2] = np.full(len(item[1]), 'limegreen', dtype=object)
    item[4] = pd.DataFrame({'Start Mb': [1_010_000], 'Finish Mb': [1_020_000]})
    plots, _ = genomic_pair_evidence([item], 2_000_000, 1000)
    _, transitions = collect_evidence(plots, ['A', 'B'], 2_000_000, True)
    assert [(t.bp, t.before, t.after) for t in transitions][:2] == [
        (1_010_000, 1, 2), (1_020_000, 2, 1)]


def test_single_mismatch_and_distance_equality_do_not_create_cluster():
    assert mismatch_intervals([1, 1001], ['crimson', 'crimson'], 1) == []
    assert mismatch_intervals([1], ['crimson'], 1000) == []
    assert mismatch_intervals([1, 1000], ['crimson', 'crimson'], 1) == [(1, 1000)]
    with pytest.raises(ValueError):
        mismatch_intervals([1], ['crimson'], -1)


def test_unknown_coverage_edge_is_not_an_rp():
    frame = pd.DataFrame({'position': [100, 200, 300, 400],
                          'bar': ['blue', 'grey', 'blue', 'orange']})
    _, transitions = collect_evidence([('A-B', frame)], ['A', 'B'], 1000, True)
    assert [(t.bp, t.before, t.after) for t in transitions] == [(400, 1, 2)]


def test_changed_state_across_missing_coverage_is_not_lost():
    frame = pd.DataFrame({'position': [100, 200, 300, 400],
                          'bar': ['blue', 'grey', 'grey', 'orange']})
    _, transitions = collect_evidence([('A-B', frame)], ['A', 'B'], 1000, True)
    assert [(t.bp, t.previous_marker_bp, t.before, t.after) for t in transitions] == [(400, 100, 1, 2)]


@pytest.mark.parametrize('third_state', ['orange', 'blue', 'grey', 'black'])
def test_fir_excursion_needs_an_independent_positive_path(third_state):
    from vp_rp_evidence import reconcile_fir_excursions
    points = [100, 200, 300, 400]
    plots = [('A-B', pd.DataFrame({'position': points, 'bar': ['orange', 'blue', 'orange', 'orange']})),
             ('A-C', pd.DataFrame({'position': points, 'bar': ['orange']*4})),
             ('B-C', pd.DataFrame({'position': points, 'bar': [third_state]*4}))]
    reviews = reconcile_fir_excursions(plots, 750)
    assert plots[0][1].bar.iloc[1] == ('orange' if third_state == 'orange' else 'blue')
    assert bool(reviews) == (third_state == 'orange')


def test_nir_candidate_interval_produces_two_distinct_joint_events(monkeypatch):
    import vp_recombination as rp
    monkeypatch.setattr(rp, 'map_separation', lambda *args: (None, 'synthetic'))
    points = np.array([100_000, 200_000, 1_000_000, 1_100_000, 1_200_000, 2_000_000, 2_500_000])
    def make(name, hir, fir, mismatch_indices):
        states = np.full(len(points), 'yellow', dtype=object)
        states[mismatch_indices] = 'crimson'
        return (name, points, states,
                pd.DataFrame(hir, columns=['Start Mb', 'Finish Mb']),
                pd.DataFrame(fir, columns=['Start Mb', 'Finish Mb']),
                (points, np.ones(len(points), dtype=bool)))
    tracks = [make('A-B', [(100_000, 2_500_000)], [(1_000_000, 2_500_000)], []),
              make('A-C', [(100_000, 2_500_000)], [], [3, 4]),
              make('B-C', [(1_200_000, 2_500_000)], [], [1, 3, 4])]
    plots, _ = genomic_pair_evidence(tracks, 3_000_000, 1000, 750)
    selected, labels, _ = rp.select_improved_rp_boundaries(plots, 3_000_000, 750,
        True, ['A', 'B', 'C'], 1, ignore_coverage_transitions=True)
    assert selected == [1_000_000, 1_200_000]
    assert labels == {1_000_000: 'A', 1_200_000: 'C'}


def test_mismatch_cluster_cannot_erase_an_accepted_fir_anchor():
    item = list(track())
    item[4] = pd.DataFrame({'Start Mb': [1_010_000], 'Finish Mb': [1_020_000]})
    plots, _ = genomic_pair_evidence([item], 2_000_000, 1000)
    values = dict(zip(plots[0][1].position, plots[0][1].bar))
    assert values[1_010_000] == 'orange'
    assert values[1_020_000] == 'black'


def test_exact_endpoint_quality_guard_ignores_internal_unknown(monkeypatch):
    import vp_recombination as rp
    monkeypatch.setattr(rp, 'map_separation', lambda *args: (0.3, 'synthetic'))
    points = [100_000, 1_000_000, 1_100_000, 1_200_000, 2_000_000]
    plots = []
    for name in ('A-B', 'A-C', 'B-C'):
        bars = (['orange', 'blue', 'orange', 'blue', 'blue'] if 'B' in name
                else ['orange', 'orange', 'grey', 'orange', 'orange'])
        plots.append((name, pd.DataFrame({'position': points, 'bar': bars})))
    segments = [(name, pd.DataFrame(), pd.DataFrame([{
        'Start Mb': 1_100_000, 'Finish Mb': 1_200_000, 'No. SNPs': 78}]))
        for name in ('A-B', 'B-C')]
    selected, labels, decisions = rp.select_improved_rp_boundaries(plots,
        3_000_000, 750, True, ['A', 'B', 'C'], 1,
        segment_tables=segments, fir_snp_min=75, ignore_coverage_transitions=True)
    assert selected == [1_000_000]
    assert labels == {1_000_000: 'B'}
    assert sum(d['status'] == 'dismissed_suspect_cluster' for d in decisions) == 2
