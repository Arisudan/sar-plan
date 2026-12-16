"""Pure-maths mapping between world metres and canvas pixels (no GUI imports)."""

from __future__ import annotations

from dataclasses import dataclass

XY = tuple[float, float]


@dataclass
class Viewport:
    scale: float = 1.0  # pixels per metre
    cx: float = 0.0  # world x at the canvas centre
    cy: float = 0.0  # world y at the canvas centre
    width: int = 800
    height: int = 600

    def to_canvas(self, x: float, y: float) -> XY:
        return self.width / 2 + (x - self.cx) * self.scale, self.height / 2 - (y - self.cy) * self.scale

    def to_world(self, px: float, py: float) -> XY:
        return self.cx + (px - self.width / 2) / self.scale, self.cy - (py - self.height / 2) / self.scale

    def fit(self, points: list[XY], margin: int = 50) -> None:
        """Centre on `points` and zoom so they fill the canvas inside `margin` pixels."""
        if not points:
            return
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        span_x = max(max(xs) - min(xs), 1.0)
        span_y = max(max(ys) - min(ys), 1.0)
        self.cx, self.cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
        self.scale = max(min((self.width - 2 * margin) / span_x, (self.height - 2 * margin) / span_y), 1e-6)

    def zoom_at(self, px: float, py: float, factor: float) -> None:
        """Zoom by `factor`, keeping the world point under pixel (px, py) fixed."""
        wx, wy = self.to_world(px, py)
        self.scale = min(max(self.scale * factor, 1e-4), 1e4)
        self.cx = wx - (px - self.width / 2) / self.scale
        self.cy = wy + (py - self.height / 2) / self.scale

    def pan(self, dx_px: float, dy_px: float) -> None:
        self.cx -= dx_px / self.scale
        self.cy += dy_px / self.scale
