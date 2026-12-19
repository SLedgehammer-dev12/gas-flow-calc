import math
from unittest.mock import patch
import pytest

from calculations import GasFlowCalculator
from constants import (
    BAR_TO_PA,
    MIN_PRESSURE_PA,
    R_J_MOL_K,
    STD_TEMP_K,
    CELSIUS_TO_KELVIN,
    convert_pressure_to_pa,
    convert_temperature_to_k,
)
from eos.models import calculate_cubic_eos_props
from flow.utils import two_phase_segment_loss


class TestAuditFixesCalculationEngine:
    def test_cubic_eos_cp_cv_uses_mass_fraction_weighting(self):
        """Finding #1: Cp/Cv in PR/SRK/Kay/GERG-88 must weight mass-basis cp_i by mass fraction."""
        calc = GasFlowCalculator()
        mole_fracs = {"Methane": 0.5, "CarbonDioxide": 0.5}
        P = 10e5
        T = 300.0

        pr = calculate_cubic_eos_props(P, T, mole_fracs, "PR")
        srk = calculate_cubic_eos_props(P, T, mole_fracs, "SRK")
        kay = calc.calculate_pseudo_critical_properties(P, T, mole_fracs)

        # True mass-weighted ideal gas Cp for 50/50 CH4 (MW=16.04, cp~2.22) + CO2 (MW=44.01, cp~0.844)
        # w_CH4 ~ 0.267, w_CO2 ~ 0.733 => Cp ~ 1.21 kJ/(kg·K) (molar-weighted bug gave ~1.53)
        for name, res in [("PR", pr), ("SRK", srk), ("Kay", kay)]:
            assert 1.15 < res["Cp"] < 1.28, f"{name} Cp={res['Cp']} looks molar-weighted instead of mass-weighted"
            expected_diff = R_J_MOL_K / res["MW"]
            assert res["Cp"] - res["Cv"] == pytest.approx(expected_diff, rel=0.02), (
                f"{name} violates Cp - Cv = R/MW_mix"
            )

    def test_lockhart_martinelli_near_dew_point_no_clamping_underestimation(self):
        """Finding #2: Near x=0.999, Lockhart-Martinelli dp_total must be >= pure vapor dp."""
        split_props = {
            "quality_mass": 0.999,
            "rho_liquid": 500.0,
            "rho_vapor": 40.0,
            "mu_liquid": 2e-4,
            "mu_vapor": 1.2e-5,
        }
        D_m = 0.2
        area = math.pi * D_m ** 2 / 4.0
        res = two_phase_segment_loss(
            m_dot=10.0, dL=100.0, D_m=D_m, area=area,
            relative_roughness=0.0002, K_seg=0.0, split_props=split_props,
        )
        # Pure vapor dp for comparison
        from flow.utils import single_phase_segment_loss
        vap = single_phase_segment_loss(
            10.0 * 0.999, 40.0, 1.2e-5, 100.0, D_m, area, 0.0002, 0.0
        )
        assert res["dp_total"] >= vap["dp_total"], (
            f"Two-phase dp ({res['dp_total']}) must not be lower than vapor-alone dp ({vap['dp_total']})"
        )

    def test_mass_flow_rate_explicit_units_and_equivalence(self):
        """Finding #3: Nm3/h, MMSCFD, unknown units, and Sm3/h <-> kg/s equivalence."""
        calc = GasFlowCalculator()
        rho_std = 0.68  # kg/Sm3 at 15°C

        # Nm3/h is at 0°C (273.15 K), so 1 Nm3 contains STD_TEMP_K / 273.15 Sm3
        m_nm3h = calc.calculate_mass_flow_rate(3600.0, "Nm3/h", rho_std)
        assert m_nm3h == pytest.approx(rho_std * (STD_TEMP_K / CELSIUS_TO_KELVIN), rel=1e-6)

        # MMSCFD: 1e6 ft3/day = 28316.846592 Sm3 / 86400 s
        m_mmscfd = calc.calculate_mass_flow_rate(1.0, "MMSCFD", rho_std)
        assert m_mmscfd == pytest.approx((28316.846592 / 86400.0) * rho_std, rel=1e-5)

        # Unknown unit must raise ValueError
        with pytest.raises(ValueError):
            calc.calculate_mass_flow_rate(100.0, "BOGUS_UNIT", rho_std)

        # End-to-end Sm3/h vs kg/s equivalence (AGENTS.md Rule 5)
        mole_fracs = {"Methane": 1.0}
        props_in = calc.calculate_thermo_properties(50e5, 298.15, mole_fracs, "CoolProp (High Accuracy EOS)")
        m_dot = calc.calculate_mass_flow_rate(10000.0, "Sm3/h", props_in["standard_density"])
        base = {
            "P_in": 50e5, "T": 298.15, "D_inner": 150.0, "L": 1000.0,
            "roughness": 0.000045, "total_k": 0.5, "mole_fractions": mole_fracs,
            "library_choice": "CoolProp (High Accuracy EOS)", "flow_mode": "compressible",
        }
        res_sm3 = calc.calculate_pressure_drop({**base, "flow_rate": 10000.0, "flow_unit": "Sm3/h"})
        res_kgs = calc.calculate_pressure_drop({**base, "flow_rate": m_dot, "flow_unit": "kg/s"})
        assert res_sm3["P_out"] == pytest.approx(res_kgs["P_out"], rel=1e-6)
        assert res_sm3["velocity_out"] == pytest.approx(res_kgs["velocity_out"], rel=1e-6)

    def test_min_pressure_clamp_stops_phantom_loss_accumulation(self):
        """Finding #4: After hitting MIN_PRESSURE_PA, pipe+fitting loss must not exceed P_in - MIN_PRESSURE_PA."""
        calc = GasFlowCalculator()
        inputs = {
            "P_in": 5e5, "T": 298.15, "D_inner": 25.0, "L": 5000.0,
            "roughness": 0.000045, "total_k": 5.0,
            "mole_fractions": {"Methane": 1.0},
            "library_choice": "CoolProp (High Accuracy EOS)",
            "flow_rate": 5000.0, "flow_unit": "Sm3/h", "flow_mode": "compressible",
        }
        res = calc.calculate_pressure_drop(inputs, num_segments=20)
        assert res["pressure_clamped"] is True
        assert res["P_out"] == pytest.approx(MIN_PRESSURE_PA)
        max_possible_dp = inputs["P_in"] - MIN_PRESSURE_PA
        assert res["delta_p_pipe"] + res["delta_p_fittings"] <= max_possible_dp * 1.01

    def test_std_density_fallback_not_zero_on_coolprop_error(self):
        """Finding #5: _get_std_density must fall back to ideal-gas standard density, never 0.0."""
        calc = GasFlowCalculator()
        with patch("calculations.cp_propssi", side_effect=ValueError("CoolProp failure")):
            d = calc._get_std_density("Methane[1.0]", MW_mix=16.04)
        assert d > 0.5  # ~0.678 kg/m3

    def test_unknown_pressure_and_temp_units_raise_value_error(self):
        """Finding #18: Unknown pressure/temperature units must raise ValueError."""
        with pytest.raises(ValueError):
            convert_pressure_to_pa(50.0, "bar(g)")
        with pytest.raises(ValueError):
            convert_temperature_to_k(20.0, "Celsius")

    def test_cubic_eos_selects_liquid_root_by_gibbs_energy(self):
        """Finding #15: PR/SRK at dense-liquid conditions must select lower-fugacity liquid root."""
        # Propane at 20 bar, 280 K is subcooled liquid (Psat ~ 5.8 bar)
        res = calculate_cubic_eos_props(20e5, 280.0, {"Propane": 1.0}, "PR")
        assert res["density"] > 400.0, f"Expected liquid density (>400 kg/m3), got {res['density']}"

    def test_non_coolprop_eos_two_phase_reports_single_phase_fallback(self):
        """Finding #13: Non-CoolProp EOS must not claim Lockhart-Martinelli when running single-phase."""
        calc = GasFlowCalculator()
        info = calc.enrich_phase_info(
            {"phase": "two_phase"}, "compressible", library_choice="Peng-Robinson (PR EOS)"
        )
        assert info["formula_mode"] != "two_phase"

    def test_mass_to_mole_fraction_ignores_zero_and_rejects_negative(self):
        """Finding #20: Negative mass entries raise ValueError; zero sum raises ValueError."""
        calc = GasFlowCalculator()
        fracs = calc.mass_to_mole_fraction({"Methane": 50.0, "Ethane": 50.0, "Propane": 0.0})
        assert sum(fracs.values()) == pytest.approx(1.0, rel=1e-6)
        assert "Propane" not in fracs
        with pytest.raises(ValueError):
            calc.mass_to_mole_fraction({"Methane": 50.0, "Propane": -10.0})
        with pytest.raises(ValueError):
            calc.mass_to_mole_fraction({"Methane": 0.0})

    def test_validate_inputs_rejects_invalid_pressure_and_diameter(self):
        """Finding #18: validate_inputs must reject P_in <= 0 and D_inner <= 0."""
        calc = GasFlowCalculator()
        with pytest.raises(ValueError):
            calc.calculate_pressure_drop({
                "P_in": 0.0, "T": 300.0, "D_inner": 100.0, "L": 100.0,
                "roughness": 0.000045, "total_k": 0.0,
                "mole_fractions": {"Methane": 1.0},
                "library_choice": "CoolProp (High Accuracy EOS)",
                "flow_rate": 100.0, "flow_unit": "Sm3/h",
            })
        with pytest.raises(ValueError):
            calc.calculate_pressure_drop({
                "P_in": 10e5, "T": 300.0, "D_inner": 0.0, "L": 100.0,
                "roughness": 0.000045, "total_k": 0.0,
                "mole_fractions": {"Methane": 1.0},
                "library_choice": "CoolProp (High Accuracy EOS)",
                "flow_rate": 100.0, "flow_unit": "Sm3/h",
            })
