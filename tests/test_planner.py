import math

import pytest

from sweepsar.planner import swath_width_m, sweep_lines, track_spacing_m

SQUARE = [(0, 0), (100, 0), (100, 100), (0, 100)]


def length(seg):
    (x1, y1), (x2, y2) = seg
    return math.hypot(x2 - x1, y2 - y1)


def test_swath_width():
    assert swath_width_m(60, 13.2, 8.8) == pytest.approx(90.0)


def test_swath_rejects_non_positive():
    with pytest.raises(ValueError):
        swath_width_m(0, 13.2, 8.8)


def test_track_spacing():
    assert track_spacing_m(90.0, 0.7) == pytest.approx(27.0)


def test_track_spacing_rejects_bad_overlap():
    with pytest.raises(ValueError):
        track_spacing_m(90.0, 1.0)


def test_east_heading_square():
    segs = sweep_lines(SQUARE, 20, 90)
    assert len(segs) == 5
    assert [round(s[0][1]) for s in segs] == [10, 30, 50, 70, 90]
    assert all(length(s) == pytest.approx(100.0) for s in segs)
    assert segs[0][0][0] < segs[0][1][0]  # first line flies east
    assert segs[1][0][0] > segs[1][1][0]  # second flies back west


def test_north_heading_lines_are_vertical():
    segs = sweep_lines(SQUARE, 20, 0)
    assert len(segs) == 5
    assert all(s[0][0] == pytest.approx(s[1][0]) for s in segs)
    assert segs[0][0][1] < segs[0][1][1]  # first line flies north


def test_spacing_never_exceeds_request():
    segs = sweep_lines(SQUARE, 30, 90)  # 100 m / 30 m -> 4 lines at 25 m
    assert len(segs) == 4
    assert segs[1][0][1] - segs[0][0][1] == pytest.approx(25.0)


def test_triangle_lines_are_clipped():
    tri = [(0, 0), (100, 0), (0, 100)]
    segs = sweep_lines(tri, 50, 90)
    assert [round(length(s)) for s in segs] == [75, 25]


def test_narrow_area_gets_one_line():
    segs = sweep_lines([(0, 0), (100, 0), (100, 5), (0, 5)], 50, 90)
    assert len(segs) == 1


def test_concave_polygon_yields_multiple_segments():
    u_shape = [(0, 0), (30, 0), (30, 60), (60, 60), (60, 0), (90, 0), (90, 90), (0, 90)]
    segs = sweep_lines(u_shape, 30, 90)
    assert len(segs) > 3


def test_rejects_bad_input():
    with pytest.raises(ValueError):
        sweep_lines(SQUARE[:2], 10, 0)
    with pytest.raises(ValueError):
        sweep_lines(SQUARE, 0, 0)
