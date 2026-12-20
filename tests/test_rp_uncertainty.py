from copy import deepcopy
from itertools import combinations
from typing import Any

import pytest

from vp_joint_inference import infer_chromosome
from vp_rp_uncertainty import center_unsupported_nir_bridges


def example(names=('A', 'B', 'C')) -> list[dict[str, Any]]:
    # Before: B-C NIR; after: A-B NIR. B is the common switching child.
    before = {names[0]+'-'+names[1]: 'HIR', names[0]+'-'+names[2]: 'HIR', names[1]+'-'+names[2]: 'NIR'}
    after = {names[0]+'-'+names[1]: 'NIR', names[0]+'-'+names[2]: 'HIR', names[1]+'-'+names[2]: 'HIR'}
    gap = {pair: 'HIR' for pair in before}
    gap[names[0]+'-'+names[2]] = 'NIR'  # unsupported scanner black
    rows = [dict(start_bp=0, end_bp=1000, pair_states=before,
                 nir_supported={names[1]+'-'+names[2]: True}),
            dict(start_bp=1000, end_bp=2000, pair_states=gap,
                 nir_supported={names[0]+'-'+names[2]: False}),
            dict(start_bp=2000, end_bp=3000, pair_states=after,
                 nir_supported={names[0]+'-'+names[1]: True})]
    return rows


def test_unsupported_nir_gap_becomes_one_uncertain_child_crossover():
    rows = example()
    original = deepcopy(rows)
    prepared, grid, reviews = center_unsupported_nir_bridges(rows, ['A', 'B', 'C'], [1000, 2000], [])
    assert grid == [1500]
    assert rows == original
    assert set(prepared[1]['pair_states'].values()) == {'UNKNOWN'}
    review, = reviews
    assert review['possible_siblings'] == ['B']
    result = infer_chromosome(prepared, ['A', 'B', 'C'], grid)
    event, = result['events']
    assert event['position_bp'] == 1500
    assert [change['sibling'] for change in event['changes']] == ['B']


@pytest.mark.parametrize('reason', ['red', 'annotated_red', 'fir', 'unknown', 'extra_candidate',
                                   'missing_flank_support', 'returning_flanks'])
def test_positive_evidence_and_distinct_events_are_not_collapsed(reason):
    rows, grid, support = example(), [1000, 2000], []
    if reason == 'red':
        support = [dict(pair='A-C', start_bp=1200, end_bp=1600)]
    elif reason == 'annotated_red':
        rows[1]['nir_supported']['A-C'] = True
    elif reason == 'fir':
        rows[1]['pair_states']['A-B'] = 'FIR'
    elif reason == 'unknown':
        rows[1]['pair_states']['A-B'] = 'UNKNOWN'
    elif reason == 'extra_candidate':
        grid.append(1700)
    elif reason == 'missing_flank_support':
        rows[0]['nir_supported'] = {}
    elif reason == 'returning_flanks':
        rows[-1]['pair_states'] = deepcopy(rows[0]['pair_states'])
    prepared, actual, reviews = center_unsupported_nir_bridges(rows, ['A', 'B', 'C'], grid, support)
    assert prepared == rows
    assert actual == sorted(grid)
    assert reviews == []


def test_evidence_subdivision_does_not_change_association():
    rows = example()
    rows[1:2] = [dict(rows[1], end_bp=1300), dict(rows[1], start_bp=1300)]
    _, grid, reviews = center_unsupported_nir_bridges(rows, ['A', 'B', 'C'], [1000, 2000], [])
    assert grid == [1500]
    assert len(reviews) == 1


def test_decoded_flanks_are_checked_against_independent_raw_support():
    rows = example()
    decoded = deepcopy(rows)
    # Scanner falsely carries the middle pair's unsupported NIR into both
    # flanks. The decoded flank states identify a candidate, not its support.
    rows[0]['pair_states']['A-C'] = 'NIR'
    rows[0]['nir_supported']['A-C'] = False
    rows[2]['pair_states']['A-C'] = 'NIR'
    rows[2]['nir_supported']['A-C'] = False
    prepared, grid, reviews = center_unsupported_nir_bridges(
        rows, ['A','B','C'], [1000,2000], [], decoded=decoded)
    assert grid == [1500]
    assert reviews[0]['possible_siblings'] == ['B']
    assert prepared[0] == rows[0]  # only the uncertainty gap is changed
    rows[0]['nir_supported']['B-C'] = False
    _, grid, reviews = center_unsupported_nir_bridges(
        rows, ['A','B','C'], [1000,2000], [], decoded=decoded)
    assert grid == [1000,2000]
    assert not reviews


def test_observed_fir_cannot_be_hidden_by_a_different_decoded_gap():
    rows = example()
    decoded = deepcopy(rows)
    rows[1]['pair_states']['A-B'] = 'FIR'
    _, grid, reviews = center_unsupported_nir_bridges(
        rows, ['A','B','C'], [1000,2000], [], decoded=decoded)
    assert grid == [1000,2000]
    assert not reviews


@pytest.mark.parametrize('count', [4, 6, 8])
def test_general_family_pattern_uses_all_pairings(count):
    names = ['K'+str(i) for i in range(count)]
    # All extra siblings inherit like A; retain distinct A/B/C configurations.
    m, p = [0, 1, 0]+[0]*(count-3), [0, 0, 1]+[0]*(count-3)
    def pattern():
        return {names[a]+'-'+names[b]: ('NIR', 'HIR', 'FIR')[int(m[a] == m[b])+int(p[a] == p[b])]
                for a, b in combinations(range(count), 2)}
    before = pattern()
    p[1] ^= 1
    after = pattern()
    # Extra siblings duplicate A, introducing unchanged FIR relationships.
    # They must not prevent using all comparisons to identify B's switch.
    gap = {pair: 'HIR' if before[pair] != after[pair] else before[pair] for pair in before}
    gap['K0-K2'] = 'NIR'
    rows = [dict(start_bp=0,end_bp=1000,pair_states=before,
                 nir_supported={pair: True for pair,state in before.items() if state == 'NIR'}),
            dict(start_bp=1000,end_bp=2000,pair_states=gap,
                 nir_supported={'K0-K2':False}),
            dict(start_bp=2000,end_bp=3000,pair_states=after,
                 nir_supported={pair: True for pair,state in after.items() if state == 'NIR'})]
    _, grid, reviews = center_unsupported_nir_bridges(rows,names,[1000,2000],[])
    assert grid == [1500]
    assert reviews[0]['possible_siblings'] == ['K1']
