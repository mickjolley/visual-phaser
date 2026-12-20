"""Short jointly inferred HIRs may be displayed below scanner reporting limits."""
import numpy as np
import pandas as pd
import pytest
from PIL import Image

from vp_graphics import (chromosome_image, make_layout, paint_inferred_hir,
                         render_inferred_band, audit_rendered_inheritance)


@pytest.mark.parametrize('cm', [False, True])
def test_short_hir_blue_overlay_preserves_raw_band_fir_and_missing_coverage(cm):
    layout = make_layout(1000, [], 100, cm, [0, 1000], [0, 10], ['A', 'B'])
    source = np.zeros((35, 100, 3), dtype=np.uint8)
    source[:20] = (220, 20, 60)
    source[20:, 35:40] = (255, 165, 0)
    source[20:, 50:55] = (128, 128, 128)
    source[20:, 55:60] = (0, 0, 255)
    result = paint_inferred_hir(source, layout, [(300, 600)])
    np.testing.assert_array_equal(result[:20], source[:20])
    assert tuple(result[25, 32]) == (0, 0, 255)
    assert tuple(result[25, 37]) == (255, 165, 0)
    assert tuple(result[25, 52]) == (128, 128, 128)
    assert tuple(result[25, 57]) == (0, 0, 255)
    assert tuple(result[25, 70]) == (0, 0, 0)
    assert tuple(source[25, 32]) == (0, 0, 0)


def test_renderer_accepts_short_inferred_hir_without_changing_scanner_tables(tmp_path):
    layout = make_layout(1000, [], 100, False, [], [], ['A', 'B'])
    positions = np.arange(0, 1001, 10)
    states = np.full(len(positions), 'yellow')
    hir, fir = pd.DataFrame(), pd.DataFrame()
    plain, inferred = tmp_path/'plain.png', tmp_path/'inferred.png'
    chromosome_image(positions, states, hir, fir, layout, plain)
    chromosome_image(positions, states, hir, fir, layout, inferred, inferred_hir=[(330, 440)])
    with Image.open(plain) as image:
        before = np.array(image)
    with Image.open(inferred) as image:
        after = np.array(image)
    np.testing.assert_array_equal(before[:20], after[:20])
    assert tuple(before[25, 38]) == (0, 0, 0)
    assert tuple(after[25, 38]) == (0, 0, 255)
    assert hir.empty and fir.empty


def test_overlay_clips_to_nonzero_graphic_origin_and_does_not_wrap():
    layout = make_layout(1000, [], 100, False, [], [], ['A', 'B'], start=500)
    source = np.zeros((35, 100, 3), dtype=np.uint8)
    result = paint_inferred_hir(source, layout, [(0, 600), (1100, 1200)])
    assert tuple(result[25, 0]) == (0, 0, 255)
    assert tuple(result[25, 50]) == (0, 0, 0)
    assert tuple(result[25, 99]) == (0, 0, 0)


def test_all_selected_hir_intervals_are_included_even_if_path_is_ambiguous():
    from tools.render_inferred_hir import hir_intervals
    inference = dict(intervals=[
        dict(start_bp=0, end_bp=100, pair_states={'A-B': 'HIR'}, state_ambiguous=False),
        dict(start_bp=100, end_bp=200, pair_states={'A-B': 'HIR'}, state_ambiguous=True),
        dict(start_bp=200, end_bp=300, pair_states={'A-B': 'NIR'}, state_ambiguous=False)])
    assert hir_intervals(inference, 'A-B') == [(0, 100), (100, 200)]


@pytest.mark.parametrize('interval', [(500, 400), (0, float('nan'))])
def test_invalid_overlay_intervals_are_rejected(interval):
    layout = make_layout(1000, [], 100, False, [], [], ['A', 'B'])
    with pytest.raises(ValueError):
        paint_inferred_hir(np.zeros((35, 100, 3), dtype=np.uint8), layout, [interval])


def joint_example(cm=False):
    layout = make_layout(1000, [], 101, cm, [0, 100, 1000], [0, 0.3, 20], ['A', 'B', 'C'])
    source = {}
    for pair in ['A-B', 'A-C', 'B-C']:
        image = np.zeros((35, 101, 3), dtype=np.uint8)
        image[:20] = (220, 20, 60)
        image[20:] = (0, 0, 255)  # stale all-HIR graphic
        source[pair] = image
    intervals = [dict(start_bp=0, end_bp=500,
                      pair_states={'A-B': 'HIR', 'A-C': 'NIR', 'B-C': 'HIR'}),
                 dict(start_bp=500, end_bp=1000,
                      pair_states={'A-B': 'NIR', 'A-C': 'HIR', 'B-C': 'HIR'})]
    return layout, source, intervals


@pytest.mark.parametrize('cm', [False, True])
def test_stale_blue_is_replaced_and_every_rendered_pixel_is_consistent(cm):
    layout, source, intervals = joint_example(cm)
    assert audit_rendered_inheritance(source, layout)['all_hir_pixels'] == 101
    result = {pair: render_inferred_band(image, layout, intervals, pair) for pair, image in source.items()}
    audit = audit_rendered_inheritance(result, layout)
    assert audit['pixels_checked'] == 101
    assert audit['inconsistent_pixels'] == audit['all_hir_pixels'] == 0
    for pair in source:
        np.testing.assert_array_equal(source[pair][:20], result[pair][:20])
    assert tuple(result['A-C'][25, 0]) == (0, 0, 0)
    assert tuple(result['A-B'][25, -1]) == (0, 0, 0)


def test_audit_detects_one_bad_pixel_in_saved_render_not_only_input_states():
    layout, source, intervals = joint_example()
    result = {pair: render_inferred_band(image, layout, intervals, pair) for pair, image in source.items()}
    result['A-C'][20:, 10] = (0, 0, 255)
    audit = audit_rendered_inheritance(result, layout)
    assert audit['inconsistent_pixels'] == audit['all_hir_pixels'] == 1


def test_full_path_uses_selected_fir_and_preserves_coverage():
    layout, source, _ = joint_example()
    source['A-B'][20:] = (255, 165, 0)  # obsolete scanner FIR
    source['A-C'][20:, 40:45] = (128, 128, 128)
    intervals = [dict(start_bp=0, end_bp=1000,
                     pair_states={'A-B': 'HIR', 'A-C': 'HIR', 'B-C': 'FIR'})]
    result = {pair: render_inferred_band(image, layout, intervals, pair) for pair, image in source.items()}
    assert tuple(result['A-B'][25, 50]) == (0, 0, 255)
    assert tuple(result['B-C'][25, 50]) == (255, 165, 0)
    assert tuple(result['A-C'][25, 42]) == (128, 128, 128)
    assert audit_rendered_inheritance(result, layout)['inconsistent_pixels'] == 0


def test_inconsistent_inference_is_rejected_before_rendering():
    layout, source, _ = joint_example()
    bad = [dict(start_bp=0, end_bp=1000, pair_states={pair: 'HIR' for pair in source})]
    with pytest.raises(ValueError, match='inconsistent joint'):
        render_inferred_band(source['A-B'], layout, bad, 'A-B')


def test_unmodelled_covered_pixels_cannot_be_hidden_as_missing_coverage():
    layout, source, intervals = joint_example()
    with pytest.raises(ValueError, match='refusing to hide'):
        render_inferred_band(source['A-B'], layout, intervals[:1], 'A-B')


def test_missing_graphic_or_nonuniform_lower_band_prevents_audit_pass():
    layout, source, _ = joint_example()
    with pytest.raises(ValueError, match='every sibling'):
        audit_rendered_inheritance({'A-B': source['A-B']}, layout)
    source['A-B'][21, 10] = (0, 0, 0)
    with pytest.raises(ValueError, match='inconsistent colors'):
        audit_rendered_inheritance(source, layout)


@pytest.mark.parametrize('count', [2, 4, 6])
def test_rendered_audit_supports_two_and_larger_sibling_sets(count):
    from itertools import combinations
    names = ['K'+str(i) for i in range(count)]
    layout = make_layout(1000, [], 50, False, [], [], names)
    m = [i % 2 for i in range(count)]
    p = [(i//2) % 2 for i in range(count)]
    states = {names[a]+'-'+names[b]: ('NIR', 'HIR', 'FIR')[int(m[a] == m[b])+int(p[a] == p[b])]
              for a, b in combinations(range(count), 2)}
    intervals = [dict(start_bp=0, end_bp=1000, pair_states=states)]
    source = np.zeros((35, 50, 3), dtype=np.uint8)
    source[20:] = (0, 0, 255)
    images = {pair: render_inferred_band(source, layout, intervals, pair) for pair in states}
    assert audit_rendered_inheritance(images, layout)['inconsistent_pixels'] == 0
