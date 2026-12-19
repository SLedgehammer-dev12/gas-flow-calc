"""Interactive 3D pipeline visualization using Matplotlib 3D (zero extra dependencies).

Renders a true 3D cylindrical pipe mesh along the pipeline length, color-mapped by
Pressure (bar) or Velocity (m/s), with inlet/outlet flanges, flow direction arrow,
two-phase transition marker, camera presets (Isometric, Side, Top), and full
Light / Dark / High-Contrast theme support.
"""

import math
import tkinter as tk
from tkinter import ttk

from constants import BAR_TO_PA
from format_utils import safe_number
from theme_colors import resolve_colors
from translations import t
from ui.widgets import ValidationHelper


def style_mpl_toolbar(toolbar, theme="light"):
    """Apply Light/Dark/High-Contrast styling to Matplotlib NavigationToolbar2Tk."""
    if toolbar is None:
        return
    colors = resolve_colors(theme)
    bg = colors["bg"]
    fg = colors["txt_dark"]
    # Matplotlib toolbar icons are black monochrome PNGs; keep button surface light enough for icon visibility
    btn_bg = "#e8eaf6" if theme == "light" else ("#cfd8dc" if theme == "dark" else "#ffffff")
    try:
        toolbar.config(background=bg)
    except Exception:
        pass
    for child in toolbar.winfo_children():
        try:
            cls = child.winfo_class()
            if cls in ("Button", "Checkbutton"):
                child.config(background=btn_bg, activebackground=colors["accent_light"])
            elif cls == "Label":
                child.config(background=bg, foreground=fg)
            else:
                child.config(background=bg)
        except Exception:
            pass


def _cleanup_container(container):
    prev_fig = getattr(container, "_active_3d_fig", None)
    if prev_fig is not None:
        try:
            prev_fig.clear()
        except Exception:
            pass
        container._active_3d_fig = None
    container._active_3d_ax = None
    for widget in container.winfo_children():
        widget.destroy()


def clear_3d_pipeline(container):
    """Clear the 3D view container and show the empty-state hint label."""
    _cleanup_container(container)
    ttk.Label(container, text=t("view3d_no_data"), style="Hint.TLabel").pack(expand=True)


def _extract_pipe_od_mm(result, app=None):
    pipe = (result or {}).get("selected_pipe")
    if isinstance(pipe, dict) and pipe.get("OD_mm") is not None:
        od_val = safe_number(pipe.get("OD_mm"), None)
        if od_val and od_val > 0:
            return od_val

    if app is not None:
        snap = getattr(app, "_active_ui_state", None)
        if isinstance(snap, dict):
            snap_d = ValidationHelper.parse_float(snap.get("diam_val"), None)
            if snap_d and snap_d > 0:
                return snap_d
        if hasattr(app, "diam_var"):
            var = app.diam_var
            raw = None
            try:
                raw = var.get()
            except tk.TclError:
                try:
                    raw = var._tk.globalgetvar(var._name)
                except Exception:
                    raw = None
            except Exception:
                raw = None
            parsed = ValidationHelper.parse_float(raw, None)
            if parsed and parsed > 0:
                return parsed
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
    if n == 0:
        return None, None
    if n == 1:
        x_arr = np.linspace(dist[0], dist[0] + 1.0, 21)
        p_arr = np.full(21, press[0], dtype=float)
        v_arr = np.full(21, vel[0], dtype=float)
    else:
        dist, press, vel = dist[:n], press[:n], vel[:n]
        x_raw = np.array(dist, dtype=float)
        p_raw = np.array(press, dtype=float)
        v_raw = np.array(vel, dtype=float)
        if x_raw[-1] <= x_raw[0]:
            # Zero-span axial profile (e.g., L=0): expand onto synthetic display span [x0, x0+1]
            x_arr = np.linspace(x_raw[0], x_raw[0] + 1.0, 21)
            p_arr = np.linspace(p_raw[0], p_raw[-1], 21)
            v_arr = np.linspace(v_raw[0], v_raw[-1], 21)
        elif len(x_raw) < 20:
            # Resample short profiles to at least 20 axial segments so gradients render smoothly
            x_arr = np.linspace(x_raw[0], x_raw[-1], 21)
            p_arr = np.interp(x_arr, x_raw, p_raw)
            v_arr = np.interp(x_arr, x_raw, v_raw)
        else:
            x_arr, p_arr, v_arr = x_raw, p_raw, v_raw

    colors = resolve_colors(theme)
    bg_color = colors["bg"]
    card_color = colors["card_bg"]
    text_color = colors["txt_dark"]
    accent = colors["accent"]
    grid_color = "#323244" if theme == "dark" else ("#666666" if theme == "contrast" else "#d0d7de")

    od_mm = _extract_pipe_od_mm(result, app=app)
    radius_mm = max(10.0, od_mm / 2.0)

    theta = np.linspace(0.0, 2.0 * math.pi, 32)
    X, THETA = np.meshgrid(x_arr, theta)
    Y = radius_mm * np.cos(THETA)
    Z = radius_mm * np.sin(THETA)

    values = p_arr if metric == "pressure" else v_arr
    # Use quad-midpoint values matching (len(theta)-1, len(x_arr)-1) surface faces so outlet values[-1] are included
    seg_vals = 0.5 * (values[:-1] + values[1:])
    val_grid = np.tile(seg_vals, (len(theta) - 1, 1))
    vmin, vmax = float(np.min(values)), float(np.max(values))
    if abs(vmax - vmin) < 1e-9:
        vmin = max(0.0, vmin - 0.5)
        vmax += 0.5

    cmap_name = "coolwarm_r" if metric == "pressure" else "plasma"
    cmap = matplotlib.colormaps[cmap_name] if hasattr(matplotlib, "colormaps") else cm.get_cmap(cmap_name)
    norm = Normalize(vmin=vmin, vmax=vmax)
    facecolors = cmap(norm(val_grid))

    fig = Figure(figsize=(6.4, 4.8))
    fig.patch.set_facecolor(bg_color)
    ax = fig.add_subplot(111, projection="3d")
    ax.set_facecolor(card_color)

    # 3D Pipe cylinder surface (shade=False preserves exact colorbar-to-surface mapping)
    ax.plot_surface(
        X, Y, Z,
        facecolors=facecolors,
        rstride=1,
        cstride=1,
        linewidth=0.0,
        antialiased=True,
        shade=False,
        alpha=0.95,
    )

    # Inlet & Outlet flange rings (1.35x OD)
    flange_r = radius_mm * 1.35
    fy = flange_r * np.cos(theta)
    fz = flange_r * np.sin(theta)
    flange_col = colors["success"] if theme != "contrast" else "#00ff00"
    out_col = colors["warn"] if theme != "contrast" else "#ffff00"
    ax.plot(np.full_like(theta, x_arr[0]), fy, fz, color=flange_col, linewidth=2.5)
    ax.plot(np.full_like(theta, x_arr[-1]), fy, fz, color=out_col, linewidth=2.5)

    # Optional two-phase transition ring marker
    phase_info = (result or {}).get("phase_info") or {}
    trans_m = (result or {}).get("transition_to_two_phase_m")
    if trans_m is None:
        trans_m = phase_info.get("transition_to_two_phase_m")
    if trans_m is not None and x_arr[0] <= trans_m <= x_arr[-1]:
        ax.plot(np.full_like(theta, float(trans_m)), fy * 1.05, fz * 1.05, color="#ff5252", linewidth=2.2, linestyle="--")
        label_x = float(trans_m) + (0.04 * max(1.0, float(x_arr[-1] - x_arr[0])) if abs(trans_m - x_arr[0]) < 1e-6 else 0.0)
        ax.text(label_x, radius_mm * 1.15, radius_mm * 1.25, f"{float(trans_m):.1f} m", color="#ff5252", fontsize=7, fontweight="bold")

    # Scale-invariant 3D flow arrow above pipe (both X-Y and X-Z barbs for Side/Top views)
    span_x = max(1.0, float(x_arr[-1] - x_arr[0]))
    arrow_z = radius_mm * 1.60
    ax_start = x_arr[0] + 0.18 * span_x
    ax_end = x_arr[0] + 0.82 * span_x
    head_dx = 0.06 * span_x
    head_dy = 0.32 * radius_mm
    ax.plot([ax_start, ax_end], [0.0, 0.0], [arrow_z, arrow_z], color=accent, linewidth=2.2)
    ax.plot([ax_end - head_dx, ax_end], [head_dy, 0.0], [arrow_z, arrow_z], color=accent, linewidth=2.2)
    ax.plot([ax_end - head_dx, ax_end], [-head_dy, 0.0], [arrow_z, arrow_z], color=accent, linewidth=2.2)
    ax.plot([ax_end - head_dx, ax_end], [0.0, 0.0], [arrow_z + head_dy, arrow_z], color=accent, linewidth=2.2)
    ax.plot([ax_end - head_dx, ax_end], [0.0, 0.0], [arrow_z - head_dy, arrow_z], color=accent, linewidth=2.2)

    # Inlet / Outlet 3D annotations offset in Y/Z with background box so Top View never occludes text
    inlet_lbl = f"{t('view3d_inlet')}\n{p_arr[0]:.2f} bar\n{v_arr[0]:.1f} m/s"
    outlet_lbl = f"{t('view3d_outlet')}\n{p_arr[-1]:.2f} bar\n{v_arr[-1]:.1f} m/s"
    bbox_in = dict(boxstyle="round,pad=0.25", facecolor=card_color, edgecolor=flange_col, alpha=0.88)
    bbox_out = dict(boxstyle="round,pad=0.25", facecolor=card_color, edgecolor=out_col, alpha=0.88)
    ax.text(x_arr[0], -radius_mm * 1.35, -radius_mm * 1.60, inlet_lbl, color=flange_col, fontsize=8, ha="center", fontweight="bold", bbox=bbox_in)
    ax.text(x_arr[-1], -radius_mm * 1.35, -radius_mm * 1.60, outlet_lbl, color=out_col, fontsize=8, ha="center", fontweight="bold", bbox=bbox_out)

    # Colorbar
    mappable = cm.ScalarMappable(norm=norm, cmap=cmap)
    mappable.set_array(values)
    cbar = fig.colorbar(mappable, ax=ax, shrink=0.68, pad=0.10, aspect=18)
    cbar_label = t("view3d_metric_pressure") if metric == "pressure" else t("view3d_metric_velocity")
    cbar.set_label(cbar_label, color=text_color, fontsize=9)
    cbar.ax.yaxis.set_tick_params(color=text_color, labelcolor=text_color)
    try:
        cbar.outline.set_edgecolor(grid_color)
    except Exception:
        pass

    # Axes styling & proportional pipe box aspect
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
    try:
        ax.set_box_aspect((2.6, 1.0, 1.0))
    except Exception:
        pass
    ax.tick_params(colors=text_color, labelsize=7)
    ax.view_init(elev=elev, azim=azim)

    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        try:
            axis.pane.set_facecolor(card_color)
            axis.pane.set_edgecolor(grid_color)
            axis.line.set_color(grid_color)
            axis._axinfo["grid"]["color"] = grid_color
        except Exception:
            pass

    fig.subplots_adjust(left=0.04, right=0.86, top=0.90, bottom=0.08)
    return fig, ax


def show_3d_pipeline(container, result, app=None, metric=None):
    """Render interactive 3D pipeline view inside the given Tkinter container."""
    prev_ax = getattr(container, "_active_3d_ax", None)
    elev = getattr(prev_ax, "elev", 24) if prev_ax is not None else 24
    azim = getattr(prev_ax, "azim", -58) if prev_ax is not None else -58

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

    fig, ax = build_3d_pipeline_figure(result, metric=active_metric, theme=theme, app=app, elev=elev, azim=azim)
    if fig is None:
        ttk.Label(container, text=t("view3d_no_data"), style="Hint.TLabel").pack(expand=True)
        return

    # Top control bar: Metric toggle + Camera presets (packed cleanly in 2 rows if needed)
    ctrl = ttk.Frame(container)
    ctrl.pack(fill="x", padx=4, pady=(2, 4))

    ttk.Label(ctrl, text=t("view3d_color_by")).pack(side="left", padx=(2, 4))
    metric_var = tk.StringVar(master=container, value=active_metric)

    def _on_metric_change():
        show_3d_pipeline(container, result, app=app, metric=metric_var.get())

    ttk.Radiobutton(
        ctrl, text=t("view3d_metric_pressure"), variable=metric_var,
        value="pressure", command=_on_metric_change,
    ).pack(side="left", padx=2)
    ttk.Radiobutton(
        ctrl, text=t("view3d_metric_velocity"), variable=metric_var,
        value="velocity", command=_on_metric_change,
    ).pack(side="left", padx=2)

    try:
        canvas = FigureCanvasTkAgg(fig, master=container)
        try:
            toolbar = NavigationToolbar2Tk(canvas, container, pack_toolbar=False)
            toolbar.update()
            style_mpl_toolbar(toolbar, theme)
            toolbar.pack(side="bottom", fill="x")
        except Exception:
            pass
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

        def _set_cam(new_elev, new_azim):
            ax.view_init(elev=new_elev, azim=new_azim)
            canvas.draw_idle()

        ttk.Button(ctrl, text=t("view3d_cam_top"), command=lambda: _set_cam(88, -90)).pack(side="right", padx=2)
        ttk.Button(ctrl, text=t("view3d_cam_side"), command=lambda: _set_cam(5, -90)).pack(side="right", padx=2)
        ttk.Button(ctrl, text=t("view3d_cam_iso"), command=lambda: _set_cam(24, -58)).pack(side="right", padx=2)

        container._active_3d_fig = fig
        container._active_3d_ax = ax
    except Exception as e:
        fig.clear()
        _cleanup_container(container)
        ttk.Label(container, text=t("view3d_no_data"), style="Hint.TLabel").pack(expand=True)
        if app:
            app.log_message(f"3D gorunum canvas hatasi: {e}", level="ERROR")
