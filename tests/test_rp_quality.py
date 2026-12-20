"""Joint-state error filters must keep independent, strongly supported events."""
from itertools import combinations

import numpy as np
import pandas as pd
import pytest

import vp_recombination as rp
from vp_rp_quality import review_joint_excursions


@pytest.fixture(autouse=True)
def no_map(monkeypatch):
    monkeypatch.setattr(rp, 'map_separation', lambda *args: (None, 'synthetic'))


def sparse_case(count=3, mismatches=2, concordant=1000):
    kits = [f'Kit{i}' for i in range(count)]
    target = kits[-1]
    frames, reviews = [], []
    for a, b in combinations(kits, 2):
        pair = f'{a}-{b}'
        changing = target in (a, b)
        bars = ['blue', 'black', 'blue', 'blue'] if changing else ['orange']*4
        frames.append((pair, pd.DataFrame({'position': [10_000, 1_000_000, 1_500_000, 5_000_000], 'bar': bars})))
        if changing:
            reviews.append(dict(pair=pair, start_bp=1_000_000, end_bp=1_500_000,
                evidence_source='observed_mismatch_cluster',
                opposite_homozygous_snps=mismatches, concordant_snps=concordant))
    _, _, decisions = rp.select_improved_rp_boundaries(frames, 6_000_000,
        750, True, kits, 1)
    assert len(decisions) == 2
    return kits, reviews, decisions


@pytest.mark.parametrize('count', [3, 4, 6])
def test_two_sparse_shared_loci_do_not_establish_a_returning_crossover_pair(count):
    kits, reviews, decisions = sparse_case(count)
    result = review_joint_excursions(decisions, reviews, [], kits, 750, 200,
                                    1, np.array([]), np.array([]))
    assert all(item['status'] == 'dismissed_sparse_nir_excursion' for item in result)
    assert all(item['joint_quality_review']['provisional'] for item in result)


@pytest.mark.parametrize('bad,good', [(3, 1000), (2, 50), (2, 100)])
def test_stronger_mismatch_support_or_insufficient_concordant_evidence_is_retained(bad, good):
    kits, reviews, decisions = sparse_case(mismatches=bad, concordant=good)
    result = review_joint_excursions(decisions, reviews, [], kits, 750, 200,
                                    1, np.array([]), np.array([]))
    assert all(item['status'] == 'retained' for item in result)


def test_independent_mismatch_positions_in_other_pair_prevent_suppression():
    kits, reviews, decisions = sparse_case()
    reviews[-1]['end_bp'] -= 1
    result = review_joint_excursions(decisions, reviews, [], kits, 750, 200,
                                    1, np.array([]), np.array([]))
    assert all(item['status'] == 'retained' for item in result)


def marginal_case(fir_cm=1.05):
    kits = ['A', 'B', 'C']
    points = [100_000, 1_000_000, 1_100_000, 2_100_000, 3_800_000, 5_000_000]
    frames = [('A-B', pd.DataFrame({'position': points,
               'bar': ['blue', 'blue', 'orange', 'blue', 'black', 'black']})),
              ('A-C', pd.DataFrame({'position': points,
               'bar': ['black', 'blue', 'blue', 'blue', 'blue', 'blue']})),
              ('B-C', pd.DataFrame({'position': points, 'bar': ['blue']*6}))]
    _, _, decisions = rp.select_improved_rp_boundaries(frames, 6_000_000, 750, True, kits, 1)
    assert len(decisions) == 3
    tables = [('A-B', pd.DataFrame(), pd.DataFrame([{'Start Mb': 1_100_000,
        'Finish Mb': 2_100_000, 'No. SNPs': 182, 'Length (cM)': round(fir_cm, 1)}]))]
    bp = np.array([0, 6_000_000])
    cm = np.array([0, 6*fir_cm])
    return kits, decisions, tables, bp, cm


def test_marginal_fir_and_invalid_three_hir_interval_form_one_net_event():
    kits, decisions, tables, bp, cm = marginal_case()
    result = review_joint_excursions(decisions, [], tables, kits, 750, 200, 1, bp, cm)
    kept = [item for item in result if item['status'] == 'retained']
    assert len(kept) == 1
    assert kept[0]['position_bp'] == 2_100_000
    assert kept[0]['assignment'] == 'A'
    assert kept[0]['provisional_assignment']
    assert kept[0]['observed_after'] == {'A-B': 'NIR', 'A-C': 'HIR', 'B-C': 'HIR'}
    assert sum(item['status'] == 'dismissed_marginal_fir_conflict' for item in result) == 2
    assert tables[0][2].iloc[0]['No. SNPs'] == 182


@pytest.mark.parametrize('cm', [1.15, 2.0])
def test_strong_fir_is_not_removed_to_satisfy_joint_model(cm):
    kits, decisions, tables, bp, cms = marginal_case(cm)
    result = review_joint_excursions(decisions, [], tables, kits, 750, 200, 1, bp, cms)
    assert all(item['status'] == 'retained' for item in result)


def test_missing_map_or_incomplete_joint_evidence_prevents_fir_collapse():
    kits, decisions, tables, bp, cm = marginal_case()
    review_joint_excursions(decisions, [], tables, kits, 750, 200, 1, [], [])
    assert all(item['status'] == 'retained' for item in decisions)
    decisions[1]['observed_after']['A-C'] = 'UNKNOWN'
    review_joint_excursions(decisions, [], tables, kits, 750, 200, 1, bp, cm)
    assert all(item['status'] == 'retained' for item in decisions)


def test_whole_chromosome_audit_finds_three_hir_and_unknown_intervals():
    from vp_rp_quality import audit_joint_intervals
    points = [100, 200, 300, 400]
    plots = [(name, pd.DataFrame({'position': points,
              'bar': ['blue', 'blue', 'grey', 'blue']}))
             for name in ('A-B', 'A-C', 'B-C')]
    plots[0][1].loc[0, 'bar'] = 'orange'
    result = audit_joint_intervals(plots, ['A', 'B', 'C'])
    assert [row['status'] for row in result['intervals']] == [
        'consistent', 'inconsistent', 'partial_consistent']
    assert result['intervals_checked'] == 3
    assert result['transitions_checked'] == 2
    assert result['inconsistent_intervals'] == 1
    assert result['transitions'][0]['status'] == 'inconsistent_observed_flanks'


def test_long_unresolved_interval_is_not_collapsed_automatically():
    kits, decisions, tables, _, _ = marginal_case()
    bp = np.array([0, 1_100_000, 2_100_000, 3_800_000, 6_000_000])
    cm = np.array([0, 1, 2.05, 10, 12])
    review_joint_excursions(decisions, [], tables, kits, 750, 200, 1, bp, cm)
    assert all(item['status'] == 'retained' for item in decisions)


def test_valid_two_event_transition_is_not_reported_as_impossible_inheritance():
    from vp_rp_quality import audit_joint_intervals
    points = [100, 200, 300]
    plots = [(name, pd.DataFrame({'position': points, 'bar': ['orange', end, end]}))
             for name, end in [('A-B', 'black'), ('A-C', 'blue'), ('B-C', 'blue')]]
    result = audit_joint_intervals(plots, ['A', 'B', 'C'])
    assert result['inconsistent_intervals'] == 0
    assert result['transitions'][0]['status'] == 'requires_multiple_events_or_conflicting_calls'
