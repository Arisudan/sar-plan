"""Offline SVG preview of a survey: no map tiles, no network, no dependencies."""

from __future__ import annotations

import math

from .geo import LatLon, LocalFrame
from .mission import MissionPlan


def _nice_length(target_m: float) -> float:
    mag = 10 ** math.floor(math.log10(target_m))
    for k in (1, 2, 5, 10):
        if k * mag >= target_m * 0.6:
            return k * mag
    return 10 * mag


def to_svg(plan: MissionPlan, area: list[LatLon], width_px: int = 800, margin_px: int = 30) -> str:
    """Standalone SVG: search area, flight path, start (green) and end (red) markers, scale bar."""
    pts = area[:-1] if len(area) > 1 and area[0] == area[-1] else area
    frame = LocalFrame((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)))
    poly = [frame.to_xy(*p) for p in pts]
    path = [frame.to_xy(*p) for p in plan.waypoints]
    allp = poly + path
    xmin, xmax = min(p[0] for p in allp), max(p[0] for p in allp)
    ymin, ymax = min(p[1] for p in allp), max(p[1] for p in allp)
    span_x, span_y = max(xmax - xmin, 1e-6), max(ymax - ymin, 1e-6)
    scale = (width_px - 2 * margin_px) / span_x
    height_px = int(span_y * scale + 2 * margin_px)

    def px(p):
        return margin_px + (p[0] - xmin) * scale, margin_px + (ymax - p[1]) * scale

    def fmt(points):
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in map(px, points))

    bar_m = _nice_length(span_x / 4)
    bx, by = margin_px, height_px - margin_px / 2
    bar_label = f"{bar_m:.0f} m" if bar_m < 1000 else f"{bar_m / 1000:g} km"
    sx, sy = px(path[0])
    ex, ey = px(path[-1])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width_px}" height="{height_px}" '
        f'viewBox="0 0 {width_px} {height_px}" font-family="sans-serif" font-size="12">\n'
        f'<rect width="100%" height="100%" fill="#ffffff"/>\n'
        f'<polygon points="{fmt(poly)}" fill="#e8f1fb" stroke="#1f4e8c" stroke-width="2"/>\n'
        f'<polyline points="{fmt(path)}" fill="none" stroke="#d97706" stroke-width="1.5"/>\n'
        f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="5" fill="#15803d"/>\n'
        f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="5" fill="#b91c1c"/>\n'
        f'<line x1="{bx}" y1="{by}" x2="{bx + bar_m * scale:.1f}" y2="{by}" stroke="#111" stroke-width="3"/>\n'
        f'<text x="{bx}" y="{by - 6}" fill="#111">{bar_label}</text>\n'
        f'<text x="{width_px - margin_px}" y="{margin_px - 10}" text-anchor="end" fill="#111">'
        f'{plan.line_count} lines, {plan.distance_m / 1000:.2f} km, {plan.flight_time_s / 60:.1f} min</text>\n'
        f"</svg>\n"
    )
