"""Exergy of heat streams and the campus exergy chain (Lectures 2, 6, 7).

Key relations
    T_lm = (T_in - T_out) / ln(T_in / T_out)          (temperatures in K)
    B    = Q * (1 - T0 / T_lm)                         exergy of heat from a cooling stream
    B_D  = T0 * S_G                                    exergy destroyed = lost work
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import constants as k


def c2k(t_c: float) -> float:
    return t_c + k.KELVIN


def t_logmean_k(t_in_c: float, t_out_c: float) -> float:
    """Log-mean (entropic average) temperature of a stream cooling t_in -> t_out, in K."""
    a, b = c2k(t_in_c), c2k(t_out_c)
    if abs(a - b) < 1e-9:
        return a
    return (a - b) / math.log(a / b)


def carnot_factor(t_k: float, t0_c: float = k.T0_C) -> float:
    """1 - T0/T: the fraction of heat at T that is exergy."""
    return 1.0 - c2k(t0_c) / t_k


def stream_exergy_factor(t_in_c: float, t_out_c: float, t0_c: float = k.T0_C) -> float:
    return carnot_factor(t_logmean_k(t_in_c, t_out_c), t0_c)


@dataclass
class Stage:
    name: str
    energy_in: float     # GJ per m2 of floor per season (any consistent unit)
    energy_out: float
    exergy_in: float
    exergy_out: float

    @property
    def exergy_destroyed(self) -> float:
        return self.exergy_in - self.exergy_out


@dataclass
class Chain:
    stages: list[Stage] = field(default_factory=list)
    gas_energy: float = 0.0
    gas_exergy: float = 0.0
    useful_heat: float = 0.0
    useful_exergy: float = 0.0

    @property
    def energy_eff(self) -> float:
        return self.useful_heat / self.gas_energy

    @property
    def exergy_eff(self) -> float:
        return self.useful_exergy / self.gas_exergy


def campus_chain(
    q_supply: float = k.Q_SUPPLY_GJ_PER_M2,
    q_demand: float = k.Q_DEMAND_GJ_PER_M2,
    boiler_eff: float = k.BOILER_EFF_LHV,
    network_loss: float = k.NETWORK_LOSS_FRAC,
    t0_c: float = k.T0_C,
    primary=(k.PRIMARY_SUPPLY_C, k.PRIMARY_RETURN_C),
    secondary=(k.SECONDARY_SUPPLY_C, k.SECONDARY_RETURN_C),
    room_c: float = k.ROOM_C,
) -> Chain:
    """Stage-by-stage energy and exergy, per m2 of heated floor per season.

    gas -> [1 combustion+boiler] -> primary water -> [2 network + stations]
        -> secondary water -> [3 radiators] -> room air (all heat) ->
        [4 split] -> needed heat | over-heating waste -> [5 envelope] -> outdoors
    """
    f_room = carnot_factor(c2k(room_c), t0_c)
    f_prim = stream_exergy_factor(*primary, t0_c)
    f_sec = stream_exergy_factor(*secondary, t0_c)

    gas_e = q_supply / boiler_eff
    gas_x = k.GAS_EXERGY_TO_LHV * gas_e

    q_prim = q_supply
    q_sec = q_supply * (1 - network_loss)
    q_room = q_sec                      # radiators pass all secondary heat to rooms
    q_need = q_demand
    if q_need > q_room:
        raise ValueError("demand exceeds heat reaching rooms: lower network_loss")

    s = [
        Stage("1 Combustion + boiler", gas_e, q_prim, gas_x, q_prim * f_prim),
        Stage("2 Network + heat-exchange stations", q_prim, q_sec, q_prim * f_prim, q_sec * f_sec),
        Stage("3 Radiator -> room air", q_sec, q_room, q_sec * f_sec, q_room * f_room),
        Stage("4 Over-heating / windows (heat not needed)", q_room, q_need, q_room * f_room, q_need * f_room),
        Stage("5 Room -> outdoors (envelope)", q_need, 0.0, q_need * f_room, 0.0),
    ]
    return Chain(s, gas_e, gas_x, q_need, q_need * f_room)


def overheating_fraction(q_supply=k.Q_SUPPLY_GJ_PER_M2, q_demand=k.Q_DEMAND_GJ_PER_M2,
                         network_loss=k.NETWORK_LOSS_FRAC) -> float:
    """Share of heat reaching rooms that was not needed (implied by the assumptions)."""
    q_room = q_supply * (1 - network_loss)
    return (q_room - q_demand) / q_room
