import math

import pytest

from calculations import GasFlowCalculator
from data import PIPE_ROUGHNESS
from flow_utils import (
    FLOW_MODE_COMPRESSIBLE,
    FLOW_MODE_INCOMPRESSIBLE,
    normalize_flow_mode,
)


@pytest.fixture
def calc():
    return GasFlowCalculator()


@pytest.fixture
def common_inputs():
    return {
        "P_in": 1_000_000,
        "T": 300,
        "mole_fractions": {"Methane": 0.9, "Ethane": 0.1},
        "library_choice": "Pseudo-Critical (Kay's Rule)",
        "flow_rate": 1000,
        "flow_unit": "Sm3/h",
        "D_inner": 50,
        "L": 1000,
        "roughness": PIPE_ROUGHNESS.get("API 5L Grade B", 4.57e-5),
        "total_k": 0,
        "flow_property": "Incompressible",
        "flow_mode": FLOW_MODE_INCOMPRESSIBLE,
    }


def test_normalize_flow_mode_accepts_english_and_turkish_labels():
    assert normalize_flow_mode("Incompressible") == FLOW_MODE_INCOMPRESSIBLE
    assert normalize_flow_mode("Compressible") == FLOW_MODE_COMPRESSIBLE
    assert normalize_flow_mode("Sıkıştırılamaz") == FLOW_MODE_INCOMPRESSIBLE
    assert normalize_flow_mode("Sıkıştırılabilir") == FLOW_MODE_COMPRESSIBLE


def test_calculate_pressure_drop_incompressible(calc, common_inputs):
    result = calc.calculate_pressure_drop(common_inputs)
    assert result["flow_mode"] == FLOW_MODE_INCOMPRESSIBLE
    assert "P_out" in result
    assert result["P_out"] < common_inputs["P_in"]
    assert result["delta_p_total"] > 0
    assert result["velocity_out"] == result["velocity_in"]
    assert result["phase_info"]["formula_mode"] in {
        "single_phase_incompressible_gas",
        "single_phase_liquid",
    }


def test_calculate_pressure_drop_incompressible_with_english_label_only(calc, common_inputs):
    inputs = common_inputs.copy()
    inputs.pop("flow_mode")
    inputs["flow_property"] = "Incompressible"
    result = calc.calculate_pressure_drop(inputs)
    assert result["flow_mode"] == FLOW_MODE_INCOMPRESSIBLE
    assert result["velocity_out"] == result["velocity_in"]


def test_calculate_pressure_drop_compressible(calc, common_inputs):
    inputs = common_inputs.copy()
    inputs["flow_property"] = "Compressible"
    inputs["flow_mode"] = FLOW_MODE_COMPRESSIBLE
    result = calc.calculate_pressure_drop(inputs)
    assert result["flow_mode"] == FLOW_MODE_COMPRESSIBLE
    assert "P_out" in result
    assert result["P_out"] < inputs["P_in"]
    assert result["delta_p_total"] > 0
    assert result["velocity_out"] > result["velocity_in"]
    assert result["phase_profile"]


def test_calculate_max_length(calc, common_inputs):
    inputs = common_inputs.copy()
    inputs["P_out_target"] = 800000
    result = calc.calculate_max_length(inputs)
    assert "L_max" in result
    assert "error" not in result
    assert "phase_info" in result
    assert "gas_props_in" in result
    assert "gas_props_out" in result

    inputs["P_out_target"] = 1100000
    with pytest.raises(ValueError, match="Çıkış basıncı giriş basıncından büyük olamaz."):
        calc.calculate_max_length(inputs)


def test_calculate_min_diameter(calc, common_inputs):
    inputs = common_inputs.copy()
    inputs["max_velocity"] = 20
    inputs["P_design"] = 1000000
    inputs["material"] = "API 5L Grade B"
    inputs["SMYS"] = 241
    inputs["F"] = 0.72
    inputs["E"] = 1.0
    inputs["T_factor"] = 1.0
    inputs["target"] = "Minimum Çap"
    inputs["optimize_weight"] = False
    inputs["fast_calculation"] = True

    result = calc.calculate_min_diameter(inputs)
    assert "selected_pipe" in result
    assert "phase_info" in result
    if "error" not in result["selected_pipe"]:
        assert result["selected_pipe"]["nominal"] is not None


def test_detect_phase_for_gas_liquid_and_two_phase(calc):
    gas_phase = calc.detect_phase((10 + 1.01325) * 1e5, 25 + 273.15, {"METHANE": 1.0})
    dry_mix_gas = calc.detect_phase(
        (10 + 1.01325) * 1e5,
        25 + 273.15,
        {"METHANE": 0.95, "ETHANE": 0.03, "NITROGEN": 0.02},
    )
    liquid_phase = calc.detect_phase((10 + 1.01325) * 1e5, 15 + 273.15, {"PROPANE": 1.0})
    two_phase = calc.detect_phase((15 + 1.01325) * 1e5, -5 + 273.15, {"METHANE": 0.8, "BUTANE": 0.2})

    assert gas_phase["phase"] == "gas"
    assert dry_mix_gas["phase"] == "gas"
    assert liquid_phase["phase"] == "liquid"
    assert two_phase["phase"] == "two_phase"
    assert two_phase["vapor_quality"] is not None


def test_calculate_pressure_drop_two_phase_builds_phase_profile(calc):
    inputs = {
        "P_in": (15 + 1.01325) * 1e5,
        "T": -5 + 273.15,
        "mole_fractions": {"METHANE": 0.8, "BUTANE": 0.2},
        "library_choice": "CoolProp (High Accuracy EOS)",
        "flow_rate": 500,
        "flow_unit": "Sm3/h",
        "D_inner": 50,
        "L": 200,
        "roughness": PIPE_ROUGHNESS.get("API 5L Grade B", 4.57e-5),
        "total_k": 0,
        "flow_property": "Compressible",
        "flow_mode": FLOW_MODE_COMPRESSIBLE,
    }

    result = calc.calculate_pressure_drop(inputs, num_segments=8)
    assert result["phase_info"]["phase"] == "two_phase"
    assert result["phase_info"]["formula_mode"] == "two_phase"
    assert result["transition_to_two_phase_m"] == 0.0
    assert len(result["phase_profile"]) == 9


def test_calculate_pressure_drop_liquid_uses_phase_specific_model(calc):
    inputs = {
        "P_in": (10 + 1.01325) * 1e5,
        "T": 15 + 273.15,
        "mole_fractions": {"PROPANE": 1.0},
        "library_choice": "CoolProp (High Accuracy EOS)",
        "flow_rate": 1.5,
        "flow_unit": "kg/s",
        "D_inner": 25,
        "L": 20,
        "roughness": PIPE_ROUGHNESS.get("API 5L Grade B", 4.57e-5),
        "total_k": 1.0,
        "flow_property": "Compressible",
        "flow_mode": FLOW_MODE_COMPRESSIBLE,
    }

    result = calc.calculate_pressure_drop(inputs, num_segments=8)
    assert result["phase_profile"][0]["phase"] == "liquid"
    assert result["phase_profile"][0]["formula_mode"] == "single_phase_liquid"
    assert result["delta_p_total"] > 0
    assert math.isfinite(result["delta_p_acceleration"])
    assert result["gas_props_out"]["density"] > 0


def test_calculate_pressure_drop_high_pressure(calc, high_pressure_inputs):
    result = calc.calculate_pressure_drop(high_pressure_inputs)
    assert result["P_out"] < high_pressure_inputs["P_in"]
    assert result["delta_p_total"] > 0
    assert result["velocity_out"] > result["velocity_in"]
    assert result["gas_props_in"]["density"] > 0
    assert result["gas_props_out"]["density"] > 0


def test_calculate_max_length_high_pressure(calc, high_pressure_inputs):
    inputs = dict(high_pressure_inputs)
    inputs["target"] = "max_length"
    inputs["P_out_target"] = 60e5
    inputs["D_inner"] = 200
    result = calc.calculate_max_length(inputs)
    assert result["L_max"] > 0
    assert result.get("Re", 0) > 0


def test_empirical_flow_models_physics_and_guards():
    from data import PIPE_MATERIALS
    from flow.utils import (
        EROSION_C_FACTORS,
        compute_empirical_pressure_drop,
        panhandle_a_flow_rate,
        panhandle_b_flow_rate,
        weymouth_flow_rate,
    )

    # 1. Every non-custom PIPE_MATERIALS entry should exist in EROSION_C_FACTORS
    for mat in PIPE_MATERIALS:
        if "Custom" not in mat:
            assert mat in EROSION_C_FACTORS, f"Missing material in EROSION_C_FACTORS: {mat}"

    # 2. Realistic pipeline: Methane (MW=16.043), 50 bar -> 45 bar, D=0.2 m, L=10 km, T=293.15 K, Z=0.90
    P_in, P_out, D_m, L, T_K, MW, Z = 50e5, 45e5, 0.2, 10000.0, 293.15, 16.043, 0.90
    m_wey = weymouth_flow_rate(P_in, P_out, D_m, L, T_K, MW, Z)
    m_pa = panhandle_a_flow_rate(P_in, P_out, D_m, L, T_K, MW, Z, efficiency=0.92)
    m_pb = panhandle_b_flow_rate(P_in, P_out, D_m, L, T_K, MW, Z, efficiency=0.95)
    for m_val in (m_wey, m_pa, m_pb):
        assert 2.0 < m_val < 25.0, f"Empirical flow out of realistic physical range: {m_val} kg/s"

    # 3. Efficiency monotonicity: higher efficiency must increase Panhandle A/B flow
    assert panhandle_a_flow_rate(P_in, P_out, D_m, L, T_K, MW, Z, 0.95) > panhandle_a_flow_rate(
        P_in, P_out, D_m, L, T_K, MW, Z, 0.85
    )
    assert panhandle_b_flow_rate(P_in, P_out, D_m, L, T_K, MW, Z, 0.95) > panhandle_b_flow_rate(
        P_in, P_out, D_m, L, T_K, MW, Z, 0.85
    )

    # 4. P_out >= P_in must return 0.0 without ValueError
    assert weymouth_flow_rate(40e5, 45e5, D_m, L, T_K, MW, Z) == 0.0
    assert panhandle_a_flow_rate(40e5, 45e5, D_m, L, T_K, MW, Z) == 0.0
    assert panhandle_b_flow_rate(40e5, 45e5, D_m, L, T_K, MW, Z) == 0.0

    # 5. Low-pressure empirical solver (P_in < 1e5 Pa) must work without error
    emp_low = compute_empirical_pressure_drop(50000.0, 40000.0, 0.2, 1000.0, T_K, MW, 1.0, 0.1)
    assert 1000.0 <= emp_low["weymouth"]["P_out"] <= 50000.0
    assert emp_low["weymouth"]["delta_p"] >= 0.0


def test_gerg88_density_calorific_and_cp_cv(calc):
    mix_ch4 = {"METHANE": 1.0}
    mix_rich = {"METHANE": 0.85, "ETHANE": 0.10, "PROPANE": 0.05}
    p_ch4 = calc.calculate_gerg88_properties(50e5, 293.15, mix_ch4)
    p_rich = calc.calculate_gerg88_properties(50e5, 293.15, mix_rich)
    assert p_ch4["thermo_fallback"] is False
    assert p_rich["thermo_fallback"] is False
    assert p_ch4["viscosity_fallback"] is True
    # Realistic density at 50 bar, 20 C (~35-40 kg/m3 for CH4, not 0.04 kg/m3)
    assert 30.0 < p_ch4["density"] < 45.0
    assert 35.0 < p_rich["density"] < 55.0
    assert abs(p_ch4["Z"] - p_rich["Z"]) > 0.02
    assert p_ch4["Cp"] > 2.1


def test_max_length_advanced_mode_ignores_leftover_length(calc, common_inputs):
    inputs = dict(common_inputs)
    inputs["flow_property"] = "Compressible"
    inputs["flow_mode"] = FLOW_MODE_COMPRESSIBLE
    inputs["P_out_target"] = 800000
    inputs["L"] = 50000  # leftover large length must not poison zero-length check
    inputs["advanced_mode"] = True
    result = calc.calculate_max_length(inputs)
    assert "error" not in result
    assert result["L_max"] > 0


def test_min_diameter_empty_alt_inputs_and_fallback_largest_id(calc, common_inputs):
    # Tiny flow -> smallest valid ND (1/2"), optimize_weight=True -> alt_inputs can be empty
    inputs_small = dict(common_inputs)
    inputs_small.update({
        "flow_rate": 5.0,
        "max_velocity": 50.0,
        "P_design": 100000.0,
        "material": "API 5L Grade B",
        "SMYS": 241,
        "F": 0.72,
        "E": 1.0,
        "T_factor": 1.0,
        "optimize_weight": True,
        "fast_calculation": True,
    })
    res_small = calc.calculate_min_diameter(inputs_small)
    assert res_small["selected_pipe"] is not None

    # Extreme flow -> exceeds 80" pipe limit -> fallback picks largest ID schedule with weight_per_m
    inputs_huge = dict(inputs_small)
    inputs_huge.update({"flow_rate": 50_000_000.0, "max_velocity": 1.0})
    res_huge = calc.calculate_min_diameter(inputs_huge)
    sel = res_huge["selected_pipe"]
    assert sel is not None
    assert "weight_per_m" in sel and sel["weight_per_m"] > 0
    assert sel["D_inner_mm"] > 1900.0


def test_min_diameter_single_candidate_does_not_crash_executor(calc, common_inputs, monkeypatch):
    inputs = dict(common_inputs)
    inputs.update({
        "flow_rate": 5.0,
        "max_velocity": 50.0,
        "P_design": 100000.0,
        "material": "API 5L Grade B",
        "SMYS": 241,
        "F": 0.72,
        "E": 1.0,
        "T_factor": 1.0,
        "optimize_weight": False,
        "fast_calculation": True,
    })
    single_pipe = [{
        "nominal": "2",
        "OD_mm": 60.3,
        "schedule": "40",
        "t_mm": 3.91,
        "D_inner_mm": 52.48,
        "t_required_mm": 1.0,
    }]
    monkeypatch.setattr(calc, "get_sorted_pipes", lambda *a, **kw: single_pipe)
    res = calc.calculate_min_diameter(inputs)
    assert res["selected_pipe"]["nominal"] == "2"
    assert res["alternatives"] == {}


def test_get_sorted_pipes_rejects_non_positive_design_params():
    from pipe.selector import get_sorted_pipes

    with pytest.raises(ValueError):
        get_sorted_pipes(1e6, 0, 0.72, 1.0, 1.0)
    with pytest.raises(ValueError):
        get_sorted_pipes(1e6, 241, 0, 1.0, 1.0)
