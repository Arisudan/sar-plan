"""Lawn-mower (boustrophedon) coverage of a polygon given in local metres."""

from __future__ import annotations

import math

from .geo import XY

Segment = tuple[XY, XY]


def swath_width_m(altitude_m: float, sensor_width_mm: float, focal_length_mm: float) -> float:
    """Ground width imaged by one frame, from the pinhole camera model."""
    if altitude_m <= 0 or sensor_width_mm <= 0 or focal_length_mm <= 0:
        raise ValueError("altitude, sensor width and focal length must be positive")
    return altitude_m * sensor_width_mm / focal_length_mm


def track_spacing_m(swath_m: float, side_overlap: float) -> float:
    """Distance between adjacent flight lines for the requested side overlap (0 <= o < 1)."""
    if not 0 <= side_overlap < 1:
        raise ValueError("side_overlap must be in [0, 1)")
    return swath_m * (1.0 - side_overlap)


def _rotate(p: XY, c: float, s: float) -> XY:
    return p[0] * c - p[1] * s, p[0] * s + p[1] * c


def sweep_lines(polygon: list[XY], spacing_m: float, heading_deg: float) -> list[Segment]:
    """Flight-line segments covering `polygon`, ordered so consecutive lines alternate direction.

    `heading_deg` is the direction of the flight lines, clockwise from north. The spacing is
    shrunk slightly so the lines divide the area evenly and never exceed `spacing_m`.
    Concave areas can yield several segments per line; they are visited in scan order.
    """
    if len(polygon) < 3:
        raise ValueError("polygon needs at least 3 vertices")
    if spacing_m <= 0:
        raise ValueError("spacing_m must be positive")

    theta = math.radians(90.0 - heading_deg)  # flight direction as a maths angle
    c, s = math.cos(theta), math.sin(theta)
    rot = [_rotate(p, c, -s) for p in polygon]  # rotate so flight lines run along +x

    ymin = min(p[1] for p in rot)
    ymax = max(p[1] for p in rot)
    height = ymax - ymin
    if height <= 0:
        raise ValueError("polygon has zero area")
    n = max(1, math.ceil(height / spacing_m))
    step = height / n

    segments: list[Segment] = []
    for k in range(n):
        y = ymin + (k + 0.5) * step
        xs = []
        for (x1, y1), (x2, y2) in zip(rot, rot[1:] + rot[:1]):
            if y1 == y2:
                continue
            if min(y1, y2) <= y < max(y1, y2):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for a, b in zip(xs[0::2], xs[1::2]):
            p, q = (a, y), (b, y)
            if len(segments) % 2:
                p, q = q, p  # boustrophedon: alternate direction
            segments.append((_rotate(p, c, s), _rotate(q, c, s)))
    return segments
