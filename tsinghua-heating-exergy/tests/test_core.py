"""Hand-checked numbers. Run: python -m pytest -q"""
import math

from heatex import alternatives, exergy, io, room, scaleup, synth


def test_logmean_and_factors():
    # 90 -> 60 C: T_lm = 30/ln(363.15/333.15) = 347.93 K (74.8 C); factor 1 - 273.15/347.96 = 0.215
    assert abs(exergy.t_logmean_k(90, 60) - 347.93) < 0.01
    assert abs(exergy.stream_exergy_factor(90, 60) - 0.215) < 0.001
    assert abs(exergy.carnot_factor(293.15) - 0.0682) < 0.0001


def test_chain_overall():
    c = exergy.campus_chain()
    # 0.30 * 0.0682 / (1.04 * 0.45/0.90) = 0.0394
    assert abs(c.exergy_eff - 0.30 * (1 - 273.15 / 293.15) / (1.04 * 0.5)) < 1e-9
    assert abs(sum(s.exergy_destroyed for s in c.stages) - c.gas_exergy) < 1e-12  # exergy balance closes


def test_campus_totals():
    t = scaleup.campus_totals()
    assert abs(t["gas_million_m3"] - 1.5e9 / 35.6 / 1e6) < 1e-6


def test_heat_pump_vs_boiler():
    rows, meta = alternatives.compare()
    assert abs(meta["carnot_COP_heating"] - 318.15 / 45) < 1e-9
    assert abs(rows[1]["exergy_eff"] - 3 * 0.4 * 0.06822 / 1.04) < 2e-4


def test_fit_recovers_synthetic_room():
    temps, win, smap, p = synth.make(seed=7)
    h = io.to_hourly(temps, win, smap, freq="5min")
    r = room.fit_output_error(h, p["q_nominal_w"], p["q_int_w"])
    assert math.isclose(r["UA"], p["ua"], rel_tol=0.03)
    assert math.isclose(r["C_J_per_K"], p["c"], rel_tol=0.05)
    assert math.isclose(r["V_win_m3_s"], p["v_win_m3_s"], rel_tol=0.10)
