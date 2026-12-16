import json
from pathlib import Path

import pytest

from sarplan.cli import load_polygon, main

EXAMPLE = str(Path(__file__).parent.parent / "examples" / "field.geojson")


def test_load_polygon_swaps_to_lat_lon():
    poly = load_polygon(EXAMPLE)
    assert poly[0] == (13.0, 80.0)
    assert len(poly) == 5


def test_plan_prints_summary_and_writes_files(tmp_path, capsys):
    gj, plan = tmp_path / "o.geojson", tmp_path / "o.plan"
    code = main(["plan", EXAMPLE, "--altitude", "60", "--speed", "10", "--endurance-min", "20",
                 "--geojson-out", str(gj), "--plan-out", str(plan)])
    out = capsys.readouterr().out
    assert code == 0
    assert "flight lines: 8" in out
    assert "battery:      OK" in out
    assert json.loads(gj.read_text())["type"] == "FeatureCollection"
    assert json.loads(plan.read_text())["fileType"] == "Plan"


def test_battery_warning(capsys):
    main(["plan", EXAMPLE, "--altitude", "60", "--speed", "10", "--endurance-min", "2"])
    assert "DOES NOT FIT" in capsys.readouterr().out


def test_missing_file_is_an_error(capsys):
    assert main(["plan", "nope.geojson", "--altitude", "60", "--speed", "10"]) == 2
    assert "error:" in capsys.readouterr().err


def test_no_polygon_is_an_error(tmp_path, capsys):
    f = tmp_path / "pt.geojson"
    f.write_text(json.dumps({"type": "Point", "coordinates": [80.0, 13.0]}))
    assert main(["plan", str(f), "--altitude", "60", "--speed", "10"]) == 2
    assert "no Polygon" in capsys.readouterr().err


def test_subcommand_required():
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == 2
