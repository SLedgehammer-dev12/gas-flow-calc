import math
from translations import t
from data import PIPE_ROUGHNESS, FITTING_K_FACTORS
from calculations import GasFlowCalculator
from format_utils import safe_format, safe_number, safe_text
from constants import convert_pressure_to_pa, convert_temperature_to_k
from flow_utils import FLOW_MODE_INCOMPRESSIBLE, normalize_flow_mode
from target_utils import (
    TARGET_PRESSURE_DROP,
    TARGET_MAX_LENGTH,
    TARGET_MIN_DIAMETER,
)
from ui.widgets import ValidationHelper


class GasFlowController:
    def __init__(self, calculator=None):
        self.calculator = calculator or GasFlowCalculator()

    def _parse_float(self, val, default=0.0):
        if val is None or val == "" or isinstance(val, bool):
            return default
        if isinstance(val, (int, float)):
            fval = float(val)
            return fval if math.isfinite(fval) else default
        parsed = ValidationHelper.parse_float(val, default)
        if parsed is None or not math.isfinite(parsed):
            return default
        return parsed

    def _parse_int(self, val, default=0):
        if val is None or val == "" or isinstance(val, bool):
            return default
        if isinstance(val, int):
            return val
        parsed = ValidationHelper.parse_int(val, default)
        return default if parsed is None else parsed

    def _read_ui_float(self, ui_state, key, omitted_default=None):
        if key not in ui_state:
            return omitted_default
        return self._parse_float(ui_state.get(key), default=None)

    def prepare_inputs(self, ui_state, mole_fractions_override=None):
        """Converts raw UI state dict into calculations input dict and validates it."""
        errors = []
        
        # 1. Gas Composition
        mole_fractions = {}
        if mole_fractions_override is not None:
            mole_fractions = mole_fractions_override
        else:
            gas_components = ui_state.get("gas_components", {})
            if not gas_components:
                errors.append(t("validation_add_gas", "Lütfen en az bir gaz bileşeni ekleyin."))
            else:
                total_mole = sum(self._parse_float(v) for v in gas_components.values())
                if total_mole <= 0:
                    errors.append(t("val_mole_total_positive", "Gaz oranları toplamı pozitif olmalıdır."))
                else:
                    mole_fractions = {k: self._parse_float(v)/total_mole for k, v in gas_components.items() if self._parse_float(v) > 0}
                    
        comp_type_str = str(ui_state.get("comp_type", "")).strip().casefold()
        mass_labels = {"mass", "kütle %", "kutle %", "mass %", t("mass_percent", "Kütle %").strip().casefold()}
        if comp_type_str in mass_labels and mole_fractions:
            mole_fractions = self.calculator.mass_to_mole_fraction(mole_fractions)
            
        # 2. Basic Params Validation (convert pressure & temperature to SI first)
        p_in_val = self._read_ui_float(ui_state, "p_in", None)
        p_unit_val = ui_state.get("p_unit") or "Barg"
        if p_in_val is None:
            P_in = 0.0
            errors.append(t("val_pressure_positive", "Giriş basıncı pozitif olmalıdır."))
        else:
            try:
                P_in = convert_pressure_to_pa(p_in_val, p_unit_val)
            except ValueError:
                P_in = 0.0
            # Allow 0 Barg (1.01325 Bara > 0), reject non-positive absolute pressure or negative gauge below vacuum
            if P_in <= 0:
                errors.append(t("val_pressure_positive", "Giriş basıncı pozitif olmalıdır."))
            elif P_in > 1001.5e5:
                errors.append(t("val_pressure_max", "Giriş basıncı 1000 bar'dan büyük olamaz."))

        t_val = self._read_ui_float(ui_state, "t_val", 25.0)
        t_unit_val = ui_state.get("t_unit") or "°C"
        if t_val is None:
            T = 0.0
            errors.append(t("val_temp_abs_zero", "Sıcaklık mutlak sıfırdan büyük olmalıdır."))
        else:
            try:
                T = convert_temperature_to_k(t_val, t_unit_val)
            except ValueError:
                T = 0.0
            if T <= 0:
                errors.append(t("val_temp_abs_zero", "Sıcaklık mutlak sıfırdan büyük olmalıdır."))
            elif T > 773.15:
                errors.append(t("val_temp_max", "Sıcaklık 500°C'den büyük olamaz."))

        flow_val = self._read_ui_float(ui_state, "flow_val", None)
        if flow_val is None or flow_val <= 0:
            errors.append(t("val_flow_positive", "Akış debisi pozitif olmalıdır."))
        elif flow_val > 1e8:
            errors.append(t("val_flow_too_high", "Akış debisi çok yüksek. Lütfen değeri kontrol edin."))

        target = ui_state.get("calc_target")

        len_val = self._read_ui_float(ui_state, "len_val", 100.0)
        diam_val = self._read_ui_float(ui_state, "diam_val", None)
        thick_val = self._read_ui_float(ui_state, "thick_val", None)
        target_p_val = self._read_ui_float(ui_state, "target_p_val", None)
        max_vel = self._read_ui_float(ui_state, "max_vel_val", 20.0)
        p_design_val = self._read_ui_float(ui_state, "p_design_val", None)
        factor_f = self._read_ui_float(ui_state, "factor_f", 0.72)
        factor_e = self._read_ui_float(ui_state, "factor_e", 1.0)
        factor_t = self._read_ui_float(ui_state, "factor_t", 1.0)
        smys_val = self._read_ui_float(ui_state, "smys_val", None)

        flow_type = ui_state.get("flow_type")
        flow_mode = normalize_flow_mode(flow_type)

        target_p_unit = ui_state.get("target_p_unit") or "Barg"
        if target_p_val is None:
            abs_pa_target = 0.0
        else:
            try:
                abs_pa_target = convert_pressure_to_pa(target_p_val, target_p_unit)
            except ValueError:
                abs_pa_target = 0.0

        if target == TARGET_PRESSURE_DROP:
            if len_val is None or len_val <= 0:
                errors.append(t("val_length_positive", "Boru uzunluğu pozitif olmalıdır."))
            if diam_val is None or diam_val <= 0:
                errors.append(t("val_diameter_positive", "Boru çapı pozitif olmalıdır."))
            if thick_val is None or thick_val <= 0:
                errors.append(t("val_thickness_positive", "Et kalınlığı pozitif olmalıdır."))
            elif diam_val is not None and thick_val >= diam_val / 2:
                errors.append(t("val_thickness_range", "Et kalınlığı yarıçaptan küçük olmalıdır."))
        elif target == TARGET_MAX_LENGTH:
            if target_p_val is None or abs_pa_target <= 0:
                errors.append(t("val_target_pressure_positive", "Hedef çıkış basıncı pozitif olmalıdır."))
            elif P_in > 0 and abs_pa_target >= P_in:
                errors.append(t("val_target_pressure_below_inlet", "Hedef çıkış basıncı giriş basıncından küçük olmalıdır."))
            if diam_val is None or diam_val <= 0:
                errors.append(t("val_diameter_positive", "Boru çapı pozitif olmalıdır."))
            if thick_val is None or thick_val <= 0:
                errors.append(t("val_thickness_positive", "Et kalınlığı pozitif olmalıdır."))
            elif diam_val is not None and thick_val >= diam_val / 2:
                errors.append(t("val_thickness_range", "Et kalınlığı yarıçaptan küçük olmalıdır."))
        elif target == TARGET_MIN_DIAMETER:
            if max_vel is None or max_vel <= 0:
                errors.append(t("val_max_velocity_positive", "Maksimum hız limiti pozitif olmalıdır."))
            if p_design_val is None or p_design_val <= 0:
                errors.append(t("val_design_pressure_positive", "Tasarım basıncı pozitif olmalıdır."))
            if flow_mode != FLOW_MODE_INCOMPRESSIBLE and (len_val is None or len_val <= 0):
                errors.append(t("val_length_required_compressible", "Sıkıştırılabilir akış çap hesabı için boru uzunluğu gereklidir."))
            if (
                factor_f is None or factor_f <= 0
                or factor_e is None or factor_e <= 0
                or factor_t is None or factor_t <= 0
            ):
                errors.append(t("val_design_factors_positive", "Tasarım faktörleri (F, E, T) pozitif olmalıdır."))
            if smys_val is None or smys_val <= 0:
                errors.append(t("val_smys_positive", "Minimum çap hesabı için SMYS (akma dayanımı) pozitif olmalıdır."))

        D_inner = (diam_val or 0.0) - 2 * (thick_val or 0.0)
        if target != TARGET_MIN_DIAMETER and diam_val is not None and thick_val is not None and D_inner <= 0:
            msg_invalid_d = t("val_invalid_diameter", "Geçersiz boru çapı/kalınlığı. İç çap negatif veya sıfır olamaz.")
            if not any(msg_invalid_d in e for e in errors):
                errors.append(msg_invalid_d)

        if errors:
            return None, errors

        len_val = 0.0 if len_val is None else len_val
        diam_val = 0.0 if diam_val is None else diam_val
        thick_val = 0.0 if thick_val is None else thick_val
        max_vel = 20.0 if max_vel is None else max_vel
        p_design_val = 0.0 if p_design_val is None else p_design_val
        factor_f = 0.72 if factor_f is None else factor_f
        factor_e = 1.0 if factor_e is None else factor_e
        factor_t = 1.0 if factor_t is None else factor_t
        smys_val = 0.0 if smys_val is None else smys_val
            
        # Design pressure conversion
        p_design_unit = ui_state.get("p_design_unit") or "Barg"
        abs_pa_design = convert_pressure_to_pa(p_design_val, p_design_unit)
        P_design_gauge = max(0, abs_pa_design - 101325)
        
        # Fittings K (separate base_k and ball_valve_count so min-diameter re-evaluates Kv dynamically)
        base_k = 0.0
        ball_valve_count = 0
        ball_valve_kv = self._parse_float(ui_state.get("ball_valve_kv", 0))
        fitting_counts = ui_state.get("fitting_counts", {})
        for name, count_val in fitting_counts.items():
            count = self._parse_int(count_val)
            if count > 0 and name in FITTING_K_FACTORS:
                if name == "Küresel Vana (Tam Açık)" and ball_valve_kv > 0:
                    ball_valve_count += count
                else:
                    base_k += FITTING_K_FACTORS[name] * count
        total_k = base_k
        if ball_valve_count > 0:
            if ball_valve_kv > 0 and D_inner > 0:
                total_k += ball_valve_count * 1.5989e-3 * (D_inner ** 4) / (ball_valve_kv ** 2)
            else:
                total_k += ball_valve_count * FITTING_K_FACTORS["Küresel Vana (Tam Açık)"]

        material = ui_state.get("material", "API 5L Grade B")

        return {
            "P_in": P_in, "T": T, "mole_fractions": mole_fractions,
            "library_choice": ui_state.get("thermo_model"),
            "flow_rate": flow_val, "flow_unit": ui_state.get("flow_unit"),
            "D_inner": D_inner, "L": len_val,
            "roughness": PIPE_ROUGHNESS.get(material, 4.57e-5),
            "base_k": base_k,
            "ball_valve_count": ball_valve_count,
            "ball_valve_kv": ball_valve_kv,
            "total_k": total_k,
            "flow_property": flow_type,
            "flow_mode": flow_mode,
            "target": target,
            "P_out_target": abs_pa_target if target == TARGET_MAX_LENGTH else 0,

            # Min Diameter additions
            "max_velocity": max_vel,
            "optimize_weight": ui_state.get("opt_weight", False),
            "fast_calculation": ui_state.get("fast_calc", False),
            "P_design": P_design_gauge,
            "material": material,
            "SMYS": smys_val,
            "F": factor_f,
            "E": factor_e,
            "T_factor": factor_t,
            "advanced_mode": ui_state.get("advanced_mode", False),
        }, None

    def get_results_table_data(self, result, target, ui_state):
        """Returns a list of tuples (param, value, unit, tag) to populate the results treeview."""
        if not result: return []
        rows = []
        
        if target == TARGET_PRESSURE_DROP:
            rows.append((t("label_inlet_pressure", "Giriş Basıncı"), safe_format(self._parse_float(ui_state.get('p_in', 0)), ".2f"), ui_state.get('p_unit', '')))
            rows.append((t("label_outlet_pressure", "Çıkış Basıncı"), safe_format(safe_number(result['P_out'], 0.0)/1e5, ".4f"), "bara"))
            rows.append((t("label_total_pressure_drop", "Toplam Basınç Kaybı"), safe_format(safe_number(result['delta_p_total'], 0.0)/1e5, ".4f"), "bar"))
            rows.append((t("label_inlet_velocity", "Giriş Hızı"), safe_format(result['velocity_in'], ".2f"), "m/s"))
            rows.append((t("label_outlet_velocity", "Çıkış Hızı"), safe_format(result['velocity_out'], ".2f"), "m/s"))

        elif target == TARGET_MAX_LENGTH:
            if "error" in result:
                rows.append((t("label_status", "Durum"), t("label_error", "HATA"), "", "error"))
                rows.append((t("label_message", "Mesaj"), safe_text(result['error']), ""))
            else:
                rows.append((t("label_max_length", "Maksimum Uzunluk"), safe_format(result['L_max'], ".2f"), "m"))
                rows.append(("Reynolds", safe_format(result['Re'], ".0f"), ""))
                rows.append((t("label_friction_factor", "Sürtünme Faktörü (f)"), safe_format(result.get('f'), ".5f"), ""))
                rows.append((t("label_inlet_velocity", "Giriş Hızı"), safe_format(result.get('velocity_in'), ".2f"), "m/s"))
                rows.append((t("label_outlet_velocity", "Çıkış Hızı"), safe_format(result.get('velocity_out'), ".2f"), "m/s"))
                rows.append((t("label_outlet_pressure", "Çıkış Basıncı"), safe_format(safe_number(result.get('P_out'), 0.0)/1e5, ".4f"), "bara"))

        elif target == TARGET_MIN_DIAMETER:
            if result.get('selected_pipe'):
                p = result['selected_pipe']
                rows.append((t("label_selected_pipe", "Seçilen Boru"), f"{safe_text(p['nominal'])}\"", f"Sch {safe_text(p['schedule'])}", "success"))
                rows.append((t("label_inner_diameter", "İç Çap"), safe_format(p['D_inner_mm'], ".2f"), "mm"))
                if 'weight_per_m' in p:
                    rows.append((t("unit_weight", "Birim Ağırlık"), safe_format(p['weight_per_m'], ".2f"), "kg/m"))
                rows.append((t("label_outlet_velocity", "Çıkış Hızı"), safe_format(result['velocity_out'], ".2f"), "m/s"))
                rows.append((t("label_limit_velocity", "Limit Hız"), safe_format(result['max_vel'], ".2f"), "m/s"))

                status_code = result.get('velocity_status_code')
                if status_code == "ok":
                    vel_status_text = t("vel_status_ok", result.get('velocity_status', 'Uygun'))
                    status_tag = "success"
                elif status_code == "exceeded":
                    vel_status_text = t("vel_status_exceeded", result.get('velocity_status', 'Hız Limiti Aşıldı'))
                    status_tag = "warning"
                else:
                    vel_status_text = result.get('velocity_status', '')
                    vel_status_lower = str(vel_status_text).casefold()
                    status_tag = "success" if any(ok in vel_status_lower for ok in ("uygun", "suitable", "ok")) else "warning"
                rows.append((t("label_status", "Durum"), vel_status_text, "", status_tag))

                if 'alternatives' in result and result['alternatives']:
                    rows.append(("", "", ""))
                    title = t("label_alternative_options", "Alternatif Seçenekler")
                    rows.append((f"--- {title} ---", "", "", "warning"))
                    for key, alt in result['alternatives'].items():
                        p_alt = alt['pipe']
                        note_key = alt.get('note_key')
                        alt_note = t(note_key, alt.get('note', '')) if note_key else safe_text(alt.get('note', ''))
                        rows.append((f"[★] {alt_note}", f"{safe_text(p_alt['nominal'])}\" Sch {safe_text(p_alt['schedule'])}", ""))
                        if 'weight_per_m' in p_alt:
                            rows.append((f"   ↳ {t('unit_weight', 'Birim Ağırlık')}", safe_format(p_alt['weight_per_m'], ".2f"), "kg/m"))
                        if 'result' in alt and 'velocity_out' in alt['result']:
                            rows.append((f"   ↳ {t('label_outlet_velocity', 'Çıkış Hızı')}", safe_format(alt['result']['velocity_out'], ".2f"), "m/s"))
            else:
                rows.append((t("label_status", "Durum"), t("label_no_pipe_found", "Uygun Boru Yok"), "", "error"))

        if result.get("pressure_clamped"):
            rows.append((t("label_warning", "Uyarı"), t("warning_pressure_clamped"), "", "warning"))
        if result.get("length_clamped"):
            rows.append((t("label_warning", "Uyarı"), t("warning_length_clamped"), "", "warning"))

        if 'm_dot' in result:
             rows.append((t("label_mass_flow", "Kütlesel Debi"), safe_format(result['m_dot'], ".4f"), "kg/s"))

        phase_info = result.get('phase_info')
        if isinstance(phase_info, dict) and phase_info:
            tag = {
                'ok': 'success',
                'warning': 'warning',
                'critical': 'error',
            }.get(phase_info.get('warning_level', 'ok'), '')
            phase_key_map = {
                "gas": "phase_label_gas",
                "liquid": "phase_label_liquid",
                "two_phase": "phase_label_twophase",
                "supercritical": "phase_label_supercritical",
                "unknown": "phase_label_unknown",
            }
            phase_key = phase_key_map.get(phase_info.get("phase"))
            phase_label = t(phase_key, phase_info.get('phase_label_tr', '-')) if phase_key else safe_text(phase_info.get('phase_label_tr', '-'))
            rows.append((t("label_fluid_phase", "Akışkan Fazı"), phase_label, "", tag))
            vapor_quality = phase_info.get('vapor_quality')
            if vapor_quality is not None:
                rows.append((t("label_vapor_quality", "Buhar Kalitesi (Q)"), safe_format(vapor_quality, ".3f"), "[-]"))
            formula_mode = phase_info.get('formula_mode')
            if formula_mode:
                formula_label = t(f"formula_label_{formula_mode}", phase_info.get('formula_label_tr', ''))
            else:
                formula_label = phase_info.get('formula_label_tr')
            if formula_label:
                rows.append((t("label_formula_set", "Formül Seti"), safe_text(formula_label), ""))
            transition_distance = phase_info.get('transition_to_two_phase_m')
            if transition_distance is not None:
                rows.append((t("label_two_phase_transition", "İki Faz Geçişi"), safe_format(transition_distance, ".2f"), "m", tag))

        erosion = safe_number(result.get("erosion_velocity"))
        if erosion is not None:
            vel = safe_number(result.get("velocity_out"), 0.0) or 0.0
            status = "success" if vel < erosion else "warning"
            rows.append((t("label_erosion_velocity", "Erozyon Hız Limiti (API RP 14E)"), safe_format(erosion, ".2f"), "m/s", status))
            rows.append((t("label_actual_velocity", "Gerçek Hız"), safe_format(vel, ".2f"), "m/s"))

        emp = result.get("empirical")
        if isinstance(emp, dict) and emp:
            rows.append(("", "", ""))
            rows.append((f"--- {t('label_empirical_comparison', 'Empirik Model Karşılaştırması')} ---", "", "", "warning"))
            for model_key, label in [
                ("weymouth", "Weymouth"),
                ("panhandle_a", "Panhandle A"),
                ("panhandle_b", "Panhandle B"),
            ]:
                entry = emp.get(model_key) or {}
                dp = entry.get("delta_p", 0)
                p_out = entry.get("P_out", 0)
                rows.append((label, safe_format(dp / 1e5, ".4f"), "bar"))
                rows.append((f"  ↳ {t('label_outlet_pressure', 'Çıkış Basıncı')}", safe_format(p_out / 1e5, ".4f"), "bara"))

        return rows
