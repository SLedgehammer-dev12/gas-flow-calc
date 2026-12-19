import math
from constants import R_J_MOL_K, G_PER_MOL_TO_KG_PER_MOL, BAR_TO_PA
from thermo.utils import (
    get_pure_component_props,
    calculate_standard_density,
    ideal_gas_sonic_velocity,
    calculate_mixture_cp_cv,
)
from flow.utils import lee_gonzalez_eakin_viscosity
from eos.solver import solve_cubic


def _cubic_ln_phi(Z, A, B, EOS_type):
    """Dimensionless fugacity coefficient ln(phi) for PR or SRK root selection."""
    if Z <= 0 or Z <= B:
        return float("inf")
    if B <= 1e-15:
        return (Z - 1.0) - math.log(Z) - (A / Z)
    if EOS_type == "PR":
        s2 = math.sqrt(2.0)
        term = (Z + (1.0 + s2) * B) / (Z + (1.0 - s2) * B)
        if term <= 0:
            return float("inf")
        return (Z - 1.0) - math.log(Z - B) - (A / (2.0 * s2 * B)) * math.log(term)
    # SRK
    term = 1.0 + B / Z
    if term <= 0:
        return float("inf")
    return (Z - 1.0) - math.log(Z - B) - (A / B) * math.log(term)


def calculate_cubic_eos_props(P, T, mole_fractions, EOS_type, log_callback=None, normalize_fn=None):
    if log_callback:
        log_callback(f"Hesaplama: {EOS_type} modeli kullaniliyor.")
    A_c, B_c = (0.45724, 0.07780) if EOS_type == "PR" else (0.42748, 0.08664)
    kappa_coeffs = (0.37464, 1.54226, -0.26992) if EOS_type == "PR" else (0.48, 1.574, -0.176)

    components = []
    for gas, y in mole_fractions.items():
        props = get_pure_component_props(gas)
        Tr = T / props["Tc"]
        kappa = kappa_coeffs[0] + kappa_coeffs[1] * props["omega"] + kappa_coeffs[2] * props["omega"] ** 2
        alpha = (1.0 + kappa * (1.0 - math.sqrt(Tr))) ** 2
        a_i = A_c * (alpha * (R_J_MOL_K ** 2) * (props["Tc"] ** 2)) / props["Pc"]
        b_i = B_c * (R_J_MOL_K * props["Tc"]) / props["Pc"]
        components.append({
            "gas": gas, "y": y, "Tc": props["Tc"], "Pc": props["Pc"],
            "MW": props["MW"], "a_i": a_i, "b_i": b_i, "omega": props["omega"],
        })

    a_mix = 0.0
    b_mix = 0.0
    n = len(components)
    for i in range(n):
        b_mix += components[i]["y"] * components[i]["b_i"]
        for j in range(n):
            # shortcut: binary interaction parameters k_ij=0, upgrade when sour/high-CO2 accuracy <0.5% is required
            a_mix += components[i]["y"] * components[j]["y"] * math.sqrt(components[i]["a_i"] * components[j]["a_i"])

    A = a_mix * P / (R_J_MOL_K ** 2 * T ** 2)
    B = b_mix * P / (R_J_MOL_K * T)
    if EOS_type == "PR":
        a2 = B - 1.0
        a1 = A - 3.0 * B ** 2 - 2.0 * B
        a0 = -A * B + B ** 2 + B ** 3
    else:  # SRK
        a2 = -1.0
        a1 = A - B - B ** 2
        a0 = -A * B
    roots = solve_cubic(a2, a1, a0)
    physical_roots = []
    for r in roots:
        if r > B and r > 0 and all(abs(r - seen) > 1e-12 for seen in physical_roots):
            physical_roots.append(r)
    if len(physical_roots) > 1:
        Z = min(physical_roots, key=lambda r: _cubic_ln_phi(r, A, B, EOS_type))
    elif physical_roots:
        Z = physical_roots[0]
    else:
        raise ValueError(
            f"{EOS_type} modelinde P={P / BAR_TO_PA:.1f} bara, T={T:.1f} K noktasinda gercek kok bulunamadi."
        )

    MW_mix = sum(c["y"] * c["MW"] for c in components)
    density = (P * MW_mix * G_PER_MOL_TO_KG_PER_MOL) / (Z * R_J_MOL_K * T)
    standard_density = calculate_standard_density(MW_mix)
    # shortcut: gas LGE viscosity and ideal-gas sonic velocity used even on liquid root (Z<0.2); upgrade with liquid viscosity/sound-speed model if cryogenic/liquid lines need <5% accuracy
    viscosity = lee_gonzalez_eakin_viscosity(T, density, MW_mix)

    Cp_mix, Cv_mix = calculate_mixture_cp_cv(
        T, ((c["gas"], c["y"], c["MW"]) for c in components)
    )

    gamma = Cp_mix / Cv_mix if Cv_mix > 0 else 1.3
    sonic_velocity = ideal_gas_sonic_velocity(gamma, Z, T, MW_mix)

    return {
        "MW": MW_mix, "Cp": Cp_mix, "Cv": Cv_mix, "Z": Z,
        "density": density, "viscosity": viscosity,
        "standard_density": standard_density,
        "viscosity_fallback": True, "thermo_fallback": True,
        "sonic_velocity": sonic_velocity,
    }
