"""Turn a search area into a survey mission with distance, time and battery estimates."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .geo import LatLon, LocalFrame, polygon_area_m2
from .planner import swath_width_m, sweep_lines, track_spacing_m


@dataclass
class MissionPlan:
    waypoints: list[LatLon]
    altitude_m: float
    speed_ms: float
    area_m2: float
    line_count: int
    swath_m: float
    spacing_m: float
    distance_m: float
    flight_time_s: float
    usable_endurance_s: float | None  # None when no endurance was given
    fits_battery: bool | None


def plan_survey(
    polygon: list[LatLon],
    altitude_m: float,
    speed_ms: float,
    side_overlap: float = 0.7,
    heading_deg: float = 0.0,
    sensor_width_mm: float = 13.2,
    focal_length_mm: float = 8.8,
    endurance_min: float | None = None,
    reserve_fraction: float = 0.25,
) -> MissionPlan:
    """Plan a lawn-mower survey of `polygon` (lat, lon vertices).

    Flight time is path length / speed: it ignores climb, turns, wind and acceleration, so
    treat it as a lower bound. If `endurance_min` is given, `reserve_fraction` of it is held back.
    """
    if speed_ms <= 0:
        raise ValueError("speed_ms must be positive")
    if not 0 <= reserve_fraction < 1:
        raise ValueError("reserve_fraction must be in [0, 1)")
    if len(polygon) > 1 and polygon[0] == polygon[-1]:
        polygon = polygon[:-1]  # GeoJSON rings repeat the first vertex
    if len(polygon) < 3:
        raise ValueError("polygon needs at least 3 vertices")

    frame = LocalFrame((sum(p[0] for p in polygon) / len(polygon),
                        sum(p[1] for p in polygon) / len(polygon)))
    xy = [frame.to_xy(*p) for p in polygon]

    swath = swath_width_m(altitude_m, sensor_width_mm, focal_length_mm)
    spacing = track_spacing_m(swath, side_overlap)
    segments = sweep_lines(xy, spacing, heading_deg)

    points = [pt for seg in segments for pt in seg]
    distance = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
    flight_time = distance / speed_ms

    usable = None if endurance_min is None else endurance_min * 60.0 * (1.0 - reserve_fraction)
    return MissionPlan(
        waypoints=[frame.to_latlon(*pt) for pt in points],
        altitude_m=altitude_m,
        speed_ms=speed_ms,
        area_m2=polygon_area_m2(xy),
        line_count=len(segments),
        swath_m=swath,
        spacing_m=spacing,
        distance_m=distance,
        flight_time_s=flight_time,
        usable_endurance_s=usable,
        fits_battery=None if usable is None else flight_time <= usable,
    )
