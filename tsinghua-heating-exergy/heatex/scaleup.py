"""Room -> campus scale-up with heating degree-hours, and campus totals."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import constants as k

# Fallback ONLY until data/external/beijing_hourly.csv is fetched (python -m heatex.weather).
# Estimate: 15 Nov-15 Mar = 121 days, mean outdoor about -0.5 C, indoor 20 C
# -> 20.5 K * 121 d * 24 h = about 59 500 K h.  Replace with the real sum.
DEGREE_HOURS_FALLBACK = 59_500.0


def degree_hours(t_in_c: float = k.ROOM_C, weather_csv: Path | None = None) -> tuple[float, str]:
    """Sum over the season of max(T_in - T_out, 0), in K*h. Returns (value, source)."""
    if weather_csv and Path(weather_csv).exists():
        w = pd.read_csv(weather_csv, parse_dates=["time"])
        return float((t_in_c - w.temperature_2m).clip(lower=0).sum()), f"Open-Meteo ({Path(weather_csv).name})"
    return DEGREE_HOURS_FALLBACK, "fallback estimate (fetch real weather!)"


def season_heat_per_m2(ua_w_k: float, floor_m2: float, dh_kh: float) -> float:
    """GJ per m2 per season: q = UA/A * sum(dT dt)."""
    return ua_w_k / floor_m2 * dh_kh * 3600.0 / 1e9


def campus_totals(q_supply_gj_m2: float = k.Q_SUPPLY_GJ_PER_M2,
                  area_m2: float = k.CAMPUS_FLOOR_AREA_M2,
                  boiler_eff: float = k.BOILER_EFF_LHV) -> dict:
    q_supply_pj = q_supply_gj_m2 * area_m2 / 1e6
    gas_pj = q_supply_pj / boiler_eff
    gas_m3 = gas_pj * 1e9 / k.GAS_LHV_MJ_PER_M3          # PJ -> MJ = 1e9
    return {"heat_supplied_PJ": q_supply_pj, "gas_PJ": gas_pj, "gas_million_m3": gas_m3 / 1e6,
            "CO2_kt": gas_m3 * k.CO2_KG_PER_M3_GAS / 1e6}
