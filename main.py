import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox, Menu
from tkinter.scrolledtext import ScrolledText
import threading
import queue
import time
import os
import subprocess
import sys

# Modüler importlar
from auth import prompt_for_admin_password, prompt_for_login, show_password_management_dialog
from app_paths import load_config, save_config
from release_metadata import APP_VERSION, get_release_notes, get_release_notes_title
from data import ASME_B36_10M_DATA
from calculations import GasFlowCalculator
from controllers import GasFlowController
from reporting import format_max_length_report, format_min_diameter_report, format_pressure_drop_report
from translations import t, set_language, get_language
from ui.widgets import ValidationHelper
from ui.dialogs import show_about, show_user_guide, show_program_details
from ui.schematic import SchematicDrawer
from ui.graphs import clear_graphs, show_graphs
from ui.view_3d import clear_3d_pipeline
from flow_utils import FLOW_MODE_COMPRESSIBLE, normalize_flow_mode
from target_utils import TARGET_PRESSURE_DROP, TARGET_MAX_LENGTH, TARGET_MIN_DIAMETER
from ui.panels.gas_panel import GasPanel
from ui.panels.process_panel import ProcessPanel
from ui.panels.pipe_panel import PipePanel
from ui.panels.results_panel import ResultsPanel
from ui.panels.log_panel import LogPanel


from theme_manager import ThemeManager, THEMES, FONT_FAMILY, initialize_font_family
from state_manager import StateManager
from services.progress import ProgressService
from services.update_service import UpdateService
from services.report_service import ReportService
from services.project_io import ProjectIOService


def load_app_config():
    return load_config()


def save_app_config(config):
    return save_config(config)


# Config dosyasından dil ayarını yükle
def load_language_from_config():
    try:
        cfg = load_app_config()
        set_language(cfg.get("language", "tr"))
    except Exception as e:
        import traceback; traceback.print_exc()

load_language_from_config()

# --- Deleted ToolTip, ValidationHelper, ValidatedEntry (Moved to ui.widgets) ---


class GasFlowCalculatorApp:
    def __init__(self, root):
        self.root = root
        resolved_font = initialize_font_family(self.root)
        self.font_family = resolved_font
        self.root.font_family = resolved_font
        self.root.title(f"{t('app_title')} V{APP_VERSION}")
        self.root.geometry("1450x950")
        self.root.minsize(1100, 800)

        # Tema Ayarı
        cfg = load_app_config()
        self.current_theme = cfg.get("theme", "light")
        if self.current_theme not in THEMES:
            self.current_theme = "light"
        
        # Paylaşımlı renk sabitlerini ilk başta root üzerinde sakla
        self._colors = THEMES[self.current_theme]
        self.root._colors = THEMES[self.current_theme]
        self.root.current_theme = self.current_theme

        # Tema Yöneticisi
        self.theme = ThemeManager(self)

        # Durum Yöneticisi
        self.state = StateManager(self)

        # Hesaplama Motoru
        self.calculator = GasFlowCalculator()
        self.controller = GasFlowController(calculator=self.calculator)
        self.calculator.set_log_callback(self.log_message)
        # Servisler
        self.progress = ProgressService(self)
        self.update_service = UpdateService(self)
        self.updater = self.update_service.updater
        self.last_download_path = None
        self.report_service = ReportService(self)
        self.project_io = ProjectIOService(self)
        self._calc_run_id = 0
        self._reset_after_id = None
        self._calc_poll_id = None

        # Değişkenler
        self.gas_components = {}
        self.fitting_counts = {}
        self.ball_valve_kv = tk.DoubleVar(value=0.0)
        self.advanced_mode = tk.BooleanVar(value=False)
        self.log_queue = queue.Queue()
        self.calc_queue = queue.Queue()
        
        # Validasyon ve Yardımcılar
        self.validation = ValidationHelper()
        self.report_text = None
        self.schematic_canvas = None
        
        # Şema durumu değişkenleri
        self.schematic_state = "pending"  # "pending", "calculating", "completed", "error"
        self.last_calculation_time = None
        self.last_result = None
        
        # Stil
        self.setup_styles()
        
        # Arayüz Oluşturma
        self.create_main_layout()
        self.theme._apply_widget_colors(self._colors)
        
        # Menü Çubuğu
        self.create_menu()
        
        # Şema Çizicisi (Bağlamaları kur)
        self.schematic_drawer = SchematicDrawer(self) 
        self._setup_schematic_bindings()

        # Varsayılan Değerleri Kur
        self.setup_default_state()
        
        # İlk UI görünürlük ayarı
        self.update_ui_visibility()
        
        # Dil değişikliği sonrası oturum geri yükleme
        self._restore_session_after_lang_change()
        
        # Thread-safe log polling başlat (ana thread'de çalışır)
        self._poll_log_queue()
        
        self.log_message(f"{t('msg_program_started')}: V{APP_VERSION}")
        self.log_message(f"{t('msg_version')}: {APP_VERSION}")
        # Arka planda sessiz güncelleme kontrolü
        self.root.after(500, self.silent_update_check)
        
        # Güncelleme notlarını göster
        self.check_changelog()

    def setup_default_state(self):
        self.state.setup_default_state()

    def check_changelog(self):
        try:
            cfg = load_app_config()
            dismissed_version = cfg.get("dismissed_release_notes_version")
            if dismissed_version != APP_VERSION:
                self.root.after(1000, self.show_changelog_dialog)
        except Exception as e:
            self.log_message(f"Changelog kontrolu hatasi: {e}", level="ERROR")

    def show_changelog_dialog(self):
        language = get_language()
        colors = getattr(self, "_colors", None) or {}
        top = tk.Toplevel(self.root)
        top.title(get_release_notes_title(APP_VERSION, language))
        top.geometry("650x500")
        top.configure(bg=colors.get("bg", "#f0f3f8"))
        top.transient(self.root)
        top.grab_set()

        txt = ScrolledText(
            top, wrap="word", font=(self.font_family, 10),
            bg=colors.get("card", "#ffffff"),
            fg=colors.get("txt_dark", "#1c2032"),
            insertbackground=colors.get("txt_dark", "#1c2032"),
        )
        txt.pack(fill="both", expand=True, padx=10, pady=10)
        txt.insert("1.0", get_release_notes(APP_VERSION, language))
        txt.config(state="disabled")

        dont_show_var = tk.BooleanVar(value=False)
        chk = ttk.Checkbutton(top, text=t("dont_show_again"), variable=dont_show_var)
        chk.pack(anchor="w", padx=10, pady=5)

        def on_close():
            if dont_show_var.get():
                try:
                    cfg = load_app_config()
                    cfg["dismissed_release_notes_version"] = APP_VERSION
                    save_app_config(cfg)
                except Exception as e:
                    self.log_message(f"Changelog dismiss kayit hatasi: {e}", level="ERROR")
            top.destroy()

        top.protocol("WM_DELETE_WINDOW", on_close)
        btn = ttk.Button(top, text=t("dialog_ok", "OK"), command=on_close)
        btn.pack(pady=10)

    def create_menu(self):
        menubar = Menu(self.root)
        self.root.config(menu=menubar)
        
        # Dosya Menüsü
        file_menu = Menu(menubar, tearoff=0)
        menubar.add_cascade(label=t("menu_file"), menu=file_menu)
        file_menu.add_command(label=t("menu_save_project"), command=self.save_project)
        file_menu.add_command(label=t("menu_load_project"), command=self.load_project)
        file_menu.add_separator()
        file_menu.add_command(label=t("menu_exit"), command=self.root.quit)
        
        # Güncelleme Menüsü
        update_menu = Menu(menubar, tearoff=0)
        menubar.add_cascade(label=t("menu_update"), menu=update_menu)
        update_menu.add_command(label=t("menu_check_updates"), command=self.check_updates)
        update_menu.add_command(label=t("menu_download_latest"), command=self.download_latest_release)
        update_menu.add_separator()
        update_menu.add_command(label=t("menu_apply_update"), command=self.apply_update_from_zip_file)
        update_menu.add_command(label=t("menu_update_config"), command=self.open_update_config)
        
        # Dil Menüsü
        lang_menu = Menu(menubar, tearoff=0)
        menubar.add_cascade(label=t("menu_language"), menu=lang_menu)
        lang_menu.add_command(label="🇹🇷 " + t("lang_turkish"), command=lambda: self.change_language("tr"))
        lang_menu.add_command(label="🇬🇧 " + t("lang_english"), command=lambda: self.change_language("en"))
        
        # Görünüm (Tema) Menüsü
        view_menu = Menu(menubar, tearoff=0)
        menubar.add_cascade(label=t("menu_view"), menu=view_menu)
        view_menu.add_command(label="☀️  " + t("theme_light"), command=lambda: self.change_theme("light"))
        view_menu.add_command(label="🌙  " + t("theme_dark"), command=lambda: self.change_theme("dark"))
        view_menu.add_command(label="👁️  " + t("theme_contrast"), command=lambda: self.change_theme("contrast"))
        view_menu.add_separator()
        view_menu.add_checkbutton(label=t("menu_advanced_mode"), variable=self.advanced_mode)
        
        # Yardım Menüsü
        help_menu = Menu(menubar, tearoff=0)
        menubar.add_cascade(label=t("menu_help"), menu=help_menu)
        help_menu.add_command(label=t("menu_user_settings"), command=self.open_user_settings)
        help_menu.add_separator()
        help_menu.add_command(label=t("menu_user_guide"), command=self.show_user_guide)
        help_menu.add_command(label=t("program_details_title"), command=self.show_program_details)
        help_menu.add_separator()
        help_menu.add_command(label=t("menu_about"), command=self.show_about)
    
    def change_language(self, lang_code):
        """Dili değiştir ve uygulamayı yeniden başlat. Oturum verileri korunur."""
        current = get_language()
        if current == lang_code:
            return
        
        # Config dosyasını güncelle
        try:
            cfg = load_app_config()
            cfg["language"] = lang_code
            save_app_config(cfg)
        except Exception as e:
            messagebox.showerror(t("dialog_error"), str(e))
            return
        
        # Kullanıcıya bildir ve yeniden başlat
        set_language(lang_code)  # Mesajların yeni dilde görünmesi için
        if messagebox.askyesno(t("lang_change_title"), t("lang_change_message") + "\n\n" + t("lang_restart_now")):
            # Oturum verilerini kaydet (dil değişikliği sırasında veri kaybını önle)
            self._save_session_for_lang_change()
            self.root.destroy()
            cmd = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, *sys.argv]
            subprocess.Popen(cmd)
            sys.exit(0)
        else:
            set_language(current)
            try:
                cfg = load_app_config()
                cfg["language"] = current
                save_app_config(cfg)
            except Exception:
                pass

    def change_theme(self, theme_name):
        self.theme.change_theme(theme_name)

    def setup_styles(self):
        self.theme.setup_styles()

    def _get_session_file_path(self):
        return self.state._get_session_file_path()

    def _save_session_for_lang_change(self):
        self.state._save_session_for_lang_change()

    def _restore_session_after_lang_change(self):
        self.state._restore_session_after_lang_change()
    
    def show_user_guide(self):
        show_user_guide(self.root)
    
    def show_about(self):
        show_about(self.root, APP_VERSION)
    
    def show_program_details(self):
        show_program_details(self.root)

    def open_user_settings(self):
        self.root.after(100, self._do_open_user_settings)

    def _do_open_user_settings(self):
        if not prompt_for_admin_password(self.root):
            return
        if show_password_management_dialog(self.root):
            self.log_message("Kullanici ayarlari guncellendi / User settings updated", level="INFO")

    def create_main_layout(self):
        # Ana Notebook (Sekmeler)
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=15, pady=15)

        # 1. Hesaplama Sekmesi
        calc_tab = ttk.Frame(self.notebook)
        self.notebook.add(calc_tab, text="  " + t("tab_calculation") + "  ")
        self.create_calc_tab_content(calc_tab)

        # 2. Log Sekmesi
        log_tab = ttk.Frame(self.notebook)
        self.notebook.add(log_tab, text="  " + t("tab_logs") + "  ")
        self.create_log_tab_content(log_tab)

        # Alt Bilgi / Butonlar
        self.create_footer()

    def create_calc_tab_content(self, parent):
        # PanedWindow (Ayırıcı)
        self.paned_window = ttk.PanedWindow(parent, orient="horizontal")
        self.paned_window.pack(fill="both", expand=True, padx=5, pady=5)

        # Sol Panel (Kaydırılabilir Girdiler)
        left_container = ttk.Frame(self.paned_window)
        self.paned_window.add(left_container, weight=1)

        self.left_scroll_canvas = tk.Canvas(
            left_container, highlightthickness=0, bd=0,
            bg=self._colors.get("bg", "#f0f3f8"),
        )
        left_scroll = ttk.Scrollbar(left_container, orient="vertical", command=self.left_scroll_canvas.yview)
        left_panel = ttk.Frame(self.left_scroll_canvas)
        left_window_id = self.left_scroll_canvas.create_window((0, 0), window=left_panel, anchor="nw")
        self.left_scroll_canvas.configure(yscrollcommand=left_scroll.set)

        left_panel.bind(
            "<Configure>",
            lambda e: self.left_scroll_canvas.configure(scrollregion=self.left_scroll_canvas.bbox("all")),
        )
        self.left_scroll_canvas.bind(
            "<Configure>",
            lambda e: self.left_scroll_canvas.itemconfigure(left_window_id, width=e.width),
        )
        self.left_scroll_canvas.pack(side="left", fill="both", expand=True)
        left_scroll.pack(side="right", fill="y")

        def _on_left_mousewheel(event):
            try:
                widget = self.root.winfo_containing(event.x_root, event.y_root)
            except Exception:
                return
            w = widget
            inside_left = False
            gas_canvas = getattr(self, "gas_list_canvas", None)
            while w is not None:
                if gas_canvas is not None and w == gas_canvas:
                    return
                if w == self.left_scroll_canvas:
                    inside_left = True
                    break
                w = getattr(w, "master", None)
            if not inside_left:
                return
            delta = getattr(event, "delta", 0)
            if delta:
                step = -1 if delta > 0 else 1
                self.left_scroll_canvas.yview_scroll(step, "units")

        def _on_left_linux_scroll(step):
            def _handler(event):
                try:
                    widget = self.root.winfo_containing(event.x_root, event.y_root)
                except Exception:
                    return
                w = widget
                gas_canvas = getattr(self, "gas_list_canvas", None)
                while w is not None:
                    if gas_canvas is not None and w == gas_canvas:
                        return
                    if w == self.left_scroll_canvas:
                        self.left_scroll_canvas.yview_scroll(step, "units")
                        return
                    w = getattr(w, "master", None)
            return _handler

        self.root.bind("<MouseWheel>", _on_left_mousewheel, add="+")
        self.root.bind("<Button-4>", _on_left_linux_scroll(-1), add="+")
        self.root.bind("<Button-5>", _on_left_linux_scroll(1), add="+")

        # Sağ Panel (Rapor)
        right_panel = ttk.Frame(self.paned_window, width=450)
        self.paned_window.add(right_panel, weight=1)

        # --- GİRDİ GRUPLARI (Bileşenler) ---
        self.gas_panel = GasPanel(left_panel, self)
        self.gas_panel.pack(fill="x", pady=5)
        self.gas_panel.register(self)

        self.process_panel = ProcessPanel(left_panel, self)
        self.process_panel.pack(fill="x", pady=5)
        self.process_panel.register(self)

        self.pipe_panel = PipePanel(left_panel, self)
        self.pipe_panel.pack(fill="x", pady=5)
        self.pipe_panel.register(self)

        # --- SAĞ PANEL (RAPOR) ---
        self.results_panel = ResultsPanel(right_panel, self)
        self.results_panel.pack(fill="both", expand=True)
        self.results_panel.register(self)
    
    def _draw_progress_button(self, text, progress, idle=False):
        self.progress.draw_progress_button(text, progress, idle)

    def _on_progress_hover(self, event):
        self.progress.on_progress_hover(event)

    def _on_progress_leave(self, event):
        self.progress.on_progress_leave(event)

    def _on_progress_resize(self, event):
        self.progress.on_progress_resize(event)

    def update_progress(self, value, status_text=None):
        self.progress.is_calculating = self.is_calculating
        self.progress.progress_value = getattr(self, 'progress_value', 0)
        self.progress.update(value, status_text)
        self.progress_value = self.progress.progress_value

    def reset_progress_button(self):
        self.is_calculating = False
        self.progress_value = 0
        if getattr(self, "_reset_after_id", None):
            try:
                self.root.after_cancel(self._reset_after_id)
            except Exception:
                pass
            self._reset_after_id = None
        if getattr(self, "_calc_poll_id", None):
            try:
                self.root.after_cancel(self._calc_poll_id)
            except Exception:
                pass
            self._calc_poll_id = None
        self.progress.is_calculating = False
        self.progress.progress_value = 0
        if hasattr(self, "results_panel"):
            self.results_panel.widgets['is_calculating'] = False
        self.progress.reset()
    
    def _setup_schematic_bindings(self):
        """Şema otomatik güncelleme için binding'leri kur."""
        # Hesaplama hedefi değiştiğinde şemayı güncelle
        self.calc_target.trace_add("write", lambda *args: self._on_target_or_input_change())
        
        # Akış tipi değiştiğinde şemayı güncelle (ProcessPanel bağlamasını koru)
        self.flow_type.bind("<<ComboboxSelected>>", self._on_target_or_input_change, add="+")
        
        # Basınç/Sıcaklık/Debi değişkenleri için trace
        self.p_in_var.trace_add("write", self._schedule_schematic_update)
        self.t_var.trace_add("write", self._schedule_schematic_update)
        self.flow_var.trace_add("write", self._schedule_schematic_update)
        self.len_var.trace_add("write", self._schedule_schematic_update)
        self.diam_var.trace_add("write", self._schedule_schematic_update)
        self.thick_var.trace_add("write", self._schedule_schematic_update)
        self.target_p_var.trace_add("write", self._schedule_schematic_update)
        self.max_vel_var.trace_add("write", self._schedule_schematic_update)

        # Birim değişikliklerinde de şemayı güncelle
        for combo_attr in ("p_unit", "t_unit", "flow_unit", "target_p_unit"):
            if hasattr(self, combo_attr):
                getattr(self, combo_attr).bind("<<ComboboxSelected>>", self._schedule_schematic_update, add="+")

        # Fitting adetleri ve küresel vana Kv değişikliklerinde şemayı güncelle
        for fit_var in self.fitting_counts.values():
            fit_var.trace_add("write", self._schedule_schematic_update)
        if hasattr(self, "ball_valve_kv"):
            self.ball_valve_kv.trace_add("write", self._schedule_schematic_update)
        
        # Debounce için timer ID
        self._schematic_update_timer = None
    
    def _on_target_or_input_change(self, event=None):
        """Hedef veya önemli girdi değiştiğinde."""
        # Check if target actually changed to prevent infinite loops
        target_val = self.calc_target.get()
        current_target = getattr(self, '_current_target', None)
        if current_target != target_val:
            self._current_target = target_val
            self.schematic_state = "pending"
            self.last_result = None
            if hasattr(self, "results_panel"):
                try:
                    self.results_panel.clear_results_table()
                    self.results_panel.clear_profile_table()
                    self.results_panel.clear_report()
                    self.results_panel.hide_warning()
                    self.results_panel.enable_csv_export(False)
                except Exception:
                    pass
            if hasattr(self, "charts_container"):
                clear_graphs(self.charts_container)
            if hasattr(self, "view3d_container"):
                clear_3d_pipeline(self.view3d_container)
            
            # Güncelle segment butonu stillerini
            if hasattr(self, '_seg_buttons'):
                for t_val, btn in self._seg_buttons.items():
                    btn.config(style="SegBtnActive.TButton" if t_val == target_val else "SegBtn.TButton")
                    
            # UI görünürlüğünü güncelle (hedef değişti)
            self.update_ui_visibility()
        self.refresh_schematic()
    
    def _schedule_schematic_update(self, *args):
        """Şema güncellemesini 300ms gecikmeyle planla (debounce)."""
        if getattr(self, "schematic_state", "pending") in ("completed", "error") and not getattr(self, "is_calculating", False):
            self.schematic_state = "pending"
        if self._schematic_update_timer:
            self.root.after_cancel(self._schematic_update_timer)
        self._schematic_update_timer = self.root.after(300, self.refresh_schematic)
    
    def refresh_schematic(self):
        if hasattr(self, 'schematic_canvas'):
            self.schematic_drawer.draw_schematic()

    def draw_schematic(self, event=None):
        if hasattr(self, 'schematic_drawer'):
            self.schematic_drawer.draw_schematic(event)



    def create_log_tab_content(self, parent):
        self.log_panel = LogPanel(parent, self)
        self.log_panel.pack(fill="both", expand=True)
        self.log_panel.register(self)

    def log_message(self, message, level="INFO"):
        """Thread-safe log mesajı ekleme. Kuyruk ana thread'den periyodik olarak drenlenir."""
        timestamp = time.strftime("%H:%M:%S")
        # Kuyruğa yapısal veri ekle (queue.Queue thread-safe'dir)
        self.log_queue.put({"time": timestamp, "level": level, "message": message})
    
    def _poll_log_queue(self):
        """Ana thread'de periyodik olarak log kuyruğunu kontrol et."""
        try:
            if not self.root.winfo_exists():
                return
        except tk.TclError:
            return
        self.process_log_queue()
        self.root.after(200, self._poll_log_queue)

    def process_log_queue(self):
        processed = 0
        while processed < 100:
            try:
                entry = self.log_queue.get_nowait()
            except queue.Empty:
                break
            processed += 1
            self.all_logs.append(entry)
            
            # Filtre kontrolü
            current_filter = self.log_filter_var.get()
            if current_filter == t("log_all") or entry["level"] == current_filter:
                self.log_tree.insert("", "end", values=(entry["time"], entry["level"], entry["message"]), tags=(entry["level"],))
                children = self.log_tree.get_children()
                if len(children) > 2000:
                    self.log_tree.delete(*children[: len(children) - 2000])
                self.log_tree.yview_moveto(1)  # Otomatik kaydır

    def apply_log_filter(self, event=None):
        self.log_panel.apply_log_filter(event)

    def clear_logs(self):
        self.log_panel.clear_logs()

    def create_footer(self):
        footer_bg = self._colors.get("accent", "#1a237e")
        footer = tk.Frame(self.root, bg=footer_bg, height=26)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        self._footer_frame = footer

        # Sol: Uygulama adı
        brand_lbl = tk.Label(footer,
                 text=f"  Gas Flow Calc V{APP_VERSION}  |  © {datetime.now().year} {t('footer_engineering_tools')}",
                 font=(self.font_family, 8), bg=footer_bg, fg="#c5cae9")
        brand_lbl.pack(side="left")

        # Sağ: Durum etiketleri
        self.footer_status = tk.Label(footer, text=t("status_ready"),
                                      font=(self.font_family, 8, "bold"),
                                      bg=footer_bg, fg="#a5d6a7")
        self.footer_status.pack(side="right", padx=8)

        self.footer_model = tk.Label(footer, text="",
                                     font=(self.font_family, 8),
                                     bg=footer_bg, fg="#90caf9")
        self.footer_model.pack(side="right", padx=8)

        self.footer_time = tk.Label(footer, text="",
                                    font=(self.font_family, 8),
                                    bg=footer_bg, fg="#b0bec5")
        self.footer_time.pack(side="right", padx=8)
        self._footer_labels = (brand_lbl, self.footer_status, self.footer_model, self.footer_time)

    def _update_footer(self, status=None, calc_time_ms=None):
        """Durum çubuğunu günceller."""
        if status is None:
            status = t("status_ready")
        try:
            model_short = {
                "CoolProp (High Accuracy EOS)": "CoolProp",
                "AGA-8 GERG-2008": "AGA-8 GERG-2008",
                "AGA-8 DETAIL": "AGA-8 DETAIL",
                "Peng-Robinson (PR EOS)": "PR-EOS",
                "Soave-Redlich-Kwong (SRK EOS)": "SRK",
                "Pseudo-Critical (Kay's Rule)": "Kay's Rule",
                "GERG-88 (Virial EOS)": "GERG-88",
            }.get(self.thermo_model.get(), self.thermo_model.get())

            self.footer_model.config(text=f"⚙ {model_short}")

            color_map = {
                t("status_ready"): "#a5d6a7",
                t("status_calculating"): "#ffcc80",
                t("status_completed"): "#a5d6a7",
                t("status_error"): "#ef9a9a",
                "Hazır": "#a5d6a7", "Hesaplanıyor...": "#ffcc80",
                "Tamamlandı": "#a5d6a7", "Hata": "#ef9a9a",
                "Ready": "#a5d6a7", "Calculating...": "#ffcc80",
                "Completed": "#a5d6a7", "Error": "#ef9a9a",
            }
            col = color_map.get(status, "#cfd8dc")
            self.footer_status.config(text=status, fg=col)

            if calc_time_ms is not None:
                self.footer_time.config(text=f"⏱ {calc_time_ms} ms")
        except Exception as e:
            self.log_message(f"Footer guncelleme hatasi: {e}", level="ERROR")

    # --- İŞLEVSELLİK ---
    
    def filter_gas_list(self, *args):
        self.gas_panel.filter_gas_list(*args)

    def _clamp_fitting_value(self, var):
        self.pipe_panel._clamp_fitting_value(var)

    def add_gas_component(self):
        self.gas_panel.add_gas_component()

    def remove_gas(self, gas_id, widget):
        self.gas_panel.remove_gas(gas_id, widget)

    def update_gas_total(self, *args):
        self.gas_panel.update_gas_total(*args)

    def check_gas_composition(self):
        return self.gas_panel.check_gas_composition()

    def _on_nps_changed(self, event=None):
        self.pipe_panel._on_nps_changed(event)

    def _on_schedule_changed(self, event=None):
        self.pipe_panel._on_schedule_changed(event)

    def _toggle_fittings(self):
        self.pipe_panel._toggle_fittings()

    def _on_preset_selected(self, event=None):
        self.gas_panel._on_preset_selected(event)

    def _on_material_changed(self, event=None):
        self.pipe_panel._on_material_changed(event)

    def update_ui_visibility(self, event=None):
        target = self.calc_target.get()
        
        self.pipe_panel.show_length(False)
        self.pipe_panel.show_target_pressure(False)
        self.pipe_panel.show_max_velocity(False)
        
        if target == TARGET_MIN_DIAMETER:
            self.pipe_panel.show_design_frame(True)
            self.pipe_panel.lock_pipe_fields(True)
            self.pipe_panel.show_nps_schedule(False)
            self.pipe_panel.show_diameter_thickness(False)
            if normalize_flow_mode(self.flow_type.get()) == FLOW_MODE_COMPRESSIBLE:
                self.pipe_panel.show_length(True)
        else:
            self.pipe_panel.show_design_frame(False)
            self.pipe_panel.lock_pipe_fields(False)
            self.pipe_panel.show_nps_schedule(True)
            self.pipe_panel.show_diameter_thickness(True)
        
        if target == TARGET_PRESSURE_DROP:
            self.pipe_panel.show_length(True)
        elif target == TARGET_MAX_LENGTH:
            self.pipe_panel.show_target_pressure(True)
        elif target == TARGET_MIN_DIAMETER:
            self.pipe_panel.show_max_velocity(True)

    def save_report(self):
        self.report_service.save_report()

    def save_project(self):
        self.project_io.save_project()

    def load_project(self):
        self.project_io.load_project()

    def get_ui_state(self, raw_for_validation=False):
        return self.project_io.get_ui_state(raw_for_validation=raw_for_validation)

    def set_ui_state(self, data):
        self.project_io.set_ui_state(data)

    # --- HESAPLAMA BAŞLATMA ---
    def start_calculation(self):
        if getattr(self, "is_calculating", False):
            return
        try:
            self.root.focus_set()
        except Exception:
            pass
        if getattr(self, "_reset_after_id", None):
            try:
                self.root.after_cancel(self._reset_after_id)
            except Exception:
                pass
            self._reset_after_id = None
        # 1. Gaz Bileşimi Kontrolü
        is_exact, total, mole_fractions, confirmed, error_msg = self.check_gas_composition()
        
        if error_msg:
            messagebox.showerror(t("dialog_gas_error_title", "Gaz Bileşimi Hatası"), error_msg)
            return

        if not confirmed:
            return

        normalization_info = None
        if not is_exact:
            normalization_info = {
                "original_total": total,
                "message": t("normalization_message").format(total=total),
            }
            self.log_message(t("log_normalization").format(total=total), level="WARNING")

        # 2. Girdi widget görsel doğrulama & Verileri Topla — Controller üzerinden
        active_target = self.calc_target.get()
        entry_attrs = ["ent_p_in", "ent_temp", "ent_flow", "ent_kv"]
        if active_target == TARGET_PRESSURE_DROP:
            entry_attrs.extend(["ent_len", "ent_diam", "ent_thick"])
        elif active_target == TARGET_MAX_LENGTH:
            entry_attrs.extend(["ent_target_p", "ent_diam", "ent_thick"])
        elif active_target == TARGET_MIN_DIAMETER:
            entry_attrs.extend(["ent_max_vel", "ent_p_design", "ent_smys", "ent_factor_f", "ent_factor_e", "ent_factor_t"])
            if normalize_flow_mode(self.flow_type.get()) == FLOW_MODE_COMPRESSIBLE:
                entry_attrs.append("ent_len")
        for attr in entry_attrs:
            widget = getattr(self, attr, None)
            if widget is not None and callable(getattr(widget, "validate_now", None)):
                try:
                    widget.validate_now()
                except Exception:
                    pass

        ui_state = self.get_ui_state(raw_for_validation=True)
        inputs, errors = self.controller.prepare_inputs(ui_state, mole_fractions_override=mole_fractions)
        
        if errors:
            messagebox.showerror(t("dialog_input_error_title", "Girdi Hatası"), "\n".join(errors))
            return

        if inputs is None:
            messagebox.showerror(t("dialog_input_error_title", "Girdi Hatası"), t("dialog_input_prepare_error", "Girdi verileri hazırlanamadı."))
            return
            
        inputs["normalization_info"] = normalization_info

        # 3. Arayüzü Kilitle ve Progress Başlat
        self._active_calc_target = inputs["target"]
        self._active_ui_state = ui_state
        self.results_panel.set_calculating(True)
        self.schematic_state = "calculating"
        self.update_progress(0, t("progress_starting"))
        self.refresh_schematic()
        self._update_footer(t("status_calculating"))
        self._calc_start_time = time.time()
        self.progress.mark_start()
        
        self.results_panel.clear_report()
        
        if normalization_info:
            self.results_panel.append_report(f"\u26a0\ufe0f {normalization_info['message']}\n\n")
        self.results_panel.append_report(t("report_calc_started"))

        self._calc_run_id = getattr(self, "_calc_run_id", 0) + 1
        run_id = self._calc_run_id

        # 4. Thread Başlat
        threading.Thread(target=self.run_calculation_thread, args=(inputs, ui_state, run_id), daemon=True).start()
        
        # 5. Progress animasyonu başlat
        self._start_progress_animation()
        if getattr(self, "_calc_poll_id", None):
            try:
                self.root.after_cancel(self._calc_poll_id)
            except Exception:
                pass
        self._calc_poll_id = self.root.after(100, self.check_calc_queue)
    
    def _start_progress_animation(self):
        self.progress.is_calculating = self.results_panel.widgets['is_calculating']
        self.progress.start_animation()

    def run_calculation_thread(self, inputs, ui_state=None, run_id=None):
        try:
            # Kullanicidan gelen mole_fractions degisti mi kontrol et
            self.calculator.clear_thermo_cache(
                mole_fractions=inputs.get("mole_fractions")
            )
            
            target = inputs['target']
            result = None
            
            if target == TARGET_PRESSURE_DROP:
                result = self.calculator.calculate_pressure_drop(inputs)
                report = format_pressure_drop_report(inputs, result)
            elif target == TARGET_MAX_LENGTH:
                result = self.calculator.calculate_max_length(inputs)
                report = format_max_length_report(inputs, result)
            elif target == TARGET_MIN_DIAMETER:
                result = self.calculator.calculate_min_diameter(inputs)
                report = format_min_diameter_report(inputs, result)
            else:
                report = "Unsupported target."

            self.calc_queue.put(("SUCCESS", {"report": report, "result": result, "ui_state": ui_state, "target": target, "run_id": run_id}))
        except Exception as e:
            self.calc_queue.put(("ERROR", {"message": str(e), "run_id": run_id}))

    def check_calc_queue(self):
        self._calc_poll_id = None
        try:
            status, data = self.calc_queue.get_nowait()
            payload_run_id = data.get("run_id") if isinstance(data, dict) else None
            if payload_run_id is not None and payload_run_id != getattr(self, "_calc_run_id", payload_run_id):
                if getattr(self, "is_calculating", False):
                    self._calc_poll_id = self.root.after(100, self.check_calc_queue)
                return

            if status == "SUCCESS":
                # Hesaplama basariyla tamamlandi - progress'i %100 yap
                self.update_progress(100, t("progress_done"))
                self._reset_after_id = self.root.after(500, self.reset_progress_button)
                elapsed_ms = self.progress.get_elapsed_ms()
                if not elapsed_ms and getattr(self, "_calc_start_time", 0):
                    elapsed_ms = int((time.time() - self._calc_start_time) * 1000)
                self._update_footer(t("status_completed"), calc_time_ms=elapsed_ms)
                self.results_panel.clear_report()
                self.results_panel.append_report(data['report'])
                self.last_result = data['result'] # Sonucu sakla
                has_calc_error = isinstance(data.get("result"), dict) and bool(data["result"].get("error"))
                
                # Minimum Cap modunda hesaplanan boru bilgilerini arayuze senkronize et
                target = data.get("target") or getattr(self, "_active_calc_target", self.calc_target.get())
                if target == TARGET_MIN_DIAMETER and data['result'].get('selected_pipe'):
                    p = data['result']['selected_pipe']
                    
                    self.pipe_panel.lock_pipe_fields(False)
                    self.pipe_panel.widgets['nps_combo'].set(p['nominal'])
                    if p['nominal'] in ASME_B36_10M_DATA:
                        schedules = list(ASME_B36_10M_DATA[p['nominal']]["schedules"].keys())
                        self.pipe_panel.widgets['schedule_combo'].config(values=schedules)
                    else:
                        self.pipe_panel.widgets['schedule_combo'].config(values=[p['schedule']])
                    self.pipe_panel.widgets['schedule_combo'].set(p['schedule'])
                    self.pipe_panel.widgets['diam_var'].set(p['OD_mm'])
                    self.pipe_panel.widgets['thick_var'].set(p['t_mm'])
                    self.pipe_panel.lock_pipe_fields(True)
                
                # Şema durumunu güncelle
                self.schematic_state = "error" if has_calc_error else "completed"
                self.last_calculation_time = time.strftime("%H:%M:%S")
                self.refresh_schematic()  # Şemayı sonuçlarla güncelle
                
                # Tabloyu ve Profili Doldur
                try:
                    self.populate_results_table(data['result'], ui_state=data.get("ui_state"))
                except Exception as tbl_err:
                    self.log_message(f"Sonuc tablosu doldurma hatasi: {tbl_err}", level="ERROR")
                try:
                    self.populate_profile_table(data['result'])
                except Exception as prof_err:
                    self.log_message(f"Profil tablosu doldurma hatasi: {prof_err}", level="ERROR")
                self._update_warning_banner(data['result'])

                # Gömülü 2D Grafikleri Çiz
                try:
                    show_graphs(self.charts_container, data['result'], app=self)
                except Exception as chart_err:
                    self.log_message(f"Grafik cizim hatasi: {chart_err}", level="ERROR")

                # Gömülü 3D Boru Hattı Görünümünü Çiz
                if hasattr(self, "view3d_container"):
                    try:
                        from ui.view_3d import show_3d_pipeline
                        show_3d_pipeline(self.view3d_container, data['result'], app=self)
                    except Exception as v3d_err:
                        self.log_message(f"3D gorunum cizim hatasi: {v3d_err}", level="ERROR")

                try:
                    nb = self.results_panel.widgets.get("res_notebook")
                    current_tab = nb.select() if nb else None
                    keep_tabs = {
                        str(self.results_panel.widgets.get(k))
                        for k in ("tab_schematic", "tab_charts", "tab_3d")
                        if self.results_panel.widgets.get(k) is not None
                    }
                    if current_tab not in keep_tabs:
                        self.results_panel.select_tab("summary")
                except Exception:
                    self.results_panel.select_tab("summary")

                self.log_message(t("log_calc_complete", "Hesaplama başarıyla tamamlandı."), level="INFO")
            else:
                self.reset_progress_button()
                err_msg = data.get("message", str(data)) if isinstance(data, dict) else str(data)
                self._update_footer(t("status_error", "Hata"))
                messagebox.showerror(t("dialog_calc_error_title", "Hesaplama Hatası"), err_msg)
                self.results_panel.append_report(f"\n{t('label_error', 'HATA')}: {err_msg}")

                self.schematic_state = "error"
                self.refresh_schematic()

                self.log_message(t("log_calc_error").format(error=err_msg), level="ERROR")
        except queue.Empty:
            if getattr(self, "is_calculating", False):
                self._calc_poll_id = self.root.after(100, self.check_calc_queue)

    def _update_warning_banner(self, result):
        self.results_panel.hide_warning()
        warnings = []
        choked_code = result.get("choked_code")
        if choked_code in ("choked", "mach_warn"):
            warnings.append(t("warning_choked"))
        elif choked_code is None:
            status = result.get("choked_status", "N/A")
            if status not in ("OK", "N/A", t("choked_status_ok")):
                warnings.append(t("warning_choked"))

        if result.get("pressure_clamped"):
            warnings.append(t("warning_pressure_clamped"))
        if result.get("length_clamped"):
            warnings.append(t("warning_length_clamped"))

        phase_info = result.get("phase_info") or {}
        if phase_info.get("warning_level") in {"warning", "critical"}:
            warning_code = phase_info.get("warning_code")
            if warning_code:
                phase_msg = t(f"phase_warn_{warning_code}", phase_info.get("warning_msg_tr", ""))
            else:
                phase_msg = phase_info.get("warning_msg_tr")
            if phase_msg:
                warnings.append(phase_msg)

        if warnings:
            self.results_panel.show_warning(" | ".join(warnings))

    def populate_results_table(self, result, ui_state=None):
        self.results_panel.clear_results_table()
        if not result:
            return

        target = getattr(self, "_active_calc_target", self.calc_target.get())
        snapshot = ui_state if ui_state is not None else self.get_ui_state()
        rows = self.controller.get_results_table_data(result, target, snapshot)
        for param, value, unit, *extra in rows:
            tag = extra[0] if extra else ""
            self.results_panel.add_result_row(param, value, unit, tag)

    def populate_profile_table(self, result):
        self.results_panel.clear_profile_table()

        profile_data = result.get("profile_data")
        if profile_data and len(profile_data.get("distance", [])) > 0:
            d_list = profile_data.get("distance", [])
            p_list = profile_data.get("pressure", [])
            v_list = profile_data.get("velocity", [])

            for d, p, v in zip(d_list, p_list, v_list):
                try:
                    self.results_panel.add_profile_row(f"{d:.2f}", f"{p:.2f}", f"{v:.2f}")
                except (ValueError, TypeError) as fmt_err:
                    self.log_message(f"Profil verisi bicim hatasi: {fmt_err}", level="WARNING")
            
            self.results_panel.enable_csv_export(True)
        else:
            self.results_panel.enable_csv_export(False)

    def export_profile_to_csv(self):
        self.report_service.export_profile_to_csv()

    # --- Güncelleme İşlevleri ---
    def silent_update_check(self):
        self.update_service.silent_check(async_mode=True)

    def check_updates(self):
        self.update_service.check(async_mode=True)

    def download_latest_release(self):
        self.update_service.download_latest(async_mode=True)

    def open_update_config(self):
        self.update_service.open_config()

    def apply_update_from_zip_file(self):
        self.update_service.apply_update_from_file()

    def apply_update(self, zip_path: str):
        self.update_service.apply_update(zip_path)

if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    if not prompt_for_login(root):
        root.destroy()
        sys.exit(0)
    root.deiconify()
    app = GasFlowCalculatorApp(root)
    root.mainloop()
