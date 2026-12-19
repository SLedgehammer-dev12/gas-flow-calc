import json
import math
import os
import tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from app_paths import get_session_file_path
from data import COOLPROP_GASES
from translations import t
from target_utils import TARGET_PRESSURE_DROP, TARGET_MIN_DIAMETER, normalize_calc_target
from flow_utils import (
    FLOW_MODE_COMPRESSIBLE,
    FLOW_MODE_INCOMPRESSIBLE,
    normalize_flow_mode,
    get_flow_mode_label,
)
from ui.widgets import ValidationHelper


def _safe_num_var(var, default=0.0):
    """Safely read a Tk DoubleVar/IntVar even when the user typed a Turkish comma decimal or cleared the field."""
    try:
        val = var.get()
        if isinstance(val, (int, float)) and not math.isfinite(float(val)):
            return default
        return val
    except tk.TclError:
        try:
            raw = var._tk.globalgetvar(var._name)
            parsed = ValidationHelper.parse_float(raw, default)
            if parsed is None or (isinstance(parsed, (int, float)) and not math.isfinite(float(parsed))):
                return default
            return parsed
        except Exception:
            return default


def _reject_non_finite(const):
    raise ValueError(f"Invalid non-finite JSON numeric constant: {const}")


CUSTOM_NPS_SENTINEL = "__custom__"


def _is_custom_nps(value):
    s = str(value or "").strip()
    return s in (
        CUSTOM_NPS_SENTINEL,
        t("pipe_custom_nps"),
        "Manuel / Özel",
        "Manual / Custom",
        "Özel / Custom",
    )


def _safe_int_var(var, default=0):
    try:
        return var.get()
    except tk.TclError:
        try:
            raw = var._tk.globalgetvar(var._name)
            parsed = ValidationHelper.parse_int(raw, default)
            return default if parsed is None else parsed
        except Exception:
            return default


def _canonical_comp_type(value):
    s = str(value or "").strip().casefold()
    if s in ("mass", "mass %", "kütle %", "kutle %", t("mass_percent", "Kütle %").strip().casefold()):
        return "mass"
    return "mol"


def _localized_comp_type(value):
    return t("mass_percent") if _canonical_comp_type(value) == "mass" else t("mol_percent")


class StateManager:
    def __init__(self, app):
        self.app = app

    def setup_default_state(self):
        self.app.calc_target.set(TARGET_MIN_DIAMETER)

        defaults = {
            "METHANE": "98.0",
            "ETHANE": "1.0",
            "NITROGEN": "0.5",
            "CARBONDIOXIDE": "0.5"
        }

        for gas_id, value in defaults.items():
            self.app.gas_combo.set(COOLPROP_GASES[gas_id]["name"])
            self.app.add_gas_component()
            self.app.gas_components[gas_id].set(value)

        self.app.gas_combo.set(t("select_gas"))
        self.app.update_gas_total()

    def save_project(self):
        try:
            data = self.get_ui_state()
            path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON Files", "*.json")])
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=4, ensure_ascii=False)
                messagebox.showinfo(t("dialog_success"), t("project_saved"))
        except Exception as e:
            messagebox.showerror(t("dialog_error"), f"{t('save_error')}: {str(e)}")

    def load_project(self):
        try:
            path = filedialog.askopenfilename(filetypes=[("JSON Files", "*.json")])
            if path:
                if os.path.getsize(path) > 10 * 1_048_576:
                    raise ValueError(t("err_file_too_large"))
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f, parse_constant=_reject_non_finite)
                if not isinstance(data, dict):
                    raise ValueError(t("err_invalid_project_format"))
                self.set_ui_state(data)
                messagebox.showinfo(t("dialog_success"), t("project_loaded"))
        except Exception as e:
            messagebox.showerror(t("dialog_error"), f"{t('load_error')}: {str(e)}")

    def get_ui_state(self, raw_for_validation=False):
        gas_data = {gas_id: var.get() for gas_id, var in self.app.gas_components.items()}
        fitting_data = {name: _safe_int_var(var, 0) for name, var in self.app.fitting_counts.items()}
        num_fallback = None if raw_for_validation else 0.0
        len_fallback = None if raw_for_validation else 100.0
        t_fallback = None if raw_for_validation else 20.0
        vel_fallback = None if raw_for_validation else 20.0
        f_fallback = None if raw_for_validation else 0.72
        one_fallback = None if raw_for_validation else 1.0
        raw_nps = self.app.nps_combo.get()

        return {
            "gas_components": gas_data,
            "comp_type": _canonical_comp_type(self.app.comp_type.get()),
            "p_in": _safe_num_var(self.app.p_in_var, num_fallback), "p_unit": self.app.p_unit.get(),
            "t_val": _safe_num_var(self.app.t_var, t_fallback), "t_unit": self.app.t_unit.get(),
            "flow_val": _safe_num_var(self.app.flow_var, num_fallback), "flow_unit": self.app.flow_unit.get(),
            "calc_target": self.app.calc_target.get(),
            "thermo_model": self.app.thermo_model.get(),
            "flow_type": normalize_flow_mode(self.app.flow_type.get()),
            "material": self.app.material_combo.get(),
            "opt_weight": self.app.opt_weight_var.get(),
            "fast_calc": self.app.fast_calc_var.get(),
            "len_val": _safe_num_var(self.app.len_var, len_fallback),
            "diam_val": _safe_num_var(self.app.diam_var, num_fallback),
            "thick_val": _safe_num_var(self.app.thick_var, num_fallback),
            "nps_val": CUSTOM_NPS_SENTINEL if _is_custom_nps(raw_nps) else raw_nps,
            "schedule_val": self.app.schedule_combo.get(),
            "smys_val": _safe_num_var(self.app.smys_var, num_fallback),
            "target_p_val": _safe_num_var(self.app.target_p_var, num_fallback), "target_p_unit": self.app.target_p_unit.get(),
            "max_vel_val": _safe_num_var(self.app.max_vel_var, vel_fallback),
            "p_design_val": _safe_num_var(self.app.p_design_var, num_fallback), "p_design_unit": self.app.p_design_unit.get(),
            "factor_f": _safe_num_var(self.app.factor_f, f_fallback),
            "factor_e": _safe_num_var(self.app.factor_e, one_fallback),
            "factor_t": _safe_num_var(self.app.factor_t, one_fallback),
            "fitting_counts": fitting_data,
            "ball_valve_kv": _safe_num_var(self.app.ball_valve_kv, 0.0),
            "advanced_mode": self.app.advanced_mode.get()
        }

    def set_ui_state(self, data):
        if not isinstance(data, dict):
            return
        if getattr(self.app, "is_calculating", False):
            self.app._calc_run_id = getattr(self.app, "_calc_run_id", 0) + 1
            poll_id = getattr(self.app, "_calc_poll_id", None)
            if poll_id is not None and hasattr(self.app, "root"):
                try:
                    self.app.root.after_cancel(poll_id)
                except Exception:
                    pass
                self.app._calc_poll_id = None
            if hasattr(self.app, "reset_progress_button"):
                try:
                    self.app.reset_progress_button()
                except Exception:
                    self.app.is_calculating = False
            else:
                self.app.is_calculating = False

        def _num(key, default=0.0):
            parsed = ValidationHelper.parse_float(data.get(key, default), default)
            return default if parsed is None else parsed

        def _int(val, default=0):
            parsed = ValidationHelper.parse_int(val, default)
            return default if parsed is None else parsed

        for widget in self.app.gas_list_inner.winfo_children():
            widget.destroy()
        self.app.gas_components.clear()

        bind_mw = getattr(getattr(self.app, "gas_panel", None), "_bind_mousewheel", None)
        raw_gases = data.get("gas_components", {})
        if isinstance(raw_gases, dict):
            for gas_id, val in list(raw_gases.items())[:50]:
                if gas_id not in COOLPROP_GASES:
                    continue
                var = tk.StringVar(value=str(val))
                self.app.gas_components[gas_id] = var

                gas_name = COOLPROP_GASES.get(gas_id, {}).get("name", gas_id)

                row_frame = ttk.Frame(self.app.gas_list_inner)
                row_frame.pack(fill="x", pady=2)
                lbl = ttk.Label(row_frame, text=gas_name, width=25)
                lbl.pack(side="left")

                entry = ttk.Entry(row_frame, textvariable=var, width=8)
                entry.pack(side="left", padx=5)
                var.trace_add("write", lambda *args: self.app.update_gas_total())

                btn = ttk.Button(row_frame, text="X", width=3, command=lambda gid=gas_id, w=row_frame: self.app.remove_gas(gid, w))
                btn.pack(side="left")
                if callable(bind_mw):
                    for w in (row_frame, lbl, entry, btn):
                        bind_mw(w)

        self.app.update_gas_total()

        self.app.comp_type.set(_localized_comp_type(data.get("comp_type", "mol")))
        self.app.p_in_var.set(_num("p_in", 0))
        self.app.p_unit.set(data.get("p_unit", "Barg"))
        if hasattr(self.app, "process_panel") and callable(getattr(self.app.process_panel, "_on_p_unit_changed", None)):
            try:
                self.app.process_panel._on_p_unit_changed()
            except Exception:
                pass
        self.app.t_var.set(_num("t_val", 25))
        self.app.t_unit.set(data.get("t_unit", "°C"))
        if hasattr(self.app, "process_panel") and callable(getattr(self.app.process_panel, "_on_temp_unit_changed", None)):
            try:
                self.app.process_panel._on_temp_unit_changed()
            except Exception:
                pass
        self.app.flow_var.set(_num("flow_val", 0))
        self.app.flow_unit.set(data.get("flow_unit", "Sm³/h"))
        self.app.calc_target.set(normalize_calc_target(data.get("calc_target"), default=TARGET_MIN_DIAMETER))
        self.app.thermo_model.set(data.get("thermo_model", "CoolProp (High Accuracy EOS)"))
        flow_mode = normalize_flow_mode(data.get("flow_type", FLOW_MODE_COMPRESSIBLE))
        self.app.flow_type.set(
            get_flow_mode_label(flow_mode, t("flow_compressible"), t("flow_incompressible"))
        )
        self.app.material_combo.set(data.get("material", "API 5L Grade B"))
        self.app._on_material_changed()
        if hasattr(self.app, "opt_weight_var"):
            self.app.opt_weight_var.set(bool(data.get("opt_weight", False)))
        if hasattr(self.app, "fast_calc_var"):
            self.app.fast_calc_var.set(bool(data.get("fast_calc", True)))
        if "smys_val" in data:
            self.app.smys_var.set(_num("smys_val", 0))
        nps_val = data.get("nps_val", "")
        if nps_val:
            mapped_nps = t("pipe_custom_nps") if _is_custom_nps(nps_val) else nps_val
            self.app.nps_combo.set(mapped_nps)
            self.app._on_nps_changed()
            schedule_val = data.get("schedule_val", "")
            if schedule_val and not _is_custom_nps(nps_val):
                self.app.schedule_combo.set(schedule_val)
        else:
            try:
                self.app.nps_combo.set("")
                self.app.schedule_combo.set("")
                self.app.schedule_combo.config(values=[])
                if hasattr(self.app, "ent_diam"):
                    self.app.ent_diam.config(state="normal")
                if hasattr(self.app, "ent_thick"):
                    self.app.ent_thick.config(state="normal")
            except Exception:
                pass
        self.app.len_var.set(_num("len_val", 100))
        self.app.diam_var.set(_num("diam_val", 0))
        self.app.thick_var.set(_num("thick_val", 0))
        self.app.target_p_var.set(_num("target_p_val", 0))
        self.app.target_p_unit.set(data.get("target_p_unit", "Barg"))
        if hasattr(self.app, "pipe_panel") and callable(getattr(self.app.pipe_panel, "_on_target_p_unit_changed", None)):
            try:
                self.app.pipe_panel._on_target_p_unit_changed()
            except Exception:
                pass
        self.app.max_vel_var.set(_num("max_vel_val", 20))
        self.app.p_design_var.set(_num("p_design_val", 0))
        self.app.p_design_unit.set(data.get("p_design_unit", "Barg"))
        self.app.factor_f.set(_num("factor_f", 0.72))
        self.app.factor_e.set(_num("factor_e", 1.0))
        self.app.factor_t.set(_num("factor_t", 1.0))
        self.app.ball_valve_kv.set(_num("ball_valve_kv", 0))
        self.app.advanced_mode.set(bool(data.get("advanced_mode", False)))

        for var in self.app.fitting_counts.values():
            var.set(0)
        fit_data = data.get("fitting_counts", {})
        if isinstance(fit_data, dict):
            for name, val in fit_data.items():
                if name in self.app.fitting_counts:
                    self.app.fitting_counts[name].set(_int(val, 0))

        # Clear stale results from any previous calculation
        self.app.last_result = None
        self.app.schematic_state = "pending"
        if hasattr(self.app, "results_panel"):
            try:
                self.app.results_panel.clear_results_table()
                self.app.results_panel.clear_profile_table()
                self.app.results_panel.clear_report()
                self.app.results_panel.hide_warning()
                self.app.results_panel.enable_csv_export(False)
            except Exception:
                pass
        if hasattr(self.app, "charts_container"):
            try:
                from ui.graphs import clear_graphs
                clear_graphs(self.app.charts_container)
            except Exception:
                pass
        if hasattr(self.app, "view3d_container"):
            try:
                from ui.view_3d import clear_3d_pipeline
                clear_3d_pipeline(self.app.view3d_container)
            except Exception:
                pass
        self.app.update_ui_visibility()
        if hasattr(self.app, "refresh_schematic"):
            self.app.refresh_schematic()

    def _get_session_file_path(self):
        return get_session_file_path()

    def _save_session_for_lang_change(self):
        tmp_path = None
        try:
            session_data = self.get_ui_state()
            session_path = self._get_session_file_path()
            session_dir = os.path.dirname(session_path) or "."
            os.makedirs(session_dir, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="w", dir=session_dir, prefix=".session_", suffix=".tmp",
                encoding="utf-8", delete=False,
            ) as tmp:
                tmp_path = tmp.name
                json.dump(session_data, tmp, indent=2, ensure_ascii=False)
            if os.name != "nt":
                try:
                    os.chmod(tmp_path, 0o600)
                except OSError:
                    pass
            os.replace(tmp_path, session_path)
        except Exception as e:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
            self.app.log_message(f"Oturum kaydetme hatasi: {e}", level="WARNING")

    def _restore_session_after_lang_change(self):
        session_path = self._get_session_file_path()
        if not os.path.exists(session_path):
            return
        try:
            if os.path.getsize(session_path) > 10 * 1_048_576:
                raise ValueError(t("err_file_too_large"))
            with open(session_path, "r", encoding="utf-8") as f:
                session_data = json.load(f, parse_constant=_reject_non_finite)
            if not isinstance(session_data, dict):
                raise ValueError(t("err_invalid_project_format"))
            self.set_ui_state(session_data)
            os.remove(session_path)
            self.app.log_message(f"{t('msg_program_started')} - {t('session_restored_log')}", level="INFO")
        except Exception as e:
            self.app.log_message(f"Oturum geri yukleme hatasi: {e}", level="WARNING")
            try:
                os.remove(session_path)
            except OSError:
                pass
