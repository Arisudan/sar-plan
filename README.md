# sweepsar

Search-and-rescue **survey planner**. Give it an area, get back a lawn-mower coverage path,
a flight-time estimate and a plan file you can inspect in a ground-station app.

> **Planning only.** sweepsar never connects to, arms, or controls a vehicle. Review every
> plan yourself, respect local drone regulations and fly only with qualified operators.

## Why

After floods, earthquakes or a missing-person report, teams often need an aerial survey of a
defined area quickly. Working out flight-line spacing, path length and whether one battery is
enough is tedious and easy to get wrong in the field. sweepsar does that arithmetic from a
GeoJSON polygon, with no dependencies and no internet connection.

## Usage

```bash
pip install -e .
sweepsar plan examples/field.geojson --altitude 60 --speed 10 --endurance-min 20 \
    --geojson-out survey.geojson --plan-out survey.plan
```

```text
area:         4.00 ha
flight lines: 8 (spacing 27.0 m, swath 90.0 m)
path length:  1.77 km
flight time:  3.0 min (lower bound: no turns, climb or wind)
battery:      OK (usable 15.0 min)
```

- Camera defaults are a 1" sensor (13.2 mm) with an 8.8 mm lens. Override with `--sensor-width` and `--focal-length`.
- `--heading` sets the flight-line direction (degrees clockwise from north); `--side-overlap` defaults to 0.7.
- `--endurance-min` checks the flight against a battery, holding back `--reserve` (default 25 %).
- The area can be a GeoJSON or KML file (e.g. exported from Google Earth).
- If the survey does not fit one battery, the CLI lists the sorties needed. Each returns to the first
  waypoint, and `--plan-out survey.plan` then writes `survey_1.plan`, `survey_2.plan`, and so on.
- `--svg-out survey.svg` writes an offline preview (area, path, start/end, scale bar), no internet needed.
- `survey.geojson` can be opened in any GIS or geojson.io. `survey.plan` is a minimal
  QGroundControl plan that holds only the survey waypoints: add takeoff, return-to-launch and
  failsafes yourself and check the plan in the ground station before any flight.

## Documentation

See the [docs folder](docs/README.md): [user guide](docs/user-guide.md), [how it works](docs/how-it-works.md) and [safety and limits](docs/safety-and-limits.md).

## Limits

- Flight time is path length divided by speed: no turns, climb, wind or battery ageing.
- Flat-terrain model: no terrain following or obstacle awareness.
- The `.plan` export has not been tested against every QGroundControl version.
- Planning only: no vehicle connection, arming or control.

## Roadmap

Terrain-aware altitude, smarter splitting of large areas into compact blocks, an interactive web map.

## Development

```bash
pip install -e ".[dev]"
ruff check . && pytest -q
```

## Licence

MIT
