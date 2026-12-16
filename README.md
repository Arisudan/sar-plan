# sar-plan

Search-and-rescue **survey planner**. Give it an area, get back a lawn-mower coverage path,
a flight-time estimate and a plan file you can inspect in a ground-station app.

> **Planning only.** sar-plan never connects to, arms, or controls a vehicle. Review every
> plan yourself, respect local drone regulations and fly only with qualified operators.

## Status

Early development. Implemented so far: geodesy helpers (distances, local metric frame, polygon area).
Planned: sweep-line generation, camera/overlap maths, battery check, GeoJSON and QGroundControl
`.plan` export, CLI.

## Development

```bash
pip install -e ".[dev]"
ruff check . && pytest -q
```

## Licence

MIT
