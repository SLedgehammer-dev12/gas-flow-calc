import math
from unittest.mock import patch
import CoolProp.CoolProp as CP
import pytest

from calculations import GasFlowCalculator
from constants import MIN_PRESSURE_PA, STD_PRESSURE_PA, STD_TEMP_K
from eos.models import _cubic_ln_phi
from eos.solver import solve_cubic
from flow.utils import churchill_friction_factor, two_phase_segment_loss


class TestV681CalcFixes:
    def test_retrograde_envelope_and_supercritical_phase_mapping(self):
        """Finding #3: Retrograde upper dew point must not invert Q -> 0; supercritical must not map to unknown."""
        calc = GasFlowCalculator()
        rich_mix = {"Methane": 0.80, "Ethane": 0.10, "Propane": 0.05, "n-Butane": 0.03, "CarbonDioxide": 0.02}
        fake_env = {
            "T_min": 150.0,
            "T_max": 265.0,
            "p_min": 1e5,
            "p_max": 90e5,
            "T_crit": 215.0,
            "curve": ((250.0, 15e5), (250.0, 85e5)),
        }
        with patch.object(calc, "_get_phase_envelope_summary", return_value=fake_env):
            est_two_phase = calc._estimate_phase_from_envelope(80e5, 250.0, rich_mix)
            assert est_two_phase["phase"] == "two_phase"
            assert est_two_phase["vapor_quality"] >= 0.85, (
                f"Retrograde near upper dew point got inverted quality {est_two_phase['vapor_quality']}"
            )
            with patch("calculations.cp_propssi", side_effect=ValueError("flash failed")):
                det_super = calc.detect_phase(95e5, 250.0, rich_mix, state=None)
                assert det_super["phase"] == "supercritical"

    def test_max_length_rejects_target_below_min_pressure_or_nan(self):
        """Finding #4: P_out_target < MIN_PRESSURE_PA or non-finite must raise ValueError, not return 1,000,000 m."""
        calc = GasFlowCalculator()
        base = {
            "P_in": 50_000.0,
            "T": 298.15,
            "D_inner": 100.0,
            "L": 100.0,
            "roughness": 4.57e-5,
            "total_k": 0.0,
            "mole_fractions": {"Methane": 1.0},
            "library_choice": "Pseudo-Critical (Kay's Rule)",
            "flow_rate": 500.0,
            "flow_unit": "Sm3/h",
            "flow_mode": "compressible",
        }
        for bad_target in (0.0, 500.0, -10_000.0, float("nan")):
            with pytest.raises(ValueError):
                calc.calculate_max_length({**base, "P_out_target": bad_target})

    def test_std_density_heavy_component_returns_vapor_not_liquid(self):
        """Finding #5: Pure n-Pentane is liquid at 15C/1atm; _get_std_density must fall back to ideal vapor (~3.05 kg/m3)."""
        calc = GasFlowCalculator()
        d = calc._get_std_density("n-Pentane[1.000000]", MW_mix=72.15)
        assert 2.5 < d < 4.0, f"Expected vapor standard density (~3.05 kg/m3), got {d}"

    def test_min_diameter_default_flow_mode_and_ball_valve_kv_per_candidate(self):
        """Finding #6: Default flow_mode propagated consistently; ball_valve_kv computes K per candidate D_inner."""
        calc = GasFlowCalculator()
        base = {
            "P_in": 30e5,
            "T": 293.15,
            "L": 200.0,
            "roughness": 4.57e-5,
            "total_k": 0.5,
            "base_k": 0.5,
            "ball_valve_kv": 200.0,
            "ball_valve_count": 2,
            "mole_fractions": {"Methane": 1.0},
            "library_choice": "Pseudo-Critical (Kay's Rule)",
            "flow_rate": 20000.0,
            "flow_unit": "Sm3/h",
            "max_velocity": 20.0,
            "P_design": 50e5,
            "material": "API 5L Grade B",
            "SMYS": 241,
            "F": 0.72,
            "E": 1.0,
            "T_factor": 1.0,
        }
        res = calc.calculate_min_diameter(base)
        assert res["flow_mode"] == "compressible"
        assert res["phase_info"]["formula_mode"] == "single_phase_gas"

        # Verify dynamic Kv changes candidate selection / delta_p even when inputs['D_inner'] wasn't set
        res_no_kv = calc.calculate_min_diameter({**base, "ball_valve_kv": 0.0, "ball_valve_count": 0})
        same_pipe = res["selected_pipe"]["D_inner_mm"] == res_no_kv["selected_pipe"]["D_inner_mm"]
        if same_pipe:
            assert res["P_out"] < res_no_kv["P_out"]
        else:
            assert res["selected_pipe"]["D_inner_mm"] > res_no_kv["selected_pipe"]["D_inner_mm"]

    def test_two_phase_segment_loss_separates_fitting_and_zero_length(self):
        """Finding #7: Lockhart-Martinelli must report dp_fitting separately and return 0.0 when dL=0, K_seg=0."""
        split_props = {
            "quality_mass": 0.6,
            "rho_liquid": 450.0,
            "rho_vapor": 35.0,
            "mu_liquid": 2e-4,
            "mu_vapor": 1.2e-5,
        }
        D_m = 0.15
        area = math.pi * D_m ** 2 / 4.0

        zero_res = two_phase_segment_loss(5.0, 0.0, D_m, area, 0.0003, 0.0, split_props)
        assert zero_res["dp_total"] == 0.0
        assert zero_res["dp_friction"] == 0.0
        assert zero_res["dp_fitting"] == 0.0

        fit_only = two_phase_segment_loss(5.0, 0.0, D_m, area, 0.0003, 4.0, split_props)
        assert fit_only["dp_friction"] == 0.0
        assert fit_only["dp_fitting"] > 0.0
        assert fit_only["dp_total"] == pytest.approx(fit_only["dp_fitting"])

    def test_high_dp_compressible_midpoint_and_acceleration_accuracy(self):
        """Finding #11: Midpoint integration eliminates Forward-Euler +36% bias and includes gas acceleration."""
        calc = GasFlowCalculator()
        inputs = {
            "P_in": 50e5,
            "T": 293.15,
            "D_inner": 100.0,
            "L": 5000.0,
            "roughness": 4.57e-5,
            "total_k": 0.0,
            "mole_fractions": {"Methane": 1.0},
            "library_choice": "Pseudo-Critical (Kay's Rule)",
            "flow_rate": 25.0,
            "flow_unit": "kg/s",
            "flow_mode": "compressible",
        }
        res_20 = calc.calculate_pressure_drop(inputs, num_segments=20)
        res_200 = calc.calculate_pressure_drop(inputs, num_segments=200)
        # 20-segment midpoint should match 200-segment high-resolution reference within < 2%
        assert res_20["P_out"] == pytest.approx(res_200["P_out"], rel=0.02)
        assert res_20["delta_p_acceleration"] > 0.0

    def test_calculate_max_length_copies_final_profile_fields(self):
        """Finding #12: calculate_max_length must copy Re, choked_status, pressure_clamped, delta_p_total."""
        calc = GasFlowCalculator()
        inputs = {
            "P_in": 40e5,
            "P_out_target": 20e5,
            "T": 293.15,
            "D_inner": 100.0,
            "roughness": 4.57e-5,
            "total_k": 0.5,
            "mole_fractions": {"Methane": 1.0},
            "library_choice": "Pseudo-Critical (Kay's Rule)",
            "flow_rate": 10000.0,
            "flow_unit": "Sm3/h",
            "flow_mode": "compressible",
        }
        res = calc.calculate_max_length(inputs)
        assert res["P_out"] == pytest.approx(20e5, rel=0.02)
        assert "choked_status" in res
        assert "pressure_clamped" in res
        assert res["delta_p_total"] == pytest.approx(inputs["P_in"] - res["P_out"], rel=1e-6)

    def test_validate_inputs_rejects_nan_inf_negative_fractions_and_negative_pdesign(self):
        """Finding #15: Reject NaN/inf inputs, negative composition entries, and negative P_design."""
        calc = GasFlowCalculator()
        valid = {
            "P_in": 20e5, "T": 298.15, "D_inner": 100.0, "L": 100.0,
            "roughness": 4.57e-5, "total_k": 0.0,
            "mole_fractions": {"Methane": 1.0},
            "library_choice": "Pseudo-Critical (Kay's Rule)",
            "flow_rate": 1000.0, "flow_unit": "Sm3/h",
            "max_velocity": 20.0, "P_design": -100.0,
            "material": "API 5L Grade B", "SMYS": 241, "F": 0.72, "E": 1.0, "T_factor": 1.0,
        }
        with pytest.raises(ValueError):
            calc.calculate_pressure_drop({**valid, "P_in": float("nan")})
        with pytest.raises(ValueError):
            calc.calculate_pressure_drop({**valid, "T": float("inf")})
        with pytest.raises(ValueError):
            calc.normalize_mole_fractions({"Methane": 100.0, "Ethane": -5.0})
        with pytest.raises(ValueError):
            calc.calculate_min_diameter(valid)

    def test_sorted_pipes_cache_not_mutated_and_thicker_strictly_thicker(self):
        """Finding #15: _sorted_pipes_cache entries remain clean; alternatives['thicker'] has strictly larger t_mm."""
        calc = GasFlowCalculator()
        inputs = {
            "P_in": 30e5, "T": 293.15, "L": 100.0, "roughness": 4.57e-5, "total_k": 0.0,
            "mole_fractions": {"Methane": 1.0}, "library_choice": "Pseudo-Critical (Kay's Rule)",
            "flow_rate": 15000.0, "flow_unit": "Sm3/h", "flow_mode": "compressible",
            "max_velocity": 20.0, "P_design": 40e5, "material": "API 5L Grade B",
            "SMYS": 241, "F": 0.72, "E": 1.0, "T_factor": 1.0,
        }
        res = calc.calculate_min_diameter(inputs)
        # Cached dicts should not gain 'weight_per_m' via caller mutation
        cached = calc.get_sorted_pipes(40e5, 241, 0.72, 1.0, 1.0)
        assert all("weight_per_m" not in p for p in cached)
        if "thicker" in res["alternatives"]:
            assert res["alternatives"]["thicker"]["pipe"]["t_mm"] > res["selected_pipe"]["t_mm"]

    def test_eos_edge_cases_and_churchill_high_roughness_and_zero_length_profile(self):
        """Findings #15 & #20: B=0 fugacity, solve_cubic unique roots, Churchill high e/D, L=0 single step."""
        assert math.isfinite(_cubic_ln_phi(1.0, 0.0, 0.0, "PR"))
        assert len(solve_cubic(0.0, 1.0, -1.0)) == 3  # 3-root contract preserved
        f_rough = churchill_friction_factor(1e5, 4.5)
        assert 0.0 < f_rough < 1.0

        calc = GasFlowCalculator()
        res = calc.calculate_pressure_drop({
            "P_in": 20e5, "T": 298.15, "D_inner": 100.0, "L": 0.0,
            "roughness": 4.57e-5, "total_k": 2.0,
            "mole_fractions": {"Methane": 1.0},
            "library_choice": "Pseudo-Critical (Kay's Rule)",
            "flow_rate": 1000.0, "flow_unit": "Sm3/h",
        })
        assert len(res["profile_data"]["distance"]) == 2
