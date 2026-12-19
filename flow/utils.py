import math
from constants import MIN_PRESSURE_PA, STD_PRESSURE_PA, STD_TEMP_K
from thermo.utils import calculate_standard_density

# Phase labels
PHASE_LABEL_GAS = "Tek Fazli Gaz"
PHASE_LABEL_LIQUID = "Tek Fazli Sivi"
PHASE_LABEL_TWO_PHASE = "Iki Fazli (Gaz + Sivi Karisimi)"
PHASE_LABEL_SUPERCRITICAL = "Superkritik"
PHASE_LABEL_UNKNOWN = "Belirsiz"

# Formula labels
FORMULA_LABEL_LM = "Lockhart-Martinelli Iki Fazli Korelasyon"
FORMULA_LABEL_DW_CHURCHILL = "Darcy-Weisbach + Churchill f + Ivmelenme Duzeltmesi"
FORMULA_LABEL_DW_INCOMPRESSIBLE = "Darcy-Weisbach (Sabit Yogunluk)"
FORMULA_LABEL_DW_COMPRESSIBLE = "Darcy-Weisbach (Sikistirilabilir Gaz)"

# Phase warning messages
WARN_LIQUID_DETECTED = (
    "Sivi faz tespit edildi. Darcy-Weisbach, Churchill surtunme faktoru ve "
    "yogunluk degisimine bagli ivmelenme duzeltmesi kullanildi. "
    "Kot farki girdisi olmadigi icin yercekimi terimi hesaba dahil edilmedi."
)
WARN_CRYOGENIC_RISK = (
    "Kriyojenik bolgede sivi/kati riski var ({component_text}). "
    "CoolProp PT flash bu bolgede kararsiz olabilir; sonuc yaklasiktir."
)
WARN_TWO_PHASE = (
    "Iki fazli bolge tespit edildi. CoolProp ile Lockhart-Martinelli korelasyonu kullanilir; "
    "diger EOS modellerinde tek fazli yaklasima gecilir."
)
WARN_TWO_PHASE_ENVELOPE = (
    "CoolProp PT flash dogrudan cozulmedi; faz zarfi kullanilarak iki fazli bolge tespit edildi."
)
WARN_LOW_TEMP_SOLID = (
    "Bazi bilesenler uclu nokta sicakliginin altinda ({component_text}); "
    "kati faz riski nedeniyle CoolProp faz flash'i desteklenmedi."
)
WARN_PT_NOT_SOLVED = (
    "CoolProp faz flash'i bu PT noktasinda cozulmedi. "
    "Faz zarfi disi veya metastabil bolge nedeniyle sonuc tek-faz varsayimiyla yorumlanmalidir."
)
WARN_PHASE_UNKNOWN = "Faz belirlenemedi. Hesap tek faz varsayimlariyla yorumlanmalidir."


def churchill_friction_factor(Re, relative_roughness, log_callback=None):
    if Re <= 0:
        if log_callback:
            log_callback(f"Churchill: Gecersiz Reynolds sayisi ({Re}).", level="WARNING")
        return 0.02
    if Re < 2000:
        return 64.0 / Re
    if relative_roughness > 0.05 and log_callback:
        log_callback(f"Churchill: Yuksek bagil puruzluluk ({relative_roughness:.3f} > 0.05), korelasyon siniri zorlaniyor.", level="WARNING")
    rr_clamped = min(max(relative_roughness, 0.0), 0.5)
    inner = max(min((7.0 / Re) ** 0.9 + 0.27 * rr_clamped, 0.999999), 1e-30)
    A = (2.457 * math.log(1.0 / inner)) ** 16
    B = (37530.0 / Re) ** 16
    f_churchill = 8.0 * ((8.0 / Re) ** 12.0 + 1.0 / (A + B) ** 1.5) ** (1.0 / 12.0)
    return f_churchill


def lee_gonzalez_eakin_viscosity(T, density_kg_m3, MW_kg_kmol):
    from constants import MICROPOISE_TO_PA_S
    if density_kg_m3 <= 0:
        return 1e-6
    T_R = T * 1.8
    rho_gcc = density_kg_m3 / 1000.0
    X = 3.5 + 986.0 / T_R + 0.01 * MW_kg_kmol
    Y = max(0.1, 2.4 - 0.2 * X)
    K = ((9.4 + 0.02 * MW_kg_kmol) * T_R ** 1.5) / (209.0 + 19.0 * MW_kg_kmol + T_R)
    viscosity_micropoise = K * math.exp(X * (rho_gcc ** Y))
    return viscosity_micropoise * MICROPOISE_TO_PA_S


def single_phase_segment_loss(
    mass_flow, density, viscosity, dL, D_m, area,
    relative_roughness, K_seg, log_callback=None,
):
    velocity = mass_flow / (density * area) if density > 0 else 0.0
    if density <= 0 and log_callback:
        log_callback("_single_phase_segment_loss: Yogunluk <= 0, segment atlaniyor.", level="WARNING")
    if velocity <= 0 or viscosity <= 0:
        return {
            "dp_total": 0.0, "dp_friction": 0.0, "dp_fitting": 0.0,
            "dp_acceleration": 0.0, "velocity": velocity, "Re": 0.0, "f": 0.0,
        }
    Re = (density * velocity * D_m) / viscosity
    f = churchill_friction_factor(Re, relative_roughness, log_callback)
    dp_friction = f * (dL / D_m) * (density * velocity ** 2) / 2
    dp_fitting = K_seg * (density * velocity ** 2) / 2
    return {
        "dp_total": dp_friction + dp_fitting,
        "dp_friction": dp_friction,
        "dp_fitting": dp_fitting,
        "dp_acceleration": 0.0,
        "velocity": velocity, "Re": Re, "f": f,
    }


def liquid_acceleration_loss(mass_flow, area, density_in, density_out):
    if area <= 0 or density_in <= 0 or density_out <= 0:
        return 0.0
    mass_flux = mass_flow / area
    return mass_flux * mass_flux * ((1.0 / density_out) - (1.0 / density_in))


def two_phase_segment_loss(
    m_dot, dL, D_m, area, relative_roughness, K_seg, split_props, log_callback=None,
):
    quality_mass = min(max(split_props["quality_mass"], 1e-6), 1.0 - 1e-6)

    liquid_loss = single_phase_segment_loss(
        m_dot * (1.0 - quality_mass),
        split_props["rho_liquid"], split_props["mu_liquid"],
        dL, D_m, area, relative_roughness, K_seg, log_callback,
    )
    vapor_loss = single_phase_segment_loss(
        m_dot * quality_mass,
        split_props["rho_vapor"], split_props["mu_vapor"],
        dL, D_m, area, relative_roughness, K_seg, log_callback,
    )

    ReL = liquid_loss["Re"]
    ReV = vapor_loss["Re"]
    lam_L = ReL < 2000
    lam_V = ReV < 2000
    if lam_L and lam_V:
        C = 5
    elif lam_L and not lam_V:
        C = 12
    elif not lam_L and lam_V:
        C = 10
    else:
        C = 20

    def _lm_combine(dp_l, dp_v):
        if dp_l <= 0.0 and dp_v <= 0.0:
            return 0.0
        dp_l_pos = max(dp_l, 0.0)
        dp_v_pos = max(dp_v, 0.0)
        return dp_l_pos + C * math.sqrt(dp_l_pos * dp_v_pos) + dp_v_pos

    dp_friction = _lm_combine(liquid_loss["dp_friction"], vapor_loss["dp_friction"]) if dL > 0 else 0.0
    dp_fitting = _lm_combine(liquid_loss["dp_fitting"], vapor_loss["dp_fitting"]) if K_seg > 0 else 0.0
    dp_total = dp_friction + dp_fitting
    phi_l_sq = (dp_total / max(liquid_loss["dp_total"], 1e-12)) if dp_total > 0 else 1.0

    bulk_density = 1.0 / (
        quality_mass / split_props["rho_vapor"]
        + (1.0 - quality_mass) / split_props["rho_liquid"]
    )
    bulk_velocity = m_dot / (bulk_density * area)

    return {
        "dp_total": dp_total,
        "dp_friction": dp_friction,
        "dp_fitting": dp_fitting,
        "dp_acceleration": 0.0,
        "velocity": bulk_velocity,
        "Re": vapor_loss["Re"],
        "f": vapor_loss["f"],
        "quality_mass": quality_mass,
        "phi_l_sq": phi_l_sq,
    }


# --- API RP 14E Erosion Velocity ---
EROSION_C_FACTORS = {
    "ASTM A312 TP316L": 180.0,
    "ASTM A312 TP304L": 180.0,
    "API 5L Grade B": 122.0,
    "API 5L X42": 122.0,
    "API 5L X52": 122.0,
    "API 5L X60": 122.0,
    "API 5L X65": 122.0,
    "API 5L X70": 122.0,
    "API 5L X80": 122.0,
    "ASTM A53 Grade B": 122.0,
    "ASTM A106 Grade B": 122.0,
    "ASTM A335 P11": 122.0,
}


def erosion_velocity_c_metric(material):
    return EROSION_C_FACTORS.get(material, 122.0)


def compute_erosion_limit(density_kg_m3, material):
    C = erosion_velocity_c_metric(material)
    if density_kg_m3 <= 0:
        return float("inf")
    return C / math.sqrt(density_kg_m3)


# --- Empirical Gas Flow Models (Weymouth, Panhandle A, Panhandle B) ---
_AIR_MW_KG_KMOL = 28.9647


def _empirical_common_inputs(P_in_pa, P_out_pa, D_m, L, T_K, MW_kg_kmol, Z_avg):
    if L <= 0 or D_m <= 0 or T_K <= 0 or MW_kg_kmol <= 0 or Z_avg <= 0 or P_in_pa <= P_out_pa:
        return None
    P1_kpa = P_in_pa / 1000.0
    P2_kpa = max(0.0, P_out_pa) / 1000.0
    D_mm = D_m * 1000.0
    L_km = L / 1000.0
    G = MW_kg_kmol / _AIR_MW_KG_KMOL
    Pb_kpa = STD_PRESSURE_PA / 1000.0
    tb_pb = STD_TEMP_K / Pb_kpa
    dp2 = P1_kpa ** 2 - P2_kpa ** 2
    if dp2 <= 0:
        return None
    return dp2, D_mm, L_km, G, tb_pb


def _scmd_to_kg_s(q_sm3_d, MW_kg_kmol):
    return (q_sm3_d / 86400.0) * calculate_standard_density(MW_kg_kmol)


def weymouth_flow_rate(P_in_pa, P_out_pa, D_m, L, T_K, MW_kg_kmol, Z_avg):
    parsed = _empirical_common_inputs(P_in_pa, P_out_pa, D_m, L, T_K, MW_kg_kmol, Z_avg)
    if parsed is None:
        return 0.0
    dp2, D_mm, L_km, G, tb_pb = parsed
    q_sm3_d = 3.7435e-3 * tb_pb * ((dp2 / (G * T_K * L_km * Z_avg)) ** 0.5) * (D_mm ** (8.0 / 3.0))
    return _scmd_to_kg_s(q_sm3_d, MW_kg_kmol)


def panhandle_a_flow_rate(P_in_pa, P_out_pa, D_m, L, T_K, MW_kg_kmol, Z_avg, efficiency=0.92):
    if efficiency <= 0:
        return 0.0
    parsed = _empirical_common_inputs(P_in_pa, P_out_pa, D_m, L, T_K, MW_kg_kmol, Z_avg)
    if parsed is None:
        return 0.0
    dp2, D_mm, L_km, G, tb_pb = parsed
    q_sm3_d = (
        4.5965e-3
        * efficiency
        * (tb_pb ** 1.0788)
        * ((dp2 / ((G ** 0.8539) * T_K * L_km * Z_avg)) ** 0.5394)
        * (D_mm ** 2.6182)
    )
    return _scmd_to_kg_s(q_sm3_d, MW_kg_kmol)


def panhandle_b_flow_rate(P_in_pa, P_out_pa, D_m, L, T_K, MW_kg_kmol, Z_avg, efficiency=0.95):
    if efficiency <= 0:
        return 0.0
    parsed = _empirical_common_inputs(P_in_pa, P_out_pa, D_m, L, T_K, MW_kg_kmol, Z_avg)
    if parsed is None:
        return 0.0
    dp2, D_mm, L_km, G, tb_pb = parsed
    q_sm3_d = (
        1.002e-2
        * efficiency
        * (tb_pb ** 1.02)
        * ((dp2 / ((G ** 0.961) * T_K * L_km * Z_avg)) ** 0.51)
        * (D_mm ** 2.53)
    )
    return _scmd_to_kg_s(q_sm3_d, MW_kg_kmol)


def compute_empirical_pressure_drop(P_in_pa, P_out_pa, D_m, L, T_K, MW_kg_kmol, Z_avg, m_dot):
    # shortcut: empirical equations omit fittings total_k and hold Z_avg constant; upgrade to Levenberg-Marquardt/equivalent-length if fitting-heavy lines need empirical comparison
    def solve_p_out(flow_fn):
        if L <= 0 or D_m <= 0 or m_dot <= 0 or P_in_pa <= MIN_PRESSURE_PA:
            return P_out_pa, 0.0
        P_low = min(MIN_PRESSURE_PA, P_in_pa)
        P_high = P_in_pa
        for _ in range(40):
            P_mid = (P_low + P_high) / 2.0
            q = flow_fn(P_in_pa, P_mid, D_m, L, T_K, MW_kg_kmol, Z_avg)
            if q > m_dot:
                P_low = P_mid
            else:
                P_high = P_mid
        p_solved = (P_low + P_high) / 2.0
        return p_solved, abs(P_in_pa - p_solved)

    P_wey, dp_wey = solve_p_out(weymouth_flow_rate)
    P_pa, dp_pa = solve_p_out(panhandle_a_flow_rate)
    P_pb, dp_pb = solve_p_out(panhandle_b_flow_rate)
    return {
        "weymouth": {"P_out": P_wey, "delta_p": dp_wey},
        "panhandle_a": {"P_out": P_pa, "delta_p": dp_pa},
        "panhandle_b": {"P_out": P_pb, "delta_p": dp_pb},
    }
