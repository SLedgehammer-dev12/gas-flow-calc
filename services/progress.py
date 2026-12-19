import time
from translations import t
from theme_colors import THEMES

try:
    from theme_manager import FONT_FAMILY
except ImportError:  # pragma: no cover
    FONT_FAMILY = "Segoe UI"


class ProgressService:
    def __init__(self, app):
        self.app = app
        self.is_calculating = False
        self.progress_value = 0
        self._calc_start_time = 0
        self._anim_after_id = None

    def _get_colors(self):
        colors = getattr(self.app, "_colors", None)
        if isinstance(colors, dict) and colors:
            return colors
        theme_name = getattr(self.app, "current_theme", "light")
        if isinstance(theme_name, str) and theme_name in THEMES:
            return THEMES[theme_name]
        return THEMES["light"]

    def _get_font_family(self):
        ff = getattr(self.app, "font_family", FONT_FAMILY)
        return ff if isinstance(ff, str) and ff else FONT_FAMILY

    def _format_progress_text(self, pct):
        tmpl = t("calculating_progress")
        try:
            if "{pct}" in tmpl:
                return tmpl.format(pct=int(pct))
            return f"{tmpl}{int(pct)}%"
        except Exception:
            return f"{int(pct)}%"

    def draw_progress_button(self, text, progress, idle=False):
        canvas = self.app.progress_canvas
        canvas.delete("all")
        raw_w = canvas.winfo_width()
        raw_h = canvas.winfo_height()
        width = raw_w if isinstance(raw_w, (int, float)) and raw_w > 0 else 400
        height = raw_h if isinstance(raw_h, (int, float)) and raw_h > 0 else 50
        colors = self._get_colors()
        font_family = self._get_font_family()
        idle_fill = colors.get("success", "#28a745")
        track_fill = colors.get("progress_track", colors.get("border", "#6c757d"))
        fg_color = colors.get("accent_fg", "white")

        if idle:
            canvas.create_rectangle(0, 0, width, height, fill=idle_fill, outline="")
            canvas.create_text(width/2, height/2, text=text,
                             font=(font_family, 12, "bold"), fill=fg_color)
        else:
            canvas.create_rectangle(0, 0, width, height, fill=track_fill, outline="")
            progress_width = (progress / 100) * width
            if progress_width > 0:
                canvas.create_rectangle(0, 0, progress_width, height, fill=idle_fill, outline="")
            canvas.create_text(width/2, height/2, text=text,
                             font=(font_family, 12, "bold"), fill=fg_color)

    def on_progress_hover(self, event):
        if not self.is_calculating:
            self.app.progress_canvas.config(cursor="hand2")
            self._hover_draw()

    def on_progress_leave(self, event):
        if not self.is_calculating:
            self.draw_progress_button(t("btn_calculate"), 0, idle=True)

    def on_progress_resize(self, event):
        if not self.is_calculating:
            self.draw_progress_button(t("btn_calculate"), 0, idle=True)
        else:
            text = self._format_progress_text(self.progress_value)
            self.draw_progress_button(text, self.progress_value, idle=False)

    def _hover_draw(self):
        canvas = self.app.progress_canvas
        raw_w = canvas.winfo_width()
        raw_h = canvas.winfo_height()
        width = raw_w if isinstance(raw_w, (int, float)) and raw_w > 0 else 400
        height = raw_h if isinstance(raw_h, (int, float)) and raw_h > 0 else 50
        colors = self._get_colors()
        font_family = self._get_font_family()
        hover_fill = colors.get("success_hover", "#2dbe50")
        fg_color = colors.get("accent_fg", "white")
        canvas.delete("all")
        canvas.create_rectangle(0, 0, width, height, fill=hover_fill, outline="")
        canvas.create_text(width/2, height/2, text=t("btn_calculate"),
                          font=(font_family, 12, "bold"), fill=fg_color)

    def update(self, value, status_text=None):
        self.progress_value = min(100, max(0, value))
        text = status_text or self._format_progress_text(self.progress_value)
        try:
            self.draw_progress_button(text, self.progress_value, idle=False)
            self.app.progress_canvas.update_idletasks()
        except Exception:
            pass

    def reset(self):
        self.is_calculating = False
        self.progress_value = 0
        if self._anim_after_id is not None:
            try:
                self.app.root.after_cancel(self._anim_after_id)
            except Exception:
                pass
            self._anim_after_id = None
        try:
            self.draw_progress_button(t("btn_calculate"), 0, idle=True)
            self.app.progress_canvas.config(cursor="hand2")
        except Exception:
            pass

    def start_animation(self):
        self._anim_after_id = None
        if not self.is_calculating:
            return
        pv = self.progress_value
        if pv < 90:
            increment = max(1, (90 - pv) / 20)
            self.progress_value = min(90, pv + increment)
            self.update(self.progress_value)
        if self.is_calculating and self.progress_value < 90:
            try:
                self._anim_after_id = self.app.root.after(100, self.start_animation)
            except Exception:
                self._anim_after_id = None

    def mark_start(self):
        self._calc_start_time = time.time()

    def get_elapsed_ms(self):
        if not self._calc_start_time:
            return 0
        return int((time.time() - self._calc_start_time) * 1000)
