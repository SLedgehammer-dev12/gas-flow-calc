import math
import tkinter as tk
from tkinter import ttk
from translations import t

class ToolTip(object):
    def __init__(self, widget, text='widget info'):
        self.wait_time = 500     # miliseconds
        self.wrap_length = 180   # pixels
        self.widget = widget
        self.text = text
        self.widget.bind("<Enter>", self.enter, add="+")
        self.widget.bind("<Leave>", self.leave, add="+")
        self.widget.bind("<ButtonPress>", self.leave, add="+")
        self.id = None
        self.tw = None

    def enter(self, event=None):
        self.schedule()

    def leave(self, event=None):
        self.unschedule()
        self.hidetip()

    def schedule(self):
        self.unschedule()
        self.id = self.widget.after(self.wait_time, self.showtip)

    def unschedule(self):
        id = self.id
        self.id = None
        if id:
            self.widget.after_cancel(id)

    def showtip(self, event=None):
        try:
            if not self.widget.winfo_exists():
                return
            bbox = self.widget.bbox("insert")
            x, y, cx, cy = bbox if bbox else (0, 0, 0, 0)
            x += self.widget.winfo_rootx() + 25
            y += self.widget.winfo_rooty() + 20
            sw = self.widget.winfo_screenwidth()
            sh = self.widget.winfo_screenheight()
            x = min(max(x, 0), max(0, sw - 220))
            y = min(max(y, 0), max(0, sh - 80))
        except Exception:
            return
        colors = getattr(self.widget.winfo_toplevel(), "_colors", None) or {}
        bg_col = colors.get("card", "#ffffe0")
        fg_col = colors.get("txt_dark", "#000000")
        # creates a toplevel window
        self.tw = tk.Toplevel(self.widget)
        self.tw.wm_overrideredirect(True)
        self.tw.wm_geometry("+%d+%d" % (x, y))
        label = tk.Label(self.tw, text=self.text, justify='left',
                       background=bg_col, foreground=fg_col,
                       relief='solid', borderwidth=1,
                       wraplength=self.wrap_length)
        label.pack(ipadx=1)

    def hidetip(self):
        tw = self.tw
        self.tw= None
        if tw:
            tw.destroy()

# --- DOĞRULAMA SINIFI (Canlı Kontrol) ---
class ValidationHelper:
    """Kullanıcı girişleri için canlı doğrulama yardımcısı."""
    
    # Hata stilleri
    ERROR_BG = "#ffe6e6"      # Hafif kırmızı arka plan
    ERROR_FG = "#c62828"      # Koyu kırmızı metin
    NORMAL_BG = "white"
    NORMAL_FG = "black"
    WARNING_BG = "#fff3e0"    # Hafif turuncu
    
    @staticmethod
    def normalize_number(value_str):
        """
        Virgül ve nokta ile girilen sayıları normalize eder.
        Örnek: "1,5" veya "1.5" -> 1.5
        Türk lokali desteği: virgül ondalık ayracı olarak kabul edilir.
        """
        if not value_str:
            return ""
        
        # String'e çevir (StringVar olabilir)
        s = str(value_str).strip()
        
        # Boş kontrol
        if not s:
            return ""
        
        comma_count = s.count(',')
        dot_count = s.count('.')
        
        if comma_count > 0 and dot_count > 0:
            # İkisi de var - hangisi ondalık ayracı?
            last_comma = s.rfind(',')
            last_dot = s.rfind('.')
            
            if last_comma > last_dot:
                # Virgül sonda: Türk/Avrupa formatı (1.234,56)
                s = s.replace('.', '')  # Binlik noktaları kaldır
                s = s.replace(',', '.')  # Virgül -> Nokta
            else:
                # Nokta sonda: ABD formatı (1,234.56)
                s = s.replace(',', '')  # Binlik virgülleri kaldır
        elif comma_count > 0:
            # Sadece virgül var
            if comma_count == 1:
                # Tek virgül = ondalık ayracı
                s = s.replace(',', '.')
            else:
                # Birden fazla virgül = binlik ayracı
                s = s.replace(',', '')
        
        return s
    
    @staticmethod
    def parse_float(value_str, default=0.0):
        try:
            normalized = ValidationHelper.normalize_number(value_str)
            if not normalized:
                return default
            val = float(normalized)
            return val if math.isfinite(val) else None
        except (ValueError, OverflowError):
            return None
    
    @staticmethod
    def parse_int(value_str, default=0):
        try:
            normalized = ValidationHelper.normalize_number(value_str)
            if not normalized:
                return default
            val = float(normalized)
            if not math.isfinite(val) or not val.is_integer():
                return None
            return int(val)
        except (ValueError, OverflowError):
            return None


class ValidatedEntry(ttk.Entry):
    """
    Canlı doğrulama yapan Entry widget'ı.
    """
    
    def __init__(self, master, textvariable=None, validation_type="float", 
                 min_value=None, max_value=None, allow_zero=True, allow_negative=False,
                 error_callback=None, **kwargs):
        super().__init__(master, textvariable=textvariable, **kwargs)
        
        self.validation_type = validation_type
        self.min_value = min_value
        self.max_value = max_value
        self.allow_zero = allow_zero
        self.allow_negative = allow_negative
        self.error_callback = error_callback
        
        self.error_tooltip = None
        self.error_message = ""
        self.is_valid = True
        self._debounce_id = None

        # Event bağlamaları
        self.bind('<KeyRelease>', self._on_key_release)
        self.bind('<FocusOut>', self._on_focus_out)
        self.bind('<FocusIn>', self._on_focus_in)
        self.bind('<Leave>', self._hide_error_tooltip)
        self.bind('<Destroy>', self._hide_error_tooltip)

    def _resolve_theme_colors(self):
        app = self.winfo_toplevel()
        theme = getattr(app, "current_theme", "light")
        from theme_colors import get_theme_colors
        palette = get_theme_colors(theme)

        if theme == "dark":
            err_bg = "#4c1c1c"
            err_fg = "#ff8a80"
            normal_bg = palette.get("entry_bg", "#1e1e24")
            normal_fg = palette.get("entry_fg", "#e2e2e9")
        elif theme == "contrast":
            err_bg = "#ff0000"
            err_fg = "#ffffff"
            normal_bg = palette.get("entry_bg", "#000000")
            normal_fg = palette.get("entry_fg", "#ffffff")
        else:
            err_bg = "#ffe6e6"
            err_fg = palette.get("err", "#c62828")
            normal_bg = palette.get("entry_bg", "white")
            normal_fg = palette.get("entry_fg", "black")
        return normal_bg, normal_fg, err_bg, err_fg

    def _on_key_release(self, event=None):
        # Debounce timer'ını sıfırla
        if self._debounce_id:
            self.after_cancel(self._debounce_id)
            self._debounce_id = None
            
        # Doğrulamayı hemen çalıştır ve rengi güncelle
        self._validate_input()
        
        # Eğer hatalıysa ve odağa sahipse, 800ms sonra tooltip göster
        if not self.is_valid and self.focus_get() == self:
            self._debounce_id = self.after(800, self._show_error_tooltip)
        
    def _on_focus_out(self, event=None):
        if self._debounce_id:
            self.after_cancel(self._debounce_id)
            self._debounce_id = None
            
        self._normalize_and_validate()
        self._hide_error_tooltip()
        
    def _on_focus_in(self, event=None):
        if self._debounce_id:
            self.after_cancel(self._debounce_id)
            self._debounce_id = None
            
        if not self.is_valid:
            # 800ms bekleyip göster
            self._debounce_id = self.after(800, self._show_error_tooltip)
    
    def _normalize_and_validate(self):
        current = self.get()
        normalized = ValidationHelper.normalize_number(current)
        if normalized != current:
            try:
                if normalized:
                    float(normalized)
                state = self.cget('state')
                self.config(state='normal')
                self.delete(0, tk.END)
                self.insert(0, normalized)
                self.config(state=state)
            except ValueError:
                pass
        self._validate_input()
    
    def _validate_input(self):
        value_str = self.get()
        self.error_message = ""
        self.is_valid = True
        
        if not value_str.strip():
            self._set_normal_style()
            return True
        
        normalized = ValidationHelper.normalize_number(value_str)
        
        try:
            if self.validation_type == "int":
                fval = float(normalized)
                if not math.isfinite(fval) or not fval.is_integer():
                    raise ValueError("Integer required")
                value = int(fval)
            else:
                value = float(normalized)
                if not math.isfinite(value):
                    raise ValueError("Finite number required")
        except (ValueError, OverflowError):
            self.error_message = t("val_invalid_format", "Geçersiz format")
            self.is_valid = False
            self._set_error_style()
            return False
        
        if self.min_value is not None and value < self.min_value:
            self.error_message = f"{t('val_min_value', 'Min')}: {self.min_value}"
            self.is_valid = False
            self._set_error_style()
            return False
            
        if self.max_value is not None and value > self.max_value:
            self.error_message = f"{t('val_max_value', 'Max')}: {self.max_value}"
            self.is_valid = False
            self._set_error_style()
            return False
        
        if not self.allow_zero and value == 0:
            self.error_message = t("val_no_zero", "Sıfır olamaz")
            self.is_valid = False
            self._set_error_style()
            return False
        
        if not self.allow_negative and value < 0:
            self.error_message = t("val_no_negative", "Negatif olamaz")
            self.is_valid = False
            self._set_error_style()
            return False
        
        if self.validation_type == "percentage":
            if value < 0 or value > 100:
                self.error_message = "0-100%"
                self.is_valid = False
                self._set_error_style()
                return False
        
        self._set_normal_style()
        return True
    
    def validate_now(self):
        return self._validate_input()

    def _set_error_style(self):
        try:
            self.configure(style="Error.TEntry")
        except tk.TclError:
            pass
        if self.error_callback:
            self.error_callback(self, self.error_message)
    
    def _set_normal_style(self):
        try:
            self.configure(style="TEntry")
        except tk.TclError:
            pass
        self._hide_error_tooltip()
        if self.error_callback:
            self.error_callback(self, None)
    
    def _show_error_tooltip(self, event=None):
        try:
            if not self.winfo_exists():
                return
            if not self.error_message or self.error_tooltip:
                return
            if self.focus_get() != self:
                return
            x = self.winfo_rootx()
            y = self.winfo_rooty() + self.winfo_height() + 2
        except tk.TclError:
            return
        
        self.error_tooltip = tk.Toplevel(self)
        self.error_tooltip.wm_overrideredirect(True)
        self.error_tooltip.wm_geometry(f"+{x}+{y}")
        
        try:
            self.error_tooltip.wm_transient(self.winfo_toplevel())
        except Exception:
            pass
        
        app = self.winfo_toplevel()
        font_family = getattr(app, "font_family", "Segoe UI")
        theme = getattr(app, "current_theme", "light")
        _, _, tooltip_bg, tooltip_fg = self._resolve_theme_colors()
        tooltip_border = "#ffffff" if theme == "contrast" else tooltip_fg
        if theme == "contrast":
            tooltip_bg = "#000000"
            
        label = tk.Label(
            self.error_tooltip, 
            text=f"⚠ {self.error_message}",
            background=tooltip_bg, foreground=tooltip_fg,
            font=(font_family, 9), padx=8, pady=4, relief="solid", borderwidth=1,
            highlightbackground=tooltip_border
        )
        label.pack()
    
    def _hide_error_tooltip(self, event=None):
        if self._debounce_id:
            self.after_cancel(self._debounce_id)
            self._debounce_id = None
            
        if self.error_tooltip:
            self.error_tooltip.destroy()
            self.error_tooltip = None
    
    def get_value(self, default=0.0):
        if self.validation_type == "int":
            return ValidationHelper.parse_int(self.get(), default=int(default))
        return ValidationHelper.parse_float(self.get(), default=default)
