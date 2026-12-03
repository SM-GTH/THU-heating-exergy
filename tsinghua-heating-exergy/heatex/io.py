"""Load raw logger files -> one clean hourly table.

Raw formats (written by the ESP32 logger; never edit them by hand):
  data/raw/temps_YYYY-MM-DD.csv   timestamp_utc,node,sensor_id,T_C
  data/raw/window_YYYY-MM-DD.csv  timestamp_utc,node,window_open      (state changes)
  hardware/sensor_map.csv         sensor_id,role,offset_K             (role: T_sup/T_ret/T_in/T_out)

Output columns (hourly by default, Asia/Shanghai time index):
  T_sup, T_ret, T_in, T_out  [C]     window [fraction of the hour open, 0..1]
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

TZ = "Asia/Shanghai"


def read_raw(raw_dir: Path):
    raw_dir = Path(raw_dir)
    temps = pd.concat([pd.read_csv(f) for f in sorted(raw_dir.glob("temps_*.csv"))], ignore_index=True)
    wf = sorted(raw_dir.glob("window_*.csv"))
    win = pd.concat([pd.read_csv(f) for f in wf], ignore_index=True) if wf else \
        pd.DataFrame(columns=["timestamp_utc", "node", "window_open"])
    return temps, win


def to_hourly(temps: pd.DataFrame, win: pd.DataFrame, sensor_map: pd.DataFrame,
              plausible=(-30.0, 100.0), freq: str = "1h") -> pd.DataFrame:
    """freq="1h" for energy sums; freq="5min" for the dynamic (C, window) fit."""
    t = temps.merge(sensor_map, on="sensor_id", how="inner")
    t["T_C"] = t["T_C"] + t["offset_K"]                       # calibration
    t = t[(t.T_C > plausible[0]) & (t.T_C < plausible[1]) & (t.T_C != 85.0)]  # 85.0 = DS18B20 power-on error
    t["time"] = pd.to_datetime(t.timestamp_utc, utc=True).dt.tz_convert(TZ)
    wide = t.pivot_table(index="time", columns="role", values="T_C", aggfunc="mean")
    hourly = wide.resample(freq).mean()

    # window: step function from state changes -> fraction of each hour open
    grid = pd.date_range(wide.index.min().floor("1min"), wide.index.max().ceil("1min"), freq="1min")
    w = pd.Series(np.nan, index=grid)
    if len(win):
        ev = win.copy()
        ev["time"] = pd.to_datetime(ev.timestamp_utc, utc=True).dt.tz_convert(TZ).dt.floor("1min")
        ev = ev.groupby("time").window_open.last()
        w.loc[w.index.intersection(ev.index)] = ev.reindex(w.index.intersection(ev.index)).values
    w = w.ffill().fillna(0)
    hourly["window"] = w.resample(freq).mean()
    return hourly.dropna()


ROOT = Path(__file__).resolve().parents[1]


def load_dataset(freq: str = "1h"):
    """Real data if data/raw has logger files, otherwise the synthetic test set.

    Returns (df, source) where source is "real" or "SYNTHETIC". Every script prints
    the source and stamps it on its figures, so synthetic numbers never end up in the report.
    """
    raw = ROOT / "data" / "raw"
    if list(raw.glob("temps_*.csv")):
        temps, win = read_raw(raw)
        smap = pd.read_csv(ROOT / "hardware" / "sensor_map.csv")
        return to_hourly(temps, win, smap, freq=freq), "real"
    from . import synth
    temps, win, smap, _ = synth.make()
    return to_hourly(temps, win, smap, freq=freq), "SYNTHETIC"


def load_room_config() -> dict:
    import json
    return json.loads((ROOT / "hardware" / "room.json").read_text())
