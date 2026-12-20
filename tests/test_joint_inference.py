"""Global inference is checked against independently constructed family states."""
from itertools import combinations, product

import numpy as np
import pytest

from vp_joint_inference import (InferenceCosts, crossover_distances, infer_chromosome,
                               inheritance_bits, sharing, annotate_nir_support)


def interval(start, end, m, p, names):
    return dict(start_bp=start, end_bp=end, pair_states={
        a+'-'+b: ('NIR', 'HIR', 'FIR')[int(m[i] == m[j])+int(p[i] == p[j])]
        for (i, a), (j, b) in combinations(enumerate(names), 2)})


def check_model(result, names):
    # Independent exhaustive oracle for the small-family tests. Every decoded
    # row must equal an explicitly generated two-parent inheritance state.
    possible = {tuple(int(m[a] == m[b])+int(p[a] == p[b])
                      for a, b in combinations(range(len(names)), 2))
                for m in product((0, 1), repeat=len(names))
                for p in product((0, 1), repeat=len(names))}
    for row in result['intervals']:
        actual = tuple(('NIR', 'HIR', 'FIR').index(row['pair_states'][a+'-'+b])
                       for a, b in combinations(names, 2))
        assert actual in possible


def test_global_flanks_resolve_three_hir_without_inventing_an_excursion():
    names = ['A', 'B', 'C']
    left = interval(0, 1_000_000, [0, 0, 1], [0, 1, 0], names)
    all_hir = {a+'-'+b: 'HIR' for a, b in combinations(names, 2)}
    conflict = dict(start_bp=1_000_000, end_bp=1_050_000, pair_states=all_hir)
    right = dict(left, start_bp=1_050_000, end_bp=3_000_000)
    result = infer_chromosome([left, conflict, right], names)
    check_model(result, names)
    assert result['events'] == []
    assert result['corrections']
    assert len(result['candidate_reviews']) == 2
    assert all_hir['B-C'] == 'HIR'  # observations were not edited


@pytest.mark.parametrize('count', [3, 4, 5, 6])
def test_unique_child_switch_is_supported_for_three_and_more_siblings(count):
    names = ['Kit'+str(i) for i in range(count)]
    m, p = [0]*count, [0]*count
    before = interval(0, 1_000_000, m, p, names)
    m[-1] = 1
    after = interval(1_000_000, 3_000_000, m, p, names)
    result = infer_chromosome([before, after], names)
    assert result['search_exact']
    event, = result['events']
    assert event['changes'][0]['sibling'] == names[-1]
    assert event['possible_siblings'] == [names[-1]]
    assert not event['assignment_ambiguous']
    if count < 6:
        check_model(result, names)


@pytest.mark.parametrize('count', [8, 20])
def test_large_family_search_is_bounded_and_explicitly_approximate(count):
    names = ['K'+str(i) for i in range(count)]
    m, p = [0]*count, [0]*count
    rows = [interval(0, 1_000_000, m, p, names)]
    m[-1] = 1
    rows.append(interval(1_000_000, 2_000_000, m, p, names))
    result = infer_chromosome(rows, names, beam_width=8)
    assert not result['search_exact']
    assert result['search'] == 'bounded_beam'
    assert result['events'][0]['possible_siblings'] == [names[-1]]


def test_all_unknown_observations_do_not_invent_a_recombination():
    names = ['A', 'B', 'C']
    values = {a+'-'+b: 'UNKNOWN' for a, b in combinations(names, 2)}
    result = infer_chromosome([dict(start_bp=0, end_bp=100, pair_states=values),
                               dict(start_bp=100, end_bp=200, pair_states=values)], names)
    assert result['events'] == []
    assert all(row['state_ambiguous'] for row in result['intervals'])
    assert all(row['observed_pairs'] == 0 for row in result['intervals'])
    assert result['corrections'] == []


def test_two_sibling_assignment_is_reported_ambiguous():
    names = ['A', 'B']
    rows = [interval(0, 1000, [0, 0], [0, 0], names),
            interval(1000, 2000, [0, 1], [0, 0], names)]
    result = infer_chromosome(rows, names)
    assert result['events'][0]['assignment_ambiguous']
    assert result['events'][0]['possible_siblings'] == names


def test_short_definite_fir_boundary_is_not_erased_by_distance_penalty():
    names = ['A', 'B', 'C']
    rows = [interval(0, 1_000_000, [0, 0, 0], [0, 1, 0], names),
            interval(1_000_000, 1_000_050, [0, 0, 0], [0, 0, 0], names),
            interval(1_000_050, 2_000_000, [0, 0, 0], [0, 1, 0], names)]
    result = infer_chromosome(rows, names)
    assert [event['position_bp'] for event in result['events']] == [1_000_000, 1_000_050]
    assert all(event['possible_siblings'] == ['B'] for event in result['events'])


def test_four_separate_supported_crossovers_remain_four():
    names = ['A', 'B', 'C', 'D']
    m, p = [0]*4, [0]*4
    rows = [interval(0, 1_000_000, m, p, names)]
    for i, child in enumerate([1, 2, 0, 3], start=1):
        m[child] ^= 1
        rows.append(interval(i*1_000_000, (i+1)*1_000_000, m, p, names))
    result = infer_chromosome(rows, names)
    assert len(result['events']) == 4
    assert [e['possible_siblings'] for e in result['events']] == [['B'], ['C'], ['A'], ['D']]


def test_accepted_short_nir_interval_is_preserved_after_sparse_noise_review():
    names = ['A', 'B', 'C']
    # A short but jointly valid NIR call is not automatically an error merely
    # because returning crossover explanations cost more than a few SNP errors.
    rows = [interval(0, 1_000_000, [0, 0, 1], [0, 0, 0], names),
            interval(1_000_000, 1_050_000, [0, 0, 1], [0, 0, 1], names),
            interval(1_050_000, 2_000_000, [0, 0, 1], [0, 0, 0], names)]
    result = infer_chromosome(rows, names)
    assert [e['position_bp'] for e in result['events']] == [1_000_000, 1_050_000]
    assert all(e['possible_siblings'] == ['C'] for e in result['events'])


def test_future_information_changes_earlier_conflicting_interval():
    names = ['A', 'B', 'C']
    ambiguous = dict(start_bp=0, end_bp=100,
                     pair_states={a+'-'+b: 'HIR' for a, b in combinations(names, 2)})
    right_a = interval(100, 10_000, [0, 0, 1], [0, 1, 0], names)
    right_b = interval(100, 10_000, [0, 0, 0], [0, 1, 1], names)
    a = infer_chromosome([ambiguous, right_a], names)
    b = infer_chromosome([ambiguous, right_b], names)
    assert a['intervals'][0]['pair_states'] != b['intervals'][0]['pair_states']
    assert a['events'] == b['events'] == []


def test_whole_chromosome_ties_are_exposed_instead_of_arbitrary_confidence():
    names = ['A', 'B', 'C']
    row = dict(start_bp=0, end_bp=1000,
               pair_states={a+'-'+b: 'HIR' for a, b in combinations(names, 2)})
    result = infer_chromosome([row], names)
    assert result['intervals'][0]['state_ambiguous']
    check_model(result, names)


def test_multiple_switches_at_one_boundary_are_preserved():
    names = ['A', 'B', 'C', 'D', 'E']
    rows = [interval(0, 1000, [0]*5, [0]*5, names),
            interval(1000, 2000, [0, 1, 1, 0, 0], [0]*5, names)]
    result = infer_chromosome(rows, names)
    event, = result['events']
    assert {c['sibling'] for c in event['changes']} == {'B', 'C'}
    assert event['possible_event_counts'] == [2]


def test_per_kit_genotype_cost_and_missing_call_handling():
    from vp_joint_inference import _genotype_cost
    # all-FIR is incompatible with opposite homozygotes; an unknown child
    # imposes no discordance. Duplicate pair comparisons cannot amplify this.
    assert _genotype_cost(np.array([0]), 3, np.array([[0, 2, 3]]))[0] == 1
    assert _genotype_cost(np.array([0]), 3, np.array([[0, 3, 3]]))[0] == 0


@pytest.mark.parametrize('changing,constant', [('A-C', 'B-C'), ('B-C', 'A-C')])
def test_absent_short_hir_call_does_not_override_supported_other_pair_nir(changing, constant):
    names = ['A', 'B', 'C']
    left = interval(0, 1_000_000, [0, 0, 1], [0, 0, 1], names)
    states = {'A-B': 'HIR', 'A-C': 'NIR', 'B-C': 'NIR'}
    middle = dict(start_bp=1_000_000, end_bp=2_000_000,
                  pair_states=states,
                  nir_supported={changing: False, constant: True})
    right = dict(left, start_bp=2_000_000, end_bp=3_000_000)
    result = infer_chromosome([left, middle, right], names)
    expected = changing[0]
    assert [e['possible_siblings'] for e in result['events']] == [[expected], [expected]]
    assert result['intervals'][1]['pair_states'][changing] == 'HIR'
    assert result['intervals'][1]['pair_states'][constant] == 'NIR'
    assert states[changing] == 'NIR'


def test_nir_support_annotation_uses_observed_clusters_and_splits_support_limits():
    names = ['A', 'B', 'C']
    rows = [dict(start_bp=0, end_bp=1000, pair_states={'A-B': 'HIR', 'A-C': 'NIR', 'B-C': 'NIR'})]
    positions = np.array([100, 200, 600, 900])
    calls = np.array([[0, 2, 0], [0, 2, 0], [0, 1, 1], [0, 1, 2]])
    annotated, evidence = annotate_nir_support(rows, names, (positions, calls), 1)
    # B-C has a two-marker IBS0 cluster. A-C has only one isolated IBS0 SNP.
    supported = [r for r in annotated if r['nir_supported']['B-C']]
    assert [(r['start_bp'], r['end_bp']) for r in supported] == [(100, 200)]
    assert all(not r['nir_supported']['A-C'] for r in annotated)
    assert any(r['pair'] == 'B-C' and r['opposite_homozygous_snps'] == 2 for r in evidence)
    assert 'nir_supported' not in rows[0]


def test_nir_support_does_not_bridge_large_unobserved_gaps():
    names = ['A', 'B', 'C']
    rows = [dict(start_bp=0, end_bp=5_000_000, pair_states={'A-B': 'NIR'})]
    positions = np.array([100, 200, 4_000_000, 4_000_100])
    calls = np.array([[0, 2, 3]]*4)
    annotated, _ = annotate_nir_support(rows, names, (positions, calls), 1000)
    central = next(r for r in annotated if r['start_bp'] == 200)
    assert central['end_bp'] == 4_000_000
    assert not central['nir_supported']['A-B']


def test_anchor_is_invariant_to_subdivision_of_identical_observations():
    names = ['A', 'B', 'C']
    a = interval(0, 800, [0]*3, [0]*3, names)
    b = interval(800, 1000, [0, 1, 0], [0]*3, names)
    original = infer_chromosome([a, b], names, candidate_positions=[])
    split = [dict(a, start_bp=start, end_bp=end) for start, end in [(0, 300), (300, 600), (600, 800)]]+[b]
    subdivided = infer_chromosome(split, names, candidate_positions=[])
    assert original['intervals'] == subdivided['intervals']


def test_genotype_encoder_masks_partial_no_calls_and_multiallelic_loci():
    import pandas as pd
    from tools.infer_rp_chromosomes import encode_genotypes
    frame = pd.DataFrame({'A_a': ['A', 'A', 'A'], 'A_b': ['G', '?', 'C'],
                          'B_a': ['G', 'G', 'G'], 'B_b': ['G', 'G', 'G']})
    assert encode_genotypes(frame, ['A', 'B']).tolist() == [[1, 2], [3, 2], [3, 3]]


def test_missing_region_does_not_imply_a_precisely_located_crossover():
    names = ['A', 'B', 'C']
    missing = {a+'-'+b: 'UNKNOWN' for a, b in combinations(names, 2)}
    rows = [interval(0, 100, [0]*3, [0]*3, names),
            dict(start_bp=100, end_bp=200, pair_states=missing),
            interval(200, 300, [0, 0, 1], [0]*3, names)]
    result = infer_chromosome(rows, names)
    assert len(result['events']) == 1
    assert result['events'][0]['assignment_ambiguous']
    assert all(review['possible_event_counts'] == [0, 1] for review in result['candidate_reviews'])


def test_unique_assignments_do_not_depend_on_input_sibling_order():
    names = ['A', 'B', 'C', 'D']
    rows = [interval(0, 1000, [0]*4, [0]*4, names),
            interval(1000, 2000, [0, 1, 0, 0], [0]*4, names)]
    expected = infer_chromosome(rows, names)['events']
    actual = infer_chromosome(rows, ['D', 'B', 'A', 'C'])['events']
    assert [(e['position_bp'], e['possible_siblings']) for e in expected] == [
        (e['position_bp'], e['possible_siblings']) for e in actual]


def test_reference_exceptions_are_localized_and_limited_to_two_events():
    from tools.infer_rp_chromosomes import compare_events
    expected = [dict(bp=34_000_000, sibling='A')]
    actual = [dict(bp=34_000_000, sibling='B')]
    assert compare_events(expected, actual, 4)['accepted']
    assert not compare_events(expected, actual, 3)['accepted']
    # A disagreement elsewhere on an exception chromosome is still a failure.
    elsewhere = [dict(bp=55_000_000, sibling='A')]
    wrong = [dict(bp=55_000_000, sibling='B')]
    assert not compare_events(elsewhere, wrong, 4)['accepted']
    three_extras = [dict(bp=142_000_000+i, sibling='A') for i in range(3)]
    assert not compare_events([], three_extras, 8)['accepted']


def test_reference_alignment_distinguishes_one_missing_event_from_shifted_labels():
    from tools.infer_rp_chromosomes import compare_events
    expected = [dict(bp=10_000_000, sibling='A'), dict(bp=11_000_000, sibling='B'),
                dict(bp=20_000_000, sibling='C')]
    actual = [dict(bp=10_001_000, sibling='A'), dict(bp=20_002_000, sibling='C')]
    result = compare_events(expected, actual, 1)
    assert result['difference_count'] == 1
    assert result['differences'][0]['kind'] == 'missing_event'
    assert len(result['matched']) == 2
    assert not result['accepted']


def test_transition_distance_agrees_with_independent_homolog_flips():
    codes = np.array([0, 2, 2 | (4 << 3), 6 | (6 << 3)], dtype=np.uint64)
    m, p = inheritance_bits(codes, 3)
    distances = crossover_distances(codes, codes, 3)
    for a, b in product(range(len(codes)), repeat=2):
        expected = sum(min(np.count_nonzero(bits[a] != bits[b]),
                           np.count_nonzero(bits[a] == bits[b])) for bits in (m, p))
        assert distances[a, b] == expected
    assert sharing([0], 3, [(0, 1), (0, 2), (1, 2)]).tolist() == [[2, 2, 2]]


@pytest.mark.parametrize('rows', [
    [dict(start_bp=2, end_bp=1, pair_states={})],
    [dict(start_bp=0, end_bp=10, pair_states={}), dict(start_bp=20, end_bp=30, pair_states={})],
    [dict(start_bp=0, end_bp=10, pair_states={'A-Z': 'HIR'})],
    [dict(start_bp=0, end_bp=10, pair_states={'A-B': 'bad'})]])
def test_invalid_evidence_is_rejected(rows):
    with pytest.raises(ValueError):
        infer_chromosome(rows, ['A', 'B', 'C'])


def test_invalid_cost_and_genotype_axes_are_rejected():
    names = ['A', 'B', 'C']
    rows = [interval(0, 100, [0]*3, [0]*3, names)]
    with pytest.raises(ValueError):
        infer_chromosome(rows, names, costs=InferenceCosts(crossover=float('nan')))
    with pytest.raises(ValueError):
        infer_chromosome(rows, names, genotypes=(np.array([10, 10]), np.zeros((2, 3))))
    with pytest.raises(ValueError):
        infer_chromosome(rows, names, candidate_positions=[100])
