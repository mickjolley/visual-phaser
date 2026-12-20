"""Mismatch evidence must survive rasterization at either genomic scale."""
import numpy as np
import pandas as pd
import pytest
from PIL import Image

from vp_graphics import chromosome_image, make_layout, x_position


@pytest.mark.parametrize('linear_cm', [False, True])
def test_subpixel_opposite_homozygotes_survive_at_resolution_five(tmp_path, linear_cm):
    # Synthetic markers reproduce the relative spacing of a reviewed short
    # mismatch cluster. No real genotypes or kit identities are used.
    positions = np.array([100_000, 180_168_002, 180_168_024, 180_168_294,
                          180_194_048, 180_195_232, 180_196_562,
                          180_265_019, 180_267_462, 190_963_766])
    states = np.full(len(positions), 'limegreen', dtype=object)
    states[[2, 5, 7]] = 'crimson'
    layout = make_layout(191_154_276, [], 5000, linear_cm,
                         [0, 100_000_000, 191_154_276], [0, 90, 200], ['A', 'B'])
    path = tmp_path/'track.png'
    chromosome_image(positions, states, pd.DataFrame(), pd.DataFrame(), layout, path)
    with Image.open(path) as image:
        assert image.width == 5000
        for point in positions[[2, 5, 7]]:
            assert image.getpixel((int(x_position(point, layout)), 5)) == (220, 20, 60)


def test_mismatch_priority_is_independent_of_marker_order(tmp_path):
    from vp_graphics import aggregate_snp_colors
    layout = make_layout(10000, [], 10, False, [], [], ['A', 'B'])
    positions = np.array([2010, 2020, 2030, 2040])
    states = np.array(['yellow', 'crimson', 'limegreen', 'grey'])
    for order in (np.arange(4), np.arange(4)[::-1]):
        result = aggregate_snp_colors(positions[order], states[order], layout,
                                      np.full(10, 'grey', dtype=object))
        assert result[2] == 'crimson'
        assert sum(result == 'crimson') == 1


def test_unknown_only_pixel_remains_unknown():
    from vp_graphics import aggregate_snp_colors
    layout = make_layout(10000, [], 10, False, [], [], ['A', 'B'])
    result = aggregate_snp_colors([2010, 2020], ['grey', 'grey'], layout,
                                  np.full(10, 'limegreen', dtype=object))
    assert result[2] == 'grey'
