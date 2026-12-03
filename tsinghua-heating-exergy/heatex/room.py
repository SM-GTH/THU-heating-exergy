"""Room energy balance and the three UA methods.

Lumped room model (one thermal capacity):
    C dT_in/dt = Q_rad + Q_int - UA (T_in - T_out) - Q_win
    Q_win      = rho cp V_win (T_in - T_out)  while the window is open

Radiator output (EN 442 / GB/T 13754 style characteristic):
    Q_rad = Q_n (dT / dT_n)^n,   dT = (T_sup + T_ret)/2 - T_in,   n ~ 1.3
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import constants as k

# Nominal test temperature differences
DT_N_EN442 = 50.0      # 75/65/20 C (European rating)
DT_N_GB = 64.5         # 95/70/18 C (Chinese GB rating for cast-iron radiators)


# ---------------------------------------------------------------- Method 1
@dataclass
class Element:
    name: str
    area_m2: float
    u_w_m2k: float


def ua_envelope(elements: list[Element], room_volume_m3: float, ach: float = 0.5) -> dict:
    """UA = sum(U_i A_i) + rho cp V_dot.  ach = air changes per hour."""
    ua_cond = sum(e.area_m2 * e.u_w_m2k for e in elements)
    ua_vent = k.RHO_AIR * k.CP_AIR * room_volume_m3 * ach / 3600.0
    return {"UA_conduction": ua_cond, "UA_ventilation": ua_vent, "UA_total": ua_cond + ua_vent}


# ---------------------------------------------------------------- Method 2
def radiator_output_w(t_sup, t_ret, t_in, q_nominal_w, dt_nominal=DT_N_GB, n=1.3):
    dt = (np.asarray(t_sup) + np.asarray(t_ret)) / 2.0 - np.asarray(t_in)
    dt = np.clip(dt, 0.0, None)
    return q_nominal_w * (dt / dt_nominal) ** n


def ua_steady_state(df: pd.DataFrame, q_nominal_w: float, q_int_w: float,
                    dt_nominal=DT_N_GB, n=1.3, max_dTdt_k_per_h=0.2) -> dict:
    """Method 2: UA = (Q_rad + Q_int)/(T_in - T_out) over near-steady, window-closed hours.

    df: hourly means with columns T_sup, T_ret, T_in, T_out, window (0..1 fraction open).
    """
    d = df.copy()
    d["Q_rad"] = radiator_output_w(d.T_sup, d.T_ret, d.T_in, q_nominal_w, dt_nominal, n)
    d["dTdt"] = d.T_in.diff().abs()
    sel = d[(d.window < 0.01) & (d.dTdt < max_dTdt_k_per_h) & ((d.T_in - d.T_out) > 5)]
    ua_each = (sel.Q_rad + q_int_w) / (sel.T_in - sel.T_out)
    return {"UA": float(ua_each.median()), "UA_iqr": (float(ua_each.quantile(0.25)), float(ua_each.quantile(0.75))),
            "n_hours": int(len(sel))}


# ---------------------------------------------------------------- Method 3
def fit_grey_box(df: pd.DataFrame, q_nominal_w: float, q_int_w: float,
                 dt_nominal=DT_N_GB, n=1.3, dt_s=3600.0) -> dict:
    """Method 3: least-squares fit of UA, C and window flow V_win from the logged series.

    Discretised balance (hourly):  C (T[t+1]-T[t])/dt = Q_rad + Q_int - UA dT - rho cp V_win w dT
    Linear in (UA, V_win, 1/C) after rearranging:
        Q_rad + Q_int = UA*dT + (rho cp V_win)*w*dT + C*dTdt
    """
    d = df.copy()
    d["Q_rad"] = radiator_output_w(d.T_sup, d.T_ret, d.T_in, q_nominal_w, dt_nominal, n)
    d["dT"] = d.T_in - d.T_out
    # central difference for dT_in/dt, evaluated at the same time as the inputs
    d["dTdt"] = (d.T_in.shift(-1) - d.T_in.shift(1)) / (2 * dt_s)
    d = d.dropna()
    X = np.column_stack([d.dT, d.window * d.dT, d.dTdt])
    y = (d.Q_rad + q_int_w).to_numpy()
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    ua, wcoef, c = coef
    resid = y - X @ coef
    # standard errors
    dof = max(len(y) - 3, 1)
    s2 = resid @ resid / dof
    cov = s2 * np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(cov))
    return {"UA": float(ua), "UA_se": float(se[0]),
            "V_win_m3_s": float(wcoef / (k.RHO_AIR * k.CP_AIR)),
            "C_J_per_K": float(c), "C_se": float(se[2]),
            "rmse_W": float(np.sqrt(np.mean(resid ** 2))), "n_hours": int(len(y))}


def window_waste(df: pd.DataFrame, v_win_m3_s: float, dt_s=3600.0) -> dict:
    """Extra heat lost through open windows over the record, J and kWh."""
    q = k.RHO_AIR * k.CP_AIR * v_win_m3_s * df.window * (df.T_in - df.T_out)
    e = float((q.clip(lower=0) * dt_s).sum())
    return {"E_win_J": e, "E_win_kWh": e / 3.6e6}


def simulate_room(t_out, t_sup, t_ret, window, ua, c, q_nominal_w, q_int_w, v_win_m3_s,
                  t_in0=20.0, dt_s=30.0, dt_nominal=DT_N_GB, n=1.3):
    """Forward-Euler simulation of the room (used by the twin and by synthetic tests)."""
    t_out, t_sup, t_ret, window = map(np.asarray, (t_out, t_sup, t_ret, window))
    t = np.empty(len(t_out))
    t[0] = t_in0
    for i in range(len(t) - 1):
        q_rad = radiator_output_w(t_sup[i], t_ret[i], t[i], q_nominal_w, dt_nominal, n)
        dT = t[i] - t_out[i]
        q_loss = ua * dT + k.RHO_AIR * k.CP_AIR * v_win_m3_s * window[i] * dT
        t[i + 1] = t[i] + dt_s * (q_rad + q_int_w - q_loss) / c
    return t


def fit_output_error(df: pd.DataFrame, q_nominal_w: float, q_int_w: float, dt_s: float = 300.0,
                     dt_nominal=DT_N_GB, n=1.3, x0=(40.0, 2e6, 0.03), restart_hours: int = 24) -> dict:
    """Method 3 (preferred): choose UA, C, V_win so the SIMULATED room temperature matches
    the measured one (output-error fit). Use 5-min data.

    Why not plain regression on dT/dt? Differentiating noisy probe data biases C and V_win
    towards zero (errors-in-variables). Simulating avoids differentiating. The simulation is
    restarted from the measured T_in every `restart_hours` so errors cannot pile up.
    """
    from scipy.optimize import least_squares

    d = df.dropna()
    seg = int(restart_hours * 3600 / dt_s)
    arrays = [d[c].to_numpy() for c in ("T_out", "T_sup", "T_ret", "window", "T_in")]

    def resid(p):
        ua, c, vw = p[0], p[1] * 1e6, p[2]
        out = []
        for s in range(0, len(d) - 1, seg):
            sl = slice(s, min(s + seg, len(d)))
            t_out, t_sup, t_ret, w, t_in = (a[sl] for a in arrays)
            sim = simulate_room(t_out, t_sup, t_ret, w, ua, c, q_nominal_w, q_int_w, vw,
                                t_in0=t_in[0], dt_s=dt_s, dt_nominal=dt_nominal, n=n)
            out.append(sim - t_in)
        return np.concatenate(out)

    r = least_squares(resid, x0=(x0[0], x0[1] / 1e6, x0[2]), bounds=([1, 0.05, 0], [500, 50, 1]))
    J = r.jac
    dof = max(len(r.fun) - 3, 1)
    cov = np.linalg.pinv(J.T @ J) * (r.fun @ r.fun / dof)
    se = np.sqrt(np.diag(cov))
    return {"UA": float(r.x[0]), "UA_se": float(se[0]), "C_J_per_K": float(r.x[1] * 1e6),
            "C_se": float(se[1] * 1e6), "V_win_m3_s": float(r.x[2]), "V_win_se": float(se[2]),
            "rmse_K": float(np.sqrt(np.mean(r.fun ** 2))), "n_points": int(len(r.fun))}
