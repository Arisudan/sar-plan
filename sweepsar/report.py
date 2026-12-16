"""Plain-text summary of a survey, shared by the CLI and the desktop app."""

from __future__ import annotations

from .mission import MissionPlan
from .sorties import Sortie


def format_summary(m: MissionPlan, sorties: list[Sortie] | None = None) -> str:
    lines = [
        f"area:         {m.area_m2 / 1e4:.2f} ha",
        f"flight lines: {m.line_count} (spacing {m.spacing_m:.1f} m, swath {m.swath_m:.1f} m)",
        f"path length:  {m.distance_m / 1000:.2f} km",
        f"flight time:  {m.flight_time_s / 60:.1f} min (lower bound: no turns, climb or wind)",
    ]
    if m.holes:
        lines.insert(1, f"keep-out:     {len(m.holes)} zone(s), flown around (area is net of them)")
    if m.fits_battery is not None:
        verdict = "OK" if m.fits_battery else "DOES NOT FIT in one flight: see sorties below"
        lines.append(f"battery:      {verdict} (usable {m.usable_endurance_s / 60:.1f} min)")
    if sorties:
        lines.append(f"sorties:      {len(sorties)} (each returns to the first waypoint)")
        for i, so in enumerate(sorties, start=1):
            lines.append(f"  {i}: {so.flight_time_s / 60:.1f} min, {so.distance_m / 1000:.2f} km")
    return "\n".join(lines)
