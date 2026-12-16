import pytest

from sweepsar.cli import load_polygon, main
from sweepsar.mission import plan_survey
from sweepsar.report import format_summary
from sweepsar.sorties import sorties_for, split_sorties

FIELD = load_polygon("examples/field.geojson")


def test_defaults_are_the_plain_lower_bound():
    m = plan_survey(FIELD, 60, 10)
    assert m.flight_time_s == pytest.approx(m.distance_m / 10)
    assert "lower bound" in format_summary(m)


def test_turn_and_fixed_allowances_add_up():
    base = plan_survey(FIELD, 60, 10)
    m = plan_survey(FIELD, 60, 10, turn_time_s=4, fixed_time_s=90)
    assert m.turns == base.line_count - 1 == 7
    assert m.flight_time_s == pytest.approx(base.flight_time_s + 7 * 4 + 90)
    assert m.distance_m == base.distance_m
    text = format_summary(m)
    assert "7 turn(s) at 4 s and 90 s per flight" in text and "lower bound" not in text


def test_negative_allowances_are_rejected():
    with pytest.raises(ValueError, match="negative"):
        plan_survey(FIELD, 60, 10, turn_time_s=-1)
    with pytest.raises(ValueError, match="negative"):
        plan_survey(FIELD, 60, 10, fixed_time_s=-1)


def test_allowances_can_push_a_survey_over_the_battery():
    ok = plan_survey(FIELD, 60, 10, endurance_min=5)
    slow = plan_survey(FIELD, 60, 10, endurance_min=5, turn_time_s=15, fixed_time_s=120)
    assert ok.fits_battery and not slow.fits_battery


def test_sorties_count_turns_and_fixed_time_once_per_flight():
    plan = plan_survey(FIELD, 60, 10, endurance_min=5, turn_time_s=5, fixed_time_s=60)
    sorties = sorties_for(plan)
    plain = split_sorties(plan.line_points, plan.speed_ms, plan.usable_endurance_s)
    assert len(sorties) >= len(plain)
    for so in sorties:
        lines = len(so.waypoints) // 2
        assert so.flight_time_s == pytest.approx(so.distance_m / 10 + (lines - 1) * 5 + 60)
        assert so.flight_time_s <= plan.usable_endurance_s + 1e-6


def test_one_line_that_cannot_fit_with_the_overhead_is_an_error():
    with pytest.raises(ValueError, match="exceeds the battery"):
        sorties_for(plan_survey(FIELD, 60, 10, endurance_min=2, fixed_time_s=200))


def test_cli_options(capsys):
    rc = main(["plan", "examples/field.geojson", "--altitude", "60", "--speed", "10",
               "--turn-time", "4", "--flight-overhead", "90"])
    out = capsys.readouterr().out
    assert rc == 0 and "includes 7 turn(s) at 4 s and 90 s per flight" in out
    assert main(["plan", "examples/field.geojson", "--altitude", "60", "--speed", "10", "--turn-time", "-1"]) == 2
