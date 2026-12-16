# How it works

All steps run offline in plain Python. Source: `sweepsar/`.

## 1. Camera swath (`planner.swath_width_m`)

The ground width covered by one frame comes from the pinhole camera model:

```
swath = altitude × sensor_width / focal_length
```

For 60 m, a 13.2 mm sensor and an 8.8 mm lens: 60 × 13.2 / 8.8 = **90 m**.

## 2. Line spacing (`planner.track_spacing_m`)

```
spacing = swath × (1 − side_overlap)
```

With 70 % side overlap: 90 × 0.3 = **27 m**. Only side overlap is modelled. Overlap along the
flight direction depends on the camera trigger interval, which sweepsar does not set.

## 3. Local frame (`geo.LocalFrame`)

Latitude and longitude are projected to metres east and north of the area's centre using an
equirectangular approximation. This is accurate enough for areas a few kilometres across.

## 4. Sweep lines (`planner.sweep_lines`)

1. Rotate the polygon so the requested heading points along the x axis.
2. Count the lines: `n = ceil(height / spacing)`. Space them evenly, so the real spacing is
   `height / n`, never more than requested.
3. For each line, intersect it with the polygon edges and keep the inside parts.
4. Alternate the direction of successive segments (boustrophedon) and rotate back.

Concave areas can give several segments on one line. They are visited in scan order, so the
aircraft crosses outside the area between them.

## 5. Time and battery (`mission.plan_survey`)

```
path length = sum of the distances between consecutive waypoints (including turns between lines)
flight time = path length / speed
usable      = endurance × (1 − reserve)
```

This is a **lower bound**: it ignores takeoff, climb, turn dynamics, wind and battery ageing.

## 6. Sorties (`sorties.split_sorties`)

Lines are added greedily to the current sortie while its total time, including the transit from
the launch point to its first line and back from its last line, fits the usable time. Then a new
sortie starts. Splitting is by line order, so sorties are strips of the area, not optimised blocks.
