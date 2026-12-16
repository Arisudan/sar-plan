"""Command line entry point: `sweepsar plan AREA.geojson --altitude 60 --speed 8`."""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from .export import to_geojson, to_qgc_plan
from .geo import LatLon
from .mission import plan_survey
from .render import to_svg
from .sorties import split_sorties


def _load_kml(path: str) -> list[LatLon]:
    """First Polygon in a KML file (trusted local files only), as (lat, lon) vertices."""
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        raise ValueError(f"invalid KML: {exc}") from exc
    for poly in root.iter():
        if poly.tag.rsplit("}", 1)[-1] != "Polygon":
            continue
        for node in poly.iter():
            if node.tag.rsplit("}", 1)[-1] == "coordinates" and node.text:
                pts = []
                for tok in node.text.split():
                    lon, lat = tok.split(",")[:2]
                    pts.append((float(lat), float(lon)))
                return pts
    raise ValueError("no Polygon found in the KML file")


def load_polygon(path: str) -> list[LatLon]:
    """First Polygon found in a GeoJSON or KML file, as (lat, lon) vertices."""
    if path.lower().endswith(".kml"):
        return _load_kml(path)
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
        verdict = "OK" if m.fits_battery else "DOES NOT FIT in one flight: see sorties below"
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
    sorties = None
    if m.usable_endurance_s is not None:
        sorties = split_sorties(m.waypoints, m.speed_ms, m.usable_endurance_s)
    if args.svg_out:
        Path(args.svg_out).write_text(to_svg(m, area, sorties))
    if args.plan_out:
        out = Path(args.plan_out)
        if sorties and len(sorties) > 1:
            for i, so in enumerate(sorties, start=1):
                part = out.with_name(f"{out.stem}_{i}{out.suffix}")
                part.write_text(json.dumps(to_qgc_plan(dataclasses.replace(m, waypoints=so.waypoints)),
                                           indent=2))
        else:
            out.write_text(json.dumps(to_qgc_plan(m), indent=2))
    print(_text(m))
    if sorties:
        print(f"sorties:      {len(sorties)} (each returns to the first waypoint)")
        for i, so in enumerate(sorties, start=1):
            print(f"  {i}: {so.flight_time_s / 60:.1f} min, {so.distance_m / 1000:.2f} km")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="sweepsar", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("plan", help="plan a lawn-mower survey of a GeoJSON polygon")
    s.add_argument("area", help="GeoJSON or KML file containing the search-area Polygon")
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
    s.add_argument("--svg-out", help="write an offline SVG preview of the survey")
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
