"""Compare heat sources on the same basis: 1 GJ of heat delivered into rooms.

Exergy efficiency = (exergy of useful outputs) / (exergy of fuel used)
    heat at room temperature has exergy Q (1 - T0/T_room)
    electricity is pure exergy
    fuel exergy = 1.04 x LHV (natural gas; grid fuel treated the same for simplicity)
"""
from __future__ import annotations

from . import constants as k
from .exergy import c2k, carnot_factor


def compare(q_room_gj: float = 1.0, t0_c: float = k.T0_C, network_loss: float = k.NETWORK_LOSS_FRAC,
            boiler_eff: float = k.BOILER_EFF_LHV, cop: float = k.HP_COP_REAL,
            grid_effs=k.GRID_EFFICIENCIES, chp_e=k.CHP_ELEC_EFF, chp_h=k.CHP_HEAT_EFF,
            t_supply_hp_c: float = 45.0) -> list[dict]:
    f_room = carnot_factor(c2k(k.ROOM_C), t0_c)
    x_heat = q_room_gj * f_room
    rows = []

    fuel = q_room_gj / (boiler_eff * (1 - network_loss))
    rows.append({"option": "Gas boiler + district network (now)", "fuel_GJ": fuel, "elec_out_GJ": 0.0,
                 "exergy_eff": x_heat / (k.GAS_EXERGY_TO_LHV * fuel), "note": "current system"})

    for g in grid_effs:
        fuel = q_room_gj / cop / g
        rows.append({"option": f"Air-source heat pump, COP {cop:g}, grid {g:.0%}", "fuel_GJ": fuel,
                     "elec_out_GJ": 0.0, "exergy_eff": x_heat / (k.GAS_EXERGY_TO_LHV * fuel),
                     "note": "fuel burned at the power plant"})

    fuel = q_room_gj / (chp_h * (1 - network_loss))
    w = chp_e * fuel
    for g in grid_effs:
        rows.append({"option": f"Gas CHP + network (credit grid {g:.0%})", "fuel_GJ": fuel - w / g,
                     "elec_out_GJ": w, "exergy_eff": (x_heat + w) / (k.GAS_EXERGY_TO_LHV * fuel),
                     "note": "fuel_GJ = net, after crediting electricity that a plant would otherwise make"})

    carnot_cop = c2k(t_supply_hp_c) / (t_supply_hp_c - t0_c)
    for r in rows:
        r["fuel_vs_boiler"] = r["fuel_GJ"] / rows[0]["fuel_GJ"]
    return rows, {"carnot_COP_heating": carnot_cop, "f_room": f_room,
                  "hp_second_law_eff_elec": cop / carnot_cop}
