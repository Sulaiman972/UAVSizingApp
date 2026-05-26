from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

import numpy as np
from ambiance import Atmosphere


@dataclass
class UAVParameters:
    mtow: float = 250.0
    cd_0: float = 0.035
    v_max: float = 32.0
    v_stall: float = 12.0
    cl_max: float = 2.4
    s_to: float = 70.0
    ar: float = 10.0
    oswald: float = 0.80
    prop_eff: float = 0.75
    mu: float = 0.01
    cl_c: float = 0.35
    delta_cl_flap_to: float = 0.50
    cd_0_lg: float = 0.008
    cd_0_hld_to: float = 0.004
    roc: float = 3.4
    roc_c: float = 2.0
    l_to_d_max: float = 13.0
    field_altitude_m: float = 0.0
    max_operational_altitude_m: float = 100.0
    highest_altitude_m: float = 120.0
    hp_conversion_kw: float = 1000.0
    g: float = Atmosphere(0.0).grav_accel[0]


def as_array(wing_loading: np.ndarray | float) -> np.ndarray:
    return np.asarray(wing_loading, dtype=float)


def derived_values(params: UAVParameters) -> Dict[str, float]:
    rho_sl = Atmosphere(0.0).density[0]
    rho_field = Atmosphere(params.field_altitude_m).density[0]
    rho_alt = Atmosphere(params.max_operational_altitude_m).density[0]
    rho_highest = Atmosphere(params.highest_altitude_m).density[0]

    induced_drag_factor = 1.0 / (np.pi * params.oswald * params.ar)
    sigma_alt = rho_alt / rho_sl
    sigma_highest = rho_highest / rho_sl
    v_to = 1.1 * params.v_stall
    cl_to = params.cl_c + params.delta_cl_flap_to
    cl_r = params.cl_max / (1.1**2)
    cd_0_to = params.cd_0 + params.cd_0_lg + params.cd_0_hld_to
    cd_to = cd_0_to + induced_drag_factor * cl_to**2
    cd_g = cd_to - params.mu * cl_to
    stall_limit = 0.5 * rho_sl * params.v_stall**2 * params.cl_max

    return {
        "rho_sl": rho_sl,
        "rho_field": rho_field,
        "rho_alt": rho_alt,
        "rho_highest": rho_highest,
        "k": induced_drag_factor,
        "sigma_alt": sigma_alt,
        "sigma_highest": sigma_highest,
        "v_to": v_to,
        "cl_to": cl_to,
        "cl_r": cl_r,
        "cd_0_to": cd_0_to,
        "cd_to": cd_to,
        "cd_g": cd_g,
        "stall_limit": stall_limit,
    }


def power_loading_max_speed(wing_loading: np.ndarray | float, params: UAVParameters, dv: Dict[str, float]) -> np.ndarray:
    wing_loading = as_array(wing_loading)
    parasite_term = 0.5 * dv["rho_sl"] * params.v_max**3 * params.cd_0 / wing_loading
    induced_term = 2.0 * dv["k"] * wing_loading / (dv["rho_alt"] * dv["sigma_alt"] * params.v_max)
    return params.prop_eff / (parasite_term + induced_term) * params.hp_conversion_kw


def power_loading_takeoff(wing_loading: np.ndarray | float, params: UAVParameters, dv: Dict[str, float]) -> np.ndarray:
    wing_loading = as_array(wing_loading)
    exp_term = np.exp(0.5 * dv["rho_field"] * params.g * dv["cd_g"] * params.s_to / wing_loading)
    numerator = 1.0 - exp_term
    denominator = params.mu - (params.mu + dv["cd_g"] / dv["cl_r"]) * exp_term
    return numerator / denominator * params.prop_eff / dv["v_to"] * params.hp_conversion_kw


def power_loading_rate_of_climb(wing_loading: np.ndarray | float, params: UAVParameters, dv: Dict[str, float]) -> np.ndarray:
    wing_loading = as_array(wing_loading)
    drag_speed_term = np.sqrt(2.0 * wing_loading / (dv["rho_sl"] * np.sqrt(3.0 * params.cd_0 / dv["k"])))
    return 1.0 / (
        params.roc / params.prop_eff + drag_speed_term * (1.155 / params.l_to_d_max / params.prop_eff)
    ) * params.hp_conversion_kw


def power_loading_service_ceiling(
    wing_loading: np.ndarray | float, params: UAVParameters, dv: Dict[str, float]
) -> np.ndarray:
    wing_loading = as_array(wing_loading)
    drag_speed_term = np.sqrt(2.0 * wing_loading / (dv["rho_highest"] * np.sqrt(3.0 * params.cd_0 / dv["k"])))
    return dv["sigma_highest"] / (
        params.roc_c / params.prop_eff + drag_speed_term * (1.155 / params.l_to_d_max / params.prop_eff)
    ) * params.hp_conversion_kw


def evaluate_design(params: UAVParameters) -> Dict[str, object]:
    dv = derived_values(params)

    upper_x = dv["stall_limit"] * 1.2
    wing_loading = np.linspace(1.0, upper_x, 10**5)
        
    curves = {
        "Maximum speed": power_loading_max_speed(wing_loading, params, dv),
        "Take-off distance": power_loading_takeoff(wing_loading, params, dv),
        "Rate of climb": power_loading_rate_of_climb(wing_loading, params, dv),
        "Highest altitude": power_loading_service_ceiling(wing_loading, params, dv),
    }

    feasible_upper_bound = np.minimum.reduce(list(curves.values()))
    exact_constraint_values = {
        "Maximum speed": float(power_loading_max_speed(dv["stall_limit"], params, dv)),
        "Take-off distance": float(power_loading_takeoff(dv["stall_limit"], params, dv)),
        "Rate of climb": float(power_loading_rate_of_climb(dv["stall_limit"], params, dv)),
        "Highest altitude": float(power_loading_service_ceiling(dv["stall_limit"], params, dv)),
    }

    valid_region = wing_loading <= dv["stall_limit"]
    design_wing_loading = dv["stall_limit"]
    design_power_loading = min(exact_constraint_values.values())
    wing_area = params.mtow / design_wing_loading
    engine_power = params.mtow / design_power_loading

    return {
        "params": params,
        "derived": dv,
        "wing_loading": wing_loading,
        "curves": curves,
        "feasible_upper_bound": feasible_upper_bound,
        "valid_region": valid_region,
        "constraint_values_at_stall": exact_constraint_values,
        "design_wing_loading": design_wing_loading,
        "design_power_loading": design_power_loading,
        "wing_area": wing_area,
        "engine_power": engine_power,
    }
