"""Split a survey into battery-sized sorties that each start and end at a launch point."""

from __future__ import annotations

from dataclasses import dataclass

from .geo import LatLon, haversine_m


@dataclass
class Sortie:
    waypoints: list[LatLon]
    distance_m: float  # including the legs from and back to the launch point
    flight_time_s: float


def _leg(a: LatLon, b: LatLon) -> float:
    return haversine_m(a, b)


def split_sorties(
    waypoints: list[LatLon], speed_ms: float, usable_s: float, home: LatLon | None = None
) -> list[Sortie]:
    """Greedily group flight lines (waypoint pairs) into sorties of at most `usable_s` seconds.

    `home` is the launch/recovery point (default: the first waypoint). Each sortie's time counts
    the transit from home to its first line and back from its last line. Raises ValueError if
    even a single line plus the round trip cannot fit.
    """
    if speed_ms <= 0 or usable_s <= 0:
        raise ValueError("speed_ms and usable_s must be positive")
    if len(waypoints) < 2 or len(waypoints) % 2:
        raise ValueError("waypoints must be a non-empty list of line start/end pairs")
    home = home or waypoints[0]
    lines = [(waypoints[i], waypoints[i + 1]) for i in range(0, len(waypoints), 2)]

    sorties: list[Sortie] = []
    current: list[tuple[LatLon, LatLon]] = []

    def path_length(group: list[tuple[LatLon, LatLon]]) -> float:
        pts = [pt for line in group for pt in line]
        d = _leg(home, pts[0]) + _leg(pts[-1], home)
        return d + sum(_leg(a, b) for a, b in zip(pts, pts[1:]))

    def close(group: list[tuple[LatLon, LatLon]]) -> None:
        d = path_length(group)
        sorties.append(Sortie([pt for line in group for pt in line], d, d / speed_ms))

    for line in lines:
        if path_length([line]) / speed_ms > usable_s:
            raise ValueError("a single flight line plus the return trip exceeds the battery")
        if current and path_length(current + [line]) / speed_ms > usable_s:
            close(current)
            current = []
        current.append(line)
    close(current)
    return sorties
