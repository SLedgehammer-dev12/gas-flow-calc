"""Interactive 3D pipeline visualization using Matplotlib 3D (zero extra dependencies).

Renders a true 3D cylindrical pipe mesh along the pipeline length, color-mapped by
Pressure (bar) or Velocity (m/s), with inlet/outlet flanges, flow direction arrow,
camera presets (Isometric, Side, Top), and full Light / Dark / High-Contrast theme support.
"""

import math
import tkinter as tk
from tkinter import ttk

from constants import BAR_TO_PA
from format_utils import safe_number
from theme_colors import resolve_colors
from translations import t


def _cleanup_container(container):
    prev_fig = getattr(container, "_active_3d_fig", None)
    if prev_fig is not None:
        try:
            prev_fig.clear()
        except Exception:
            pass
        container._active_3d_fig = None
    for widget in container.winfo_children():
        widget.destroy()


def _extract_pipe_od_mm(result, app=None):
    pipe = (result or {}).get("selected_pipe")
    if isinstance(pipe, dict) and pipe.get("OD_mm"):
        return float(pipe["OD_mm"])
    if app is not None and hasattr(app, "diam_var"):
        try:
            val = float(app.diam_var.get())
            if val > 0:
                return val
        except Exception:
            pass
    return 150.0


def build_3d_pipeline_figure(result, metric="pressure", theme="light", app=None, elev=24, azim=-58):
    """Build and return (fig, ax) for the 3D cylindrical pipeline profile."""
    import matplotlib
    import numpy as np
    from matplotlib import cm
    from matplotlib.colors import Normalize
    from matplotlib.figure import Figure

    data = (result or {}).get("profile_data") or {}
    dist = [safe_number(d, 0.0) or 0.0 for d in data.get("distance", [])]
    press = [(safe_number(p, 0.0) or 0.0) / BAR_TO_PA for p in data.get("pressure", [])]
    vel = [safe_number(v, 0.0) or 0.0 for v in data.get("velocity", [])]
    n = min(len(dist), len(press), len(vel))
    if n < 2:
        # Ensure at least 2 points along X so a 3D pipe segment can still be rendered
        if n == 1:
            dist = [dist[0], dist[0] + 1.0]
            press = [press[0], press[0]]
            vel = [vel[0], vel[0]]
            n = 2
        else:
            return None, None
    else:
        dist, press, vel = dist[:n], press[:n], vel[:n]

    colors = resolve_colors(theme)
    bg_color = colors["bg"]
    card_color = colors["card_bg"]
    text_color = colors["txt_dark"]
    accent = colors["accent"]
    grid_color = "#2c2c38" if theme == "dark" else ("#555555" if theme == "contrast" else "#d0d7de")

    od_mm = _extract_pipe_od_mm(result, app=app)
    radius_mm = max(10.0, od_mm / 2.0)

    x_arr = np.array(dist, dtype=float)
    theta = np.linspace(0.0, 2.0 * math.pi, 32)
    X, THETA = np.meshgrid(x_arr, theta)
    Y = radius_mm * np.cos(THETA)
    Z = radius_mm * np.sin(THETA)

    values = np.array(press if metric == "pressure" else vel, dtype=float)
    val_grid = np.tile(values, (len(theta), 1))
    vmin, vmax = float(np.min(values)), float(np.max(values))
    if abs(vmax - vmin) < 1e-9:
        vmin -= 0.5
        vmax += 0.5

    cmap_name = "coolwarm_r" if metric == "pressure" else "plasma"
    cmap = matplotlib.colormaps[cmap_name] if hasattr(matplotlib, "colormaps") else cm.get_cmap(cmap_name)
    norm = Normalize(vmin=vmin, vmax=vmax)
    facecolors = cmap(norm(val_grid))

    fig = Figure(figsize=(6.4, 4.8))
    fig.patch.set_facecolor(bg_color)
    ax = fig.add_subplot(111, projection="3d")
    ax.set_facecolor(card_color)

    # 3D Pipe cylinder surface
    ax.plot_surface(
        X, Y, Z,
        facecolors=facecolors,
        rstride=1,
        cstride=1,
        linewidth=0.0,
        antialiased=True,
        shade=True,
        alpha=0.94,
    )

    # Inlet & Outlet flange rings (1.35x OD)
    flange_r = radius_mm * 1.35
    fy = flange_r * np.cos(theta)
    fz = flange_r * np.sin(theta)
    flange_col = colors["success"] if theme != "contrast" else "#00ff00"
    out_col = colors["warn"] if theme != "contrast" else "#ffff00"
    ax.plot(np.full_like(theta, x_arr[0]), fy, fz, color=flange_col, linewidth=2.5)
    ax.plot(np.full_like(theta, x_arr[-1]), fy, fz, color=out_col, linewidth=2.5)

    # Centerline flow arrow above pipe
    span_x = max(1.0, float(x_arr[-1] - x_arr[0]))
    arrow_z = radius_mm * 1.65
    ax.quiver(
        x_arr[0] + 0.15 * span_x, 0.0, arrow_z,
        0.70 * span_x, 0.0, 0.0,
        color=accent,
        arrow_length_ratio=0.12,
        linewidth=2.0,
    )

    # Inlet / Outlet 3D annotations
    inlet_lbl = f"{t('view3d_inlet')}\n{press[0]:.2f} bar\n{vel[0]:.1f} m/s"
    outlet_lbl = f"{t('view3d_outlet')}\n{press[-1]:.2f} bar\n{vel[-1]:.1f} m/s"
    ax.text(x_arr[0], 0.0, -radius_mm * 1.85, inlet_lbl, color=flange_col, fontsize=8, ha="center", fontweight="bold")
    ax.text(x_arr[-1], 0.0, -radius_mm * 1.85, outlet_lbl, color=out_col, fontsize=8, ha="center", fontweight="bold")

    # Colorbar
    mappable = cm.ScalarMappable(norm=norm, cmap=cmap)
    mappable.set_array(values)
    cbar = fig.colorbar(mappable, ax=ax, shrink=0.68, pad=0.10, aspect=18)
    cbar_label = t("view3d_metric_pressure") if metric == "pressure" else t("view3d_metric_velocity")
    cbar.set_label(cbar_label, color=text_color, fontsize=9)
    cbar.ax.yaxis.set_tick_params(color=text_color, labelcolor=text_color)

    # Axes styling
    pipe_info = ""
    sel = (result or {}).get("selected_pipe")
    if isinstance(sel, dict) and sel.get("nominal"):
        pipe_info = f" — NPS {sel['nominal']}\" Sch {sel.get('schedule', '')} (OD {od_mm:.1f} mm)"
    else:
        pipe_info = f" — OD {od_mm:.1f} mm"
    ax.set_title(f"{t('view3d_title')}{pipe_info}", color=text_color, fontsize=10, fontweight="bold", pad=10)
    ax.set_xlabel(t("view3d_distance_axis"), color=text_color, fontsize=8, labelpad=6)
    ax.set_ylabel(t("view3d_radial_axis"), color=text_color, fontsize=8, labelpad=4)
    ax.set_zlabel(t("view3d_radial_axis"), color=text_color, fontsize=8, labelpad=4)
    ax.set_ylim(-radius_mm * 2.2, radius_mm * 2.2)
    ax.set_zlim(-radius_mm * 2.2, radius_mm * 2.2)
    ax.tick_params(colors=text_color, labelsize=7)
    ax.view_init(elev=elev, azim=azim)

    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        try:
            axis.pane.set_facecolor(card_color)
            axis.pane.set_edgecolor(grid_color)
        except Exception:
            pass

    fig.tight_layout()
    return fig, ax


def show_3d_pipeline(container, result, app=None, metric=None):
    """Render interactive 3D pipeline view inside the given Tkinter container."""
    _cleanup_container(container)

    if not result or not (result.get("profile_data") or {}).get("distance"):
        ttk.Label(container, text=t("view3d_no_data"), style="Hint.TLabel").pack(expand=True)
        return

    try:
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
    except ImportError:
        if app:
            app.log_message("3D View: matplotlib unavailable.", level="WARNING")
        return

    theme = getattr(app, "current_theme", "light") if app else "light"
    active_metric = metric or getattr(container, "_view3d_metric", "pressure")
    container._view3d_metric = active_metric

    # Top control bar: Metric toggle + Camera presets
    ctrl = ttk.Frame(container)
    ctrl.pack(fill="x", padx=4, pady=(2, 4))

    ttk.Label(ctrl, text=t("view3d_color_by")).pack(side="left", padx=(2, 6))
    metric_var = tk.StringVar(value=active_metric)

    def _on_metric_change():
        show_3d_pipeline(container, result, app=app, metric=metric_var.get())

    ttk.Radiobutton(
        ctrl, text=t("view3d_metric_pressure"), variable=metric_var,
        value="pressure", command=_on_metric_change,
    ).pack(side="left", padx=4)
    ttk.Radiobutton(
        ctrl, text=t("view3d_metric_velocity"), variable=metric_var,
        value="velocity", command=_on_metric_change,
    ).pack(side="left", padx=4)

    fig, ax = build_3d_pipeline_figure(result, metric=active_metric, theme=theme, app=app)
    if fig is None:
        ttk.Label(container, text=t("view3d_no_data"), style="Hint.TLabel").pack(expand=True)
        return

    try:
        canvas = FigureCanvasTkAgg(fig, master=container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

        def _set_cam(elev, azim):
            ax.view_init(elev=elev, azim=azim)
            canvas.draw_idle()

        ttk.Button(ctrl, text=t("view3d_cam_top"), width=8, command=lambda: _set_cam(88, -90)).pack(side="right", padx=2)
        ttk.Button(ctrl, text=t("view3d_cam_side"), width=8, command=lambda: _set_cam(5, -90)).pack(side="right", padx=2)
        ttk.Button(ctrl, text=t("view3d_cam_iso"), width=10, command=lambda: _set_cam(24, -58)).pack(side="right", padx=2)

        try:
            toolbar = NavigationToolbar2Tk(canvas, container, pack_toolbar=False)
            toolbar.update()
            toolbar.pack(side="bottom", fill="x")
        except Exception:
            pass

        container._active_3d_fig = fig
    except Exception as e:
        fig.clear()
        if app:
            app.log_message(f"3D gorunum canvas hatasi: {e}", level="ERROR")
