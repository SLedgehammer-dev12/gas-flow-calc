import builtins
from unittest.mock import MagicMock, patch

import CoolProp.CoolProp as CP
import pytest

from calculations import GasFlowCalculator
from constants import MIN_PRESSURE_PA
from pipe.selector import get_sorted_pipes


def test_stale_precomputed_phase_code_not_passed_across_pressure_shift():
    """Finding #1: P_next updated after accel check must not reuse stale phase code."""
    calc = GasFlowCalculator()
    mf = {"METHANE": 0.9, "BUTANE": 0.1}
    seen_calls = []

    orig_thermo = calc.calculate_thermo_properties
    orig_detect = calc.detect_phase

    def fake_thermo(P, T, mole_fractions, library_choice, cp_state=None):
        res = orig_thermo(P, T, mole_fractions, "Peng-Robinson (PR EOS)")
        # Simulate CoolProp direct-mode _cp_phase_code tagged with pressure P
        if P > 15e5:
            res["_cp_phase_code"] = CP.iphase_gas
        else:
            res["_cp_phase_code"] = CP.iphase_twophase
            res["density"] = max(res["density"] * 0.15, 0.5)  # large density jump shifts P_next
        return res

    def spy_detect(P, T, mole_fractions, state=None, precomputed_phase_code=None, precomputed_vapor_quality=None):
        seen_calls.append((P, precomputed_phase_code))
        return orig_detect(
            P, T, mole_fractions, state=None,
            precomputed_phase_code=precomputed_phase_code,
            precomputed_vapor_quality=precomputed_vapor_quality,
        )

    with patch.object(calc, "calculate_thermo_properties", side_effect=fake_thermo), \
         patch.object(calc, "detect_phase", side_effect=spy_detect):
        calc.calculate_pressure_drop({
            "P_in": 18e5, "T": 293.15, "mole_fractions": mf,
            "library_choice": "CoolProp (High Accuracy EOS)",
            "flow_rate": 8000.0, "flow_unit": "Sm3/h",
            "D_inner": 60.0, "L": 300.0, "roughness": 4.57e-5,
            "total_k": 0.0, "flow_mode": "compressible",
        }, num_segments=4)

    # Every call at P < 15e5 must NOT receive stale gas phase_code from P > 15e5
    for p_val, pre_code in seen_calls:
        if p_val <= 15e5 and pre_code is not None:
            assert pre_code == CP.iphase_twophase


def test_coolprop_state_none_unsupported_mixture_falls_back_to_pr_and_returns_copy():
    """Finding #2: Air+Methane returns state=None and must fall back to PR + copy dict."""
    calc = GasFlowCalculator()
    mf = {"AIR": 0.5, "METHANE": 0.5}
    res1 = calc.calculate_thermo_properties(20e5, 293.15, mf, "CoolProp (High Accuracy EOS)")
    assert res1["thermo_fallback"] is True
    assert res1["density"] > 0

    saved_rho = res1["density"]
    res1["density"] = -999.0
    res2 = calc.calculate_thermo_properties(20e5, 293.15, mf, "CoolProp (High Accuracy EOS)")
    assert res2["density"] == pytest.approx(saved_rho)


def test_coolprop_cpmass_error_preserves_state_and_returns_copy():
    """Finding #2: cpmass() ValueError inside valid CoolProp state keeps CoolProp density & Z."""
    calc = GasFlowCalculator()
    mf = {"METHANE": 0.9, "ETHANE": 0.1}
    fake_state = MagicMock()
    fake_state.update.return_value = None
    fake_state.rhomass.return_value = 35.0
    fake_state.molar_mass.return_value = 0.0174
    fake_state.viscosity.return_value = 1.2e-5
    fake_state.cpmass.side_effect = ValueError("two-phase cpmass error")
    fake_state.cvmass.side_effect = ValueError("two-phase cvmass error")
    fake_state.compressibility_factor.return_value = 0.88
    fake_state.speed_sound.return_value = 410.0
    fake_state.phase.return_value = CP.iphase_twophase
    fake_state.Q.return_value = 0.75

    props = calc.calculate_coolprop_properties(25e5, 290.0, "Methane[0.9]&Ethane[0.1]", state=fake_state, mole_fractions=mf)
    assert props["density"] == pytest.approx(35.0)
    assert props["Z"] == pytest.approx(0.88)
    assert props["Cp"] > 0 and props["Cv"] > 0
    assert props["_cp_phase_code"] == CP.iphase_twophase

    props["density"] = -1.0
    cached = calc.calculate_coolprop_properties(25e5, 290.0, "Methane[0.9]&Ethane[0.1]", state=fake_state, mole_fractions=mf)
    assert cached["density"] == pytest.approx(35.0)


def test_clamped_acceleration_does_not_swamp_friction_loss():
    """Finding #7: MIN_PRESSURE_PA clamp must not let 1/rho(1000 Pa) swamp delta_p_pipe."""
    calc = GasFlowCalculator()
    res = calc.calculate_pressure_drop({
        "P_in": 50e5, "T": 293.15, "mole_fractions": {"METHANE": 1.0},
        "library_choice": "Peng-Robinson (PR EOS)",
        "flow_rate": 15000.0, "flow_unit": "Sm3/h",
        "D_inner": 40.0, "L": 1000.0, "roughness": 4.57e-5,
        "total_k": 0.0, "flow_mode": "compressible",
    }, num_segments=20)
    assert res["pressure_clamped"] is True
    assert res["P_out"] == pytest.approx(MIN_PRESSURE_PA)
    assert res["delta_p_pipe"] > res["delta_p_acceleration"]


def test_max_length_default_consistent_and_length_clamped_without_scipy():
    """Findings #8 & #18: Default max_length respects P_out_target at high Mach and sets length_clamped without scipy."""
    calc = GasFlowCalculator()
    # High-velocity compressible case (Ma ~ 0.65 at outlet)
    res = calc.calculate_max_length({
        "P_in": 10e5, "P_out_target": 3e5, "T": 293.15,
        "mole_fractions": {"METHANE": 1.0},
        "library_choice": "Peng-Robinson (PR EOS)",
        "flow_rate": 5000.0, "flow_unit": "Sm3/h",
        "D_inner": 70.0, "L": 100.0, "roughness": 4.57e-5, "total_k": 0.0,
        "flow_mode": "compressible", "advanced_mode": False,
    })
    assert res["L_max"] > 0
    assert abs(res["P_out"] - 3e5) / 3e5 < 0.03

    # Block scipy import and trigger upper-bound clamp
    orig_import = builtins.__import__

    def no_scipy(name, globals=None, locals=None, fromlist=(), level=0):
        if name.startswith("scipy"):
            raise ImportError("scipy blocked")
        return orig_import(name, globals, locals, fromlist, level)

    with patch("builtins.__import__", side_effect=no_scipy), \
         patch.object(calc, "calculate_pressure_drop", return_value={
             "P_out": 20e5, "delta_p_pipe": 10e5, "delta_p_fittings": 0.0,
             "delta_p_acceleration": 0.0, "delta_p_total": 30e5,
             "velocity_in": 1.0, "velocity_out": 2.0, "Re": 1e5, "f": 0.015,
             "gas_props_in": calc.calculate_thermo_properties(50e5, 293.15, {"METHANE": 1.0}, "Peng-Robinson (PR EOS)"),
             "gas_props_out": calc.calculate_thermo_properties(20e5, 293.15, {"METHANE": 1.0}, "Peng-Robinson (PR EOS)"),
             "profile_data": {"distance": [0.0, 100.0], "pressure": [50e5, 20e5], "velocity": [1.0, 2.0]},
             "phase_info": {"phase": "gas", "phase_label_tr": "Tek Fazli Gaz", "formula_mode": "darcy", "formula_label_tr": "Darcy", "warning_level": "ok", "warning_msg_tr": ""},
         }):
        res_clamped = calc.calculate_max_length({
            "P_in": 50e5, "P_out_target": 10e5, "T": 293.15,
            "mole_fractions": {"METHANE": 1.0},
            "library_choice": "Peng-Robinson (PR EOS)",
            "flow_rate": 1000.0, "flow_unit": "Sm3/h",
            "D_inner": 200.0, "L": 100.0, "roughness": 4.57e-5, "total_k": 0.0,
            "flow_mode": "compressible", "advanced_mode": True,
        })
    assert res_clamped["length_clamped"] is True


def test_low_pressure_cache_and_validation_guards():
    """Finding #18: Fine cache resolution below 50 kPa, MIN_PRESSURE_PA inlet guard, finite checks."""
    calc = GasFlowCalculator()
    assert calc._pressure_cache_key(103425.12) != calc._pressure_cache_key(103424.98)

    with pytest.raises(ValueError):
        calc.validate_inputs({
            "mole_fractions": {"METHANE": 1.0}, "P_in": 500.0,
            "T": 293.15, "flow_rate": 100.0, "L": 10.0,
        })
    with pytest.raises(ValueError):
        calc.validate_inputs({
            "mole_fractions": {"METHANE": 1.0}, "P_in": None,
            "T": 293.15, "flow_rate": 100.0, "L": 10.0,
        })
    with pytest.raises(ValueError):
        calc.calculate_min_diameter({
            "P_in": 20e5, "T": 293.15, "mole_fractions": {"METHANE": 1.0},
            "library_choice": "Peng-Robinson (PR EOS)",
            "flow_rate": 1000.0, "flow_unit": "Sm3/h", "flow_mode": "compressible",
            "max_velocity": float("nan"), "P_design": 40e5, "material": "API 5L Grade B",
            "SMYS": 241.0, "F": 0.72, "E": 1.0, "T_factor": 1.0,
            "L": 100.0, "roughness": 4.57e-5, "total_k": 0.0,
        })
    with pytest.raises(ValueError):
        get_sorted_pipes(40e5, float("nan"), 0.72, 1.0, 1.0)


def test_aga8_checks_ierr_and_calls_molar_mass_first():
    """Finding #18: AGA-8 must call calc_molar_mass() before calc_properties() and fail on ierr != 0."""
    calc = GasFlowCalculator()
    call_order = []

    class FakeGerg:
        def __init__(self):
            self.pressure = 0.0
            self.temperature = 0.0
            self.d = 1.0
            self.z = 0.9
            self.mm = 16.04
            self.cp = 35.0
            self.cv = 27.0
            self.w = 410.0
            self.ierr = 7

        def set_composition(self, comp):
            pass

        def calc_density(self, flag=0):
            call_order.append("calc_density")

        def calc_molar_mass(self):
            call_order.append("calc_molar_mass")

        def calc_properties(self):
            call_order.append("calc_properties")

    with patch("calculations._PYAGA8_AVAILABLE", True), \
         patch("calculations._pyaga8_Gerg2008", FakeGerg):
        with pytest.raises(ValueError):
            calc.calculate_aga8_properties(20e5, 293.15, {"METHANE": 1.0}, "GERG2008")
    assert call_order.index("calc_molar_mass") < call_order.index("calc_properties")


def test_transient_two_phase_warning_preserved_and_dak_clamp_no_false_convergence():
    """Finding #18 & Low-1: Mid-pipe two-phase warning preserved; DAK 5.0 clamp checks residual."""
    calc = GasFlowCalculator()
    call_idx = {"n": 0}

    def phase_seq(P, T, mole_fractions, state=None, **kwargs):
        idx = call_idx["n"]
        call_idx["n"] += 1
        if idx == 1:
            return {
                "phase": "two_phase", "phase_label_tr": "Iki Fazli",
                "vapor_quality": 0.7, "warning_level": "critical",
                "warning_msg_tr": "Two phase transient", "phase_code": 6,
            }
        return {
            "phase": "gas", "phase_label_tr": "Tek Fazli Gaz",
            "vapor_quality": None, "warning_level": "ok",
            "warning_msg_tr": "", "phase_code": 5,
        }

    with patch.object(calc, "detect_phase", side_effect=phase_seq):
        res = calc.calculate_pressure_drop({
            "P_in": 20e5, "T": 293.15, "mole_fractions": {"METHANE": 1.0},
            "library_choice": "Peng-Robinson (PR EOS)",
            "flow_rate": 1000.0, "flow_unit": "Sm3/h",
            "D_inner": 100.0, "L": 200.0, "roughness": 4.57e-5,
            "total_k": 0.0, "flow_mode": "compressible",
        }, num_segments=3)
    assert res["phase_info"]["warning_level"] == "critical"
    assert res["phase_info"]["warning_msg_tr"] == "Two phase transient"

    # DAK at extreme high Pr/low Tr where NR hits clamp and residual stays nonzero
    logs = []
    calc.set_log_callback(lambda msg, lvl="INFO": logs.append((lvl, msg)))
    calc.calculate_pseudo_critical_properties(500e5, 50.0, {"METHANE": 1.0})
    assert any("yakinsamadi" in msg for _, msg in logs)
