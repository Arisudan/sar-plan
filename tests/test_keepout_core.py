import math

import pytest

from sweepsar.geo import crosses_interior, point_in_polygon
from sweepsar.planner import sweep_lines
from sweepsar.routing import detour, offset_vertices

SQUARE = [(0, 0), (100, 0), (100, 100), (0, 100)]
HOLE = [(40, 40), (60, 40), (60, 60), (40, 60)]


def test_point_in_polygon():
    assert point_in_polygon((50, 50), SQUARE)
    assert not point_in_polygon((150, 50), SQUARE)


def test_segment_through_polygon_crosses():
    assert crosses_interior((0, 50), (100, 50), HOLE)


def test_segment_missing_polygon_does_not_cross():
    assert not crosses_interior((0, 10), (100, 10), HOLE)


def test_segment_touching_edge_does_not_cross():
    assert not crosses_interior((0, 40), (100, 40), HOLE)  # runs along the bottom edge
    assert not crosses_interior((50, 0), (50, 40), HOLE)  # ends on the boundary


def test_segment_ending_inside_crosses():
    assert crosses_interior((0, 50), (50, 50), HOLE)


def test_sweep_lines_are_split_around_a_hole():
    segs = sweep_lines(SQUARE, 20, 90, holes=[HOLE])
    # lines at y = 10, 30, 50, 70, 90; only y = 50 meets the hole (x 40..60)
    assert len(segs) == 6
    mid = [s for s in segs if abs(s[0][1] - 50) < 1e-6]
    assert len(mid) == 2
    assert sorted(max(p[0] for p in s) - min(p[0] for p in s) for s in mid) == pytest.approx([40.0, 40.0])


def test_no_segment_enters_the_hole():
    for heading in (0, 37, 90, 135):
        for a, b in sweep_lines(SQUARE, 7, heading, holes=[HOLE]):
            assert not crosses_interior(a, b, HOLE)


def test_hole_outside_area_changes_nothing():
    far = [(500, 500), (520, 500), (520, 520), (500, 520)]
    assert sweep_lines(SQUARE, 20, 90, holes=[far]) == sweep_lines(SQUARE, 20, 90)


def test_hole_partly_outside_area_is_clipped():
    edge = [(80, 40), (140, 40), (140, 60), (80, 60)]
    mid = [s for s in sweep_lines(SQUARE, 20, 90, holes=[edge]) if abs(s[0][1] - 50) < 1e-6]
    assert len(mid) == 1
    assert max(p[0] for p in mid[0]) == pytest.approx(80.0)


def test_overlapping_holes_are_merged():
    h2 = [(50, 40), (80, 40), (80, 60), (50, 60)]
    mid = [s for s in sweep_lines(SQUARE, 20, 90, holes=[HOLE, h2]) if abs(s[0][1] - 50) < 1e-6]
    assert len(mid) == 2
    assert sorted(max(p[0] for p in s) for s in mid) == pytest.approx([40.0, 100.0])


def test_hole_covering_everything_is_an_error():
    cover = [(-10, -10), (110, -10), (110, 110), (-10, 110)]
    with pytest.raises(ValueError, match="cover the whole"):
        sweep_lines(SQUARE, 20, 90, holes=[cover])


def test_detour_is_straight_when_nothing_is_in_the_way():
    assert detour((0, 10), (100, 10), [HOLE]) == [(0, 10), (100, 10)]


def test_detour_goes_around_a_hole():
    path = detour((0, 50), (100, 50), [HOLE], clearance_m=3.0)
    assert path[0] == (0, 50) and path[-1] == (100, 50)
    assert len(path) > 2
    for p, q in zip(path, path[1:]):
        assert not crosses_interior(p, q, HOLE)
    length = sum(math.dist(p, q) for p, q in zip(path, path[1:]))
    assert 100 < length < 140


def test_detour_goes_around_two_holes():
    other = [(70, 40), (90, 40), (90, 60), (70, 60)]
    path = detour((0, 50), (100, 50), [HOLE, other])
    for p, q in zip(path, path[1:]):
        assert not crosses_interior(p, q, HOLE) and not crosses_interior(p, q, other)


def test_offset_vertices_move_outwards():
    for ring in (HOLE, HOLE[::-1]):
        for p in offset_vertices(ring, 3.0):
            assert not point_in_polygon(p, HOLE)
            assert min(math.dist(p, v) for v in HOLE) == pytest.approx(3.0 * math.sqrt(2), rel=0.01)
