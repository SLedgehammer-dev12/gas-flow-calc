import functools
import math
import threading
import CoolProp.CoolProp as CP

from constants import R_J_MOL_K, STD_PRESSURE_PA, STD_TEMP_K, G_PER_MOL_TO_KG_PER_MOL

COOLPROP_LOCK = threading.RLock()


def _cp_arg(value):
    if isinstance(value, str):
        return value.encode("ascii")
    return value


def cp_propssi(*args):
    with COOLPROP_LOCK:
        try:
            return CP.PropsSI(*args)
        except TypeError:
            return CP.PropsSI(*(_cp_arg(arg) for arg in args))


def cp_abstract_state(backend, fluids):
    with COOLPROP_LOCK:
        try:
            return CP.AbstractState(backend, fluids)
        except TypeError:
            return CP.AbstractState(_cp_arg(backend), _cp_arg(fluids))


def build_gas_name_lookup(coolprop_gases):
    lookup = {}
    for gas_key, gas_props in coolprop_gases.items():
        canonical_name = gas_props["id"]
        lookup[gas_key.casefold()] = canonical_name
        lookup[canonical_name.casefold()] = canonical_name
        lookup[gas_props["name"].casefold()] = canonical_name
    return lookup


def normalize_gas_name(gas, lookup):
    key = str(gas).strip().casefold()
    canonical = lookup.get(key)
    if canonical is None:
        unicode_sub_map = str.maketrans(
            "\u2080\u2081\u2082\u2083\u2084\u2085\u2086\u2087\u2088\u2089",
            "0123456789",
        )
        key = key.translate(unicode_sub_map)
        for k, v in lookup.items():
            if k.translate(unicode_sub_map) == key:
                return v
    if canonical is None:
        raise ValueError(f"Desteklenmeyen gaz tanimi: {gas}")
    return canonical


@functools.lru_cache(maxsize=64)
def _get_pure_component_props_cached(gas_id):
    return (
        cp_propssi("Tcrit", gas_id),
        cp_propssi("Pcrit", gas_id),
        cp_propssi("ACENTRIC", gas_id),
        cp_propssi("M", gas_id) * 1000,
    )


def get_pure_component_props(gas_id):
    try:
        tc, pc, omega, mw = _get_pure_component_props_cached(gas_id)
        return {"Tc": tc, "Pc": pc, "omega": omega, "MW": mw}
    except Exception as e:
        raise ValueError(
            f"CoolProp hatasi ({gas_id}): Kritik ozellikler alinamadi. {str(e)}"
        ) from e


def calculate_standard_density(MW_mix):
    # shortcut: ideal-gas Z_std=1.0 at 15C/101325 Pa; upgrade with EOS Z_std when custody-transfer STP accuracy <0.5% is required
    return (STD_PRESSURE_PA * MW_mix * G_PER_MOL_TO_KG_PER_MOL) / (
        1.0 * R_J_MOL_K * STD_TEMP_K
    )


def ideal_gas_sonic_velocity(gamma, Z, T, MW_mix):
    # shortcut: ideal-gas c=sqrt(gamma*Z*R*T/MW) approximation; invalid for dense liquids where speed of sound is >10x higher
    return math.sqrt(gamma * Z * R_J_MOL_K * T / (MW_mix * G_PER_MOL_TO_KG_PER_MOL))


def calculate_mixture_cp_cv(T, components_y_mw):
    """Mass-fraction weighted ideal-gas Cp and Cv (kJ/(kg*K)) for a mixture.
    components_y_mw: iterable of (gas_id, mole_fraction, mw_g_per_mol).
    """
    items = list(components_y_mw)
    mw_mix = sum(y * mw for _, y, mw in items)
    if mw_mix <= 0:
        return 2.0, 1.6

    cp_mix = 0.0
    cv_mix = 0.0
    for gas_id, y, mw_i in items:
        w_i = (y * mw_i) / mw_mix
        try:
            cp_i = cp_propssi("CP0MASS", "T", T, "P", STD_PRESSURE_PA, gas_id) / 1000.0
            cv_i = max(0.1, cp_i - (R_J_MOL_K / mw_i))
        except Exception:
            cp_i = 2.0
            cv_i = 1.6
        cp_mix += w_i * cp_i
        cv_mix += w_i * cv_i

    if cv_mix <= 0:
        cv_mix = 1.0
    return cp_mix, cv_mix
