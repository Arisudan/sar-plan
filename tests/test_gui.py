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
