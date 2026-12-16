"""Small geodesy helpers: distances, a local metric frame and polygon area."""

from __future__ import annotations

import math

EARTH_RADIUS_M = 6371008.8

LatLon = tuple[float, float]
XY = tuple[float, float]


def haversine_m(a: LatLon, b: LatLon) -> float:
    """Great-circle distance in metres between two (lat, lon) points in degrees."""
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(h))


class LocalFrame:
    """Equirectangular frame around an origin: x = metres east, y = metres north.

    Accurate to well under a metre per kilometre for survey areas of a few km,
    which is all the planner needs.
    """

    def __init__(self, origin: LatLon):
        self.lat0, self.lon0 = origin
        self._cos = math.cos(math.radians(self.lat0))

    def to_xy(self, lat: float, lon: float) -> XY:
        x = math.radians(lon - self.lon0) * EARTH_RADIUS_M * self._cos
        y = math.radians(lat - self.lat0) * EARTH_RADIUS_M
        return x, y

    def to_latlon(self, x: float, y: float) -> LatLon:
        lat = self.lat0 + math.degrees(y / EARTH_RADIUS_M)
        lon = self.lon0 + math.degrees(x / (EARTH_RADIUS_M * self._cos))
        return lat, lon


def polygon_area_m2(points: list[XY]) -> float:
    """Absolute area of a simple polygon given in metres (shoelace formula)."""
    s = 0.0
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0
