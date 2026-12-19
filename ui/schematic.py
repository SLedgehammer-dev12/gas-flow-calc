import tkinter as tk
from translations import t
from constants import convert_pressure_to_pa, BAR_TO_PA
from target_utils import (
    TARGET_PRESSURE_DROP,
    TARGET_MAX_LENGTH,
    TARGET_MIN_DIAMETER,
)
from ui.widgets import ValidationHelper
from theme_colors import get_theme_colors


class SchematicDrawer:
    def __init__(self, main_app):
        self.app = main_app
        self.font_family = getattr(main_app, "font_family", "Segoe UI")
        self._resize_after_id = None
        self._last_size = None

    def get_float_value(self, variable, default=0.0):
        try:
            val = variable.get()
        except tk.TclError:
            try:
                val = variable._tk.globalgetvar(variable._name)
            except Exception:
                return default
        except Exception:
            return default
        parsed = ValidationHelper.parse_float(val, default)
        return default if parsed is None else parsed

    def get_int_value(self, variable, default=0):
        try:
            val = variable.get()
        except tk.TclError:
            try:
                val = variable._tk.globalgetvar(variable._name)
            except Exception:
                return default
        except Exception:
            return default
        parsed = ValidationHelper.parse_int(val, default)
        return default if parsed is None else parsed

    # ──────────────────────────────────────────────
    # Yardımcı çizim metodları
    # ──────────────────────────────────────────────
    def _rounded_rect(self, canvas, x1, y1, x2, y2, r=10, **kwargs):
        """Canvas üzerinde iç dikiş çizgisi olmadan köşeleri yuvarlak dikdörtgen çizer."""
        fill = kwargs.get("fill", "")
        outline = kwargs.get("outline", "")
        width = kwargs.get("width", 1)
        if fill:
            canvas.create_arc(x1, y1, x1 + 2 * r, y1 + 2 * r, start=90, extent=90, style=tk.PIESLICE, fill=fill, outline="")
            canvas.create_arc(x2 - 2 * r, y1, x2, y1 + 2 * r, start=0, extent=90, style=tk.PIESLICE, fill=fill, outline="")
            canvas.create_arc(x1, y2 - 2 * r, x1 + 2 * r, y2, start=180, extent=90, style=tk.PIESLICE, fill=fill, outline="")
            canvas.create_arc(x2 - 2 * r, y2 - 2 * r, x2, y2, start=270, extent=90, style=tk.PIESLICE, fill=fill, outline="")
            canvas.create_rectangle(x1 + r, y1, x2 - r, y2, fill=fill, outline="")
            canvas.create_rectangle(x1, y1 + r, x2, y2 - r, fill=fill, outline="")
        if outline:
            canvas.create_arc(x1, y1, x1 + 2 * r, y1 + 2 * r, start=90, extent=90, style=tk.ARC, outline=outline, width=width)
            canvas.create_arc(x2 - 2 * r, y1, x2, y1 + 2 * r, start=0, extent=90, style=tk.ARC, outline=outline, width=width)
            canvas.create_arc(x1, y2 - 2 * r, x1 + 2 * r, y2, start=180, extent=90, style=tk.ARC, outline=outline, width=width)
            canvas.create_arc(x2 - 2 * r, y2 - 2 * r, x2, y2, start=270, extent=90, style=tk.ARC, outline=outline, width=width)
            canvas.create_line(x1 + r, y1, x2 - r, y1, fill=outline, width=width)
            canvas.create_line(x1 + r, y2, x2 - r, y2, fill=outline, width=width)
            canvas.create_line(x1, y1 + r, x1, y2 - r, fill=outline, width=width)
            canvas.create_line(x2, y1 + r, x2, y2 - r, fill=outline, width=width)

    def _info_card(self, canvas, cx, cy, title, value, unit="", color="#1976d2", bg="#e3f2fd",
                   title_font=None, val_font=None, width=110):
        """Başlık+değer bilgisi içeren düzgün bilgi kartı çizer."""
        if title_font is None:
            title_font = (self.font_family, 8)
        if val_font is None:
            val_font = (self.font_family, 10, "bold")
        hw = width // 2
        self._rounded_rect(canvas, cx-hw, cy-28, cx+hw, cy+10, r=6, fill=bg, outline=color, width=1)
        canvas.create_text(cx, cy-17, text=title, font=title_font, fill=color)
        canvas.create_text(cx, cy+0, text=f"{value} {unit}".strip(), font=val_font, fill=color)

    def _pipe_3d(self, canvas, x1, y, x2, half_h, fill, outline, dash=()):
        """Boru gövdesi (3 katmanlı, 3D etkisi verir)."""
        # Ana dikdörtgen
        kw = dict(fill=fill, outline=outline, width=2)
        if dash:
            kw['dash'] = dash
        canvas.create_rectangle(x1, y - half_h, x2, y + half_h, **kw)
        # Üst aydınlık şerit (highlight)
        canvas.create_rectangle(x1 + 3, y - half_h + 3, x2 - 3, y - half_h + 8,
                                 fill=self._lighten(fill), outline="")
        # Alt gölge şerit
        canvas.create_rectangle(x1 + 3, y + half_h - 8, x2 - 3, y + half_h - 3,
                                 fill=self._darken(fill), outline="")

    @staticmethod
    def _expand_hex(hex_color):
        if isinstance(hex_color, str) and len(hex_color) == 4 and hex_color.startswith("#"):
            return f"#{hex_color[1]*2}{hex_color[2]*2}{hex_color[3]*2}"
        return hex_color

    @staticmethod
    def _lighten(hex_color):
        """Rengi %40 açık yap (basit)."""
        try:
            hc = SchematicDrawer._expand_hex(hex_color)
            r = min(255, int(hc[1:3], 16) + 80)
            g = min(255, int(hc[3:5], 16) + 80)
            b = min(255, int(hc[5:7], 16) + 80)
            return f"#{r:02x}{g:02x}{b:02x}"
        except Exception:
            return hex_color

    @staticmethod
    def _darken(hex_color):
        """Rengi %30 koyu yap (basit)."""
        try:
            hc = SchematicDrawer._expand_hex(hex_color)
            r = max(0, int(hc[1:3], 16) - 50)
            g = max(0, int(hc[3:5], 16) - 50)
            b = max(0, int(hc[5:7], 16) - 50)
            return f"#{r:02x}{g:02x}{b:02x}"
        except Exception:
            return hex_color

    def _gradient_bar(self, canvas, x1, y1, x2, y2, pct, col_left="#1976d2", col_right="#d32f2f"):
        """Renk geçişli doluluk çubuğu (en fazla 24 blok dikdörtgen ile hızlı çizim)."""
        total_w = max(1.0, x2 - x1)
        fill_w = total_w * min(1.0, max(0.0, pct))
        steps = min(24, max(1, int(fill_w / 4)))
        seg_w = fill_w / steps
        cl = self._expand_hex(col_left)
        cr = self._expand_hex(col_right)
        r1, g1, b1 = int(cl[1:3], 16), int(cl[3:5], 16), int(cl[5:7], 16)
        r2, g2, b2 = int(cr[1:3], 16), int(cr[3:5], 16), int(cr[5:7], 16)
        for i in range(steps):
            t_val = i / max(1, steps - 1)
            r = int(r1 * (1 - t_val) + r2 * t_val)
            g = int(g1 * (1 - t_val) + g2 * t_val)
            b = int(b1 * (1 - t_val) + b2 * t_val)
            c = f"#{r:02x}{g:02x}{b:02x}"
            sx1 = x1 + i * seg_w
            sx2 = min(x1 + fill_w, sx1 + seg_w + 0.5)
            canvas.create_rectangle(sx1, y1, sx2, y2, fill=c, outline="")
        # Çerçeve
        canvas.create_rectangle(x1, y1, x2, y2, outline="#9e9e9e", fill="")

    # ──────────────────────────────────────────────
    # Ana çizim metodu
    # ──────────────────────────────────────────────
    def draw_schematic(self, event=None):
        """Hesaplama hedefine ve duruma göre interaktif sistem şeması çizer."""
        canvas = self.app.schematic_canvas
        if self._resize_after_id and hasattr(canvas, "after_cancel"):
            try:
                canvas.after_cancel(self._resize_after_id)
            except Exception:
                pass
            self._resize_after_id = None
        if event is not None:
            size = (getattr(event, "width", None), getattr(event, "height", None))
            if size == self._last_size:
                return
            self._last_size = size
            if hasattr(canvas, "after"):
                self._resize_after_id = canvas.after(45, self._render_schematic_now)
                return
        self._render_schematic_now()

    def _render_schematic_now(self):
        canvas = self.app.schematic_canvas
        try:
            if hasattr(canvas, "winfo_exists") and not canvas.winfo_exists():
                return
        except Exception:
            return
        canvas.delete("all")

        # Stile göre canvas arka planını güncelle
        theme = getattr(self.app, 'current_theme', 'light')
        theme_palette = get_theme_colors(theme)
        canvas.config(bg=theme_palette.get('card', '#ffffff'), highlightthickness=0)

        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w < 150 or h < 150:
            return

        target = self.app.calc_target.get()
        state  = getattr(self.app, 'schematic_state', 'pending')

        # ========== GEOMETRİ ==========
        mid_y      = h // 2 + 5
        card_w     = min(110, max(84, int(w * 0.22)))
        margin_x   = max(card_w + 14, int(w * 0.16))
        pipe_x1    = margin_x
        pipe_x2    = max(pipe_x1 + 80, w - margin_x)
        pipe_half  = 24

        # ========== RENK PALETLERİ & KART ARKA PLANLARI ==========
        if theme == "dark":
            grid_color = "#25252d"
            card_bg = {
                'known':   "#1a233d", 'result':  "#1b3320",
                'warning': "#33241b", 'error':   "#3d1b1b", 'neutral': "#25252d"
            }
            C = {
                'known':     theme_palette.get('accent', '#8c9eff'),
                'unknown':   theme_palette.get('err', '#e57373'),
                'result':    theme_palette.get('success', '#81c784'),
                'warning':   theme_palette.get('warn', '#ffb74d'),
                'text':      theme_palette.get('txt_dark', '#e2e2e9'),
                'subtext':   theme_palette.get('txt_mid', '#a5a5b2'),
                'pipe_ok':   "#2a3154", 'pipe_olok': theme_palette.get('accent', '#8c9eff'),
                'pipe_pnd':  "#3d2f1f", 'pipe_olpnd': theme_palette.get('warn', '#ffb74d'),
                'pipe_err':  "#4c1c1c", 'pipe_olerr': theme_palette.get('err', '#e57373'),
                'pipe_calc': "#1e351f", 'pipe_olcalc': theme_palette.get('success', '#81c784'),
            }
        elif theme == "contrast":
            grid_color = "#1c1c1c"
            card_bg = {
                'known': "#000000", 'result': "#000000", 'warning': "#000000",
                'error': "#000000", 'neutral': "#000000"
            }
            C = {
                'known': "#ffff00", 'unknown': "#ff0000", 'result': "#00ff00", 'warning': "#ffaa00",
                'text': "#ffffff", 'subtext': "#dddddd",
                'pipe_ok': "#333333", 'pipe_olok': "#ffffff", 'pipe_pnd': "#222222", 'pipe_olpnd': "#ffff00",
                'pipe_err': "#442222", 'pipe_olerr': "#ff0000", 'pipe_calc': "#223322", 'pipe_olcalc': "#00ff00",
            }
        else:
            grid_color = "#f7f7f7"
            card_bg = {
                'known': "#e3f2fd", 'result': "#e8f5e9", 'warning': "#fff3e0",
                'error': "#ffebee", 'neutral': "#f5f5f5"
            }
            C = {
                'known': "#1565c0", 'unknown': "#c62828", 'result': "#2e7d32",
                'warning': "#e65100", 'text': "#37474f", 'subtext': "#78909c",
                'pipe_ok': "#bbdefb", 'pipe_olok': "#1565c0",
                'pipe_pnd': "#fff3e0", 'pipe_olpnd': "#fb8c00",
                'pipe_err': "#ffcdd2", 'pipe_olerr': "#c62828",
                'pipe_calc': "#f1f8e9", 'pipe_olcalc': "#388e3c",
            }

        # ========== ARKAPLAN GRİDİ ==========
        for gx in range(0, w, 40):
            canvas.create_line(gx, 0, gx, h, fill=grid_color, width=1)
        for gy in range(0, h, 40):
            canvas.create_line(0, gy, w, gy, fill=grid_color, width=1)

        # ========== DURUM ROZET (Sağ Üst) ==========
        s_cfg = {
            'pending':    ("📝 " + t("schematic_pending"),    C['subtext'], card_bg['neutral']),
            'calculating':("⏳ " + t("schematic_calculating"), C['warning'], card_bg['warning']),
            'completed':  ("✅ " + t("schematic_completed"),   C['result'], card_bg['result']),
            'error':      ("❌ " + t("schematic_error"),       C['unknown'], card_bg['error']),
        }
        s_txt, s_fg, s_bg = s_cfg.get(state, s_cfg['pending'])
        self._rounded_rect(canvas, w-210, 6, w-6, 32, r=8, fill=s_bg, outline=s_fg, width=1)
        canvas.create_text(w-108, 19, text=s_txt, font=(self.font_family, 9, "bold"), fill=s_fg)
        if state == 'completed' and hasattr(self.app, 'last_calculation_time') and self.app.last_calculation_time:
            canvas.create_text(w-108, 40, text=f"🕐 {self.app.last_calculation_time}",
                               font=(self.font_family, 8), fill=C['subtext'])

        # ========== BAŞLIK SATIRI ==========
        title_map = {
            TARGET_PRESSURE_DROP: (t("schematic_title_pd"), "P_in · T · Q · L · D  →  P_out"),
            TARGET_MAX_LENGTH:    (t("schematic_title_ml"), "P_in · P_out · T · Q · D  →  L_max"),
            TARGET_MIN_DIAMETER:  (t("schematic_title_md"), "P_in · T · Q · V_max  →  D_min"),
        }
        t1, t2 = title_map.get(target, (target, ""))
        canvas.create_text(20, 18, text=t1, font=(self.font_family, 11, "bold"), fill=C['known'], anchor="w")
        canvas.create_text(20, 36, text=t2, font=(self.font_family, 8),          fill=C['subtext'],  anchor="w")

        # ========== BORU GÖSTERİMİ ==========
        pipe_colors = {
            'pending':    (C['pipe_pnd'],  C['pipe_olpnd']),
            'calculating':(C['pipe_pnd'],  C['pipe_olpnd']),
            'completed':  (C['pipe_ok'],   C['pipe_olok']),
            'error':      (C['pipe_err'],  C['pipe_olerr']),
        }
        if target == TARGET_MIN_DIAMETER and state == 'pending':
            p_fill, p_out_col = C['pipe_pnd'], C['pipe_olpnd']
            dash = (6, 4)
        elif target == TARGET_MAX_LENGTH and state in ('pending', 'calculating'):
            p_fill, p_out_col = C['pipe_ok'], C['pipe_olok']
            dash = ()
        else:
            p_fill, p_out_col = pipe_colors.get(state, (C['pipe_ok'], C['pipe_olok']))
            dash = ()

        self._pipe_3d(canvas, pipe_x1, mid_y, pipe_x2, pipe_half, p_fill, p_out_col, dash=dash)

        # ========== AKİŞ OKLARI ==========
        arr_col = C['result'] if state == 'completed' else C['known']
        # Sol ok
        canvas.create_line(10, mid_y, pipe_x1, mid_y, arrow=tk.LAST, width=3, fill=arr_col,
                           arrowshape=(10, 12, 5))
        canvas.create_text(pipe_x1 // 2, mid_y - 18, text=t("schematic_inlet"),
                           font=(self.font_family, 8, "bold"), fill=arr_col)
        # Sağ ok
        canvas.create_line(pipe_x2, mid_y, w-10, mid_y, arrow=tk.LAST, width=3, fill=arr_col,
                           arrowshape=(10, 12, 5))
        canvas.create_text(pipe_x2 + (w - pipe_x2) // 2, mid_y - 18, text=t("schematic_outlet"),
                           font=(self.font_family, 8, "bold"), fill=arr_col)

        # ========== GİRİŞ BİLGİ KARTI ==========
        try:
            p_in   = self.get_float_value(self.app.p_in_var, 0)
            t_val  = self.get_float_value(self.app.t_var, 25)
            q_val  = self.get_float_value(self.app.flow_var, 0)

            hw = card_w // 2
            card_x = max(hw + 4, pipe_x1 // 2)
            p_top_y = min(mid_y - 82, mid_y - pipe_half - 48)
            t_top_y = min(mid_y - 42, mid_y - pipe_half - 10)
            self._info_card(canvas, card_x, p_top_y,
                            title="P_in",
                            value=f"{p_in:.1f}",
                            unit=self.app.p_unit.get(),
                            color=C['known'], bg=card_bg['known'], width=card_w)
            self._info_card(canvas, card_x, t_top_y,
                            title="T",
                            value=f"{t_val:.1f}",
                            unit=self.app.t_unit.get(),
                            color=C['known'], bg=card_bg['known'], width=card_w)
            q_txt = f"{q_val:.2f}" if abs(q_val) < 100 else f"{q_val:.0f}"
            q_w = min(max(card_w, len(q_txt) * 7 + 22), max(card_w, pipe_x1 - 12))
            q_x = max(q_w // 2 + 4, pipe_x1 // 2)
            self._info_card(canvas, q_x, mid_y + 58,
                            title="Q",
                            value=q_txt,
                            unit=self.app.flow_unit.get(),
                            color=C['known'], bg=card_bg['known'], width=q_w)
        except Exception:
            pass

        # ========== FITTING BADGE (Boru üstünde, metinle çakışmaz) ==========
        try:
            total_fit = sum(self.get_int_value(v, 0) for v in self.app.fitting_counts.values())
            if total_fit > 0:
                fx = max(pipe_x1 + 36, pipe_x1 + (pipe_x2 - pipe_x1) * 0.22)
                fy = mid_y - pipe_half - 24
                self._rounded_rect(canvas, fx - 32, fy - 14, fx + 32, fy + 14, r=6,
                                   fill=card_bg['warning'], outline=C['warning'], width=2)
                canvas.create_text(fx, fy, text=f"⚙ ×{total_fit}", font=(self.font_family, 8, "bold"), fill=C['warning'])
                canvas.create_text(fx, fy - 22, text=t("schematic_fitting"), font=(self.font_family, 7), fill=C['warning'])
        except Exception:
            pass

        # ========== HEDEF BAZLI İÇERİK ==========
        raw_res = getattr(self.app, 'last_result', None)
        result = raw_res if (state == 'completed' and isinstance(raw_res, dict) and not raw_res.get('error')) else None

        if target == TARGET_PRESSURE_DROP:
            self._draw_pressure_drop_schematic(canvas, w, h, mid_y, pipe_x1, pipe_x2, pipe_half, C, result, card_bg, grid_color)
        elif target == TARGET_MAX_LENGTH:
            self._draw_max_length_schematic(canvas, w, h, mid_y, pipe_x1, pipe_x2, pipe_half, C, result, card_bg, grid_color)
        elif target == TARGET_MIN_DIAMETER:
            self._draw_min_diameter_schematic(canvas, w, h, mid_y, pipe_x1, pipe_x2, pipe_half, C, result, card_bg, grid_color)

    # ──────────────────────────────────────────────
    # Hedef bazlı detay çiziciler
    # ──────────────────────────────────────────────
    def _draw_pressure_drop_schematic(self, canvas, w, h, mid_y, x1, x2, ph, C, result, card_bg, grid_color="#e0e0e0"):

        # Boru üstü: Çap etiketi
        D_val  = self.get_float_value(self.app.diam_var, 0)
        t_wall = self.get_float_value(self.app.thick_var, 0)
        D_in   = D_val - 2 * t_wall if D_val > 0 else 0
        canvas.create_text((x1+x2)/2, mid_y,
                           text=f"OD {D_val:.0f} mm  |  ID {D_in:.1f} mm",
                           font=(self.font_family, 8, "bold"), fill=C['text'])

        # Boru altı: Uzunluk oku
        L_val = self.get_float_value(self.app.len_var, 0)
        ay = mid_y + ph + 15
        canvas.create_line(x1, ay, x2, ay, arrow=tk.BOTH, fill=C['known'], width=1, dash=(4,2))
        canvas.create_text((x1+x2)/2, ay + 12,
                           text=f"L = {L_val:.0f} m",
                           font=(self.font_family, 8), fill=C['known'])

        if result and 'P_out' in result:
            p_out     = result['P_out'] / BAR_TO_PA
            delta_p   = result.get('delta_p_total', 0) / BAR_TO_PA
            v_out     = result.get('velocity_out', 0)
            v_in      = result.get('velocity_in', 0)
            p_in_raw  = self.get_float_value(self.app.p_in_var, 0)
            try:
                p_in_bar = convert_pressure_to_pa(p_in_raw, self.app.p_unit.get()) / BAR_TO_PA
            except Exception:
                p_in_bar = max(p_out + abs(delta_p), 0.001)

            # Sağ: P_out kutusu (sağ kenara taşmayacak şekilde sınırla)
            out_w = min(115, max(84, w - x2 - 8))
            out_cx = min(w - out_w // 2 - 4, x2 + (w - x2) // 2)
            self._info_card(canvas, out_cx, mid_y - 60,
                            title="P_out", value=f"{p_out:.3f}", unit="bara",
                            color=C['result'], bg=card_bg['result'], width=out_w)
            # ΔP
            dp_pct = min(1.0, abs(delta_p) / max(p_in_bar, 0.001))
            bar_x1, bar_y1 = x2 + 6, mid_y + 16
            bar_x2, bar_y2 = w - 8,  mid_y + 30
            if bar_x2 > bar_x1 + 10:
                self._gradient_bar(canvas, bar_x1, bar_y1, bar_x2, bar_y2, dp_pct,
                                   "#43a047", "#d32f2f")
            canvas.create_text((bar_x1+bar_x2)/2, mid_y + 48,
                               text=f"ΔP = {delta_p:.3f} bar\n({dp_pct*100:.1f}%)",
                               font=(self.font_family, 8), fill=C['warning'], justify="center")

            # Hız badge
            v_col = C['warning'] if v_out > 20 else C['result']
            v_txt = f"💨  v_in {v_in:.1f} m/s  →  v_out {v_out:.1f} m/s"
            v_hw = max(84, min(max(84, (x2 - x1) // 2 + 20), len(v_txt) * 4 + 16))
            self._rounded_rect(canvas, (x1+x2)/2 - v_hw, mid_y + 62, (x1+x2)/2 + v_hw, mid_y + 84,
                                r=6, fill=card_bg['neutral'], outline=v_col, width=1)
            canvas.create_text((x1+x2)/2, mid_y + 73,
                               text=v_txt,
                               font=(self.font_family, 8, "bold"), fill=v_col)

            self._draw_detail_bar(canvas, w, h, C, result, grid_color=grid_color)
        else:
            # Bilinmeyen P_out
            out_w = min(110, max(84, w - x2 - 8))
            cx = min(w - out_w // 2 - 4, x2 + (w - x2) // 2)
            self._info_card(canvas, cx, mid_y - 50,
                            title="P_out", value="?", unit="",
                            color=C['unknown'], bg=card_bg['error'], width=out_w)

    def _draw_max_length_schematic(self, canvas, w, h, mid_y, x1, x2, ph, C, result, card_bg, grid_color="#e0e0e0"):
        # Boru üstü: Çap etiketi
        D_val = self.get_float_value(self.app.diam_var, 0)
        canvas.create_text((x1+x2)/2, mid_y,
                           text=f"D = {D_val:.0f} mm",
                           font=(self.font_family, 8, "bold"), fill=C['known'])

        # Sağ: Hedef basınç
        p_tgt = self.get_float_value(self.app.target_p_var, 0)
        out_w = min(120, max(88, w - x2 - 8))
        cx = min(w - out_w // 2 - 4, x2 + (w - x2) // 2)
        self._info_card(canvas, cx, mid_y - 60,
                        title=t("schematic_target_outlet"), value=f"{p_tgt:.1f}",
                        unit=self.app.target_p_unit.get(),
                        color=C['known'], bg=card_bg['known'], width=out_w)

        if result and 'L_max' in result:
            L_max = result['L_max']
            # Orta: L_max sonuç kutusu
            self._rounded_rect(canvas, (x1+x2)/2 - 100, mid_y + 40, (x1+x2)/2 + 100, mid_y + 80,
                                r=10, fill=card_bg['result'], outline=C['result'], width=2)
            canvas.create_text((x1+x2)/2, mid_y + 56,
                               text=f"✅  L_max = {L_max:.1f} m",
                               font=(self.font_family, 11, "bold"), fill=C['result'])
            canvas.create_text((x1+x2)/2, mid_y + 71,
                               text=f"({L_max/1000:.3f} km)",
                               font=(self.font_family, 8), fill=C['subtext'])

            # Uzunluk oku
            ay = mid_y + ph + 8
            canvas.create_line(x1, ay, x2, ay, arrow=tk.BOTH, fill=C['result'], width=1)

            self._draw_detail_bar(canvas, w, h, C, result, grid_color=grid_color)
        else:
            ay = mid_y + ph + 8
            canvas.create_line(x1, ay, x2 - 30, ay, fill=C['unknown'], width=2, dash=(4,2))
            canvas.create_text((x1+x2)/2, mid_y + 48,
                               text=f"❓ L_max = ?",
                               font=(self.font_family, 11, "bold"), fill=C['unknown'])

    def _draw_min_diameter_schematic(self, canvas, w, h, mid_y, x1, x2, ph, C, result, card_bg, grid_color):
        # Uzunluk oku
        L_val = self.get_float_value(self.app.len_var, 0)
        ay = mid_y + ph + 15
        canvas.create_line(x1, ay, x2, ay, arrow=tk.BOTH, fill=C['known'], width=1, dash=(4, 2))
        canvas.create_text((x1+x2)/2, ay + 12,
                           text=f"L = {L_val:.0f} m",
                           font=(self.font_family, 8), fill=C['known'])

        if result and result.get('selected_pipe'):
            pipe = result['selected_pipe']
            # Boru gövdesi içinde seçilen NPS
            canvas.create_text((x1+x2)/2, mid_y,
                               text=f"✅  NPS {pipe['nominal']}\"  Sch {pipe['schedule']}",
                               font=(self.font_family, 11, "bold"), fill=C['result'])

            # Sağ panel: OD / ID / ağırlık
            out_w = min(110, max(84, w - x2 - 8))
            cx = min(w - out_w // 2 - 4, x2 + (w - x2) // 2)
            self._info_card(canvas, cx, mid_y - 78,
                            title="OD", value=f"{pipe['OD_mm']:.1f}", unit="mm",
                            color=C['result'], bg=card_bg['result'], width=out_w)
            self._info_card(canvas, cx, mid_y - 38,
                            title="ID", value=f"{pipe['D_inner_mm']:.1f}", unit="mm",
                            color=C['result'], bg=card_bg['result'], width=out_w)
            if 'weight_per_m' in pipe:
                self._info_card(canvas, cx, mid_y + 52,
                                title=t("schematic_weight"), value=f"{pipe['weight_per_m']:.2f}", unit="kg/m",
                                color=C['text'], bg=card_bg['neutral'], width=out_w)

            # Durum badge (uzunluk okunun altında, çakışmayı önler)
            vel_out = result.get('velocity_out', result.get('velocity_in', 0))
            vel_lim = result.get('max_vel', 20)
            v_pct   = min(1.0, vel_out / max(vel_lim, 0.001))
            v_col   = C['warning'] if v_pct > 0.9 else C['result']

            vel_txt = f"💨 {vel_out:.1f} m/s  /  {vel_lim:.0f} m/s {t('schematic_limit')}  ({v_pct*100:.0f}%)"
            vel_hw = max(90, min(max(90, (x2 - x1) // 2 + 20), len(vel_txt) * 4 + 16))
            self._rounded_rect(canvas, (x1+x2)/2 - vel_hw, mid_y + 64, (x1+x2)/2 + vel_hw, mid_y + 86,
                                r=6, fill=card_bg['neutral'], outline=v_col, width=1)
            canvas.create_text((x1+x2)/2, mid_y + 75,
                               text=vel_txt,
                               font=(self.font_family, 8, "bold"), fill=v_col)

            # Hız doluluk çubuğu
            bx1, bx2 = (x1+x2)/2 - vel_hw, (x1+x2)/2 + vel_hw
            self._gradient_bar(canvas, bx1, mid_y + 88, bx2, mid_y + 98, v_pct,
                               "#43a047", "#d32f2f")

            self._draw_detail_bar(canvas, w, h, C, result, include_pipe=True, pipe=pipe, grid_color=grid_color)
        else:
            canvas.create_text((x1+x2)/2, mid_y,
                               text=f"❓  D_min = ?",
                               font=(self.font_family, 11, "bold"), fill=C['unknown'])

    # ──────────────────────────────────────────────
    # Ortak alt detay şeridi
    # ──────────────────────────────────────────────
    def _draw_detail_bar(self, canvas, w, h, C, result, include_pipe=False, pipe=None, grid_color="#e0e0e0"):
        """Alt kısımdaki teknik detay şeridini çizer."""
        dy = h - 30
        items = []

        Re = result.get('Re', 0)
        if Re > 0:
            regime = t("schematic_laminar") if Re < 2300 else (t("schematic_transitional") if Re < 4000 else t("schematic_turbulent"))
            items.append((f"Re: {Re/1000:.1f}k  ({regime})", C['result'] if Re >= 4000 else C['warning']))

        f = result.get('f', 0)
        if f > 0:
            items.append((f"f = {f:.5f}", C['text']))

        dp_pipe = result.get('delta_p_pipe', 0) / BAR_TO_PA
        dp_fit  = result.get('delta_p_fittings', 0) / BAR_TO_PA
        if dp_pipe + dp_fit > 0:
            items.append((f"{t('schematic_pipe_dp')}: {dp_pipe:.3f} bar", C['text']))
            items.append((f"ΔP {t('schematic_fitting').lower()}: {dp_fit:.3f} bar", C['warning']))

        rho = result.get('gas_props_in', {}).get('density', 0)
        if rho > 0:
            items.append((f"ρ: {rho:.2f} kg/m³", C['subtext']))

        if include_pipe and pipe:
            t_mm  = pipe.get('t_mm', 0)
            t_req = pipe.get('t_required_mm', 0)
            if t_mm > 0:
                items.append((f"{t('schematic_pipe_wt')}: {t_mm:.2f} mm (min {t_req:.2f})", C['text']))

        n = len(items)
        if n == 0:
            return
        if w < 620 and n > 3:
            split = (n + 1) // 2
            rows = [items[:split], items[split:]]
            canvas.create_line(10, dy - 30, w - 10, dy - 30, fill=grid_color, width=1)
            for row_idx, row_items in enumerate(rows):
                ry = dy - 14 + row_idx * 16
                rn = len(row_items)
                for i, (txt, col) in enumerate(row_items):
                    cx = w * (i + 0.5) / rn
                    canvas.create_text(cx, ry, text=txt, font=(self.font_family, 8), fill=col, anchor="center")
        else:
            canvas.create_line(10, dy - 22, w - 10, dy - 22, fill=grid_color, width=1)
            for i, (txt, col) in enumerate(items):
                cx = w * (i + 0.5) / n
                canvas.create_text(cx, dy, text=txt, font=(self.font_family, 8), fill=col, anchor="center")

