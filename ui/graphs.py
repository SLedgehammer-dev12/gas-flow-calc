from constants import BAR_TO_PA
from translations import t
from theme_colors import resolve_colors
from format_utils import safe_number
from ui.view_3d import style_mpl_toolbar


def clear_graphs(container):
    """Clear any previously rendered 2D charts and free Figure resources."""
    _cleanup_previous_figure(container)


def _cleanup_previous_figure(container):
    prev_fig = getattr(container, "_active_fig", None)
    if prev_fig is not None:
        try:
            prev_fig.clear()
        except Exception:
            pass
        container._active_fig = None
    for widget in container.winfo_children():
        widget.destroy()


def show_graphs(container, result, app=None):
    """Hesaplama sonuçları için grafikleri sağlanan container içine çizer."""
    if not result:
        if app:
            app.log_message("Grafikler: Hesaplama sonucu bulunamadi.", level="WARNING")
        _cleanup_previous_figure(container)
        return

    try:
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
    except ImportError:
        _cleanup_previous_figure(container)
        if app:
            app.log_message("Grafikler: matplotlib kullanilamiyor, grafikler devre disi.", level="WARNING")
        return

    data = result.get('profile_data')
    if not data or len(data.get('distance', [])) == 0:
        if app:
            app.log_message("Grafikler: Profil verisi bulunamadi, grafik cizilemiyor.", level="WARNING")
        _cleanup_previous_figure(container)
        return

    _cleanup_previous_figure(container)

    theme = getattr(app, "current_theme", "light") if app else "light"
    colors = resolve_colors(theme)

    if theme == "dark":
        grid_color = "#2c2c38"
        line1_color = colors["accent"]
        line2_color = colors.get("accent2", "#b388ff")
    elif theme == "contrast":
        grid_color = "#ffffff"
        line1_color = "#ffff00"
        line2_color = "#00ffff"
    else:
        grid_color = "#e0e0e0"
        line1_color = "blue"
        line2_color = "red"

    card_color = colors["card_bg"]
    bg_color = colors["bg"]
    text_color = colors["txt_dark"]

    # Figür oluştur (pyplot/MacOSX backend çakışmasını önlemek için OO Figure API)
    fig = Figure(figsize=(6, 5))
    ax1 = fig.add_subplot(2, 1, 1)
    ax2 = fig.add_subplot(2, 1, 2, sharex=ax1)
    
    # Arka plan renklerini ayarla
    fig.patch.set_facecolor(bg_color)
    
    # Profil verileri
    dist = [safe_number(d, 0.0) or 0.0 for d in data.get('distance', [])]
    press = [(safe_number(p, 0.0) or 0.0) / BAR_TO_PA for p in data.get('pressure', [])]  # bar
    vel = [safe_number(v, 0.0) or 0.0 for v in data.get('velocity', [])]  # m/s
    n = min(len(dist), len(press), len(vel))
    if n == 0:
        _cleanup_previous_figure(container)
        return
    dist, press, vel = dist[:n], press[:n], vel[:n]
    pt_marker = "o" if (n == 1 or max(dist) == min(dist)) else None

    # Basınç Grafiği
    ax1.set_facecolor(card_color)
    ax1.plot(dist, press, color=line1_color, linewidth=2, marker=pt_marker)
    ax1.set_ylabel(t("chart_pressure"), color=line1_color)
    ax1.tick_params(axis='y', labelcolor=line1_color, colors=text_color)
    ax1.tick_params(axis='x', colors=text_color)
    ax1.grid(True, linestyle='--', alpha=0.7, color=grid_color)
    ax1.set_title(t("chart_pressure_profile"), color=text_color)
    for spine in ax1.spines.values():
        spine.set_color(grid_color)

    # Hız Grafiği
    ax2.set_facecolor(card_color)
    ax2.plot(dist, vel, color=line2_color, linewidth=2, marker=pt_marker)
    ax2.set_xlabel(t("chart_distance"), color=text_color)
    ax2.set_ylabel(t("chart_velocity"), color=line2_color)
    ax2.tick_params(axis='y', labelcolor=line2_color, colors=text_color)
    ax2.tick_params(axis='x', colors=text_color)
    ax2.grid(True, linestyle='--', alpha=0.7, color=grid_color)
    ax2.set_title(t("chart_velocity_profile"), color=text_color)
    for spine in ax2.spines.values():
        spine.set_color(grid_color)

    fig.tight_layout()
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
        container._active_fig = fig
    except Exception as e:
        fig.clear()
        if app:
            app.log_message(f"Grafikler: Canvas olusturma hatasi: {e}", level="ERROR")
        return
