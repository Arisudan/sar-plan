"""Smoke tests for the Tk app. Skipped without a display; CI runs them under Xvfb."""

from pathlib import Path

import pytest

tk = pytest.importorskip("tkinter")

from sweepsar.gui import App

EX = str(Path(__file__).parent.parent / "examples" / "flood_plain.geojson")


@pytest.fixture
def app():
    try:
        a = App()
    except tk.TclError:
        pytest.skip("no display available")
    a.update()
    yield a
    a.destroy()


def _label_texts(widget):
    texts = []
    for w in widget.winfo_children():
        if w.winfo_class() in ("TLabel", "Label"):
            texts.append(str(w.cget("text")))
        texts.extend(_label_texts(w))
    return texts


def test_window_starts_with_safety_notice(app):
    assert any("never connects to or controls a vehicle" in t for t in _label_texts(app))


def test_load_area_plans_and_shows_summary(app):
    app.vars["heading_deg"].set("90")
    app.vars["endurance_min"].set("10")
    app.vars["altitude_m"].set("80")
    app.vars["speed_ms"].set("9")
    app.load_area(EX)
    app.update()
    text = app.summary.get("1.0", "end")
    assert "flight lines: 15" in text
    assert "sorties:      3" in text
    assert "Planned 15 lines in 3 sortie(s)" in app.status.get()


def test_invalid_number_is_reported_not_raised(app):
    app.load_area(EX)
    app.vars["altitude_m"].set("abc")
    app.plan()
    assert "Invalid number" in app.status.get()


def test_planning_without_area_explains_what_to_do(app):
    app.plan()
    assert "at least 3 corners" in app.status.get()


def test_drawing_an_area_creates_a_plan(app):
    app.toggle_draw()
    for x, y in [(100, 100), (500, 100), (500, 400), (100, 400)]:
        app.draft.append(app.view.to_world(x, y))
    app.finish_draw()
    app.update()
    assert len(app.model.area) == 4
    assert app.model.plan is not None
    assert not app.draw_mode


def test_too_few_corners_when_drawing(app):
    app.toggle_draw()
    app.draft.append((0.0, 0.0))
    app.finish_draw()
    assert "at least 3 corners" in app.status.get()
    assert app.model.plan is None


def test_clear_area(app):
    app.load_area(EX)
    app.clear_area()
    assert app.model.area == [] and app.model.plan is None


FIELD = str(Path(__file__).parent.parent / "examples" / "field.geojson")
KO = str(Path(__file__).parent.parent / "examples" / "field_with_keepouts.geojson")


def test_keepout_needs_an_area_first(app):
    app.toggle_keepout()
    assert not app.draw_mode and "before adding keep-out" in app.status.get()


def test_loading_an_area_with_zones_shows_them(app):
    app.load_area(KO)
    app.update()
    assert len(app.model.holes) == 2 and "avoiding 2 keep-out zone(s)" in app.status.get()
    assert app.model.plan is not None and app.model.plan.holes


def test_drawing_a_keepout_replans_around_it(app):
    app.load_area(FIELD)
    before = app.model.plan
    app.toggle_keepout()
    assert app.draw_mode and app.draw_kind == "keepout"
    x0, y0 = app.view.to_canvas(*app.frame_geo.to_xy(13.0007, 80.0007))
    x1, y1 = app.view.to_canvas(*app.frame_geo.to_xy(13.0011, 80.0011))
    for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        app.draft.append(app.view.to_world(x, y))
    app.finish_draw()
    app.update()
    assert len(app.model.holes) == 1 and app.model.plan is not None
    assert app.model.plan.area_m2 < before.area_m2
    assert len(app.model.area) == 4


def test_keepout_with_too_few_corners(app):
    app.load_area(FIELD)
    app.toggle_keepout()
    app.draft.append((0.0, 0.0))
    app.finish_draw()
    assert "keep-out zone needs at least 3" in app.status.get() and app.model.holes == []


def test_new_area_drops_old_zones(app):
    app.load_area(KO)
    app.clear_area()
    assert app.model.holes == []
