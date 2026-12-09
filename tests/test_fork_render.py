import random
import pytest

from PIL import Image

from visual_phaser.render import IntervalIndex, TrackIndex, tile, chromosome_image, scale_image
from visual_phaser.packed import PackedRows


@pytest.mark.parametrize('kind', ['state', 'band', 'gap'])
@pytest.mark.parametrize('width', [75., .75])
def test_cm_plateau_at_image_edge_never_reverses_rectangle(tmp_path, kind, width):
    # The final map interval has no cM increase: positions 50..100 all map
    # to x == image width, which is one beyond the last drawable pixel.
    states = [[0, 100, 'yellow']]
    segments = []
    if kind == 'state':
        states = [[0, 50, 'limegreen'], [50, 100, 'yellow']]
    elif kind == 'band':
        segments = [{'start': 60, 'end': 100, 'type': 'HIR', 'reported': True}]
    else:
        states = [[0, 60, 'yellow']]
    track = {'states': PackedRows.intervals(states).compressed(), 'segments': segments}
    path = tmp_path / 'plateau.png'
    chromosome_image(track, [0, 100], [0., width], path, [0, 50, 100], [0., 1., 1.])
    with Image.open(path) as image:
        assert image.size == (round(width*96/72), 35)
        if kind == 'state':
            assert image.getpixel((image.width-1, 5)) == (255, 255, 0)
        elif kind == 'band':
            assert image.getpixel((image.width-1, 25)) == (0, 0, 255)
        else:
            assert image.getpixel((image.width-1, 25)) == (128, 128, 128)


def test_continuous_pair_bands_and_scale_follow_unequal_column_geometry(tmp_path):
    bounds, points = [0, 50, 100], [0, 225, 300]
    track = {"states": [[0, 50, "limegreen"], [50, 100, "crimson"]],
             "segments": [{"type": "FIR", "start": 0, "end": 50, "reported": True}]}
    path = tmp_path / "pair.png"
    chromosome_image(track, bounds, points, path)
    with Image.open(path) as im:
        assert im.size == (400, 35)
        assert im.getpixel((299, 5)) == (50, 205, 50)
        assert im.getpixel((300, 5)) == (220, 20, 60)
        assert im.getpixel((299, 25)) == (255, 165, 0)
        assert im.getpixel((300, 25)) == (0, 0, 0)
    scale_image(bounds, points, tmp_path / "scale.png")
    with Image.open(tmp_path / "scale.png") as im:
        assert im.size == (400, 35)
        # The 50 BP tick is at the same nonlinear column boundary as the bands.
        assert im.getpixel((300, 30)) == (0, 0, 0)


def test_segment_palette_is_orange_blue_black_with_unknown_grey(tmp_path):
    track = {"states": [[0, 20, "limegreen"], [20, 40, "grey"], [40, 60, "crimson"],
                         [80, 100, "yellow"]],
             "segments": [{"type": "HIR", "start": 0, "end": 100, "reported": True},
                          {"type": "FIR", "start": 0, "end": 20, "reported": True}]}
    # The 40:60 interval has observed data but no reported HIR/FIR segment.
    track["segments"][0]["end"] = 40
    track["segments"].append({"type": "HIR", "start": 60, "end": 100, "reported": True})
    path = tmp_path/"palette.png"
    tile(track, 0, 100, path, pixels=100)
    with Image.open(path) as im:
        assert im.getpixel((10, 18)) == (255, 165, 0)
        assert im.getpixel((30, 5)) == (255, 255, 255)
        assert im.getpixel((30, 18)) == (128, 128, 128)
        assert im.getpixel((50, 18)) == (0, 0, 0)
        assert im.getpixel((70, 5)) == (255, 255, 255)
        assert im.getpixel((70, 18)) == (128, 128, 128)
        assert im.getpixel((90, 18)) == (0, 0, 255)


def test_interval_index_matches_brute_force_with_nested_intervals():
    rng = random.Random(73)
    intervals = [(start, start+rng.randrange(1, 200), "state") for start in rng.sample(range(1000), 200)]
    index = IntervalIndex(intervals)
    for start in range(0, 1000, 17):
        actual = index.overlapping(start, start+29)
        expected = sorted([r for r in intervals if r[0] < start+29 and r[1] > start], key=lambda r: r[0])
        assert actual == expected


def test_indexed_render_is_pixel_identical_to_reference(tmp_path):
    track = {"states": [[10, 60, "yellow"], [60, 150, "limegreen"], [200, 240, "crimson"],
                        [240, 300, "yellow"], [350, 480, "limegreen"]],
             "segments": [{"start": 10, "end": 480, "type": "HIR", "reported": True},
                          {"start": 60, "end": 150, "type": "FIR", "reported": True},
                          {"start": 350, "end": 480, "type": "FIR", "reported": True}]}
    index = TrackIndex(track)
    for start in range(0, 500, 23):
        reference, indexed = tmp_path / "reference.png", tmp_path / "indexed.png"
        tile(track, start, start+61, reference)
        tile(track, start, start+61, indexed, index=index)
        with Image.open(reference) as a, Image.open(indexed) as b:
            assert a.tobytes() == b.tobytes()
