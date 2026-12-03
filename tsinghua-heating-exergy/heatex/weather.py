"""Fetch hourly Beijing (Tsinghua) outdoor temperature from Open-Meteo (free, no key).

Run on your own computer (needs internet):
    python -m heatex.weather 2025-11-15 2026-03-15        # last full heating season
    python -m heatex.weather 2026-11-15 2026-12-20 --out data/external/beijing_now.csv

Why: the campus scale-up needs heating degree-hours for a whole season, and the
outdoor ESP32 probe should be cross-checked against an independent source.
"""
from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

import pandas as pd

LAT, LON = 40.003, 116.326   # Tsinghua main campus
URL = ("https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}"
       "&start_date={a}&end_date={b}&hourly=temperature_2m&timezone=Asia%2FShanghai")


def fetch(start: str, end: str) -> pd.DataFrame:
    with urllib.request.urlopen(URL.format(lat=LAT, lon=LON, a=start, b=end), timeout=60) as r:
        h = json.load(r)["hourly"]
    return pd.DataFrame({"time": pd.to_datetime(h["time"]), "temperature_2m": h["temperature_2m"]})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("start"); ap.add_argument("end")
    ap.add_argument("--out", default="data/external/beijing_hourly.csv")
    a = ap.parse_args()
    df = fetch(a.start, a.end)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(a.out, index=False)
    dh = (20 - df.temperature_2m).clip(lower=0).sum()
    print(f"saved {len(df)} hours to {a.out}; mean T_out = {df.temperature_2m.mean():.2f} C; "
          f"degree-hours (base 20 C) = {dh:,.0f} K h")
