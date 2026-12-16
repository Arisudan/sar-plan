"""Command line entry point: `sarplan plan AREA.geojson --altitude 60 --speed 8`."""

from __future__ import annotations

import argparse
import json
import sys

from .export import to_geojson, to_qgc_plan
from .geo import LatLon
from .mission import plan_survey


def load_polygon(path: str) -> list[LatLon]:
    """First Polygon found in a GeoJSON file, as (lat, lon) vertices."""
    with open(path) as fh:
        obj = json.load(fh)
    if obj.get("type") == "FeatureCollection":
        geoms = [f.get("geometry") or {} for f in obj.get("features", [])]
    elif obj.get("type") == "Feature":
        geoms = [obj.get("geometry") or {}]
    else:
        geoms = [obj]
    for g in geoms:
        if g.get("type") == "Polygon":
            return [(lat, lon) for lon, lat in g["coordinates"][0]]
    raise ValueError("no Polygon found in the GeoJSON file")


def _text(m) -> str:
    lines = [
        f"area:         {m.area_m2 / 1e4:.2f} ha",
        f"flight lines: {m.line_count} (spacing {m.spacing_m:.1f} m, swath {m.swath_m:.1f} m)",
        f"path length:  {m.distance_m / 1000:.2f} km",
        f"flight time:  {m.flight_time_s / 60:.1f} min (lower bound: no turns, climb or wind)",
    ]
    if m.fits_battery is not None:
        verdict = "OK" if m.fits_battery else "DOES NOT FIT: split the area or add batteries"
        lines.append(f"battery:      {verdict} (usable {m.usable_endurance_s / 60:.1f} min)")
    return "\n".join(lines)


def cmd_plan(args: argparse.Namespace) -> int:
    area = load_polygon(args.area)
    m = plan_survey(
        area, args.altitude, args.speed, args.side_overlap, args.heading,
        args.sensor_width, args.focal_length, args.endurance_min, args.reserve,
    )
    if args.geojson_out:
        with open(args.geojson_out, "w") as fh:
            json.dump(to_geojson(m, area), fh, indent=2)
    if args.plan_out:
        with open(args.plan_out, "w") as fh:
            json.dump(to_qgc_plan(m), fh, indent=2)
    print(_text(m))
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="sarplan", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("plan", help="plan a lawn-mower survey of a GeoJSON polygon")
    s.add_argument("area", help="GeoJSON file containing the search-area Polygon")
    s.add_argument("--altitude", type=float, required=True, help="flight altitude in metres")
    s.add_argument("--speed", type=float, required=True, help="ground speed in m/s")
    s.add_argument("--side-overlap", type=float, default=0.7, help="side overlap 0-1 (default 0.7)")
    s.add_argument("--heading", type=float, default=0.0,
                   help="flight-line direction, degrees clockwise from north (default 0)")
    s.add_argument("--sensor-width", type=float, default=13.2, help="sensor width in mm")
    s.add_argument("--focal-length", type=float, default=8.8, help="focal length in mm")
    s.add_argument("--endurance-min", type=float, help="battery endurance in minutes")
    s.add_argument("--reserve", type=float, default=0.25, help="battery reserve fraction")
    s.add_argument("--geojson-out", help="write area and path as GeoJSON")
    s.add_argument("--plan-out", help="write a QGroundControl .plan file")
    s.set_defaults(func=cmd_plan)
    args = p.parse_args(argv)
    try:
        return args.func(args)
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
