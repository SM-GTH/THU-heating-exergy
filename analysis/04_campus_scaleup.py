# %% [markdown]
# # 04 From one room to the whole campus
# q_season = UA / A_floor * sum(T_in - T_out) dt     (heating degree-hours)
# Compared with the literature 0.30 GJ/m2 (need) and 0.45 GJ/m2 (supplied), then x 3e6 m2.
# **Run `python -m heatex.weather 2025-11-15 2026-03-15` once on your laptop** so the real
# season degree-hours replace the fallback estimate.

# %%
import json

import pandas as pd
from _common import PROC, ROOT, save, plt

from heatex import constants as k
from heatex import io, scaleup

cfg = io.load_room_config()
dh, dh_src = scaleup.degree_hours(k.ROOM_C, ROOT / "data" / "external" / "beijing_hourly.csv")
print(f"Season degree-hours (base {k.ROOM_C:.0f} C): {dh:,.0f} K h   [{dh_src}]")

summary_file = PROC / "02_UA_summary.json"
ua = json.loads(summary_file.read_text()) if summary_file.exists() else None
if ua is None:
    print("Run 02 first for measured UA; using the envelope estimate only.")
rows = []
for name, val in ([("UA method 1 (envelope)", ua["UA_m1"]), ("UA method 2 (steady)", ua["UA_m2"]),
                   ("UA method 3 (dynamic)", ua["UA_m3"])] if ua else []):
    q = scaleup.season_heat_per_m2(val, cfg["floor_area_m2"], dh)
    rows.append({"basis": name, "UA_W_K": val, "q_GJ_per_m2": q, "ratio_to_lit_0.30": q / k.Q_DEMAND_GJ_PER_M2,
                 "campus_PJ_if_all_rooms_like_this": q * k.CAMPUS_FLOOR_AREA_M2 / 1e6})
tab = pd.DataFrame(rows)
if len(tab):
    tab["data_source"] = ua["source"]
    print(tab.round(3).to_string(index=False))
    print("\nNote: a room with an outside wall and window loses more per m2 than the campus average\n"
          "(interior rooms, corridors, labs with equipment gains). State this when comparing with 0.30 GJ/m2.")
tab.to_csv(PROC / "04_room_to_campus.csv", index=False)

tot = scaleup.campus_totals()
print("\nCampus totals per season (public figures + assumed boiler efficiency):")
for key, v in tot.items():
    print(f"  {key:18s} {v:,.2f}")
(PROC / "04_campus_totals.json").write_text(json.dumps({**tot, "degree_hours": dh, "degree_hours_source": dh_src}, indent=2))

# %% Figure: campus energy, uncertainty range from the +-30 % on public numbers
lo, hi = scaleup.campus_totals(k.Q_SUPPLY_GJ_PER_M2 * 0.7), scaleup.campus_totals(k.Q_SUPPLY_GJ_PER_M2 * 1.3)
fig, ax = plt.subplots(1, 2, figsize=(8, 3))
for a, key, lab in ((ax[0], "gas_million_m3", "Gas (million m3 / season)"), (ax[1], "CO2_kt", "CO2 (kt / season)")):
    a.bar([0], [tot[key]], yerr=[[tot[key] - lo[key]], [hi[key] - tot[key]]], capsize=6, color="#756bb1")
    a.set_xticks([]); a.set_title(lab, fontsize=9); a.text(0, tot[key] * 0.5, f"{tot[key]:.0f}", ha="center", color="w")
save(fig, "04_campus_totals")
