"""SweepSAR desktop app (Linux). Standard-library Tk only: no extra dependencies.

Planning only: the app never connects to or controls a vehicle.
"""

from __future__ import annotations

import math
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from . import __version__
from .geo import LocalFrame
from .model import PlannerModel
from .render import PALETTE
from .viewport import Viewport

BG, PANEL, GRID, INK, MUTED = "#0b1220", "#111a2e", "#1e2b47", "#e2e8f0", "#94a3b8"
ACCENT, TEAL, KEEPOUT = "#fbbf24", "#5eead4", "#fb7185"
DEFAULT_CENTRE = (13.0827, 80.2707)

SAFETY = "Planning only. SweepSAR never connects to or controls a vehicle. Review every plan."

FIELDS = [
    ("Altitude (m)", "altitude_m", "60"),
    ("Speed (m/s)", "speed_ms", "10"),
    ("Side overlap (0-0.95)", "side_overlap", "0.7"),
    ("Heading (deg from N)", "heading_deg", "0"),
    ("Sensor width (mm)", "sensor_width_mm", "13.2"),
    ("Focal length (mm)", "focal_length_mm", "8.8"),
    ("Battery endurance (min)", "endurance_min", ""),
    ("Battery reserve (0-0.9)", "reserve_fraction", "0.25"),
    ("Keep-out margin (m)", "keepout_buffer_m", "5"),
]


def _nice(target: float) -> float:
    mag = 10 ** math.floor(math.log10(max(target, 1e-9)))
    for k in (1, 2, 5, 10):
        if k * mag >= target * 0.6:
            return k * mag
    return 10 * mag


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"SweepSAR {__version__}")
        self.geometry("1200x860")
        self.minsize(960, 700)
        self.configure(bg=BG)
        self.model = PlannerModel()
        self.frame_geo = LocalFrame(DEFAULT_CENTRE)
        self.view = Viewport(scale=0.5)
        self.draw_mode = False
        self.draw_kind = "area"  # or "keepout"
        self.draft: list[tuple[float, float]] = []
        self._pan_last: tuple[int, int] | None = None
        self.vars: dict[str, tk.StringVar] = {}
        self._set_icon()
        self._style()
        self._menu()
        self._layout()
        self._bindings()
        self.after(50, self.redraw)

    # ---- construction -------------------------------------------------
    def _set_icon(self) -> None:
        icon = Path(__file__).parent / "assets" / "icon.png"
        try:
            self._icon = tk.PhotoImage(file=str(icon))
            self.iconphoto(True, self._icon)
        except tk.TclError:
            pass

    def _style(self) -> None:
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=PANEL, foreground=INK, fieldbackground=BG, bordercolor=GRID)
        s.configure("TLabel", background=PANEL, foreground=INK)
        s.configure("Muted.TLabel", foreground=MUTED)
        s.configure("Title.TLabel", font=("TkDefaultFont", 15, "bold"))
        s.configure("Warn.TLabel", background="#3b2a05", foreground=ACCENT, padding=6)
        s.configure("TEntry", fieldbackground=BG, foreground=INK, insertcolor=INK)
        s.configure("TButton", background=GRID, foreground=INK, padding=6)
        s.map("TButton", background=[("active", "#2a3b63")])
        s.configure("Accent.TButton", background=ACCENT, foreground="#1a1203", font=("TkDefaultFont", 10, "bold"))
        s.map("Accent.TButton", background=[("active", "#fcd34d")])

    def _menu(self) -> None:
        m = tk.Menu(self)
        f = tk.Menu(m, tearoff=0)
        f.add_command(label="Open area (GeoJSON / KML)...", accelerator="Ctrl+O", command=self.open_area)
        f.add_separator()
        f.add_command(label="Export GeoJSON...", command=lambda: self.export("geojson"))
        f.add_command(label="Export QGroundControl plan...", command=lambda: self.export("plan"))
        f.add_command(label="Export SVG preview...", command=lambda: self.export("svg"))
        f.add_separator()
        f.add_command(label="Quit", accelerator="Ctrl+Q", command=self.destroy)
        m.add_cascade(label="File", menu=f)
        h = tk.Menu(m, tearoff=0)
        h.add_command(label="About", command=self.about)
        m.add_cascade(label="Help", menu=h)
        self.config(menu=m)

    def _layout(self) -> None:
        side = ttk.Frame(self, padding=12, width=340)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        ttk.Label(side, text="SweepSAR", style="Title.TLabel").pack(anchor="w")
        ttk.Label(side, text="Search-and-rescue survey planner", style="Muted.TLabel").pack(anchor="w", pady=(0, 8))
        ttk.Label(side, text=SAFETY, style="Warn.TLabel", wraplength=262, justify="left").pack(fill="x", pady=(0, 8))

        row = ttk.Frame(side)
        row.pack(fill="x", pady=(0, 6))
        ttk.Button(row, text="Open area", command=self.open_area).pack(side="left", expand=True, fill="x")
        self.draw_btn = ttk.Button(row, text="Draw area", command=self.toggle_draw)
        self.draw_btn.pack(side="left", expand=True, fill="x", padx=(6, 0))
        row2 = ttk.Frame(side)
        row2.pack(fill="x", pady=(0, 8))
        ttk.Button(row2, text="Clear area", command=self.clear_area).pack(side="left", expand=True, fill="x")
        self.keepout_btn = ttk.Button(row2, text="Draw keep-out", command=self.toggle_keepout)
        self.keepout_btn.pack(side="left", expand=True, fill="x", padx=(6, 0))

        centre = ttk.Frame(side)
        centre.pack(fill="x", pady=(0, 8))
        ttk.Label(centre, text="Canvas centre lat, lon (for drawing)", style="Muted.TLabel").pack(anchor="w")
        self.lat_var = tk.StringVar(value=f"{DEFAULT_CENTRE[0]}")
        self.lon_var = tk.StringVar(value=f"{DEFAULT_CENTRE[1]}")
        er = ttk.Frame(centre)
        er.pack(fill="x")
        ttk.Entry(er, textvariable=self.lat_var, width=10).pack(side="left", expand=True, fill="x")
        ttk.Entry(er, textvariable=self.lon_var, width=10).pack(side="left", expand=True, fill="x", padx=(6, 0))

        grid = ttk.Frame(side)
        grid.pack(fill="x", pady=(4, 8))
        for i, (label, key, default) in enumerate(FIELDS):
            ttk.Label(grid, text=label).grid(row=i, column=0, sticky="w", pady=1)
            var = tk.StringVar(value=default)
            self.vars[key] = var
            e = ttk.Entry(grid, textvariable=var, width=9)
            e.grid(row=i, column=1, sticky="e", pady=1)
            e.bind("<Return>", lambda _e: self.plan())
        grid.columnconfigure(0, weight=1)

        ttk.Button(side, text="Plan survey", style="Accent.TButton", command=self.plan).pack(fill="x", pady=(4, 8))
        self.summary = tk.Text(side, height=12, bg=BG, fg=INK, relief="flat", wrap="word",
                               font=("TkFixedFont", 9), padx=8, pady=8, state="disabled")
        self.summary.pack(fill="both", expand=True)

        right = ttk.Frame(self)
        right.pack(side="left", fill="both", expand=True)
        self.canvas = tk.Canvas(right, bg=PANEL, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.status = tk.StringVar(value="Open an area file or click Draw area.")
        ttk.Label(right, textvariable=self.status, style="Muted.TLabel", padding=(10, 4)).pack(fill="x")

    def _bindings(self) -> None:
        c = self.canvas
        c.bind("<Configure>", self._on_resize)
        c.bind("<Button-1>", self._on_click)
        c.bind("<Double-Button-1>", lambda e: self.finish_draw())
        c.bind("<Button-3>", lambda e: self.finish_draw())
        c.bind("<ButtonPress-2>", self._pan_start)
        c.bind("<B2-Motion>", self._pan_move)
        c.bind("<MouseWheel>", self._wheel)
        c.bind("<Button-4>", lambda e: self._zoom(e, 1.15))
        c.bind("<Button-5>", lambda e: self._zoom(e, 1 / 1.15))
        self.bind("<Escape>", lambda e: self.cancel_draw())
        self.bind("<Control-o>", lambda e: self.open_area())
        self.bind("<Control-q>", lambda e: self.destroy())

    # ---- actions -------------------------------------------------------
    def _set_summary(self, text: str) -> None:
        self.summary.config(state="normal")
        self.summary.delete("1.0", "end")
        self.summary.insert("1.0", text)
        self.summary.config(state="disabled")

    def _read_params(self) -> bool:
        p = self.model.params
        try:
            for key in ("altitude_m", "speed_ms", "side_overlap", "heading_deg",
                        "sensor_width_mm", "focal_length_mm", "reserve_fraction", "keepout_buffer_m"):
                setattr(p, key, float(self.vars[key].get()))
            e = self.vars["endurance_min"].get().strip()
            p.endurance_min = float(e) if e else None
        except ValueError:
            self.status.set("Invalid number in the parameters.")
            return False
        return True

    def plan(self) -> None:
        if not self._read_params():
            return
        if len(self.model.area) < 3:
            self._set_summary(self.model.summary())
            self.status.set("Draw or open an area with at least 3 corners first.")
            return
        ok = self.model.compute()
        self._set_summary(self.model.summary())
        if ok and self.model.plan:
            n = len(self.model.sorties or [1])
            zones = f", avoiding {len(self.model.holes)} keep-out zone(s)" if self.model.holes else ""
            self.status.set(f"Planned {self.model.plan.line_count} lines in {n} sortie(s){zones}.")
        else:
            self.status.set("Could not plan: see the message on the left.")
        self.redraw()

    def open_area(self) -> None:
        path = filedialog.askopenfilename(
            title="Open search area",
            filetypes=[("GeoJSON / KML", "*.geojson *.json *.kml"), ("All files", "*.*")])
        if path:
            self.load_area(path)

    def load_area(self, path: str) -> None:
        try:
            self.model.load_area(path)
        except (OSError, ValueError, KeyError) as exc:
            messagebox.showerror("Cannot open area", str(exc))
            return
        self._recentre_on_area()
        self.status.set(f"Loaded {Path(path).name} ({len(self.model.area)} corners).")
        self.plan()

    def _recentre_on_area(self) -> None:
        area = self.model.area
        self.frame_geo = LocalFrame((sum(p[0] for p in area) / len(area), sum(p[1] for p in area) / len(area)))
        self.lat_var.set(f"{self.frame_geo.lat0:.6f}")
        self.lon_var.set(f"{self.frame_geo.lon0:.6f}")
        self.view.fit([self.frame_geo.to_xy(*p) for p in area])

    def clear_area(self) -> None:
        self.cancel_draw()
        self.model.set_area([])
        self._set_summary(self.model.summary())
        self.status.set("Area cleared.")
        self.redraw()

    def toggle_draw(self) -> None:
        if self.draw_mode:
            self.finish_draw()
            return
        try:
            self.frame_geo = LocalFrame((float(self.lat_var.get()), float(self.lon_var.get())))
        except ValueError:
            self.status.set("Canvas centre must be numbers: latitude, longitude.")
            return
        self.model.set_area([])
        self.view = Viewport(scale=0.5, width=self.view.width, height=self.view.height)
        self.draw_kind = "area"
        self.draw_mode, self.draft = True, []
        self.draw_btn.config(text="Finish area")
        self.status.set("Click corners. Double-click, right-click or press Finish to close the area. Esc cancels.")
        self.redraw()

    def toggle_keepout(self) -> None:
        """Draw a keep-out zone inside the current area (a no-fly zone, lake, building...)."""
        if self.draw_mode:
            self.finish_draw()
            return
        if len(self.model.area) < 3:
            self.status.set("Draw or open a search area before adding keep-out zones.")
            return
        self.draw_kind = "keepout"
        self.draw_mode, self.draft = True, []
        self.keepout_btn.config(text="Finish keep-out")
        self.status.set("Click the corners of the zone to avoid. Double-click, right-click or press Finish to close it. Esc cancels.")
        self.redraw()

    def _end_draw(self) -> list[tuple[float, float]]:
        corners = list(self.draft)
        self.draw_mode, self.draft = False, []
        self.draw_btn.config(text="Draw area")
        self.keepout_btn.config(text="Draw keep-out")
        return corners

    def finish_draw(self) -> None:
        if not self.draw_mode:
            return
        kind = self.draw_kind
        corners = self._end_draw()
        if len(corners) < 3:
            self.status.set("A keep-out zone needs at least 3 corners." if kind == "keepout"
                            else "An area needs at least 3 corners.")
            self.redraw()
            return
        latlon = [self.frame_geo.to_latlon(x, y) for x, y in corners]
        if kind == "keepout":
            self.model.add_keepout(latlon)
        else:
            self.model.set_area(latlon)
        self.plan()

    def cancel_draw(self) -> None:
        if self.draw_mode:
            self._end_draw()
            self.status.set("Drawing cancelled.")
            self.redraw()

    def export(self, kind: str) -> None:
        if self.model.plan is None:
            messagebox.showinfo("Nothing to export", "Plan a survey first.")
            return
        ext = {"geojson": ".geojson", "plan": ".plan", "svg": ".svg"}[kind]
        path = filedialog.asksaveasfilename(title="Export", defaultextension=ext,
                                            initialfile=f"survey{ext}")
        if not path:
            return
        try:
            if kind == "geojson":
                self.model.export_geojson(path)
                written = [path]
            elif kind == "svg":
                self.model.export_svg(path)
                written = [path]
            else:
                written = self.model.export_plans(path)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Export failed", str(exc))
            return
        names = ", ".join(Path(w).name for w in written)
        self.status.set(f"Exported {names}.")
        if kind == "plan":
            messagebox.showinfo(
                "Exported",
                "The plan contains survey waypoints only. Add takeoff, return-to-launch and "
                "failsafes in your ground station and review every waypoint before flying.")

    def about(self) -> None:
        messagebox.showinfo(
            "About SweepSAR",
            f"SweepSAR {__version__}\nSearch-and-rescue survey planner.\n\n{SAFETY}\n\n"
            "https://github.com/Arisudan/sweepsar")

    # ---- canvas events ---------------------------------------------------
    def _on_resize(self, e: tk.Event) -> None:
        self.view.width, self.view.height = e.width, e.height
        self.redraw()

    def _on_click(self, e: tk.Event) -> None:
        if self.draw_mode:
            self.draft.append(self.view.to_world(e.x, e.y))
            self.redraw()

    def _pan_start(self, e: tk.Event) -> None:
        self._pan_last = (e.x, e.y)

    def _pan_move(self, e: tk.Event) -> None:
        if self._pan_last:
            self.view.pan(e.x - self._pan_last[0], e.y - self._pan_last[1])
            self._pan_last = (e.x, e.y)
            self.redraw()

    def _zoom(self, e: tk.Event, factor: float) -> None:
        self.view.zoom_at(e.x, e.y, factor)
        self.redraw()

    def _wheel(self, e: tk.Event) -> None:
        self._zoom(e, 1.15 if e.delta > 0 else 1 / 1.15)

    # ---- drawing -----------------------------------------------------------
    def redraw(self) -> None:
        c, v = self.canvas, self.view
        c.delete("all")
        w, h = v.width, v.height
        step = _nice(120 / v.scale)  # grid every ~120 px
        x0, y1 = v.to_world(0, 0)
        x1, y0 = v.to_world(w, h)
        gx = math.floor(x0 / step) * step
        while gx <= x1:
            px = v.to_canvas(gx, 0)[0]
            c.create_line(px, 0, px, h, fill=GRID)
            gx += step
        gy = math.floor(y0 / step) * step
        while gy <= y1:
            py = v.to_canvas(0, gy)[1]
            c.create_line(0, py, w, py, fill=GRID)
            gy += step

        area = [self.frame_geo.to_xy(*p) for p in self.model.area]
        if len(area) >= 3:
            flat = [q for p in area for q in v.to_canvas(*p)]
            c.create_polygon(flat, fill="#12383b", outline=TEAL, width=2)
        plan = self.model.plan
        for i, ring in enumerate(self.model.holes):
            flat = [q for p in ring for q in v.to_canvas(*self.frame_geo.to_xy(*p))]
            if plan and i < len(plan.holes_buffered):
                grown = [q for p in plan.holes_buffered[i] for q in v.to_canvas(*self.frame_geo.to_xy(*p))]
                c.create_polygon(grown, fill="", outline=KEEPOUT, dash=(4, 4))
            c.create_polygon(flat, fill="#3b1d2c", outline=KEEPOUT, width=2)
        if self.draft:
            pts = [q for p in self.draft for q in v.to_canvas(*p)]
            if len(self.draft) > 1:
                c.create_line(pts, fill=TEAL, width=2)
            for p in self.draft:
                x, y = v.to_canvas(*p)
                c.create_oval(x - 4, y - 4, x + 4, y + 4, fill=TEAL, outline=BG)

        if plan:
            groups = [s.waypoints for s in self.model.sorties] if self.model.sorties and len(self.model.sorties) > 1 \
                else [plan.waypoints]
            for i, g in enumerate(groups):
                pts = [q for p in g for q in v.to_canvas(*self.frame_geo.to_xy(*p))]
                c.create_line(pts, fill=PALETTE[i % len(PALETTE)], width=2, capstyle="round", joinstyle="round")
            sx, sy = v.to_canvas(*self.frame_geo.to_xy(*groups[0][0]))
            ex, ey = v.to_canvas(*self.frame_geo.to_xy(*groups[-1][-1]))
            for (x, y), col, label in (((sx, sy), "#34d399", "START"), ((ex, ey), "#f87171", "END")):
                c.create_oval(x - 6, y - 6, x + 6, y + 6, fill=col, outline=BG, width=2)
                c.create_text(x + 12, y, text=label, fill=INK, anchor="w", font=("TkDefaultFont", 9, "bold"))
        elif not area and not self.draft:
            c.create_text(w / 2, h / 2, fill=MUTED, font=("TkDefaultFont", 14),
                          text="Open a GeoJSON/KML area or click Draw area")

        bar_m = _nice(v.width / v.scale / 6)
        bx, by = 24, h - 24
        c.create_line(bx, by, bx + bar_m * v.scale, by, fill=INK, width=3)
        c.create_text(bx + bar_m * v.scale + 8, by, text=f"{bar_m:g} m" if bar_m < 1000 else f"{bar_m / 1000:g} km",
                      fill=MUTED, anchor="w")
        c.create_text(w - 24, 24, text="N", fill=INK, font=("TkDefaultFont", 11, "bold"))
        c.create_line(w - 24, 56, w - 24, 34, fill=INK, width=2, arrow="last")


def main() -> int:
    try:
        app = App()
    except tk.TclError as exc:
        print(f"error: cannot open a display ({exc}). SweepSAR needs a desktop session.")
        return 2
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
