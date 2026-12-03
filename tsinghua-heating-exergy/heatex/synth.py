"""Synthetic sensor data, in the same raw format the ESP32 logger will write.

Why: the whole analysis pipeline (cleaning -> UA fit -> exergy -> scale-up -> AI
twin) can be built and TESTED before the sensors arrive. Because the true UA, C and
window flow are known here, we can check that the fitting method recovers them.
This is method verification, and it goes in the report as one sentence + one number.

Never mix synthetic files with real data: they are written to data/synthetic/.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .room import simulate_room

TRUE = dict(ua=45.0, c=3.0e6, q_nominal_w=2000.0, q_int_w=120.0, v_win_m3_s=0.05)


def make(days=14, dt_s=30, seed=1, start="2026-12-07 00:00", **over):
    p = {**TRUE, **over}
    rng = np.random.default_rng(seed)
    n = int(days * 86400 / dt_s)
    t = pd.date_range(start, periods=n, freq=f"{dt_s}s", tz="Asia/Shanghai")
    hours = (np.arange(n) * dt_s / 3600.0)
    # Outdoor: daily cycle (min ~6:00) + slow weather drift
    drift = np.interp(hours, np.arange(0, days * 24 + 25, 24), rng.normal(-1.0, 3.0, days + 2))
    t_out = drift + 4.5 * np.sin(2 * np.pi * (hours - 9) / 24)
    # Supply follows a heating curve (colder outside -> hotter water), return ~8 K lower
    t_sup = 58 - 0.7 * t_out + rng.normal(0, 0.3, n)
    t_ret = t_sup - 8 - 0.05 * (t_sup - 50)
    # Window: opened most mornings ~7:30 for 10-25 min, sometimes at night
    window = np.zeros(n)
    for d in range(days):
        if rng.random() < 0.85:
            s = int((d * 24 + 7.5 + rng.normal(0, 0.5)) * 3600 / dt_s)
            window[s:s + int(rng.uniform(10, 25) * 60 / dt_s)] = 1
        if rng.random() < 0.25:
            s = int((d * 24 + 22 + rng.normal(0, 0.5)) * 3600 / dt_s)
            window[s:s + int(rng.uniform(20, 60) * 60 / dt_s)] = 1
    t_in = simulate_room(t_out, t_sup, t_ret, window, p["ua"], p["c"], p["q_nominal_w"],
                         p["q_int_w"], p["v_win_m3_s"], t_in0=21.0, dt_s=dt_s)

    def probe(x, sd=0.08):  # DS18B20: noise + 0.0625 K resolution
        return np.round((x + rng.normal(0, sd, len(x))) / 0.0625) * 0.0625

    ts = t.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = []
    for role, arr, node in [("T_sup", t_sup, "A"), ("T_ret", t_ret, "A"),
                            ("T_in", t_in, "B"), ("T_out", t_out, "C")]:
        rows.append(pd.DataFrame({"timestamp_utc": ts, "node": node,
                                  "sensor_id": f"SYN-{role}", "T_C": probe(arr)}))
    temps = pd.concat(rows, ignore_index=True)
    # window events (state changes only), as the reed-switch node will log them
    ch = np.flatnonzero(np.diff(np.r_[0, window]) != 0)
    win = pd.DataFrame({"timestamp_utc": ts[ch], "node": "B", "window_open": window[ch].astype(int)})
    sensor_map = pd.DataFrame({"sensor_id": [f"SYN-{r}" for r in ("T_sup", "T_ret", "T_in", "T_out")],
                               "role": ["T_sup", "T_ret", "T_in", "T_out"], "offset_K": 0.0})
    return temps, win, sensor_map, p
