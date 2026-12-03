"""Digital twin: predict the room's hourly heat demand, physics vs machine learning.

Physics twin : Q = UA (T_in - T_out) + rho cp V_win w (T_in - T_out) + C dT_in/dt - Q_int
               with UA, C, V_win fitted on the TRAINING days only (output-error fit).
ML twin      : gradient boosting on (T_out, hour of day, window, T_sup) -> radiator heat.
Both are scored on HELD-OUT days. Report the error of each; explain which you trust and why.

Run:  python ai/twin_model.py          (real data if present, otherwise synthetic)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from heatex import io, room  # noqa: E402


def main(train_frac=0.7):
    cfg = io.load_room_config()
    rad = cfg["radiator"]
    qn = rad["sections"] * rad["q_per_section_W"]
    kw = dict(q_nominal_w=qn, q_int_w=cfg["q_internal_W"], dt_nominal=rad["rating_dT_K"], n=rad["exponent_n"])

    h5, source = io.load_dataset("5min")
    h1, _ = io.load_dataset("1h")
    cut = h1.index[int(len(h1) * train_frac)]
    print(f"DATA SOURCE: {source}; train < {cut}, test >= {cut}")

    # target: radiator heat output each hour (W), from the measured water temperatures
    h1 = h1.copy()
    h1["Q_rad"] = room.radiator_output_w(h1.T_sup, h1.T_ret, h1.T_in, qn, rad["rating_dT_K"], rad["exponent_n"])
    train, test = h1[h1.index < cut], h1[h1.index >= cut]

    # Physics twin: parameters from training period only
    p = room.fit_output_error(h5[h5.index < cut], **kw)
    dTdt = test.T_in.diff().bfill() / 3600.0
    dT = test.T_in - test.T_out
    q_phys = p["UA"] * dT + 1.2 * 1005 * p["V_win_m3_s"] * test.window * dT + p["C_J_per_K"] * dTdt - cfg["q_internal_W"]

    # ML twin
    from sklearn.ensemble import GradientBoostingRegressor
    feats = lambda d: np.column_stack([d.T_out, d.index.hour, d.window, d.T_sup])  # noqa: E731
    ml = GradientBoostingRegressor(random_state=0).fit(feats(train), train.Q_rad)
    q_ml = ml.predict(feats(test))

    res = pd.DataFrame({"Q_rad_measured_W": test.Q_rad, "Q_physics_W": q_phys, "Q_ml_W": q_ml})
    mae = {c: float((res[c] - res.Q_rad_measured_W).abs().mean()) for c in ("Q_physics_W", "Q_ml_W")}
    print(f"Fitted on training days: UA={p['UA']:.1f} W/K, C={p['C_J_per_K']/1e6:.2f} MJ/K")
    print(f"Held-out MAE: physics {mae['Q_physics_W']:.0f} W, ML {mae['Q_ml_W']:.0f} W "
          f"(mean load {res.Q_rad_measured_W.mean():.0f} W)")
    out = ROOT / "data" / "processed"
    out.mkdir(parents=True, exist_ok=True)
    res.to_csv(out / "twin_heldout.csv")
    return res, mae, p


if __name__ == "__main__":
    main()
