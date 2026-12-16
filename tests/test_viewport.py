import pytest

from sweepsar.viewport import Viewport


def test_round_trip():
    v = Viewport(scale=2.5, cx=10, cy=-4, width=800, height=600)
    x, y = v.to_world(*v.to_canvas(33.0, 71.0))
    assert (x, y) == pytest.approx((33.0, 71.0))


def test_centre_maps_to_canvas_centre():
    v = Viewport(scale=3, cx=5, cy=7, width=800, height=600)
    assert v.to_canvas(5, 7) == (400, 300)


def test_north_is_up():
    v = Viewport()
    assert v.to_canvas(0, 10)[1] < v.to_canvas(0, 0)[1]


def test_fit_puts_points_inside_margin():
    v = Viewport(width=1000, height=600)
    pts = [(0, 0), (400, 0), (400, 200), (0, 200)]
    v.fit(pts, margin=50)
    for p in pts:
        x, y = v.to_canvas(*p)
        assert 50 - 1e-6 <= x <= 950 + 1e-6
        assert 50 - 1e-6 <= y <= 550 + 1e-6


def test_fit_ignores_empty_input():
    v = Viewport(scale=2)
    v.fit([])
    assert v.scale == 2


def test_zoom_keeps_point_under_cursor_fixed():
    v = Viewport(scale=1.0, cx=0, cy=0, width=800, height=600)
    before = v.to_world(200, 150)
    v.zoom_at(200, 150, 2.0)
    assert v.scale == pytest.approx(2.0)
    assert v.to_world(200, 150) == pytest.approx(before)


def test_pan_moves_the_world_with_the_cursor():
    v = Viewport(scale=2.0, width=800, height=600)
    p = v.to_canvas(10, 10)
    v.pan(30, -20)
    q = v.to_canvas(10, 10)
    assert (q[0] - p[0], q[1] - p[1]) == pytest.approx((30, -20))
