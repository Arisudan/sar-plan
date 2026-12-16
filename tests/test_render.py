import xml.etree.ElementTree as ET
from pathlib import Path

from sweepsar.cli import main
from sweepsar.geo import LocalFrame
from sweepsar.mission import plan_survey
from sweepsar.render import to_svg


def _plan():
    f = LocalFrame((13.0, 80.0))
    area = [f.to_latlon(x, y) for x, y in [(0, 0), (200, 0), (200, 200), (0, 200)]]
    return area, plan_survey(area, altitude_m=60, speed_ms=10)


def test_svg_is_valid_xml_with_expected_shapes():
    area, plan = _plan()
    root = ET.fromstring(to_svg(plan, area))
    ns = "{http://www.w3.org/2000/svg}"
    assert root.tag == ns + "svg"
    assert len(root.findall(ns + "polygon")) == 1
    assert len(root.findall(ns + "polyline")) == 1
    assert len(root.findall(ns + "circle")) == 2


def test_polyline_has_one_point_per_waypoint():
    area, plan = _plan()
    root = ET.fromstring(to_svg(plan, area))
    pts = root.find("{http://www.w3.org/2000/svg}polyline").get("points").split()
    assert len(pts) == len(plan.waypoints)


def test_svg_mentions_summary_and_scale():
    area, plan = _plan()
    svg = to_svg(plan, area)
    assert "8 lines" in svg
    assert " m</text>" in svg


def test_cli_writes_svg(tmp_path):
    out = tmp_path / "s.svg"
    ex = str(Path(__file__).parent.parent / "examples" / "field.geojson")
    assert main(["plan", ex, "--altitude", "60", "--speed", "10", "--svg-out", str(out)]) == 0
    assert out.read_text().startswith("<svg")
