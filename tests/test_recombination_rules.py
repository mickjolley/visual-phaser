"""Synthetic directed-transition cases; no private DNA fixtures."""
import ast
from itertools import combinations, product
import json
import io
from pathlib import Path
from types import SimpleNamespace
from typing import Any
import re
import subprocess
import sys
import tarfile

import numpy as np
import pandas as pd
import pytest

import vp_recombination as rp


ROOT = Path(__file__).resolve().parents[1]
KITS = ['A', 'B', 'C']
PAIRS = [('A', 'B'), ('A', 'C'), ('B', 'C')]
COLORS = {0: 'black', 1: 'blue', 2: 'orange', None: 'grey'}
MAP_SEPARATION = rp.map_separation


def plots(initial, changes):
    points = sorted({100_000, *(point for _, point, _ in changes), 240_000_000})
    result = []
    for pair, state in zip(PAIRS, initial):
        bars = []
        for point in points:
            for changed_pair, bp, value in changes:
                if changed_pair == pair and point == bp:
                    state = value
            bars.append(COLORS[state])
        result.append(('-'.join(pair), pd.DataFrame({'position': points, 'bar': bars})))
    return result


def run(evidence, assign=True, **kwargs):
    return rp.select_improved_rp_boundaries(evidence, 249_250_621, 750, assign, KITS, 1, **kwargs)


@pytest.fixture(autouse=True)
def no_real_map(monkeypatch):
    monkeypatch.setattr(rp, 'map_separation', lambda *args: (None, 'map_unavailable_for_synthetic_test'))


def test_all_three_hir_is_not_a_true_inheritance_state():
    for values in product(range(3), repeat=3):
        observations = dict(zip(PAIRS, values))
        assert rp.inheritance_consistent(observations, KITS) == (
            sorted(values) in ([2, 2, 2], [1, 1, 2], [0, 0, 2], [0, 1, 1]))


def inheritance_oracle(kits):
    """Independent exhaustive inheritance model, practical only for small sets."""
    pairs = list(combinations(kits, 2))
    signatures = {}
    for bits in product((0, 1), repeat=2*len(kits)):
        signature = tuple(sum(bits[2*kits.index(a)+parent] == bits[2*kits.index(b)+parent]
                              for parent in (0, 1)) for a, b in pairs)
        signatures[bits] = signature
    edges = {}
    for bits, before in signatures.items():
        for i, kit in enumerate(kits):
            for parent in (0, 1):
                after = list(bits)
                after[2*i+parent] ^= 1
                edges.setdefault((before, signatures[tuple(after)]), set()).add(kit)
    return pairs, set(signatures.values()), edges


def test_four_sibling_constraints_match_exhaustive_inheritance_oracle():
    kits = ['A', 'B', 'C', 'D']
    pairs, valid, edges = inheritance_oracle(kits)
    for signature in product(range(3), repeat=len(pairs)):
        assert rp.inheritance_consistent(dict(zip(pairs, signature)), kits) == (signature in valid)
    for before, after in product(valid, repeat=2):
        assert set(rp.single_event_siblings(dict(zip(pairs, before)),
            dict(zip(pairs, after)), kits)) == edges.get((before, after), set())
    # Missing observations constrain only the comparisons that were observed.
    before, after = next(iter(edges))
    partial = tuple(None if i % 2 else value for i, value in enumerate(after))
    expected = set().union(*(children for (start, end), children in edges.items()
        if start == before and all(a is None or a == b for a, b in zip(partial, end))))
    assert set(rp.single_event_siblings(dict(zip(pairs, before)),
        dict(zip(pairs, partial)), kits)) == expected


def inherited_plots(kits, events):
    """Generate all pair bands from known parental inheritance and crossovers."""
    pairs = list(combinations(kits, 2))
    points = [100_000, *(point for point, _, _ in events), 240_000_000]
    haplotypes = {kit: [0, 0] for kit in kits}
    bars = {pair: [] for pair in pairs}
    for point in points:
        for bp, child, parent in events:
            if point == bp:
                haplotypes[child][parent] ^= 1
        for pair in pairs:
            bars[pair].append(COLORS[sum(a == b for a, b in zip(
                haplotypes[pair[0]], haplotypes[pair[1]]))])
    return [('-'.join(pair), pd.DataFrame({'position': points, 'bar': bars[pair]}))
            for pair in pairs]


@pytest.mark.parametrize('count', [4, 5, 8, 20])
def test_larger_sibling_sets_assign_one_event_using_every_pair(count):
    kits = [f'Kit{i}' for i in range(count)]
    evidence = inherited_plots(kits, [(1_000_000, kits[1], 0)])
    # Different observed edges of the same crossover may have different endpoints.
    delay = 0
    for pair, frame in evidence:
        if kits[1] in pair.split('-'):
            position = frame.loc[1, 'position']
            assert isinstance(position, (int, np.integer))
            frame.loc[1, 'position'] = position + delay
            delay += 10_000
    for ordering in (kits, list(reversed(kits))):
        selected, labels, decisions = rp.select_improved_rp_boundaries(
            list(reversed(evidence)), 249_250_621, 750, True, ordering, 1)
        assert selected == [1_000_000] and labels == {1_000_000: kits[1]}
        assert len(decisions[0]['evidence']) == count-1
        assert not decisions[0]['unresolved']


@pytest.mark.parametrize('count', [4, 6])
def test_larger_sets_keep_close_crossovers_in_different_siblings(count):
    kits = [f'Kit{i}' for i in range(count)]
    selected, labels, _ = rp.select_improved_rp_boundaries(inherited_plots(kits, [
        (1_000_000, kits[1], 0), (1_200_000, kits[2], 0)]),
        249_250_621, 750, True, kits, 1)
    assert selected == [1_000_000, 1_200_000]
    assert labels == {1_000_000: kits[1], 1_200_000: kits[2]}


@pytest.mark.parametrize('extra_support', [78, 84, None])
@pytest.mark.parametrize('count', [4, 6])
def test_cluster_guard_requires_marginal_support_from_every_affected_sibling(
        monkeypatch, count, extra_support):
    monkeypatch.setattr(rp, 'map_separation', cluster_map)
    kits = [f'Kit{i}' for i in range(count)]
    evidence = inherited_plots(kits, [
        (144_906_508, kits[1], 0), (145_565_335, kits[1], 0),
        (146_650_007, kits[1], 0), (156_671_013, kits[2], 0)])
    tables = []
    for pair, _ in evidence:
        if kits[1] not in pair.split('-'):
            continue
        support = extra_support if kits[-1] in pair.split('-') else 78
        if support is not None:
            tables.append((pair, pd.DataFrame(), pd.DataFrame([{
                'Start Mb': 145_550_795, 'Finish Mb': 146_643_555, 'No. SNPs': support}])))
    selected, labels, decisions = rp.select_improved_rp_boundaries(evidence,
        249_250_621, 750, True, kits, 1, segment_tables=tables, fir_snp_min=75)
    if extra_support == 78:
        assert selected == [144_906_508, 156_671_013]
        assert labels == {144_906_508: kits[1], 156_671_013: kits[2]}
        assert sum(d['status'] == 'dismissed_suspect_cluster' for d in decisions) == 2
    else:
        assert len(selected) == 4
        assert all(d['status'] == 'retained' for d in decisions)


def test_larger_sets_reject_missing_or_duplicate_pair_evidence():
    kits = ['A', 'B', 'C', 'D']
    evidence = inherited_plots(kits, [])
    for incomplete in (evidence[:-1], evidence[:-1]+evidence[:1]):
        with pytest.raises(ValueError, match='all sibling pair comparisons exactly once'):
            rp.select_improved_rp_boundaries(incomplete, 249_250_621, 750, True, kits, 1)


def test_four_sibling_cli_generates_all_six_comparisons(tmp_path):
    from test_graphics import make_inputs, run_engine
    from vp_workbook import read_layouts
    inputs, output, maps = make_inputs(tmp_path)
    workbook = run_engine(tmp_path, inputs, output, maps, 'four_siblings', False,
        chroms=(1,), rp_set_rules='improved', siblings=['A', 'B', 'C', 'X'], save_segments=True)
    assert read_layouts(workbook)[0]['Chr1']['siblings'] == ['A', 'B', 'C', 'X']
    diagnostics = json.loads((output/'four_siblings_rp_decisions.json').read_text())
    assert diagnostics
    segments = json.loads((output/'four_siblings_segments.json').read_text())
    assert {s['Pair'] for s in segments['segments']} == {'-'.join(pair)
        for pair in combinations(['A', 'B', 'C', 'X'], 2)}


def test_early_nir_hir_overlap_is_one_centered_event_even_at_high_map_distance(monkeypatch):
    monkeypatch.setattr(rp, 'map_separation', lambda *args: (2.046, 'available'))
    evidence = plots([0, 1, 1], [(PAIRS[0], 3_616_601, 1), (PAIRS[1], 4_351_888, 0)])
    selected, labels, decisions = run(evidence)
    assert selected == [3_984_245]
    assert labels == {3_984_245: 'A'}
    assert decisions[0]['separation_cm'] == 2.046
    assert decisions[0]['full_model_possible_siblings'] == ['A']
    assert not decisions[0]['unresolved']


def test_close_fir_edges_from_two_pairings_are_one_fixed_event():
    selected, labels, decisions = run(plots([1, 1, 2], [
        (PAIRS[1], 83_482_711, 2), (PAIRS[2], 83_790_596, 1)]))
    assert selected == [83_482_711]
    assert labels == {83_482_711: 'C'}
    assert decisions[0]['placement'] == 'fir_anchor'


def four_event_evidence(offset=0):
    return plots([1, 2, 1], [
        (PAIRS[1], 200_481_934, 1),
        (PAIRS[0], 200_916_660, 0),
        (PAIRS[2], 201_080_293, 2),
        (PAIRS[1], 201_938_995, 0),
        (PAIRS[1], 209_844_517+offset, 1),
        (PAIRS[2], 210_499_394+offset, 1)])


@pytest.mark.parametrize('offset', [0, -10_000, 10_000])
def test_intervening_third_pair_preserves_four_events_with_flexible_positions(offset):
    selected, _, decisions = run(four_event_evidence(offset))
    assert len(selected) == 4
    regions = [(200_400_000, 200_600_000), (201_000_000, 201_200_000),
               (201_800_000, 202_100_000), (210_300_000, 210_700_000)]
    assert all(lo <= bp <= hi for bp, (lo, hi) in zip(selected, regions))
    assert len(decisions[1]['evidence']) == 2  # Nearest FIR gets the HIR/NIR observation.
    assert decisions[0]['unresolved']  # Preserve conflicting observations as uncertainty.
    assert decisions[0]['blocked_fir_merges'][0]['intervening_positions'] == [200_916_660]
    assert decisions[2]['assignment'] == 'A'
    assert decisions[2]['assignment_basis'] == 'segment_absence_relaxed_model'


def test_fir_island_assigns_common_sibling_using_other_pairs_positive_hir_calls():
    evidence = plots([1, 0, 1], [
        (PAIRS[0], 25_398_545, 2), (PAIRS[0], 27_398_467, 1)])
    selected, labels, decisions = run(evidence)
    assert selected == [25_398_545, 27_398_467]
    assert labels == {point: 'A' for point in selected}
    assert all(d['provisional_assignment'] for d in decisions)
    assert all(d['assignment_basis'] == 'segment_absence_relaxed_model' for d in decisions)


def test_every_retained_boundary_has_one_label_with_explicit_legacy_fallback():
    # B and C are both NIR to A; their FIR/HIR change alone does not identify one.
    selected, labels, decisions = run(plots([0, 0, 2], [(PAIRS[2], 1_000_000, 1)]))
    assert set(labels) == set(selected)
    assert labels[1_000_000] == 'B'
    assert decisions[0]['assignment'] == 'B'
    assert decisions[0]['assignment_candidates'] == ['B', 'C']
    assert decisions[0]['assignment_basis'] == 'legacy_vote_fallback'
    assert decisions[0]['provisional_assignment']
    assert decisions[0]['legacy_vote']['tied_siblings'] == ['B', 'C']
    assert not run(plots([0, 0, 2], [(PAIRS[2], 1_000_000, 1)]), assign=False)[1]


@pytest.mark.parametrize('kits', [KITS, ['A', 'B', 'C', 'D']])
def test_fallback_matches_legacy_votes_without_changing_rp_positions(vp, kits):
    pairs = list(combinations(kits, 2))
    points = [100_000, 1_000_000, 1_100_000, 240_000_000]
    evidence = []
    for pair in pairs:
        values = [2, 1, 2, 2] if pair == ('B', 'C') else [0, 0, 0, 0]
        evidence.append(('-'.join(pair), pd.DataFrame({
            'position': points, 'bar': [COLORS[value] for value in values]})))
    positions, labels, decisions = rp.select_improved_rp_boundaries(evidence,
        249_250_621, 750, True, kits, 1)
    old_positions, old_labels = vp.select_rp_boundaries([1, 2], ['B-C', 'B-C'],
        points, 249_250_621, 750, True, kits, ['fir', 'fir'])
    assert positions == old_positions and labels == old_labels
    assert all(d['assignment_basis'] == 'legacy_vote_fallback' for d in decisions)


def test_provisional_and_ambiguous_workbook_labels_include_explanatory_comments():
    from openpyxl import Workbook
    from vp_graphics import make_layout, add_rp_labels
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    selected, labels, decisions = run(plots([1, 0, 1], [
        (PAIRS[0], 25_398_545, 2), (PAIRS[0], 27_398_467, 1)]))
    layout = make_layout(249_250_621, selected, 1000, False, [], [], KITS)
    add_rp_labels(sheet, layout, labels, KITS, decisions=decisions)
    for bp in selected:
        cell = sheet.cell(3, 7+layout['boundaries'].index(bp))
        assert cell.value == 'A'
        assert cell.comment and 'Provisional assignment' in cell.comment.text
    workbook.close()


@pytest.mark.parametrize('end', [25_500_000, 27_398_467])
def test_same_pair_fir_start_and_end_remain_distinct_even_within_tolerance(end):
    selected, _, decisions = run(plots([1, 1, 2], [
        (PAIRS[0], 25_398_545, 2), (PAIRS[0], end, 1)]))
    assert selected == [25_398_545, end]
    assert len(decisions) == 2


def test_assign_off_and_input_frames_are_unchanged():
    evidence = four_event_evidence()
    copies = [(pair, frame.copy(deep=True)) for pair, frame in evidence]
    selected, labels, _ = run(evidence, assign=False)
    assert len(selected) == 4 and not labels
    for (_, actual), (_, expected) in zip(evidence, copies):
        pd.testing.assert_frame_equal(actual, expected)


def test_zero_tolerance_groups_exactly_coincident_pair_observations_only():
    evidence = plots([0, 1, 1], [(PAIRS[0], 1_000_000, 1), (PAIRS[1], 1_000_000, 0)])
    selected, labels, _ = rp.select_improved_rp_boundaries(evidence, 249_250_621, 0, True, KITS, 1)
    assert selected == [1_000_000] and labels == {1_000_000: 'A'}


def test_missing_pair_and_invalid_sibling_set_are_explicit_errors():
    evidence = plots([0, 1, 1], [])
    with pytest.raises(ValueError, match='all sibling'):
        run(evidence[:2])
    with pytest.raises(ValueError, match='at least three'):
        rp.select_improved_rp_boundaries(evidence, 249_250_621, 750, True, ['A', 'B'], 1)


def test_map_interpolation_coverage_and_cache(tmp_path):
    archive_path = tmp_path/'maps.tar.gz'
    with tarfile.open(archive_path, 'w:gz') as archive:
        for chrom in range(1, 23):
            content = (f'chr\tpos\trate\tcM\nchr{chrom}\t1000000\t1\t0\n'
                       f'chr{chrom}\t2000000\t2\t1\nchr{chrom}\t3000000\t0\t3\n').encode()
            member = tarfile.TarInfo(f'Refined_genetic_map_b37/sexavg_chr{chrom}.txt')
            member.size = len(content)
            archive.addfile(member, io.BytesIO(content))
    cm, status = MAP_SEPARATION(1, 1_500_000, 2_500_000, archive_path)
    assert cm == pytest.approx(1.5) and status == 'available'
    assert MAP_SEPARATION(1, 999_999, 2_500_000, archive_path) == (None, 'outside_map_range')
    assert MAP_SEPARATION(23, 1_000_000, 2_000_000, archive_path) == (None, 'autosomal_map_not_applicable')
    assert rp._load_map_series(str(archive_path), 'sexavg') is rp._load_map_series(str(archive_path), 'sexavg')
    assert not rp._load_map_series(str(archive_path), 'sexavg')[1][0].flags.writeable
    assert MAP_SEPARATION(1, 1_000_000, 2_000_000, tmp_path/'missing.gz')[1].startswith('map_unavailable')


@pytest.mark.parametrize('mode', ['improvd', True])
def test_invalid_mode_fails_before_input_processing(tmp_path, mode):
    config = tmp_path/'invalid.py'
    config.write_text('RP_SET_RULES = '+repr(mode), encoding='utf-8')
    result = subprocess.run([sys.executable, str(ROOT/'Visual_Phaser.V1.3.2.py'), str(config)],
                            cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert result.returncode != 0
    assert "RP_SET_RULES must be 'legacy' or 'improved'" in result.stderr
    assert not list(tmp_path.glob('*.xlsx'))


def test_improved_with_two_siblings_shows_config_error_before_loading(tmp_path):
    config = tmp_path/'two.py'
    config.write_text("from VP_configV1 import *\nRP_SET_RULES = 'improved'\n"
                      "AUTO_REC_PNTS = True\nSIBLINGS = ['A', 'B']\nCOUSINS = []\n", encoding='utf-8')
    result = subprocess.run([sys.executable, str(ROOT/'Visual_Phaser.V1.3.2.py'), str(config)],
                            cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert result.returncode == 2
    assert '[VP_CONFIG_ERROR]' in result.stdout and 'three distinct full siblings' in result.stdout
    assert 'Traceback' not in result.stderr


def test_gui_save_appends_optional_mode_once_and_validates():
    source = ast.parse((ROOT/'VP_Config_GUI.py').read_text(encoding='utf-8-sig'))
    frame = next(n for n in source.body if isinstance(n, ast.ClassDef) and n.name == 'VPConfigBoaFrame')
    names = ['_update_config_lines', '_collect_control_value', '_format_value']
    methods: list[ast.stmt] = [n for n in frame.body if isinstance(n, ast.FunctionDef) and n.name in names]
    namespace: dict[str, Any] = {'re': re, 'RAW_STRING_FIELDS': (), 'LIST_FIELDS': (),
        'LINE_LIST_FIELDS': (), 'BOOLEAN_FIELDS': (), 'INTEGER_FIELDS': (), 'FLOAT_FIELDS': ()}
    exec(compile(ast.Module(body=methods, type_ignores=[]), 'GUI config save', 'exec'), namespace)
    editor = SimpleNamespace(controls={'RP_SET_RULES': SimpleNamespace(GetValue=lambda: 'improved')})
    editor._collect_control_value = lambda *args: namespace['_collect_control_value'](editor, *args)
    editor._format_value = lambda *args: namespace['_format_value'](editor, *args)
    update = lambda lines: namespace['_update_config_lines'](editor, lines)
    saved = update(['# Existing config\n', 'ARP_TOLERANCE = 750'])
    assert saved[-1] == "RP_SET_RULES = 'improved'\n"
    assert update(saved) == saved
    editor.controls['RP_SET_RULES'].GetValue = lambda: 'invalid'
    with pytest.raises(ValueError, match='RP_SET_RULES'):
        update(saved)


def test_diagnostics_write_preserves_existing_file_on_serialization_failure(tmp_path):
    path = tmp_path/'decisions.json'
    path.write_text('keep', encoding='utf-8')
    with pytest.raises(TypeError):
        rp.write_decisions(path, {1: {'rp_decisions': [object()]}})
    assert path.read_text() == 'keep'
    assert not list(tmp_path.glob('.vp-rp-*'))
    rp.write_decisions(path, {1: {'rp_decisions': [{'position_bp': 1_000_000}]}})
    assert json.loads(path.read_text())['chromosomes']['1'][0]['position_bp'] == 1_000_000


def test_cli_modes_preserve_segments_and_missing_setting_is_legacy(tmp_path):
    from test_graphics import make_inputs, run_engine
    from vp_workbook import read_layouts
    inputs, output, maps = make_inputs(tmp_path)
    generated = {}
    for name, mode in [('missing', None), ('legacy', 'legacy'), ('improved', 'improved')]:
        path = run_engine(tmp_path, inputs, output, maps, name, False, chroms=(1,),
                          save_segments=True, rp_set_rules=mode)
        generated[name] = (read_layouts(path)[0],
            json.loads((output/(name+'_segments.json')).read_text()))
    assert generated['missing'][0] == generated['legacy'][0]
    assert generated['missing'][1]['parameters']['rp_set_rules'] == 'legacy'
    assert generated['improved'][1]['parameters']['rp_set_rules'] == 'improved'
    assert generated['missing'][1]['segments'] == generated['legacy'][1]['segments'] == generated['improved'][1]['segments']
    assert not (output/'legacy_rp_decisions.json').exists()
    decisions = json.loads((output/'improved_rp_decisions.json').read_text())
    layout = generated['improved'][0]['Chr1']
    assert decisions['algorithm'] == 'chromosome_wide_inference'
    assert layout['rps'] == sorted({e['position_bp']
                                   for e in decisions['chromosome_inferences']['1']['events']})
    diagnostics_before = (output/'improved_rp_decisions.json').read_bytes()
    run_engine(tmp_path, inputs, output, maps, 'improved', False, chroms=(1,),
               cousins=True, rp_set_rules='improved')
    assert read_layouts(output/'improved.xlsx')[0] == generated['improved'][0]
    assert (output/'improved_rp_decisions.json').read_bytes() == diagnostics_before


def test_worker_x_uses_legacy_selector_in_improved_mode(tmp_path, vp, monkeypatch):
    from test_graphics import make_inputs
    import numpy as np
    inputs, output, _ = make_inputs(tmp_path)
    cache = {}
    for kit in KITS:
        _, frame = vp.agnostic_load_individual_dna(kit, str(inputs), 'X')
        frame = frame.loc[frame['chromosome'] == 1].copy()
        frame['chromosome'] = 23
        cache[kit] = frame
    monkeypatch.setattr(vp, 'worker_dna_cache', cache)
    original = vp.select_rp_boundaries
    called = []
    def legacy(*args):
        called.append(True)
        return original(*args)
    monkeypatch.setattr(vp, 'select_rp_boundaries', legacy)
    def forbidden(*args):
        raise AssertionError('Autosomal improved rules must not handle X')
    monkeypatch.setattr(rp, 'select_improved_rp_boundaries', forbidden)
    config = dict(vars(vp._cfg))
    config.update(WORKING_DIRECTORY=str(output), REFERENCE_CM=100, LINEAR_CHROMOSOME=False,
                  CHROM_TRUE_SIZE=False, RESOLUTION=5, COUSINS=[], REPAIR_FILES=False,
                  X_HIR_CUTOFF=1, X_FIR_CUTOFF=1, HIR_SNP_MIN=10, FIR_SNP_MIN=10,
                  RP_SET_RULES='improved')
    result = vp.thread_chromosome(23, [('A', 'B'), ('A', 'C'), ('B', 'C')],
        KITS, str(inputs), np.array([1, 2_000_000, 4_000_000, 6_000_000]),
        np.array([0, 10, 70, 100]), 6_000_000, KITS, config)
    assert result is not None and called
    assert result['rp_decisions'][0]['rule'] == 'legacy_X_fallback'


def reversal_cluster(offset=0):
    changes = []
    for point, state in [(144_906_508, 1), (145_565_335, 2), (146_650_007, 1)]:
        changes.extend((pair, point+offset, state) for pair in (PAIRS[0], PAIRS[2]))
    changes.extend([(PAIRS[2], 156_671_013+offset, 2), (PAIRS[1], 156_740_026+offset, 1)])
    return plots([2, 2, 2], changes)


def marginal_island_tables(support=78, offset=0):
    return [('-'.join(pair), pd.DataFrame(), pd.DataFrame([{
        'Start Mb': 145_550_795+offset, 'Finish Mb': 146_643_555+offset,
        'No. SNPs': support}])) for pair in (PAIRS[0], PAIRS[2])]


def cluster_map(chrom, start, end, *args):
    # Synthetic map with the same scale across the tested region; no real DNA.
    return abs(end-start)*0.294642/(146_650_007-144_906_508), 'available'


@pytest.mark.parametrize('offset', [0, 10_000_000])
@pytest.mark.parametrize('assign', [True, False])
def test_marginal_reversals_keep_net_crossover_and_following_other_sibling_rp(monkeypatch, offset, assign):
    monkeypatch.setattr(rp, 'map_separation', cluster_map)
    evidence = reversal_cluster(offset)
    tables = marginal_island_tables(offset=offset)
    original_plots = [frame.copy(deep=True) for _, frame in evidence]
    original_tables = [fir.copy(deep=True) for _, _, fir in tables]
    selected, labels, decisions = run(evidence, assign=assign,
        segment_tables=tables, fir_snp_min=75)
    assert selected == [144_906_508+offset, 156_671_013+offset]
    assert labels == ({144_906_508+offset: 'B', 156_671_013+offset: 'C'} if assign else {})
    dismissed = [d for d in decisions if d['status'] == 'dismissed_suspect_cluster']
    assert len(dismissed) == 2
    assert decisions[0]['status'] == 'retained'
    assert decisions[0]['cluster_quality_review']['retained_position_bp'] == 144_906_508+offset
    assert decisions[0]['cluster_quality_review']['net_crossover_sibling'] == 'B'
    assert decisions[0]['unresolved']  # A supported net switch does not resolve the endpoint.
    for d in dismissed:
        review = d['cluster_quality_review']
        assert review['fir_snp_min'] == 75 and review['marginal_support_limit'] == 83
        assert review['detected_flanks_differ'] and not review['replacement_rp_inferred']
        assert not review['prior_cousin_phasing_automatically_checked']
    assert decisions[-1]['status'] == 'retained'
    for (_, frame), original in zip(evidence, original_plots):
        pd.testing.assert_frame_equal(frame, original)
    for (_, _, fir), original in zip(tables, original_tables):
        pd.testing.assert_frame_equal(fir, original)


def test_cluster_dismissal_is_not_specific_to_kit_names(monkeypatch):
    monkeypatch.setattr(rp, 'map_separation', cluster_map)
    evidence = [(pair.replace('A', 'First').replace('B', 'Second').replace('C', 'Third'), frame)
                for pair, frame in reversal_cluster()]
    tables = [(pair.replace('A', 'First').replace('B', 'Second').replace('C', 'Third'), hir, fir)
              for pair, hir, fir in marginal_island_tables()]
    selected, labels, _ = rp.select_improved_rp_boundaries(evidence, 249_250_621, 750,
        True, ['First', 'Second', 'Third'], 1, segment_tables=tables, fir_snp_min=75)
    assert selected == [144_906_508, 156_671_013]
    assert labels == {144_906_508: 'Second', 156_671_013: 'Third'}


@pytest.mark.parametrize('offset', [0, 10_000_000])
@pytest.mark.parametrize('assign', [True, False])
def test_net_crossover_uses_reported_fir_endpoint_and_updates_assignment(monkeypatch, offset, assign):
    monkeypatch.setattr(rp, 'map_separation', cluster_map)
    tables = marginal_island_tables(offset=offset)
    for index, endpoint in enumerate((144_896_319, 144_900_000)):
        tables[index] = (tables[index][0], tables[index][1], pd.concat([
            tables[index][2], pd.DataFrame([{'Start Mb': 100_000,
                'Finish Mb': endpoint+offset, 'No. SNPs': 2000}])], ignore_index=True))
    selected, labels, decisions = run(reversal_cluster(offset), assign=assign,
        segment_tables=tables, fir_snp_min=75)
    anchor = 144_896_319+offset
    assert selected == [anchor, 156_671_013+offset]
    assert labels == ({anchor: 'B', 156_671_013+offset: 'C'} if assign else {})
    retained = decisions[0]
    assert retained['plot_position_bp'] == 144_906_508+offset
    assert retained['placement'] == 'fir_segment_endpoint'
    assert retained['endpoint_anchor']['pair'] == 'A-B'
    assert retained['cluster_quality_review']['retained_position_bp'] == anchor
    assert all(d['cluster_quality_review']['retained_position_bp'] == anchor
               for d in decisions[:3])


def test_fir_endpoint_anchor_rejects_ambiguous_or_out_of_bin_segments():
    decision = {'position_bp': 1000, 'evidence': [{'pair': 'A-B', 'before': 'FIR',
        'after': 'HIR', 'position_bp': 1000, 'previous_display_marker_bp': 900}]}
    for endpoints in ([899], [1001], [950, 975]):
        table = pd.DataFrame([{'Start Mb': 100, 'Finish Mb': end} for end in endpoints])
        rp.anchor_to_fir_endpoint(decision, [('A-B', pd.DataFrame(), table)])
        assert decision['position_bp'] == 1000 and 'endpoint_anchor' not in decision
    rp.anchor_to_fir_endpoint(decision, [('A-B', pd.DataFrame(), pd.DataFrame([
        {'Start Mb': 100, 'Finish Mb': 950}]))], preceding_rp=960)
    assert decision['position_bp'] == 1000


@pytest.mark.parametrize('support', [84, 750])
def test_strong_fir_support_prevents_automatic_cluster_dismissal(monkeypatch, support):
    monkeypatch.setattr(rp, 'map_separation', cluster_map)
    selected, _, decisions = run(reversal_cluster(),
        segment_tables=marginal_island_tables(support), fir_snp_min=75)
    assert len(selected) == 4
    assert all(d['status'] == 'retained' for d in decisions)


def test_one_strong_pair_prevents_cluster_dismissal(monkeypatch):
    monkeypatch.setattr(rp, 'map_separation', cluster_map)
    tables = marginal_island_tables()
    tables[1][2].loc[:, 'No. SNPs'] = 500
    selected, _, _ = run(reversal_cluster(), segment_tables=tables, fir_snp_min=75)
    assert len(selected) == 4


@pytest.mark.parametrize('missing', ['map', 'support'])
def test_missing_quality_evidence_retains_cluster_and_flags_review(monkeypatch, missing):
    if missing != 'map':
        monkeypatch.setattr(rp, 'map_separation', cluster_map)
    selected, _, decisions = run(reversal_cluster(),
        segment_tables=None if missing == 'support' else marginal_island_tables(), fir_snp_min=75)
    assert len(selected) == 4
    assert all(d['status'] == 'retained' for d in decisions)
    assert decisions[0]['cluster_quality_review']['decision'] == 'review_required'
    assert decisions[0]['unresolved']


def test_genetically_separated_reversals_are_not_dismissed(monkeypatch):
    monkeypatch.setattr(rp, 'map_separation', lambda chrom, a, b, *args: (abs(b-a)/1_000_000, 'available'))
    selected, _, decisions = run(reversal_cluster(), segment_tables=marginal_island_tables(), fir_snp_min=75)
    assert len(selected) == 4 and all(d['status'] == 'retained' for d in decisions)


def test_worker_supplies_segment_support_to_improved_quality_rules(tmp_path, vp, monkeypatch):
    from test_graphics import make_inputs
    import numpy as np
    inputs, output, _ = make_inputs(tmp_path)
    cache = {}
    for kit in KITS:
        _, frame = vp.agnostic_load_individual_dna(kit, str(inputs), 'X')
        cache[kit] = frame
    monkeypatch.setattr(vp, 'worker_dna_cache', cache)
    captured = {}
    original = rp.select_improved_rp_boundaries
    def record(*args, **kwargs):
        captured.update(kwargs)
        return original(*args, **kwargs)
    monkeypatch.setattr(rp, 'select_improved_rp_boundaries', record)
    config = dict(vars(vp._cfg))
    config.update(WORKING_DIRECTORY=str(output), REFERENCE_CM=100, LINEAR_CHROMOSOME=False,
                  CHROM_TRUE_SIZE=False, RESOLUTION=5, COUSINS=[], REPAIR_FILES=False,
                  HIR_CUTOFF=1, FIR_CUTOFF=1, HIR_SNP_MIN=10, FIR_SNP_MIN=10,
                  RP_SET_RULES='improved')
    result = vp.thread_chromosome(1, [('A', 'B'), ('A', 'C'), ('B', 'C')],
        KITS, str(inputs), np.array([1, 2_000_000, 4_000_000, 6_000_000]),
        np.array([0, 10, 70, 100]), 6_000_000, KITS, config)
    assert result is not None
    assert captured['fir_snp_min'] == 10
    assert {pair for pair, _, _ in captured['segment_tables']} == {'A-B', 'A-C', 'B-C'}
    assert any(not fir.empty for _, _, fir in captured['segment_tables'])
