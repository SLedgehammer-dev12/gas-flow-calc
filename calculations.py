
import math
import threading
from concurrent.futures import ThreadPoolExecutor
import CoolProp.CoolProp as CP
from data import COOLPROP_GASES, PIPE_MATERIALS
from flow_utils import FLOW_MODE_INCOMPRESSIBLE, normalize_flow_mode
from constants import (
    R_J_MOL_K, STD_PRESSURE_PA, STD_TEMP_K, MIN_PRESSURE_PA,
    BAR_TO_PA, G_PER_MOL_TO_KG_PER_MOL, CELSIUS_TO_KELVIN,
    DAK_NR_MAX_ITER, DAK_RHO_R_CONVERGENCE,
    THREAD_POOL_MAX_WORKERS, FUTURE_TIMEOUT_SEC, THERMO_CACHE_MAXSIZE,
)

try:
    from pyaga8 import Composition as _pyaga8_Composition
    from pyaga8 import Gerg2008 as _pyaga8_Gerg2008
    from pyaga8 import Detail as _pyaga8_Detail
    _PYAGA8_AVAILABLE = True
except ImportError:
    _PYAGA8_AVAILABLE = False

# Modular imports
from eos.solver import solve_cubic
from eos.models import calculate_cubic_eos_props as _module_cubic_eos
from flow.utils import (
    churchill_friction_factor,
    lee_gonzalez_eakin_viscosity,
    single_phase_segment_loss,
    liquid_acceleration_loss,
    two_phase_segment_loss,
    compute_empirical_pressure_drop,
    compute_erosion_limit,
    PHASE_LABEL_GAS, PHASE_LABEL_LIQUID, PHASE_LABEL_TWO_PHASE,
    PHASE_LABEL_SUPERCRITICAL, PHASE_LABEL_UNKNOWN,
    FORMULA_LABEL_LM, FORMULA_LABEL_DW_CHURCHILL,
    FORMULA_LABEL_DW_INCOMPRESSIBLE, FORMULA_LABEL_DW_COMPRESSIBLE,
    WARN_LIQUID_DETECTED, WARN_CRYOGENIC_RISK, WARN_TWO_PHASE,
    WARN_TWO_PHASE_ENVELOPE, WARN_LOW_TEMP_SOLID, WARN_PT_NOT_SOLVED,
    WARN_PHASE_UNKNOWN,
)
from thermo.utils import (
    COOLPROP_LOCK,
    cp_propssi, cp_abstract_state, build_gas_name_lookup,
    normalize_gas_name as thermo_normalize_gas_name,
    get_pure_component_props,
    calculate_standard_density, ideal_gas_sonic_velocity,
    calculate_mixture_cp_cv,
)
from pipe.selector import get_sorted_pipes as _module_get_sorted_pipes, calculate_pipe_weight_api5l, nd_sort_key

_GAS_NAME_LOOKUP = build_gas_name_lookup(COOLPROP_GASES)


class GasFlowCalculator:

    @staticmethod
    def _solve_cubic(a2, a1, a0):
        return solve_cubic(a2, a1, a0)

    def __init__(self):
        self.log_callback = None
        self._std_density_cache = {}
        self._thermo_cache = {}
        self._phase_cache = {}
        self._phase_envelope_cache = {}
        self._triple_point_cache = {}
        self._cache_lock = threading.Lock()
        self._last_composition_hash = None
        self._sorted_pipes_cache = {}

    @staticmethod
    def _pressure_cache_key(P):
        return round(P, 2) if abs(P) < 5e4 else round(P, -1)

    def set_log_callback(self, callback):
        """Log mesajlarını dışarıya (örn. GUI) iletmek için callback fonksiyonu.
        Not: calculate_min_diameter alternatifleri ThreadPoolExecutor'da çalıştırdığı için callback thread-safe olmalıdır."""
        self.log_callback = callback

    def log(self, message, level="INFO"):
        if self.log_callback:
            self.log_callback(message, level)

    def clear_thermo_cache(self, mole_fractions=None):
        with self._cache_lock:
            force_clear = True
            if mole_fractions is not None:
                comp_hash = self._composition_key(mole_fractions)
                if comp_hash == self._last_composition_hash:
                    force_clear = False
                else:
                    self._last_composition_hash = comp_hash
            if force_clear:
                self._thermo_cache.clear()
                self._phase_cache.clear()
                self._std_density_cache.clear()
                self._phase_envelope_cache.clear()
                self._triple_point_cache.clear()

    def _cache_put(self, cache, key, value, maxsize=THERMO_CACHE_MAXSIZE):
        if key not in cache and maxsize and len(cache) >= maxsize:
            try:
                cache.pop(next(iter(cache)))
            except StopIteration:
                pass
        cache[key] = value

    def _composition_key(self, mole_fractions):
        items = sorted((k, round(v, 6)) for k, v in mole_fractions.items() if v > 0)
        return tuple(items)

    def build_mixture_string(self, mole_fractions):
        normalized = self.normalize_mole_fractions(mole_fractions)
        return "&".join([f"{gas}[{fraction:.6f}]" for gas, fraction in normalized.items()])

    def normalize_mole_fractions(self, mole_fractions):
        total_moles = 0.0
        moles = {}
        for gas, fraction in mole_fractions.items():
            val = float(fraction) if fraction else 0.0
            if not math.isfinite(val) or val < 0:
                raise ValueError(f"Gecersiz gaz orani ({gas}): {fraction}")
            if val > 0:
                canonical = self.normalize_gas_name(gas)
                moles[canonical] = moles.get(canonical, 0.0) + val
                total_moles += val
        if total_moles <= 0:
            raise ValueError("Toplam mol sifir!")
        return {k: v / total_moles for k, v in moles.items()}

    def normalize_gas_name(self, gas):
        return thermo_normalize_gas_name(gas, _GAS_NAME_LOOKUP)

    def validate_inputs(self, inputs, require_diameter=False):
        if not inputs.get("mole_fractions"):
            raise ValueError("Gaz bilesimi bos olamaz.")
        for key in ("P_in", "T", "flow_rate", "L", "roughness", "total_k"):
            if key in inputs:
                raw = inputs[key]
                if raw is None or not math.isfinite(float(raw)):
                    raise ValueError(f"Gecersiz sayisal girdi ({key}).")
        if inputs.get("P_in", 0) <= MIN_PRESSURE_PA:
            raise ValueError(f"Giris basinci en az {MIN_PRESSURE_PA:.0f} Pa olmalidir.")
        if inputs.get("T", 0) <= 0:
            raise ValueError("Sicaklik pozitif olmalidir.")
        if inputs.get("flow_rate", 0) <= 0:
            raise ValueError("Debi pozitif olmalidir.")
        if require_diameter:
            d_in = inputs.get("D_inner", 0)
            if not math.isfinite(float(d_in)) or d_in <= 0:
                raise ValueError("Boru ic capi pozitif olmalidir.")
        if inputs.get("L", 0) < 0:
            raise ValueError("Boru uzunlugu negatif olamaz.")
        if inputs.get("roughness", 0) < 0:
            raise ValueError("Puruzluluk negatif olamaz.")
        if inputs.get("total_k", 0) < 0:
            raise ValueError("Toplam K degeri negatif olamaz.")

    def mass_to_mole_fraction(self, mass_fractions):
        mw_map = {}
        mole_sum = 0.0
        positive_items = []
        for gas, mass_pct in mass_fractions.items():
            val = float(mass_pct) if mass_pct is not None else 0.0
            if not math.isfinite(val) or val < 0:
                raise ValueError(f"Gecersiz kutle orani ({gas}): {mass_pct}")
            if val == 0:
                continue
            canonical = self.normalize_gas_name(gas)
            try:
                MW = float(cp_propssi('M', canonical)) * 1000
            except Exception as e:
                raise ValueError(f"Molar kutle alinamadi ({canonical}): {e}") from e
            mw_map[canonical] = MW
            mole_sum += val / MW
            positive_items.append((gas, canonical, val))
        if mole_sum <= 0:
            raise ValueError("Kutle kesirleri toplami pozitif olmalidir.")
        return {
            gas: (val / mw_map[canonical]) / mole_sum
            for gas, canonical, val in positive_items
        }

    def is_mass_flow_unit(self, flow_unit):
        return str(flow_unit).strip().casefold() in ("kg/s", "kg/h", "lb/s", "lb/h")

    def calculate_mass_flow_rate(self, flow_rate, flow_unit, standard_density):
        unit = str(flow_unit).strip().replace("³", "3").casefold()
        val = float(flow_rate)
        mass_factors = {
            "kg/s": 1.0,
            "kg/h": 1.0 / 3600.0,
            "lb/s": 0.45359237,
            "lb/h": 0.45359237 / 3600.0,
        }
        if unit in mass_factors:
            return val * mass_factors[unit]

        if not (math.isfinite(standard_density) and standard_density > 0):
            raise ValueError("Hacimsel debi donusumu icin standart yogunluk pozitif olmalidir.")

        # shortcut: Nm3 ignores Z_n/Z_s ratio and MMSCFD uses ISO 15C base (~0.2% vs API 60F)
        nm3_to_sm3 = STD_TEMP_K / CELSIUS_TO_KELVIN
        mmscfd_to_sm3s = 28316.846592 / 86400.0
        vol_to_sm3s = {
            "sm3/h": 1.0 / 3600.0,
            "sm3/s": 1.0,
            "sm3/d": 1.0 / 86400.0,
            "nm3/h": nm3_to_sm3 / 3600.0,
            "nm3/s": nm3_to_sm3,
            "mmscfd": mmscfd_to_sm3s,
        }
        if unit in vol_to_sm3s:
            return val * vol_to_sm3s[unit] * standard_density

        raise ValueError(f"Unsupported flow unit: {flow_unit}")

    def get_friction_factor(self, Re, relative_roughness):
        return self.get_churchill_friction_factor(Re, relative_roughness)

    def get_churchill_friction_factor(self, Re, relative_roughness):
        return churchill_friction_factor(Re, relative_roughness, log_callback=self.log)

    def _lee_gonzalez_eakin_viscosity(self, T, density_kg_m3, MW_kg_kmol):
        return lee_gonzalez_eakin_viscosity(T, density_kg_m3, MW_kg_kmol)

    def get_pure_component_props(self, gas_id):
        return get_pure_component_props(gas_id)

    def calculate_cubic_eos_props(self, P, T, mole_fractions, EOS_type):
        normalized = self.normalize_mole_fractions(mole_fractions)
        return _module_cubic_eos(P, T, normalized, EOS_type, log_callback=self.log)

    def create_coolprop_state(self, mole_fractions):
        normalized = self.normalize_mole_fractions(mole_fractions)
        if len(normalized) == 0:
            return None
        try:
            fluids = []
            fractions = []
            for gas, fraction in normalized.items():
                gas_id = COOLPROP_GASES.get(gas, {}).get("id", gas)
                fluids.append(gas_id)
                fractions.append(fraction)
            state = cp_abstract_state("HEOS", "&".join(fluids))
            state.set_mole_fractions(fractions)
            return state
        except Exception:
            return None

    def _phase_envelope_key(self, mole_fractions):
        normalized = self.normalize_mole_fractions(mole_fractions)
        return tuple((gas, round(fraction, 8)) for gas, fraction in sorted(normalized.items()))

    def _get_phase_envelope_summary(self, mole_fractions):
        key = self._phase_envelope_key(mole_fractions)
        with self._cache_lock:
            if key in self._phase_envelope_cache:
                return self._phase_envelope_cache[key]

        normalized = dict(key)
        if len(normalized) <= 1:
            summary = None
        else:
            try:
                with COOLPROP_LOCK:
                    state = cp_abstract_state("HEOS", "&".join(normalized.keys()))
                    state.set_mole_fractions(list(normalized.values()))
                    state.build_phase_envelope("")
                    envelope = state.get_phase_envelope_data()
                    t_crit = None
                    try:
                        cpts = state.all_critical_points()
                        if cpts:
                            t_crit = float(cpts[0].T)
                    except Exception:
                        t_crit = None
                summary = {
                    "T_min": min(envelope.T),
                    "T_max": max(envelope.T),
                    "p_min": min(envelope.p),
                    "p_max": max(envelope.p),
                    "T_crit": t_crit,
                    "curve": tuple((float(t), float(p)) for t, p in zip(envelope.T, envelope.p)),
                }
            except Exception as exc:
                self.log(f"Phase envelope olusturulamadi: {exc}", "WARNING")
                summary = None

        with self._cache_lock:
            self._cache_put(self._phase_envelope_cache, key, summary)
        return summary

    def _get_components_below_triple_point(self, mole_fractions, T):
        normalized = self.normalize_mole_fractions(mole_fractions)
        components = []
        for gas, fraction in normalized.items():
            triple_T = None
            with self._cache_lock:
                if gas in self._triple_point_cache:
                    triple_T = self._triple_point_cache[gas]
            if triple_T is None:
                try:
                    triple_T = float(cp_propssi("TTRIPLE", gas))
                except Exception:
                    continue
                with self._cache_lock:
                    self._cache_put(self._triple_point_cache, gas, triple_T)
            if T + 1e-6 < triple_T:
                components.append({
                    "gas": gas,
                    "fraction": fraction,
                    "T_triple": triple_T,
                })
        return components

    def _interpolate_envelope_pressures(self, envelope_summary, T):
        if not envelope_summary or "curve" not in envelope_summary:
            return []

        curve = envelope_summary["curve"]
        pressures = []
        for index in range(len(curve) - 1):
            T1, P1 = curve[index]
            T2, P2 = curve[index + 1]
            if (T1 <= T <= T2) or (T2 <= T <= T1):
                if abs(T2 - T1) < 1e-12:
                    pressures.extend((P1, P2))
                else:
                    ratio = (T - T1) / (T2 - T1)
                    pressures.append(P1 + ratio * (P2 - P1))

        pressures.sort()
        unique_pressures = []
        for value in pressures:
            if not unique_pressures or abs(value - unique_pressures[-1]) > max(1e-3, abs(value) * 1e-6):
                unique_pressures.append(value)
        return unique_pressures

    def _estimate_phase_from_envelope(self, P, T, mole_fractions):
        envelope = self._get_phase_envelope_summary(mole_fractions)
        pressures = self._interpolate_envelope_pressures(envelope, T)
        if not pressures:
            return None

        low_pressure = min(pressures)
        high_pressure = max(pressures)
        tolerance = max(100.0, abs(high_pressure) * 1e-4)

        t_crit = envelope.get("T_crit") if isinstance(envelope, dict) else None
        above_t_crit = t_crit is not None and T > t_crit

        if len(pressures) == 1:
            if P < low_pressure - tolerance:
                return {"phase": "gas", "vapor_quality": None, "envelope_pressures": tuple(pressures)}
            if P > high_pressure + tolerance:
                high_phase = "supercritical" if above_t_crit else "liquid"
                return {"phase": high_phase, "vapor_quality": None, "envelope_pressures": tuple(pressures)}
            return {"phase": "two_phase", "vapor_quality": 0.5, "envelope_pressures": tuple(pressures)}

        if P < low_pressure - tolerance:
            return {"phase": "gas", "vapor_quality": None, "envelope_pressures": tuple(pressures)}
        if P > high_pressure + tolerance:
            high_phase = "supercritical" if above_t_crit else "liquid"
            return {"phase": high_phase, "vapor_quality": None, "envelope_pressures": tuple(pressures)}

        span = max(high_pressure - low_pressure, tolerance)
        if above_t_crit:
            # shortcut: retrograde region between two dew points has Q=1 at both boundaries; symmetric interior dip avoids inverting upper dew point to Q=0
            mid_p = 0.5 * (low_pressure + high_pressure)
            dist_norm = min(1.0, abs(P - mid_p) / max(0.5 * span, tolerance))
            vapor_quality = 0.85 + 0.15 * (dist_norm ** 2)
        else:
            # shortcut: linear envelope interpolation between bubble and dew curves; upgrade with full PT flash when available
            vapor_quality = (high_pressure - P) / span
        vapor_quality = min(max(vapor_quality, 0.0), 1.0)
        return {
            "phase": "two_phase",
            "vapor_quality": vapor_quality,
            "envelope_pressures": tuple(pressures),
        }

    def detect_phase(
        self,
        P,
        T,
        mole_fractions,
        state=None,
        precomputed_phase_code=None,
        precomputed_vapor_quality=None,
    ):
        normalized = self.normalize_mole_fractions(mole_fractions)
        phase_cache_key = (self._pressure_cache_key(P), round(T, 2), self._phase_envelope_key(normalized))
        if precomputed_phase_code is None:
            with self._cache_lock:
                if phase_cache_key in self._phase_cache:
                    return dict(self._phase_cache[phase_cache_key])

        phase_code = CP.iphase_unknown
        vapor_quality = None
        fallback_reason = None
        envelope_hint = None
        low_temperature_components = self._get_components_below_triple_point(normalized, T)

        if precomputed_phase_code is not None and int(precomputed_phase_code) != CP.iphase_unknown:
            phase_code = int(precomputed_phase_code)
            vapor_quality = precomputed_vapor_quality
        elif state is not None:
            try:
                with COOLPROP_LOCK:
                    try:
                        state.unspecify_phase()
                    except Exception as e:
                        self.log(f"unspecify_phase basarisiz: {e}", level="WARNING")
                    state.update(CP.PT_INPUTS, P, T)
                    phase_code = int(state.phase())
                    if phase_code == CP.iphase_twophase:
                        try:
                            quality_value = state.Q()
                            if 0.0 <= quality_value <= 1.0:
                                vapor_quality = quality_value
                        except ValueError:
                            vapor_quality = None
            except ValueError as exc:
                fallback_reason = str(exc)
                phase_code = CP.iphase_unknown

        if phase_code == CP.iphase_unknown:
            mixture = self.build_mixture_string(normalized)
            try:
                phase_code = int(cp_propssi("Phase", "P", P, "T", T, mixture))
                if phase_code == CP.iphase_twophase:
                    try:
                        quality_value = cp_propssi("Q", "P", P, "T", T, mixture)
                        if 0.0 <= quality_value <= 1.0:
                            vapor_quality = quality_value
                    except Exception:
                        vapor_quality = None
            except Exception as exc:
                fallback_reason = str(exc)
                phase_code = CP.iphase_unknown

        if phase_code == CP.iphase_unknown:
            envelope_hint = self._estimate_phase_from_envelope(P, T, normalized)
            if envelope_hint:
                vapor_quality = envelope_hint.get("vapor_quality")
                phase_code = {
                    "gas": CP.iphase_gas,
                    "liquid": CP.iphase_liquid,
                    "two_phase": CP.iphase_twophase,
                    "supercritical": CP.iphase_supercritical,
                }.get(envelope_hint["phase"], CP.iphase_unknown)

        if len(normalized) > 1 and phase_code in (
            CP.iphase_liquid,
            CP.iphase_supercritical_liquid,
            CP.iphase_unknown,
        ):
            envelope = self._get_phase_envelope_summary(normalized)
            if envelope and T > envelope["T_max"] + 1e-6:
                phase_code = CP.iphase_gas

        if phase_code in (CP.iphase_gas, CP.iphase_supercritical_gas):
            phase_info = {
                "phase": "gas",
                "phase_label_tr": PHASE_LABEL_GAS,
                "vapor_quality": None,
                "warning_level": "ok",
                "warning_msg_tr": "",
                "phase_code": phase_code,
            }
            if envelope_hint:
                phase_info["phase_detection_source"] = "envelope"
        elif phase_code in (CP.iphase_liquid, CP.iphase_supercritical_liquid):
            phase_info = {
                "phase": "liquid",
                "phase_label_tr": PHASE_LABEL_LIQUID,
                "vapor_quality": None,
                "warning_level": "warning",
                "warning_code": "liquid",
                "warning_msg_tr": WARN_LIQUID_DETECTED,
                "phase_code": phase_code,
            }
            if envelope_hint:
                phase_info["phase_detection_source"] = "envelope"
            if low_temperature_components:
                significant = [item["gas"] for item in low_temperature_components if item["fraction"] >= 0.01]
                component_text = ", ".join(significant or [low_temperature_components[0]["gas"]])
                phase_info["warning_level"] = "critical"
                phase_info["warning_code"] = None
                phase_info["warning_msg_tr"] = WARN_CRYOGENIC_RISK.format(component_text=component_text)
                phase_info["solid_risk_components"] = low_temperature_components
        elif phase_code == CP.iphase_twophase:
            warning_level = "warning"
            if vapor_quality is None or vapor_quality <= 0.85:
                warning_level = "critical"
            phase_info = {
                "phase": "two_phase",
                "phase_label_tr": PHASE_LABEL_TWO_PHASE,
                "vapor_quality": vapor_quality,
                "warning_level": warning_level,
                "warning_code": "two_phase",
                "warning_msg_tr": WARN_TWO_PHASE,
                "phase_code": phase_code,
            }
            if envelope_hint:
                phase_info["phase_detection_source"] = "envelope"
                phase_info["warning_code"] = "two_phase_envelope"
                phase_info["warning_msg_tr"] = WARN_TWO_PHASE_ENVELOPE
        elif phase_code in (CP.iphase_supercritical, CP.iphase_critical_point):
            phase_info = {
                "phase": "supercritical",
                "phase_label_tr": PHASE_LABEL_SUPERCRITICAL,
                "vapor_quality": None,
                "warning_level": "ok",
                "warning_msg_tr": "",
                "phase_code": phase_code,
            }
        else:
            warning_code = "unknown"
            if low_temperature_components:
                significant = [item["gas"] for item in low_temperature_components if item["fraction"] >= 0.01]
                component_text = ", ".join(significant or [low_temperature_components[0]["gas"]])
                warning_message = WARN_LOW_TEMP_SOLID.format(component_text=component_text)
                warning_code = None
            elif fallback_reason:
                warning_message = WARN_PT_NOT_SOLVED
                warning_code = "pt_unsolved"
            else:
                warning_message = WARN_PHASE_UNKNOWN

            phase_info = {
                "phase": "unknown",
                "phase_label_tr": PHASE_LABEL_UNKNOWN,
                "vapor_quality": vapor_quality,
                "warning_level": "critical" if low_temperature_components else "warning",
                "warning_code": warning_code,
                "warning_msg_tr": warning_message,
                "phase_code": phase_code,
                "solid_risk_components": low_temperature_components or None,
                "phase_detection_error": fallback_reason,
            }
            if fallback_reason and not envelope_hint:
                self.log(
                    "CoolProp faz tespiti PT flash ile cozulmedi; envelope veya model fallback kullanilacak.",
                    "WARNING",
                )

        with self._cache_lock:
            self._cache_put(self._phase_cache, phase_cache_key, dict(phase_info))
        return phase_info

    def enrich_phase_info(self, phase_info, flow_mode, library_choice=None):
        info = dict(phase_info)
        phase = info.get("phase")
        use_two_phase_lm = (
            phase == "two_phase"
            and (library_choice is None or library_choice == "CoolProp (High Accuracy EOS)")
        )

        if use_two_phase_lm:
            info["formula_mode"] = "two_phase"
            info["formula_label_tr"] = FORMULA_LABEL_LM
        elif phase == "liquid":
            info["formula_mode"] = "single_phase_liquid"
            info["formula_label_tr"] = FORMULA_LABEL_DW_CHURCHILL
        elif normalize_flow_mode(flow_mode) == FLOW_MODE_INCOMPRESSIBLE:
            info["formula_mode"] = "single_phase_incompressible_gas"
            info["formula_label_tr"] = FORMULA_LABEL_DW_INCOMPRESSIBLE
        else:
            info["formula_mode"] = "single_phase_gas"
            info["formula_label_tr"] = FORMULA_LABEL_DW_COMPRESSIBLE

        return info

    def _build_phase_split_state(self, fluids, fractions):
        state = cp_abstract_state("HEOS", "&".join(fluids))
        state.set_mole_fractions(fractions)
        return state

    def _phase_split_properties(self, P, T, mole_fractions, state):
        normalized = self.normalize_mole_fractions(mole_fractions)
        fluids = list(normalized.keys())

        quality_molar = state.Q()
        if len(fluids) == 1:
            liquid_state = self._build_phase_split_state(fluids, [1.0])
            vapor_state = self._build_phase_split_state(fluids, [1.0])
            liquid_state.update(CP.PQ_INPUTS, P, 0.0)
            vapor_state.update(CP.PQ_INPUTS, P, 1.0)
        else:
            liquid_fractions = state.mole_fractions_liquid()
            vapor_fractions = state.mole_fractions_vapor()
            liquid_state = self._build_phase_split_state(fluids, liquid_fractions)
            vapor_state = self._build_phase_split_state(fluids, vapor_fractions)
            try:
                liquid_state.specify_phase(CP.iphase_liquid)
            except Exception:
                pass
            try:
                vapor_state.specify_phase(CP.iphase_gas)
            except Exception:
                pass
            liquid_state.update(CP.PT_INPUTS, P, T)
            vapor_state.update(CP.PT_INPUTS, P, T)

        mw_liquid = liquid_state.molar_mass()
        mw_vapor = vapor_state.molar_mass()
        denom = quality_molar * mw_vapor + (1.0 - quality_molar) * mw_liquid
        quality_mass = quality_molar if denom <= 0 else (quality_molar * mw_vapor) / denom

        rho_liquid = liquid_state.rhomass()
        rho_vapor = vapor_state.rhomass()
        try:
            mu_liquid = liquid_state.viscosity()
        except Exception:
            mu_liquid = self._lee_gonzalez_eakin_viscosity(T, rho_liquid, mw_liquid * 1000.0)
        try:
            mu_vapor = vapor_state.viscosity()
        except Exception:
            mu_vapor = self._lee_gonzalez_eakin_viscosity(T, rho_vapor, mw_vapor * 1000.0)

        return {
            "quality_molar": quality_molar,
            "quality_mass": quality_mass,
            "rho_liquid": rho_liquid,
            "rho_vapor": rho_vapor,
            "mu_liquid": mu_liquid,
            "mu_vapor": mu_vapor,
        }

    def _single_phase_segment_loss(
        self, mass_flow, density, viscosity, dL, D_m, area,
        relative_roughness, K_seg,
    ):
        return single_phase_segment_loss(
            mass_flow, density, viscosity, dL, D_m, area,
            relative_roughness, K_seg, log_callback=self.log,
        )

    def _liquid_acceleration_loss(self, mass_flow, area, density_in, density_out):
        return liquid_acceleration_loss(mass_flow, area, density_in, density_out)

    def _two_phase_segment_loss(self, m_dot, dL, D_m, area, relative_roughness, K_seg, split_props):
        return two_phase_segment_loss(
            m_dot, dL, D_m, area, relative_roughness, K_seg, split_props,
            log_callback=self.log,
        )

    def _get_std_density(self, mixture, MW_mix=None):
        """Standart yoğunluğu cache'den al veya hesapla (kilit dışında CoolProp çağrısı).
        Ağır hidrokarbon/su buharı gibi bileşenler 15°C/1 atm'de sıvı ise ideal gaz buhar yoğunluğuna düşer."""
        with self._cache_lock:
            if mixture in self._std_density_cache:
                cached = self._std_density_cache[mixture]
                if cached > 0:
                    return cached

        ideal_d = calculate_standard_density(MW_mix) if MW_mix and MW_mix > 0 else 0.0
        d = 0.0
        try:
            phase_stp = int(cp_propssi('Phase', 'P', STD_PRESSURE_PA, 'T', STD_TEMP_K, mixture))
            if phase_stp in (CP.iphase_gas, CP.iphase_supercritical_gas):
                d = float(cp_propssi('D', 'P', STD_PRESSURE_PA, 'T', STD_TEMP_K, mixture))
            else:
                d = ideal_d
                self.log(
                    "Standart kosullarda (15C, 1 atm) akiskan gaz fazinda degil; ideal gaz standart yogunlugu kullanildi.",
                    "WARNING",
                )
        except Exception as e:
            try:
                raw_d = float(cp_propssi('D', 'P', STD_PRESSURE_PA, 'T', STD_TEMP_K, mixture))
                if ideal_d > 0 and raw_d > 5.0 * ideal_d:
                    d = ideal_d
                else:
                    d = raw_d
            except Exception:
                d = ideal_d
                self.log(f"Standart yogunluk CoolProp'tan alinamadi ({e}); ideal gaz fallback kullanildi.", "WARNING")

        if d <= 0 and ideal_d > 0:
            d = ideal_d
        with self._cache_lock:
            self._cache_put(self._std_density_cache, mixture, d)
            return d

    def _state_phase_candidates(self, phase_hint, low_temperature_components):
        if phase_hint == "gas":
            return (CP.iphase_gas, CP.iphase_liquid)
        if phase_hint == "liquid":
            return (CP.iphase_liquid, CP.iphase_twophase, CP.iphase_gas)
        if phase_hint == "two_phase":
            return (CP.iphase_liquid, CP.iphase_gas)
        if low_temperature_components:
            return (CP.iphase_liquid, CP.iphase_twophase, CP.iphase_gas)
        return (CP.iphase_gas, CP.iphase_liquid)

    def _update_state_with_phase_fallback(self, state, P, T, mole_fractions, phase_info=None):
        with COOLPROP_LOCK:
            try:
                state.unspecify_phase()
            except Exception as e:
                self.log(f"unspecify_phase (fallback) basarisiz: {e}", level="WARNING")

            try:
                state.update(CP.PT_INPUTS, P, T)
                return {"mode": "direct", "imposed_phase": None}
            except ValueError as direct_error:
                resolved_phase_info = phase_info
                if resolved_phase_info is None:
                    if mole_fractions:
                        resolved_phase_info = self.detect_phase(P, T, mole_fractions, state=None)
                    else:
                        resolved_phase_info = {"phase": "unknown", "solid_risk_components": []}
                phase_hint = resolved_phase_info.get("phase")
                low_temperature_components = resolved_phase_info.get("solid_risk_components") or []
                last_error = direct_error

                for imposed_phase in self._state_phase_candidates(phase_hint, low_temperature_components):
                    try:
                        try:
                            state.unspecify_phase()
                        except Exception as e:
                            self.log(f"unspecify_phase (candidate {imposed_phase}) basarisiz: {e}", level="DEBUG")
                        state.specify_phase(imposed_phase)
                        state.update(CP.PT_INPUTS, P, T)
                        return {"mode": "imposed", "imposed_phase": imposed_phase}
                    except Exception as imposed_error:
                        last_error = imposed_error

                raise last_error

    def _approximate_two_phase_split_properties(self, P, T, mole_fractions, phase_info):
        # shortcut: bulk-composition metastable split fallback; upgrade with full VLE flash if CoolProp fails
        normalized = self.normalize_mole_fractions(mole_fractions)
        quality_molar = phase_info.get("vapor_quality")
        if quality_molar is None:
            quality_molar = 0.5

        gas_state = self.create_coolprop_state(normalized)
        liquid_state = self.create_coolprop_state(normalized)
        rho_liquid = rho_vapor = mu_liquid = mu_vapor = None
        mw_liquid = mw_vapor = 16.04

        if gas_state is not None and liquid_state is not None:
            try:
                gas_state.specify_phase(CP.iphase_gas)
                gas_state.update(CP.PT_INPUTS, P, T)
                liquid_state.specify_phase(CP.iphase_liquid)
                liquid_state.update(CP.PT_INPUTS, P, T)
                rho_vapor = gas_state.rhomass()
                rho_liquid = liquid_state.rhomass()
                mw_vapor = gas_state.molar_mass() * 1000.0
                mw_liquid = liquid_state.molar_mass() * 1000.0
                try:
                    mu_vapor = gas_state.viscosity()
                except Exception:
                    mu_vapor = self._lee_gonzalez_eakin_viscosity(T, rho_vapor, mw_vapor)
                try:
                    mu_liquid = liquid_state.viscosity()
                except Exception:
                    mu_liquid = self._lee_gonzalez_eakin_viscosity(T, rho_liquid, mw_liquid)
            except Exception as exc:
                self.log(f"Metastabil split basarisiz ({exc}); PR/ideal yogunluk fallback kullaniliyor.", "WARNING")
                rho_liquid = rho_vapor = None

        if rho_liquid is None or rho_vapor is None:
            pr_props = self.calculate_cubic_eos_props(P, T, normalized, "PR")
            rho_vapor = min(pr_props["density"], 200.0)
            rho_liquid = max(pr_props["density"], 400.0)
            mu_vapor = pr_props["viscosity"]
            mu_liquid = self._lee_gonzalez_eakin_viscosity(T, rho_liquid, pr_props["MW"])
            mw_vapor = mw_liquid = pr_props["MW"]

        denom = quality_molar * mw_vapor + (1.0 - quality_molar) * mw_liquid
        quality_mass = quality_molar if denom <= 0 else (quality_molar * mw_vapor) / denom

        return {
            "quality_molar": quality_molar,
            "quality_mass": min(max(quality_mass, 1e-6), 1.0 - 1e-6),
            "rho_liquid": rho_liquid,
            "rho_vapor": rho_vapor,
            "mu_liquid": mu_liquid,
            "mu_vapor": mu_vapor,
            "approximate": True,
        }

    def _get_two_phase_split_properties(self, P, T, mole_fractions, state, phase_info):
        try:
            self._update_state_with_phase_fallback(state, P, T, mole_fractions, phase_info=phase_info)
            quality = state.Q()
            if 0.0 <= quality <= 1.0 and int(state.phase()) == CP.iphase_twophase:
                split_props = self._phase_split_properties(P, T, mole_fractions, state)
                split_props["approximate"] = False
                return split_props
        except Exception as e:
            self.log(f"Iki faz PT split cozulmedi, yaklasik split kullanilacak: {e}", level="WARNING")

        self.log(
            "CoolProp iki faz PT split cozulmedi; gaz/sivi dallari ile yaklasik split kullaniliyor.",
            "WARNING",
        )
        return self._approximate_two_phase_split_properties(P, T, mole_fractions, phase_info)

    def _coolprop_pr_fallback(self, P, T, mole_fractions, standard_density, cache_key, error):
        self.log(
            "CoolProp PT flash cozulmedi; Peng-Robinson fallback ile hesap devam ediyor.",
            "WARNING",
        )
        props = self.calculate_cubic_eos_props(P, T, mole_fractions, "PR")
        if standard_density and standard_density > 0:
            props["standard_density"] = standard_density
        props["viscosity_fallback"] = True
        props["thermo_fallback"] = True
        props["fallback_reason"] = str(error)
        with self._cache_lock:
            self._cache_put(self._thermo_cache, cache_key, props)
        return dict(props)

    def calculate_coolprop_properties(self, P, T, mixture, state=None, mole_fractions=None):
        # Termodinamik özellik cache’i: aynı (P, T, mixture) üçlüsü için tekrar hesaplama
        cache_key = (self._pressure_cache_key(P), round(T, 2), mixture)
        with self._cache_lock:
            if cache_key in self._thermo_cache:
                return dict(self._thermo_cache[cache_key])
        viscosity_fallback = False
        cp_phase_code = None
        cp_vapor_quality = None

        # —— Standart yoğunluk: cache’den (MW_mix fallback ile) ——
        mw_est = None
        if mole_fractions:
            try:
                norm_mf = self.normalize_mole_fractions(mole_fractions)
                mw_est = sum(y * get_pure_component_props(g)["MW"] for g, y in norm_mf.items())
            except Exception:
                mw_est = None
        standard_density = self._get_std_density(mixture, MW_mix=mw_est)
        if state:
            try:
                with COOLPROP_LOCK:
                    state_resolution = self._update_state_with_phase_fallback(
                        state,
                        P,
                        T,
                        mole_fractions or {},
                        phase_info=None,
                    )
                    density = state.rhomass()
                    MW_mix = state.molar_mass() * 1000
                    try:
                        viscosity = state.viscosity()
                    except Exception:
                        viscosity_fallback = True
                        viscosity = (
                            self._lee_gonzalez_eakin_viscosity(T, density, MW_mix)
                            if density > 0
                            else 1.5e-5 * math.sqrt(max(MW_mix, 1.0) / 16.04)
                        )
                    try:
                        Cp = state.cpmass() / 1000
                        Cv = state.cvmass() / 1000
                    except ValueError:
                        if mole_fractions:
                            norm_mf = self.normalize_mole_fractions(mole_fractions)
                            Cp, Cv = calculate_mixture_cp_cv(
                                T, ((g, f, get_pure_component_props(g)["MW"]) for g, f in norm_mf.items())
                            )
                        else:
                            Cp, Cv = 2.2, 1.7
                    try:
                        Z = state.compressibility_factor()
                    except ValueError:
                        Z = (
                            (P * MW_mix * G_PER_MOL_TO_KG_PER_MOL) / (density * R_J_MOL_K * T)
                            if density > 0 else 1.0
                        )
                    thermo_fallback = state_resolution["mode"] != "direct"
                    if state_resolution["mode"] == "direct":
                        try:
                            cp_phase_code = int(state.phase())
                            if cp_phase_code == CP.iphase_twophase:
                                q_val = state.Q()
                                if 0.0 <= q_val <= 1.0:
                                    cp_vapor_quality = q_val
                        except Exception:
                            cp_phase_code = None

                    # Sonic Velocity
                    try:
                        sonic_velocity = state.speed_sound()
                    except ValueError:
                        gamma = Cp / Cv if Cv > 0 else 1.3
                        sonic_velocity = ideal_gas_sonic_velocity(gamma, Z, T, MW_mix)

            except (ValueError, RuntimeError) as e:
                if mole_fractions is not None:
                    return self._coolprop_pr_fallback(P, T, mole_fractions, standard_density, cache_key, e)
                return self.calculate_coolprop_properties(P, T, mixture, state=None, mole_fractions=None)
        else:
            # AbstractState yok, doğrudan PropsSI — standart yoğunluk cache’den zaten geldi
            try:
                MW_mix = cp_propssi('M', 'P', P, 'T', T, mixture) * 1000
                thermo_fallback = False
                density = cp_propssi('D', 'P', P, 'T', T, mixture)

                try:
                    viscosity = cp_propssi('V', 'P', P, 'T', T, mixture)
                except Exception:
                    viscosity_fallback = True
                    if density > 0:
                        viscosity = self._lee_gonzalez_eakin_viscosity(T, density, MW_mix)
                    else:
                        viscosity = 1.5e-5 * math.sqrt(MW_mix / 16.04)

                Cp = cp_propssi('C', 'P', P, 'T', T, mixture) / 1000
                Cv = cp_propssi('O', 'P', P, 'T', T, mixture) / 1000
                Z = cp_propssi('Z', 'P', P, 'T', T, mixture)

                try:
                    sonic_velocity = cp_propssi('A', 'P', P, 'T', T, mixture)
                except ValueError:
                    gamma = Cp / Cv if Cv > 0 else 1.3
                    sonic_velocity = ideal_gas_sonic_velocity(gamma, Z, T, MW_mix)
            except (ValueError, RuntimeError) as e:
                if mole_fractions is not None:
                    return self._coolprop_pr_fallback(P, T, mole_fractions, standard_density, cache_key, e)
                raise

        props = {
            "MW": MW_mix, "Cp": Cp, "Cv": Cv, "Z": Z,
            "density": density,
            "viscosity": viscosity, "standard_density": standard_density, 
            "viscosity_fallback": viscosity_fallback,
            "thermo_fallback": thermo_fallback,
            "sonic_velocity": sonic_velocity,
            "_cp_phase_code": cp_phase_code,
            "_cp_vapor_quality": cp_vapor_quality,
        }
        with self._cache_lock:
            self._cache_put(self._thermo_cache, cache_key, props)
        return dict(props)

    def calculate_pseudo_critical_properties(self, P, T, mole_fractions):
        mole_fractions = self.normalize_mole_fractions(mole_fractions)
        Ppc, Tpc, MW_mix = 0.0, 0.0, 0.0
        for gas, y in mole_fractions.items():
            props = self.get_pure_component_props(gas)
            Ppc += y * props['Pc']; Tpc += y * props['Tc']; MW_mix += y * props['MW']

        # Wichert-Aziz sour-gas correction for CO2 + H2S mixtures
        y_co2 = mole_fractions.get("CarbonDioxide", 0.0)
        y_h2s = mole_fractions.get("HydrogenSulfide", 0.0)
        A_acid = y_co2 + y_h2s
        if A_acid > 0.0:
            Tpc_R = Tpc * 1.8
            eps_R = 120.0 * (A_acid ** 0.9 - A_acid ** 1.6) + 15.0 * (y_h2s ** 0.5 - y_h2s ** 4)
            Tpc_corr_R = max(50.0, Tpc_R - eps_R)
            Ppc = Ppc * (Tpc_corr_R / Tpc_R) * (Tpc_R / (Tpc_R + y_h2s * (1.0 - y_h2s) * eps_R))
            Tpc = Tpc_corr_R / 1.8

        Pr = P / Ppc; Tr = T / Tpc
        A1 = 0.3265; A2 = -1.0700; A3 = -0.5339; A4 = 0.01569; A5 = -0.05165
        A6 = 0.5475; A7 = -0.7361; A8 = 0.1844; A9 = 0.1056; A10 = 0.6134; A11 = 0.7210

        if Pr < 0.01:
            Z = 1.0
        else:
            R1 = A1 + A2/Tr + A3/Tr**3 + A4/Tr**4 + A5/Tr**5
            R2 = 0.27 * Pr / Tr
            R3 = A6 + A7/Tr + A8/Tr**2
            R4 = A9 * (A7/Tr + A8/Tr**2)

            def _dak_residual(rr):
                rr_safe = max(min(rr, 5.0), 1e-8)
                exp_term = math.exp(-A11 * rr_safe**2)
                f_val = (
                    R1 * rr_safe - R2 / rr_safe + R3 * rr_safe**2 - R4 * rr_safe**5
                    + A10 * (1 + A11 * rr_safe**2) * (rr_safe**2 / Tr**3) * exp_term + 1.0
                )
                d_term_exp = (
                    (2 * A10 * rr_safe / Tr**3) * exp_term * (1 + A11 * rr_safe**2)
                    - (2 * A10 * A11 * rr_safe**3 / Tr**3) * exp_term * (1 + A11 * rr_safe**2)
                    + A10 * (rr_safe**2 / Tr**3) * exp_term * (2 * A11 * rr_safe)
                )
                df_val = R1 + R2 / rr_safe**2 + 2 * R3 * rr_safe - 5 * R4 * rr_safe**4 + d_term_exp
                return f_val, df_val

            rho_r = min(max(R2, 1e-6), 3.0)
            converged = False
            for _ in range(DAK_NR_MAX_ITER):
                f, df = _dak_residual(rho_r)
                if abs(df) < 1e-10:
                    break
                rho_r_new = rho_r - f / df
                rho_r_new = min(max(rho_r_new, 0.5 * rho_r), min(5.0, max(2.0 * rho_r, 3.0)))
                if abs(rho_r_new - rho_r) < DAK_RHO_R_CONVERGENCE and abs(_dak_residual(rho_r_new)[0]) < 1e-6:
                    rho_r = rho_r_new
                    converged = True
                    break
                rho_r = rho_r_new

            if not converged:
                # Bracketed bisection fallback on rho_r in (1e-6, 3.5)
                lo, hi = 1e-6, 3.5
                f_lo = _dak_residual(lo)[0]
                f_hi = _dak_residual(hi)[0]
                if f_lo * f_hi <= 0:
                    for _ in range(40):
                        mid = 0.5 * (lo + hi)
                        f_mid = _dak_residual(mid)[0]
                        if f_lo * f_mid <= 0:
                            hi = mid
                        else:
                            lo, f_lo = mid, f_mid
                        if abs(hi - lo) < DAK_RHO_R_CONVERGENCE:
                            break
                    rho_r = 0.5 * (lo + hi)
                    converged = True
            if not converged:
                self.log(f"DAK Z faktoru iterasyonu yakinsamadi (Pr={Pr:.2f}, Tr={Tr:.2f}).", "WARNING")
            Z = (0.27 * Pr) / (rho_r * Tr) if rho_r > 0 else 1.0
            if not math.isfinite(Z) or Z <= 0:
                Z = 1.0
            
        density = (P * MW_mix * G_PER_MOL_TO_KG_PER_MOL) / (Z * R_J_MOL_K * T)
        standard_density = calculate_standard_density(MW_mix)
        
        viscosity = self._lee_gonzalez_eakin_viscosity(T, density, MW_mix)

        Cp_mix, Cv_mix = calculate_mixture_cp_cv(
            T, ((gas, y, get_pure_component_props(gas)["MW"]) for gas, y in mole_fractions.items())
        )
        gamma = Cp_mix / Cv_mix if Cv_mix > 0 else 1.3
        sonic_velocity = ideal_gas_sonic_velocity(gamma, Z, T, MW_mix)

        return {
            "MW": MW_mix, "Cp": Cp_mix, "Cv": Cv_mix, "Z": Z, "density": density,
            "viscosity": viscosity, "standard_density": standard_density,
            "viscosity_fallback": False, "thermo_fallback": False,
            "Ppc": Ppc, "Tpc": Tpc, "Pr": Pr, "Tr": Tr,
            "sonic_velocity": sonic_velocity
        }

    def calculate_aga8_properties(self, P, T, mole_fractions, eos_type="GERG2008"):
        # PYAGA8 kompozisyon mapping
        _AGA8_COMPONENT_MAP = {
            "Methane": "methane", "Ethane": "ethane", "Propane": "propane",
            "IsoButane": "isobutane", "n-Butane": "n_butane", "Isopentane": "isopentane",
            "n-Pentane": "n_pentane", "n-Hexane": "n_hexane", "n-Heptane": "n_heptane",
            "n-Octane": "n_octane", "Nitrogen": "nitrogen", "CarbonDioxide": "carbon_dioxide",
            "Oxygen": "oxygen", "Water": "water", "HydrogenSulfide": "hydrogen_sulfide",
            "Hydrogen": "hydrogen", "Helium": "helium", "Argon": "argon",
        }
        if not _PYAGA8_AVAILABLE:
            raise ImportError("pyaga8 kutuphanesi yuklu degil. AGA-8 modelleri kullanilamaz.")
        normalized = self.normalize_mole_fractions(mole_fractions)
        comp = _pyaga8_Composition()
        total = 0.0
        skipped = []
        for gas, fraction in normalized.items():
            field = _AGA8_COMPONENT_MAP.get(gas)
            if field:
                setattr(comp, field, fraction)
                total += fraction
            else:
                skipped.append(gas)
        if skipped:
            self.log(f"AGA-8 desteklenmeyen bilesenler atlandi ve kalanlar normalize edildi: {', '.join(skipped)}", "WARNING")
        if total <= 0:
            raise ValueError("AGA-8: desteklenen gaz bileseni yok.")
        if abs(total - 1.0) > 1e-12:
            for gas, fraction in normalized.items():
                field = _AGA8_COMPONENT_MAP.get(gas)
                if field:
                    setattr(comp, field, fraction / total)

        EOS_class = _pyaga8_Gerg2008 if eos_type == "GERG2008" else _pyaga8_Detail
        state = EOS_class()
        state.set_composition(comp)
        state.pressure = P / 1000.0
        state.temperature = T
        if eos_type == "GERG2008":
            state.calc_density(0)
            if (getattr(state, "d", 0.0) <= 0 or getattr(state, "ierr", 0) != 0):
                state.calc_density(2)  # retry liquid root if vapor failed
        else:
            state.calc_density()
        state.calc_molar_mass()
        state.calc_properties()

        ierr = getattr(state, "ierr", 0)
        Z = state.z
        MW_mix = state.mm
        density_kg_m3 = state.d * MW_mix
        if ierr != 0 or not (math.isfinite(Z) and Z > 0 and math.isfinite(MW_mix) and MW_mix > 0 and math.isfinite(density_kg_m3) and density_kg_m3 > 0):
            raise ValueError(f"AGA-8 ({eos_type}) gecerli yogunluk/Z yakinsayamadi (P={P/BAR_TO_PA:.1f} bara, T={T:.1f} K).")
        standard_density = calculate_standard_density(MW_mix)

        viscosity_fallback = False
        try:
            viscosity = state.viscosity()
        except Exception:
            viscosity_fallback = True
            viscosity = self._lee_gonzalez_eakin_viscosity(T, density_kg_m3, MW_mix)

        return {
            "MW": MW_mix,
            "Cp": state.cp / MW_mix,
            "Cv": state.cv / MW_mix,
            "Z": Z,
            "density": density_kg_m3,
            "viscosity": viscosity,
            "standard_density": standard_density,
            "sonic_velocity": state.w,
            "viscosity_fallback": viscosity_fallback,
            "thermo_fallback": False,
        }

    def calculate_gerg88_properties(self, P, T, mole_fractions):
        # ISO 6976 superior calorific values at normal conditions (0°C, 1 atm), MJ/Nm3
        _GERG88_CALORIFIC_VALUES = {
            "METHANE": 39.82, "ETHANE": 70.29, "PROPANE": 101.21,
            "NBUTANE": 133.78, "ISOBUTANE": 132.97, "NPENTANE": 169.34,
            "ISOPENTANE": 168.79, "NHEXANE": 205.50, "NHEPTANE": 242.06,
            "NOCTANE": 278.74, "HYDROGEN": 12.75, "HYDROGENSULFIDE": 25.10,
            "NITROGEN": 0.0, "CARBONDIOXIDE": 0.0, "OXYGEN": 0.0,
            "HELIUM": 0.0, "ARGON": 0.0, "WATER": 0.0,
        }

        try:
            import pygerg
        except ImportError as exc:
            raise ImportError("pygerg kutuphanesi yuklu degil. GERG-88 modeli kullanilamaz.") from exc

        normalized = self.normalize_mole_fractions(mole_fractions)

        x3 = sum(v for k, v in normalized.items() if k in ("CARBONDIOXIDE", "CarbonDioxide"))
        x5 = sum(v for k, v in normalized.items() if k in ("HYDROGEN", "Hydrogen"))

        MW_mix = 0.0
        hs = 0.0
        comp_mw = {}
        for gas, fraction in normalized.items():
            props = self.get_pure_component_props(gas)
            mw = props["MW"]
            comp_mw[gas] = mw
            MW_mix += fraction * mw
            cal_key = gas.upper().replace("-", "")
            hs += fraction * _GERG88_CALORIFIC_VALUES.get(cal_key, 0.0)

        if hs <= 0:
            # shortcut: GERG-88 SGERG requires positive calorific value; upgrade by routing inert gases to CoolProp/AGA-8
            self.log("GERG-88: yanici bilesen yok (Hs=0); referans Hs=38.0 MJ/Nm3 kullanildi.", "WARNING")
            hs = 38.0

        rm = MW_mix / 28.9626

        P_bar = max(0, P / BAR_TO_PA)
        T_c = T - CELSIUS_TO_KELVIN

        thermo_fallback = False
        try:
            _, Z, molar_density_kmol = pygerg.sgerg(x3, hs, rm, x5, P_bar, T_c)
            density = molar_density_kmol * MW_mix
            if not (math.isfinite(Z) and Z > 0 and math.isfinite(density) and density > 0):
                raise ValueError(f"GERG-88 gecersiz sonuc (Z={Z}, d={density})")
        except Exception as e:
            thermo_fallback = True
            self.log(f"GERG-88 hesaplanamadi ({e}); ideal gaz fallback kullaniliyor.", "WARNING")
            Z = 1.0
            density = (P * MW_mix * G_PER_MOL_TO_KG_PER_MOL) / (Z * R_J_MOL_K * T)

        standard_density = calculate_standard_density(MW_mix)

        viscosity = self._lee_gonzalez_eakin_viscosity(T, density, MW_mix)

        Cp_mix, Cv_mix = calculate_mixture_cp_cv(
            T, ((gas, fraction, comp_mw[gas]) for gas, fraction in normalized.items())
        )

        gamma = Cp_mix / Cv_mix if Cv_mix > 0 else 1.3
        sonic_velocity = ideal_gas_sonic_velocity(gamma, Z, T, MW_mix)

        return {
            "MW": MW_mix, "Cp": Cp_mix, "Cv": Cv_mix, "Z": Z,
            "density": density, "viscosity": viscosity,
            "standard_density": standard_density,
            "viscosity_fallback": True, "thermo_fallback": thermo_fallback,
            "sonic_velocity": sonic_velocity,
        }

    def calculate_thermo_properties(self, P, T, mole_fractions, library_choice, state=None):
        mole_fractions = self.normalize_mole_fractions(mole_fractions)
        if library_choice == "CoolProp (High Accuracy EOS)":
            mixture = self.build_mixture_string(mole_fractions)
            return self.calculate_coolprop_properties(P, T, mixture, state, mole_fractions=mole_fractions)
        elif library_choice == "AGA-8 GERG-2008":
            return self.calculate_aga8_properties(P, T, mole_fractions, "GERG2008")
        elif library_choice == "AGA-8 DETAIL":
            return self.calculate_aga8_properties(P, T, mole_fractions, "DETAIL")
        elif library_choice == "Peng-Robinson (PR EOS)":
            return self.calculate_cubic_eos_props(P, T, mole_fractions, "PR")
        elif library_choice == "Soave-Redlich-Kwong (SRK EOS)":
            return self.calculate_cubic_eos_props(P, T, mole_fractions, "SRK")
        elif library_choice == "Pseudo-Critical (Kay's Rule)":
            return self.calculate_pseudo_critical_properties(P, T, mole_fractions)
        elif library_choice == "GERG-88 (Virial EOS)":
            return self.calculate_gerg88_properties(P, T, mole_fractions)
        else:
            raise ValueError(f"Geçersiz termodinamik model seçimi: {library_choice}")

    @staticmethod
    def _two_phase_bulk_density(split_props):
        q_mass = split_props["quality_mass"]
        return 1.0 / (
            q_mass / split_props["rho_vapor"]
            + (1.0 - q_mass) / split_props["rho_liquid"]
        )

    @staticmethod
    def _resolve_total_k(inputs, D_inner_mm):
        total_k = float(inputs.get('total_k', 0.0) or 0.0)
        kv = float(inputs.get('ball_valve_kv', 0.0) or 0.0)
        count = int(inputs.get('ball_valve_count', 0) or 0)
        if kv > 0 and count > 0 and D_inner_mm > 0 and ('base_k' in inputs or total_k == 0.0):
            base_k = float(inputs.get('base_k', 0.0) or 0.0)
            return base_k + count * 1.5989e-3 * (D_inner_mm ** 4) / (kv ** 2)
        return total_k

    # --- AKIŞ VE BORU HESAPLARI ---
    def calculate_pressure_drop(self, inputs, num_segments=20):
        """
        Giriş: P_in, T, mole_fractions, library_choice, flow_rate, D_inner, L, roughness, total_k, flow_property
        Çıkış: P_out, delta_p_total, delta_p_pipe, delta_p_fittings, velocity_in, velocity_out, status, profile_data
        """
        self.validate_inputs(inputs, require_diameter=True)
        P_in = inputs['P_in']; T = inputs['T']; mole_fractions = inputs['mole_fractions']
        library_choice = inputs['library_choice']; flow_val = inputs['flow_rate']; flow_unit = inputs['flow_unit']
        D_inner = inputs['D_inner']; L = inputs['L']; roughness = inputs['roughness']
        total_k = self._resolve_total_k(inputs, D_inner)
        flow_property = inputs.get('flow_property')
        flow_mode = inputs.get('flow_mode') or normalize_flow_mode(flow_property)

        # CoolProp State Optimization
        cp_state = None
        if library_choice == "CoolProp (High Accuracy EOS)":
            cp_state = self.create_coolprop_state(mole_fractions)

        gas_props_in = self.calculate_thermo_properties(P_in, T, mole_fractions, library_choice, cp_state)
        phase_info_inlet = self.enrich_phase_info(
            self.detect_phase(
                P_in,
                T,
                mole_fractions,
                state=cp_state,
                precomputed_phase_code=gas_props_in.get("_cp_phase_code"),
                precomputed_vapor_quality=gas_props_in.get("_cp_vapor_quality"),
            ),
            flow_mode,
            library_choice=library_choice,
        )
        rho_in = gas_props_in['density']

        m_dot = self.calculate_mass_flow_rate(flow_val, flow_unit, gas_props_in['standard_density'])

        # Çapı metreye çevir (Girdi mm)
        D_m = D_inner / 1000.0
        A = math.pi * (D_m ** 2) / 4
        if phase_info_inlet["phase"] == "two_phase" and library_choice == "CoolProp (High Accuracy EOS)" and cp_state is not None:
            split_props_in = self._get_two_phase_split_properties(
                P_in, T, mole_fractions, cp_state, phase_info_inlet
            )
            rho_in_flow = self._two_phase_bulk_density(split_props_in)
        else:
            rho_in_flow = rho_in
        velocity_in = m_dot / (rho_in_flow * A)
        relative_roughness = roughness / D_m

        delta_p_total = 0.0; delta_p_pipe = 0.0; delta_p_fittings = 0.0
        Re_final = 0.0; f_final = 0.0; P_out = P_in; velocity_out = velocity_in

        segment_count = 1 if L <= 0 else max(1, int(num_segments) if num_segments else 1)
        dL = L / segment_count if segment_count > 0 else 0.0
        K_seg = total_k / segment_count if segment_count > 0 else total_k

        profile_data = {"distance": [0.0], "pressure": [P_in], "velocity": [velocity_in]}
        phase_profile = [{
            "distance": 0.0,
            "phase": phase_info_inlet["phase"],
            "phase_label_tr": phase_info_inlet["phase_label_tr"],
            "vapor_quality": phase_info_inlet.get("vapor_quality"),
            "formula_mode": phase_info_inlet["formula_mode"],
            "formula_label_tr": phase_info_inlet["formula_label_tr"],
        }]

        P_current = P_in
        total_pipe_loss = 0.0
        total_fitting_loss = 0.0
        total_acceleration_loss = 0.0
        pressure_clamped = False
        first_two_phase_info = phase_info_inlet if phase_info_inlet["phase"] == "two_phase" else None
        transition_to_two_phase_m = 0.0 if first_two_phase_info else None
        fixed_density = gas_props_in["density"]
        fixed_viscosity = gas_props_in["viscosity"]
        phase_info_out = phase_info_inlet
        props_curr = gas_props_in
        P_props_curr = P_in

        # shortcut: isothermal horizontal pipeline (no Joule-Thomson cooling or elevation head); upgrade when elevation/heat-transfer inputs are added
        for i in range(segment_count):
            current_dist = (i + 1) * dL
            if P_current <= MIN_PRESSURE_PA:
                # Already at pressure floor; fill remaining profile points without phantom loss accumulation
                profile_data["distance"].append(current_dist)
                profile_data["pressure"].append(MIN_PRESSURE_PA)
                profile_data["velocity"].append(profile_data["velocity"][-1])
                phase_profile.append({
                    "distance": current_dist,
                    "phase": phase_info_out["phase"],
                    "phase_label_tr": phase_info_out["phase_label_tr"],
                    "vapor_quality": phase_info_out.get("vapor_quality"),
                    "formula_mode": phase_info_out["formula_mode"],
                    "formula_label_tr": phase_info_out["formula_label_tr"],
                })
                continue

            current_phase = phase_info_out
            next_props = None
            P_next_props = None

            if current_phase["phase"] == "two_phase" and library_choice == "CoolProp (High Accuracy EOS)" and cp_state is not None:
                split_props = self._get_two_phase_split_properties(
                    P_current, T, mole_fractions, cp_state, current_phase
                )
                segment = self._two_phase_segment_loss(
                    m_dot, dL, D_m, A, relative_roughness, K_seg, split_props
                )
                P_next = max(MIN_PRESSURE_PA, P_current - segment["dp_total"])
                if P_current - segment["dp_total"] < MIN_PRESSURE_PA:
                    pressure_clamped = True
            else:
                liquid_phase = current_phase["phase"] == "liquid"
                incompressible_gas = (
                    flow_mode == FLOW_MODE_INCOMPRESSIBLE
                    and phase_info_inlet["phase"] in {"gas", "supercritical"}
                    and not liquid_phase
                )
                if incompressible_gas:
                    density = fixed_density
                    viscosity = fixed_viscosity
                    segment = self._single_phase_segment_loss(
                        m_dot, density, viscosity, dL, D_m, A, relative_roughness, K_seg,
                    )
                    P_next = max(MIN_PRESSURE_PA, P_current - segment["dp_total"])
                    if P_current - segment["dp_total"] < MIN_PRESSURE_PA:
                        pressure_clamped = True
                else:
                    # 2-stage midpoint (Heun) integration + damped momentum acceleration for variable-density flow
                    if props_curr is None or P_props_curr is None or self._pressure_cache_key(P_props_curr) != self._pressure_cache_key(P_current):
                        props_curr = self.calculate_thermo_properties(P_current, T, mole_fractions, library_choice, cp_state)
                        P_props_curr = P_current
                    rho_curr = props_curr["density"]
                    mu_curr = props_curr["viscosity"]
                    seg_pred = self._single_phase_segment_loss(
                        m_dot, rho_curr, mu_curr, dL, D_m, A, relative_roughness, K_seg,
                    )
                    P_mid = max(MIN_PRESSURE_PA, P_current - 0.5 * seg_pred["dp_total"])
                    props_mid = self.calculate_thermo_properties(P_mid, T, mole_fractions, library_choice, cp_state)
                    segment = self._single_phase_segment_loss(
                        m_dot, props_mid["density"], props_mid["viscosity"],
                        dL, D_m, A, relative_roughness, K_seg,
                    )
                    P_next = max(MIN_PRESSURE_PA, P_current - segment["dp_total"])
                    if P_current - segment["dp_total"] < MIN_PRESSURE_PA:
                        pressure_clamped = True
                    accel_tol = max(1.0, 1e-4 * P_current)
                    prev_dp_accel = 0.0
                    for i_acc in range(8):
                        if P_next <= MIN_PRESSURE_PA:
                            capped_accel = prev_dp_accel if i_acc > 0 else min(
                                max(0.0, self._liquid_acceleration_loss(m_dot, A, rho_curr, props_mid["density"])),
                                0.5 * (segment["dp_friction"] + segment["dp_fitting"]),
                            )
                            segment["dp_acceleration"] = capped_accel
                            segment["dp_total"] = segment["dp_friction"] + segment["dp_fitting"] + capped_accel
                            pressure_clamped = True
                            break
                        next_props = self.calculate_thermo_properties(P_next, T, mole_fractions, library_choice, cp_state)
                        P_next_props = P_next
                        rho_next = max(next_props["density"], 1e-12)
                        dp_acceleration = max(
                            0.0,
                            self._liquid_acceleration_loss(m_dot, A, rho_curr, rho_next),
                        )
                        raw_next = P_current - segment["dp_friction"] - segment["dp_fitting"] - dp_acceleration
                        if raw_next <= MIN_PRESSURE_PA:
                            capped_accel = prev_dp_accel if i_acc > 0 else min(
                                dp_acceleration,
                                0.5 * (segment["dp_friction"] + segment["dp_fitting"]),
                            )
                            segment["dp_acceleration"] = capped_accel
                            segment["dp_total"] = segment["dp_friction"] + segment["dp_fitting"] + capped_accel
                            P_next = MIN_PRESSURE_PA
                            pressure_clamped = True
                            break
                        c_iso = math.sqrt(max(P_next / rho_next, 1.0))
                        v_cand = m_dot / (rho_next * A)
                        P_updated = 0.5 * P_next + 0.5 * raw_next if v_cand >= 0.7 * c_iso else raw_next
                        segment["dp_acceleration"] = dp_acceleration
                        segment["dp_total"] = segment["dp_friction"] + segment["dp_fitting"] + dp_acceleration
                        prev_dp_accel = dp_acceleration
                        if abs(P_updated - P_next) < accel_tol:
                            P_next = P_updated
                            break
                        P_next = P_updated
                    if P_current - segment["dp_total"] < MIN_PRESSURE_PA:
                        pressure_clamped = True

            # Cap recorded losses to actual available pressure drop when hitting MIN_PRESSURE_PA
            avail_dp = max(0.0, P_current - P_next)
            raw_dp = segment.get("dp_total", 0.0)
            if raw_dp > avail_dp and raw_dp > 0.0:
                scale = avail_dp / raw_dp
                total_pipe_loss += segment["dp_friction"] * scale
                total_fitting_loss += segment["dp_fitting"] * scale
                total_acceleration_loss += segment.get("dp_acceleration", 0.0) * scale
            else:
                total_pipe_loss += segment["dp_friction"]
                total_fitting_loss += segment["dp_fitting"]
                total_acceleration_loss += segment.get("dp_acceleration", 0.0)
            Re_final = segment["Re"]
            f_final = segment["f"]

            use_precomputed_phase = (
                next_props is not None
                and P_next_props is not None
                and self._pressure_cache_key(P_next_props) == self._pressure_cache_key(P_next)
            )
            next_phase = self.enrich_phase_info(
                self.detect_phase(
                    P_next,
                    T,
                    mole_fractions,
                    state=cp_state,
                    precomputed_phase_code=next_props.get("_cp_phase_code") if use_precomputed_phase else None,
                    precomputed_vapor_quality=next_props.get("_cp_vapor_quality") if use_precomputed_phase else None,
                ),
                flow_mode,
                library_choice=library_choice,
            )
            if first_two_phase_info is None and next_phase["phase"] == "two_phase":
                first_two_phase_info = dict(next_phase)
                transition_to_two_phase_m = current_dist

            if next_phase["phase"] == "two_phase" and library_choice == "CoolProp (High Accuracy EOS)" and cp_state is not None:
                split_props_next = self._get_two_phase_split_properties(
                    P_next, T, mole_fractions, cp_state, next_phase
                )
                bulk_density_next = self._two_phase_bulk_density(split_props_next)
                v_next = m_dot / (bulk_density_next * A)
            elif flow_mode == FLOW_MODE_INCOMPRESSIBLE and phase_info_inlet["phase"] in {"gas", "supercritical"} and next_phase["phase"] != "liquid":
                v_next = velocity_in
            else:
                if next_props is None or P_next_props is None or self._pressure_cache_key(P_next_props) != self._pressure_cache_key(P_next):
                    next_props = self.calculate_thermo_properties(P_next, T, mole_fractions, library_choice, cp_state)
                    P_next_props = P_next
                v_next = m_dot / (next_props["density"] * A)

            profile_data["distance"].append(current_dist)
            profile_data["pressure"].append(P_next)
            profile_data["velocity"].append(v_next)
            phase_profile.append({
                "distance": current_dist,
                "phase": next_phase["phase"],
                "phase_label_tr": next_phase["phase_label_tr"],
                "vapor_quality": next_phase.get("vapor_quality"),
                "formula_mode": next_phase["formula_mode"],
                "formula_label_tr": next_phase["formula_label_tr"],
            })

            P_current = P_next
            phase_info_out = next_phase
            if next_props is not None:
                props_curr = next_props
                P_props_curr = P_next_props

        P_out = P_current
        if props_curr is not None and P_props_curr is not None and self._pressure_cache_key(P_props_curr) == self._pressure_cache_key(P_out):
            gas_props_out = props_curr
        else:
            gas_props_out = self.calculate_thermo_properties(P_out, T, mole_fractions, library_choice, cp_state)

        if phase_info_out["phase"] == "two_phase" and library_choice == "CoolProp (High Accuracy EOS)" and cp_state is not None:
            split_props_out = self._get_two_phase_split_properties(
                P_out, T, mole_fractions, cp_state, phase_info_out
            )
            bulk_density_out = self._two_phase_bulk_density(split_props_out)
            velocity_out = m_dot / (bulk_density_out * A)
        elif flow_mode == FLOW_MODE_INCOMPRESSIBLE and phase_info_inlet["phase"] in {"gas", "supercritical"} and phase_info_out["phase"] != "liquid":
            velocity_out = velocity_in
        else:
            velocity_out = m_dot / (gas_props_out["density"] * A)

        profile_data["velocity"][-1] = velocity_out
        delta_p_total = P_in - P_out
        delta_p_pipe = total_pipe_loss
        delta_p_fittings = total_fitting_loss
        delta_p_acceleration = total_acceleration_loss

        choked_flow_status = "N/A"
        choked_code = "na"
        if phase_info_out["phase"] in {"gas", "supercritical", "unknown"} and flow_mode != FLOW_MODE_INCOMPRESSIBLE:
            sonic_velocity_out = gas_props_out.get("sonic_velocity", 340)
            if sonic_velocity_out and sonic_velocity_out > 0:
                choked_flow_status = "OK"
                choked_code = "ok"
                if velocity_out > sonic_velocity_out:
                    choked_flow_status = "CHOKED (Sonik Hız Aşıldı!)"
                    choked_code = "choked"
                elif velocity_out > 0.8 * sonic_velocity_out:
                    choked_flow_status = "Warning (Mach > 0.8)"
                    choked_code = "mach_warn"

        phase_info = dict(phase_info_out)
        if first_two_phase_info is not None and phase_info.get("phase") != "two_phase":
            # Preserve two-phase risk warning if flow flashed to two-phase mid-pipe and re-vaporized
            phase_info["warning_level"] = first_two_phase_info.get("warning_level", "warning")
            if first_two_phase_info.get("warning_code") is not None:
                phase_info["warning_code"] = first_two_phase_info["warning_code"]
            if first_two_phase_info.get("warning_msg_tr"):
                phase_info["warning_msg_tr"] = first_two_phase_info["warning_msg_tr"]
        if transition_to_two_phase_m is not None:
            phase_info["transition_to_two_phase_m"] = transition_to_two_phase_m

        result = {
            "P_out": P_out, "delta_p_total": delta_p_total,
            "delta_p_pipe": delta_p_pipe, "delta_p_fittings": delta_p_fittings,
            "delta_p_acceleration": delta_p_acceleration,
            "velocity_in": velocity_in, "velocity_out": velocity_out,
            "Re": Re_final, "f": f_final,
            "gas_props_in": gas_props_in, "gas_props_out": gas_props_out,
            "m_dot": m_dot,
            "profile_data": profile_data,
            "phase_profile": phase_profile,
            "transition_to_two_phase_m": transition_to_two_phase_m,
            "choked_status": choked_flow_status,
            "choked_code": choked_code,
            "flow_mode": flow_mode,
            "phase_info": phase_info,
            "pressure_clamped": pressure_clamped,
        }

        if inputs.get("advanced_mode"):
            rho_avg = (gas_props_in["density"] + gas_props_out.get("density", gas_props_in["density"])) / 2.0
            T_avg = T
            Z_avg = (gas_props_in["Z"] + gas_props_out.get("Z", gas_props_in["Z"])) / 2.0
            MW = gas_props_in["MW"]
            empirical = compute_empirical_pressure_drop(
                P_in, P_out, D_m, L, T_avg, MW, Z_avg, m_dot,
            )
            result["empirical"] = empirical
            erosion_vel = compute_erosion_limit(rho_avg, inputs.get("material", "API 5L Grade B"))
            result["erosion_velocity"] = erosion_vel

        return result

    @staticmethod
    def _empty_profile_data(P, velocity=0.0):
        return {"distance": [0.0], "pressure": [P], "velocity": [velocity]}

    def calculate_max_length(self, inputs):
        """Maksimum uzunluk hesabı (Binary Search)."""
        self.validate_inputs(inputs, require_diameter=True)
        P_in = inputs['P_in']; P_out_target = inputs['P_out_target']
        flow_property = inputs.get('flow_property')
        flow_mode = inputs.get('flow_mode') or normalize_flow_mode(flow_property)
        cp_state = None
        if inputs.get('library_choice') == "CoolProp (High Accuracy EOS)":
            cp_state = self.create_coolprop_state(inputs['mole_fractions'])
        phase_info = self.enrich_phase_info(
            self.detect_phase(P_in, inputs['T'], inputs['mole_fractions'], state=cp_state),
            flow_mode,
            library_choice=inputs.get('library_choice'),
        )
        
        # Basınç Kontrolü
        if P_out_target is None or not math.isfinite(float(P_out_target)) or P_out_target < MIN_PRESSURE_PA:
            raise ValueError(f"Hedef cikis basinci en az {MIN_PRESSURE_PA:.0f} Pa olmalidir.")
        if P_out_target > P_in:
            raise ValueError("Çıkış basıncı giriş basıncından büyük olamaz.")

        D_inner = inputs['D_inner']
        total_k = self._resolve_total_k(inputs, D_inner)

        if abs(P_in - P_out_target) < 1.0:
            gas_props_in = self.calculate_thermo_properties(P_in, inputs['T'], inputs['mole_fractions'], inputs['library_choice'], cp_state)
            m_dot = self.calculate_mass_flow_rate(inputs['flow_rate'], inputs['flow_unit'], gas_props_in['standard_density'])
            D_m_eq = D_inner / 1000.0
            A_eq = math.pi * (D_m_eq ** 2) / 4.0
            vel_eq = m_dot / (gas_props_in['density'] * A_eq) if gas_props_in['density'] > 0 else 0.0

            return {
                "L_max": 0,
                "Re": 0, "f": 0,
                "delta_p_pipe": 0, "delta_p_fittings": 0, "delta_p_acceleration": 0,
                "delta_p_total": 0,
                "m_dot": m_dot,
                "gas_props_in": gas_props_in,
                "gas_props_out": gas_props_in,
                "note": "Giriş ve çıkış basıncı eşit.",
                "phase_info": phase_info,
                "flow_mode": flow_mode,
                "profile_data": self._empty_profile_data(P_in, vel_eq),
                "velocity_in": vel_eq,
                "velocity_out": vel_eq,
                "P_out": P_in,
                "choked_status": "N/A",
                "choked_code": "na",
                "pressure_clamped": False,
                "length_clamped": False,
            }

        T = inputs['T']; mole_fractions = inputs['mole_fractions']
        library_choice = inputs['library_choice']; flow_val = inputs['flow_rate']; flow_unit = inputs['flow_unit']
        roughness = inputs['roughness']

        gas_props_in = self.calculate_thermo_properties(P_in, T, mole_fractions, library_choice, cp_state)
        rho_in = gas_props_in['density']
        
        m_dot = self.calculate_mass_flow_rate(flow_val, flow_unit, gas_props_in['standard_density'])

        # Çapı metreye çevir
        D_m = D_inner / 1000.0
        A = math.pi * (D_m ** 2) / 4
        velocity_in = m_dot / (rho_in * A)
        relative_roughness = roughness / D_m
        
        delta_p_total_target = P_in - P_out_target
        L_max = 0; Re_final = 0; f_final = 0; delta_p_pipe = 0; delta_p_fittings = 0; delta_p_acceleration = 0
        phase_out_hint = self.detect_phase(P_out_target, T, mole_fractions, state=cp_state)
        sonic_in = gas_props_in.get("sonic_velocity", 340.0) or 340.0
        ma_in = velocity_in / sonic_in if sonic_in > 0 else 0.0
        phase_aware_binary = (
            phase_info["phase"] in {"liquid", "two_phase", "unknown"}
            or phase_out_hint["phase"] in {"liquid", "two_phase", "unknown"}
            or (flow_mode != FLOW_MODE_INCOMPRESSIBLE and (ma_in > 0.2 or P_out_target / P_in < 0.7))
        )

        f_est = self.get_churchill_friction_factor(
            (rho_in * velocity_in * D_m) / gas_props_in['viscosity'] if gas_props_in['viscosity'] > 0 else 1e5,
            relative_roughness
        )
        L_est = (delta_p_total_target * 2 * D_m) / (f_est * rho_in * velocity_in ** 2) if velocity_in > 0 else 1000.0
        L_high_limit = max(1_000_000.0, L_est * 10.0)

        def _solve_root_length(eval_fn, L_lo, L_hi, max_bisect=50, initial_guess=None):
            nonlocal length_clamped
            bracket_lo = L_lo
            bracket_hi = L_hi

            if initial_guess is not None and math.isfinite(initial_guess) and initial_guess > L_lo:
                probe = min(L_hi, max(L_lo + 1.0, initial_guess * 1.5))
                while probe < L_hi:
                    val_probe = eval_fn(probe)
                    if val_probe <= 0:
                        bracket_hi = probe
                        break
                    bracket_lo = probe
                    probe = min(L_hi, probe * 2.0)

            if bracket_hi == L_hi and eval_fn(L_hi) > 0:
                length_clamped = True
                self.log(f"Maksimum uzunluk arama ust sinirina ({L_hi:.0f} m) dayandi.", "WARNING")
                return L_hi
            try:
                from scipy.optimize import brentq
                return brentq(eval_fn, bracket_lo, bracket_hi, xtol=0.1, maxiter=50)
            except ImportError:
                pass
            except ValueError as exc:
                self.log(f"brentq yakinsamadi ({exc}); ikiye bolme (bisection) kullaniliyor.", "WARNING")
            for _ in range(max_bisect):
                L_mid = 0.5 * (bracket_lo + bracket_hi)
                if eval_fn(L_mid) < 0:
                    bracket_hi = L_mid
                else:
                    bracket_lo = L_mid
                if abs(bracket_hi - bracket_lo) < 0.1:
                    break
            return bracket_lo

        length_clamped = False

        if phase_aware_binary:
            def solve_outlet_pressure(length, num_segments):
                profile_inputs = dict(inputs)
                profile_inputs["L"] = length
                profile_inputs["flow_mode"] = flow_mode
                profile_inputs["advanced_mode"] = False
                profile_result = self.calculate_pressure_drop(profile_inputs, num_segments=num_segments)
                return profile_result["P_out"], profile_result

            P_min_length, zero_profile = solve_outlet_pressure(0.0, num_segments=1)
            if P_min_length < P_out_target:
                return {
                    "L_max": 0,
                    "Re": zero_profile.get("Re", 0.0),
                    "f": zero_profile.get("f", 0.0),
                    "delta_p_pipe": zero_profile.get("delta_p_pipe", 0.0),
                    "delta_p_fittings": zero_profile.get("delta_p_fittings", 0.0),
                    "delta_p_acceleration": zero_profile.get("delta_p_acceleration", 0.0),
                    "delta_p_total": zero_profile.get("delta_p_total", 0.0),
                    "m_dot": m_dot,
                    "gas_props_in": zero_profile.get("gas_props_in", gas_props_in),
                    "gas_props_out": zero_profile.get("gas_props_out", gas_props_in),
                    "error": "Sifir boru uzunlugunda bile fitting kayiplari hedef cikis basincini saglamiyor.",
                    "phase_info": zero_profile.get("phase_info", phase_info),
                    "flow_mode": flow_mode,
                    "profile_data": zero_profile.get("profile_data", self._empty_profile_data(P_in)),
                    "velocity_in": velocity_in,
                    "velocity_out": zero_profile.get("velocity_out", velocity_in),
                    "P_out": zero_profile.get("P_out", P_in),
                    "choked_status": zero_profile.get("choked_status", "N/A"),
                    "choked_code": zero_profile.get("choked_code", "na"),
                    "pressure_clamped": zero_profile.get("pressure_clamped", False),
                    "length_clamped": False,
                }

            def _f(length_val):
                P2, _prof = solve_outlet_pressure(length_val, num_segments=10 if length_val > 0 else 1)
                return P2 - P_out_target

            L_max = _solve_root_length(_f, 0.0, L_high_limit, max_bisect=40, initial_guess=L_est)
        elif flow_mode == FLOW_MODE_INCOMPRESSIBLE:
            mu = gas_props_in['viscosity']
            Re = (rho_in * velocity_in * D_m) / mu if mu > 0 else 0.0
            f = self.get_churchill_friction_factor(Re, relative_roughness)
            
            delta_p_fittings = total_k * (rho_in * velocity_in ** 2) / 2
            if delta_p_fittings >= delta_p_total_target:
                return {
                    "L_max": 0,
                    "Re": Re,
                    "f": f,
                    "delta_p_pipe": 0,
                    "delta_p_fittings": delta_p_fittings,
                    "delta_p_acceleration": 0,
                    "delta_p_total": delta_p_fittings,
                    "m_dot": m_dot,
                    "error": "Boru elemanı kayıpları toplam basınç farkını aşıyor!",
                    "phase_info": phase_info,
                    "flow_mode": flow_mode,
                    "gas_props_in": gas_props_in,
                    "gas_props_out": gas_props_in,
                    "profile_data": self._empty_profile_data(P_in, velocity_in),
                    "velocity_in": velocity_in,
                    "velocity_out": velocity_in,
                    "P_out": max(MIN_PRESSURE_PA, P_in - delta_p_fittings),
                    "choked_status": "N/A",
                    "choked_code": "na",
                    "pressure_clamped": False,
                    "length_clamped": False,
                }
            
            available_delta_p_pipe = delta_p_total_target - delta_p_fittings
            L_max = (available_delta_p_pipe * 2 * D_m) / (f * rho_in * velocity_in ** 2)
            
            Re_final = Re; f_final = f; delta_p_pipe = available_delta_p_pipe

        else: # Sıkıştırılabilir (Binary Search)
            advanced = inputs.get("advanced_mode", False)
            P_min_length = None; Re_zero = 0.0; f_zero = 0.0; dp_fit_zero = 0.0

            if advanced:
                def solve_outlet_pressure(length):
                    seg_inputs = dict(inputs)
                    seg_inputs["L"] = max(0.0, length)
                    seg_inputs["flow_mode"] = flow_mode
                    seg_inputs["advanced_mode"] = False
                    n_seg = 1 if length <= 0 else 10
                    calc = self.calculate_pressure_drop(seg_inputs, num_segments=n_seg)
                    return calc["P_out"], calc.get("Re", 0.0), calc.get("f", 0.0), calc.get("delta_p_pipe", 0.0), calc.get("delta_p_fittings", 0.0), calc

                pmin = solve_outlet_pressure(0.0)
                P_min_length = pmin[0]; Re_zero = pmin[1]; f_zero = pmin[2]; dp_fit_zero = pmin[4]
            else:
                def solve_outlet_pressure(length):
                    P1 = P_in
                    if length <= 0:
                        P2 = P1
                    else:
                        frac = min(1.0, length / max(1.0, L_high_limit))
                        P2 = max(MIN_PRESSURE_PA, P1 - delta_p_total_target * frac)
                    Re_local = 0.0; f_local = 0.0; dp_pipe_local = 0.0; dp_fit_local = 0.0

                    for _ in range(20):
                        P_avg = (P1 + P2) / 2
                        props = self.calculate_thermo_properties(P_avg, T, mole_fractions, library_choice, cp_state)
                        rho = props['density']; mu = props['viscosity']; v = m_dot / (rho * A)
                        Re_local = (rho * v * D_m) / mu if mu > 0 else 0.0
                        f_local = self.get_friction_factor(Re_local, relative_roughness)

                        dp_pipe_local = f_local * (length / D_m) * (rho * v**2) / 2
                        dp_fit_local = total_k * (rho * v**2) / 2
                        current_delta_p_total = dp_pipe_local + dp_fit_local

                        P2_new = max(MIN_PRESSURE_PA, P1 - current_delta_p_total)
                        if abs(P2_new - P2) < 1.0:
                            P2 = P2_new
                            break
                        P2 = P2_new

                    return P2, Re_local, f_local, dp_pipe_local, dp_fit_local, None

                pmin = solve_outlet_pressure(0.0)
                P_min_length = pmin[0]; Re_zero = pmin[1]; f_zero = pmin[2]; dp_fit_zero = pmin[4]

            if P_min_length < P_out_target:
                return {
                    "L_max": 0,
                    "Re": Re_zero,
                    "f": f_zero,
                    "delta_p_pipe": 0,
                    "delta_p_fittings": dp_fit_zero,
                    "delta_p_acceleration": 0,
                    "delta_p_total": dp_fit_zero,
                    "m_dot": m_dot,
                    "error": "Sifir boru uzunlugunda bile fitting kayiplari hedef cikis basincini saglamiyor.",
                    "phase_info": phase_info,
                    "flow_mode": flow_mode,
                    "gas_props_in": gas_props_in,
                    "gas_props_out": gas_props_in,
                    "profile_data": self._empty_profile_data(P_in, velocity_in),
                    "velocity_in": velocity_in,
                    "velocity_out": velocity_in,
                    "P_out": max(MIN_PRESSURE_PA, P_min_length),
                    "choked_status": "N/A",
                    "choked_code": "na",
                    "pressure_clamped": False,
                    "length_clamped": False,
                }

            def _f_comp(length_val):
                P2, _, _, _, _, _ = solve_outlet_pressure(length_val)
                return P2 - P_out_target

            L_max = _solve_root_length(_f_comp, 0.0, L_high_limit, max_bisect=50, initial_guess=L_est)
            if L_max <= 0:
                _, Re_final, f_final, delta_p_pipe, delta_p_fittings, _ = solve_outlet_pressure(L_max)

        result = {
            "L_max": L_max,
            "Re": Re_final, "f": f_final,
            "delta_p_pipe": delta_p_pipe, "delta_p_fittings": delta_p_fittings,
            "delta_p_acceleration": delta_p_acceleration,
            "delta_p_total": P_in - (P_out_target if L_max > 0 else P_in),
            "m_dot": m_dot,
            "gas_props_in": gas_props_in,
            "phase_info": phase_info,
            "flow_mode": flow_mode,
            "velocity_in": velocity_in,
            "velocity_out": velocity_in,
            "P_out": P_out_target if L_max > 0 else P_in,
            "choked_status": "N/A",
            "choked_code": "na",
            "pressure_clamped": False,
            "length_clamped": length_clamped,
        }

        if L_max > 0:
            final_inputs = dict(inputs)
            final_inputs["L"] = L_max
            final_inputs["flow_mode"] = flow_mode
            final_profile = self.calculate_pressure_drop(final_inputs, num_segments=20)
            result["phase_info"] = final_profile.get("phase_info", phase_info)
            result["phase_profile"] = final_profile.get("phase_profile")
            result["transition_to_two_phase_m"] = final_profile.get("transition_to_two_phase_m")
            result["profile_data"] = final_profile.get("profile_data")
            result["gas_props_in"] = final_profile.get("gas_props_in", gas_props_in)
            result["gas_props_out"] = final_profile.get("gas_props_out", gas_props_in)
            result["delta_p_pipe"] = final_profile.get("delta_p_pipe", delta_p_pipe)
            result["delta_p_fittings"] = final_profile.get("delta_p_fittings", delta_p_fittings)
            result["delta_p_acceleration"] = final_profile.get("delta_p_acceleration", delta_p_acceleration)
            result["delta_p_total"] = final_profile.get("delta_p_total", P_in - final_profile.get("P_out", P_out_target))
            result["velocity_in"] = final_profile.get("velocity_in", velocity_in)
            result["velocity_out"] = final_profile.get("velocity_out", velocity_in)
            result["P_out"] = final_profile.get("P_out", P_out_target)
            result["Re"] = final_profile.get("Re", Re_final)
            result["f"] = final_profile.get("f", f_final)
            result["choked_status"] = final_profile.get("choked_status", "N/A")
            result["choked_code"] = final_profile.get("choked_code", "na")
            result["pressure_clamped"] = final_profile.get("pressure_clamped", False)
            if inputs.get("advanced_mode"):
                gp_in = result["gas_props_in"]
                gp_out = result["gas_props_out"]
                Z_avg = 0.5 * (gp_in.get("Z", 1.0) + gp_out.get("Z", 1.0))
                MW = gp_in.get("MW", 16.04)
                rho_avg = 0.5 * (gp_in.get("density", 1.0) + gp_out.get("density", 1.0))
                result["empirical"] = compute_empirical_pressure_drop(
                    P_in, result["P_out"], D_m, L_max, T, MW, Z_avg, m_dot,
                )
                result["erosion_velocity"] = compute_erosion_limit(
                    rho_avg, inputs.get("material", "API 5L Grade B")
                )
        elif P_out_target > 0 and P_out_target < P_in:
            result["gas_props_out"] = self.calculate_thermo_properties(
                P_out_target, T, mole_fractions, library_choice, cp_state
            )
            result["profile_data"] = self._empty_profile_data(P_in, velocity_in)

        return result


    def calculate_min_diameter(self, inputs):
        """Minimum çap hesabı ve ticari boru seçimi (İteratif ve Karşılaştırmalı)."""
        self.validate_inputs(inputs, require_diameter=False)
        P_in = inputs['P_in']; T = inputs['T']; mole_fractions = inputs['mole_fractions']
        library_choice = inputs['library_choice']; flow_val = inputs['flow_rate']; flow_unit = inputs['flow_unit']
        max_vel = inputs['max_velocity']
        
        # Yeni Girdiler
        flow_property = inputs.get('flow_property')
        flow_mode = inputs.get('flow_mode') or normalize_flow_mode(flow_property)

        # Tasarım Parametreleri
        P_design = inputs['P_design']; material = inputs['material']
        if not math.isfinite(float(P_design)) or P_design < 0:
            raise ValueError("Tasarim basinci negatif olamaz.")
        SMYS_mpa = inputs.get('SMYS', PIPE_MATERIALS.get(material, 241))
        F = inputs['F']; E = inputs['E']; T_factor = inputs['T_factor']

        # 1. Başlangıç Tahmini (Giriş Koşulları)
        if max_vel is None or not math.isfinite(float(max_vel)) or max_vel <= 0:
            raise ValueError("Maksimum hız pozitif ve gecerli bir sayi olmalidir.")
        cp_state = None
        if library_choice == "CoolProp (High Accuracy EOS)":
            cp_state = self.create_coolprop_state(mole_fractions)
        gas_props_in = self.calculate_thermo_properties(P_in, T, mole_fractions, library_choice, cp_state)
        rho_in = gas_props_in['density']
        
        m_dot = self.calculate_mass_flow_rate(flow_val, flow_unit, gas_props_in['standard_density'])
        phase_inlet = self.detect_phase(P_in, T, mole_fractions, state=cp_state)
        if phase_inlet["phase"] == "two_phase" and library_choice == "CoolProp (High Accuracy EOS)" and cp_state is not None:
            split_in = self._get_two_phase_split_properties(P_in, T, mole_fractions, cp_state, phase_inlet)
            rho_in_eff = self._two_phase_bulk_density(split_in)
        else:
            rho_in_eff = rho_in
        flow_rate_actual_in = m_dot / rho_in_eff
        
        # D_min tahmini (Referans için)
        D_min_inner_m = math.sqrt(4 * (flow_rate_actual_in / max_vel) / math.pi)
        D_min_inner_mm = D_min_inner_m * 1000

        # 2. İteratif Seçim ve Karşılaştırma
        # Tüm boruları al (Sıralı değil, gruplanmış lazım)
        all_pipes_flat = self.get_sorted_pipes(P_design, SMYS_mpa, F, E, T_factor) 
        # get_sorted_pipes zaten t_required kontrolü yapıyor.
        
        # Gruplama: Nominal Çap -> [Schedule List]
        grouped_pipes = {}
        for p in all_pipes_flat:
            nd = p['nominal']
            if nd not in grouped_pipes: grouped_pipes[nd] = []
            grouped_pipes[nd].append(p)
            
        sorted_nds = sorted(grouped_pipes.keys(), key=nd_sort_key)
        
        optimize_weight = inputs.get('optimize_weight', False)
        fast_calc = inputs.get('fast_calculation', True) # Yeni parametre

        selected_pipe = None
        final_result = None
        alternatives = {} # "thinner", "thicker", "lowest_weight" (if not selected)
        
        valid_candidates = []
        found_valid = False
        prev_valid_d_inner = 0.0
        
        # En küçük çaptan başlayarak dene
        for nd in sorted_nds:
            schedules = sorted(grouped_pipes[nd], key=lambda x: x['t_mm']) # En inceden kalına
            
            # Bu ND için en ince (ve geçerli) schedule'ı al (zaten get_sorted_pipes geçerlileri döndürдü)
            candidate = dict(schedules[0])
            
            # —— Öneri 2: Analitik Hız Ön Filtresi ——
            # Eğer ideal gaz yaklaşımıyla dahi hız limiti çok aşılıyorsa simulásyona girme
            D_cand_m = candidate['D_inner_mm'] / 1000.0
            A_cand = math.pi * (D_cand_m ** 2) / 4
            v_ideal = (m_dot / rho_in_eff) / A_cand
            # Analitik oran: eğer ideal gaz tahmininde hız limitin %150'sinin üzerindeyse kesin uymuyor
            if v_ideal > max_vel * 1.5 and not found_valid:
                continue  # Bu çap çok küçük, simulásyona gerek yok
            
            can_skip_sim = found_valid and fast_calc and candidate['D_inner_mm'] >= prev_valid_d_inner
            if not can_skip_sim:
                # Simülasyon (Henüz geçerli bulunmadıysa VEYA hızlı hesaplama kapalıysa VEYA iç çap küçüldüyse simülasyon yap)
                sim_inputs = inputs.copy()
                sim_inputs['flow_mode'] = flow_mode
                sim_inputs['advanced_mode'] = False
                sim_inputs['D_inner'] = candidate['D_inner_mm'] # calculate_pressure_drop içinde metreye çevriliyor
                sim_res = self.calculate_pressure_drop(sim_inputs, num_segments=5) # Hızlı kontrol
                
                if sim_res['velocity_out'] <= max_vel:
                    found_valid = True
                    prev_valid_d_inner = max(prev_valid_d_inner, candidate['D_inner_mm'])
                    candidate['weight_per_m'] = calculate_pipe_weight_api5l(candidate['OD_mm'], candidate['t_mm'])
                    valid_candidates.append((candidate, nd, schedules))
            else:
                # shortcut: fast_calc skips simulation only when D_inner_mm >= previously verified valid pipe
                candidate['weight_per_m'] = calculate_pipe_weight_api5l(candidate['OD_mm'], candidate['t_mm'])
                valid_candidates.append((candidate, nd, schedules))

        if valid_candidates:
            if optimize_weight:
                valid_candidates.sort(key=lambda x: x[0]['weight_per_m'])

            # Hassas 20-segment hesap ile hız limitini doğrula; sınırda kalan adayı atla
            verified_candidates = []
            failed_keys = set()
            for best_tuple in valid_candidates:
                cand_pipe, cand_nd, cand_schedules = best_tuple
                sim_inputs = inputs.copy()
                sim_inputs['flow_mode'] = flow_mode
                sim_inputs['D_inner'] = cand_pipe['D_inner_mm']
                cand_res = self.calculate_pressure_drop(sim_inputs, num_segments=20)
                selected_pipe = cand_pipe
                nd = cand_nd
                schedules = cand_schedules
                final_result = cand_res
                if cand_res['velocity_out'] <= max_vel:
                    final_result['velocity_status'] = "Uygun"
                    final_result['velocity_status_code'] = "ok"
                    verified_candidates.append(best_tuple)
                    break
                else:
                    final_result['velocity_status'] = "Hız Limiti Aşıldı"
                    final_result['velocity_status_code'] = "exceeded"
                    failed_keys.add((cand_pipe['nominal'], cand_pipe['schedule']))

            if 'weight_per_m' not in selected_pipe:
                selected_pipe['weight_per_m'] = calculate_pipe_weight_api5l(selected_pipe['OD_mm'], selected_pipe['t_mm'])

            def run_alt_sim(inp):
                alt_inp = dict(inp)
                alt_inp['advanced_mode'] = False
                return self.calculate_pressure_drop(alt_inp, num_segments=20)

            alt_inputs = {}
            thicker_cand = next(
                (dict(s) for s in schedules[1:] if s['t_mm'] > selected_pipe['t_mm'] + 1e-6),
                None,
            )
            if thicker_cand is not None:
                thick_inp = inputs.copy()
                thick_inp['flow_mode'] = flow_mode
                thick_inp['D_inner'] = thicker_cand['D_inner_mm']
                alt_inputs['thicker'] = thick_inp

            current_nd_idx = sorted_nds.index(nd)
            thinner_cand = None
            if current_nd_idx > 0:
                prev_nd = sorted_nds[current_nd_idx - 1]
                prev_schedules = sorted(grouped_pipes[prev_nd], key=lambda x: x['t_mm'])
                thinner_cand = dict(prev_schedules[0])
                thin_inp = inputs.copy()
                thin_inp['flow_mode'] = flow_mode
                thin_inp['D_inner'] = thinner_cand['D_inner_mm']
                alt_inputs['thinner'] = thin_inp

            lightest_cand = None
            if not optimize_weight:
                remaining_valid = [
                    t for t in valid_candidates
                    if (t[0]['nominal'], t[0]['schedule']) not in failed_keys
                ]
                if remaining_valid:
                    lightest_cand = dict(min(remaining_valid, key=lambda x: x[0]['weight_per_m'])[0])
                    if lightest_cand['nominal'] != selected_pipe['nominal'] or lightest_cand['schedule'] != selected_pipe['schedule']:
                        light_inp = inputs.copy()
                        light_inp['flow_mode'] = flow_mode
                        light_inp['D_inner'] = lightest_cand['D_inner_mm']
                        alt_inputs['lowest_weight'] = light_inp

            alt_results = {}
            if alt_inputs:
                if library_choice == "CoolProp (High Accuracy EOS)":
                    for key, inp in alt_inputs.items():
                        try:
                            alt_results[key] = run_alt_sim(inp)
                        except Exception as exc:
                            self.log(f"Alternatif boru simulasyonu basarisiz ({key}): {exc}", "WARNING")
                else:
                    with ThreadPoolExecutor(max_workers=min(len(alt_inputs), THREAD_POOL_MAX_WORKERS)) as executor:
                        futures = {key: executor.submit(run_alt_sim, inp) for key, inp in alt_inputs.items()}
                        for key, fut in futures.items():
                            try:
                                alt_results[key] = fut.result(timeout=FUTURE_TIMEOUT_SEC)
                            except Exception as exc:
                                self.log(f"Alternatif boru simulasyonu basarisiz ({key}): {exc}", "WARNING")

            if 'thicker' in alt_results and thicker_cand is not None:
                thicker_cand['weight_per_m'] = calculate_pipe_weight_api5l(thicker_cand['OD_mm'], thicker_cand['t_mm'])
                alternatives['thicker'] = {
                    'pipe': thicker_cand,
                    'result': alt_results['thicker'],
                    'note': 'Daha Kalın Etli (Aynı Çap)',
                    'note_key': 'alt_thicker',
                }

            if 'thinner' in alt_results and thinner_cand is not None:
                res_thin = alt_results['thinner']
                thinner_cand['weight_per_m'] = calculate_pipe_weight_api5l(thinner_cand['OD_mm'], thinner_cand['t_mm'])
                thin_exceeded = res_thin.get('velocity_out', 0.0) > max_vel
                alternatives['thinner'] = {
                    'pipe': thinner_cand,
                    'result': res_thin,
                    'note': 'Bir Alt Çap (Hız Limiti Aşıldı)' if thin_exceeded else 'Bir Alt Çap (Hız Limiti Uygun)',
                    'note_key': 'alt_thinner_exceeded' if thin_exceeded else 'alt_thinner_ok',
                }

            if 'lowest_weight' in alt_results and lightest_cand is not None:
                res_light = alt_results['lowest_weight']
                if res_light.get('velocity_out', 0.0) <= max_vel:
                    alternatives['lowest_weight'] = {
                        'pipe': lightest_cand,
                        'result': res_light,
                        'note': 'En Düşük Ağırlıklı Boru',
                        'note_key': 'alt_lowest_weight',
                    }
        
        if selected_pipe is None:
            # Hiçbiri uymadı, en büyüğü (en büyük iç çaplı schedule) al
            if sorted_nds:
                last_nd = sorted_nds[-1]
                selected_pipe = dict(grouped_pipes[last_nd][-1])
                selected_pipe['weight_per_m'] = calculate_pipe_weight_api5l(selected_pipe['OD_mm'], selected_pipe['t_mm'])
                sim_inputs = inputs.copy()
                sim_inputs['flow_mode'] = flow_mode
                sim_inputs['D_inner'] = selected_pipe['D_inner_mm']
                final_result = self.calculate_pressure_drop(sim_inputs, num_segments=20)
                final_result['velocity_status'] = "Hız Limiti Aşıldı"
                final_result['velocity_status_code'] = "exceeded"
            else:
                return {
                    "error": "Uygun boru standardı bulunamadı.",
                    "profile_data": self._empty_profile_data(P_in),
                }

        # Sonuçları birleştir
        result = {
            "gas_props_in": gas_props_in,
            "gas_props_out": final_result.get("gas_props_out", gas_props_in),
            "m_dot": m_dot,
            "flow_rate_actual": flow_rate_actual_in, 
            "D_min_inner_mm": D_min_inner_mm, 
            "selected_pipe": selected_pipe,
            "P_design": P_design,
            "max_vel": max_vel,
            "velocity_selected": final_result['velocity_out'],
            "velocity_in": final_result['velocity_in'],
            "velocity_out": final_result['velocity_out'],
            "velocity_status": final_result['velocity_status'],
            "velocity_status_code": final_result.get('velocity_status_code', 'ok'),
            "P_out": final_result['P_out'],
            "profile_data": final_result['profile_data'],
            "alternatives": alternatives,
            "phase_info": final_result.get('phase_info'),
            "flow_mode": flow_mode,
            "choked_status": final_result.get("choked_status", "N/A"),
            "choked_code": final_result.get("choked_code", "na"),
            "pressure_clamped": final_result.get("pressure_clamped", False),
        }

        if inputs.get("advanced_mode"):
            rho_avg = (gas_props_in["density"] + result["gas_props_out"].get("density", gas_props_in["density"])) / 2.0
            erosion_vel = compute_erosion_limit(rho_avg, material)
            result["erosion_velocity"] = erosion_vel
        
        return result

    def get_sorted_pipes(self, P_design_pa, SMYS_mpa, F, E, T):
        cache_key = (round(P_design_pa, 2), round(SMYS_mpa, 1), F, E, T)
        with self._cache_lock:
            if cache_key in self._sorted_pipes_cache:
                return [dict(p) for p in self._sorted_pipes_cache[cache_key]]
        all_pipes = _module_get_sorted_pipes(P_design_pa, SMYS_mpa, F, E, T)
        with self._cache_lock:
            self._cache_put(self._sorted_pipes_cache, cache_key, all_pipes)
        return [dict(p) for p in all_pipes]
