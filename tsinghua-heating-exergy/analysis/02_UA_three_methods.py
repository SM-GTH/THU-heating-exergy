# %% [markdown]
# # 02 Room heat-loss coefficient UA by three methods
# 1. Envelope: UA = sum(U A) + rho cp V_dot          (needs: tape measure, U-value table)
# 2. Steady state: UA = (Q_rad + Q_int)/(T_in - T_out) (needs: sensors + radiator rating)
# 3. Output-error fit of the dynamic room model        (needs: sensors + radiator rating)
# **Why three:** they rely on different assumptions. Agreement within ~20-30% = credible.
# Methods 2 and 3 share the radiator rating, so only method 1 is truly independent.
# Uses real data if data/raw/ has logger files, otherwise synthetic data (clearly stamped).

# %%
import json

import pandas as pd
from _common import PROC, save, stamp, plt

from heatex import io, room

cfg = io.load_room_config()
rad = cfg["radiator"]
qn = rad["sections"] * rad["q_per_section_W"]
kw = dict(q_nominal_w=qn, q_int_w=cfg["q_internal_W"], dt_nominal=rad["rating_dT_K"], n=rad["exponent_n"])

m1 = room.ua_envelope([room.Element(**e) for e in cfg["envelope"]], cfg["volume_m3"], cfg["air_changes_per_hour"])

h1, source = io.load_dataset("1h")
h5, _ = io.load_dataset("5min")
print(f"DATA SOURCE: {source}   ({len(h1)} hours, {h1.index.min()} -> {h1.index.max()})")
m2 = room.ua_steady_state(h1, **kw)
m3 = room.fit_output_error(h5, **kw)
waste = room.window_waste(h1, m3["V_win_m3_s"])
q_rad_kwh = float(room.radiator_output_w(h1.T_sup, h1.T_ret, h1.T_in, qn, rad["rating_dT_K"], rad["exponent_n"]).sum() / 1000)

tab = pd.DataFrame([
    {"method": "1 Envelope (U-values)", "UA_W_per_K": m1["UA_total"], "detail": f"conduction {m1['UA_conduction']:.1f} + ventilation {m1['UA_ventilation']:.1f}"},
    {"method": "2 Steady state", "UA_W_per_K": m2["UA"], "detail": f"IQR {m2['UA_iqr'][0]:.1f}-{m2['UA_iqr'][1]:.1f}, {m2['n_hours']} h"},
    {"method": "3 Dynamic fit (output error)", "UA_W_per_K": m3["UA"], "detail": f"C={m3['C_J_per_K']/1e6:.2f} MJ/K, V_win={m3['V_win_m3_s']*3600:.0f} m3/h, rmse={m3['rmse_K']:.2f} K"},
])
tab["source"] = source
print(tab.to_string(index=False))
print(f"\nRadiator heat over the record: {q_rad_kwh:.0f} kWh;  extra loss from open windows: {waste['E_win_kWh']:.1f} kWh "
      f"({waste['E_win_kWh']/q_rad_kwh:.1%} of radiator heat)")
spread = tab.UA_W_per_K.max() / tab.UA_W_per_K.min() - 1
print(f"Max/min spread between methods: {spread:.0%}  (target < 30%; if larger, explain why in the report)")

tab.to_csv(PROC / "02_UA_methods.csv", index=False)
(PROC / "02_UA_summary.json").write_text(json.dumps({"source": source, "UA_m1": m1["UA_total"], "UA_m2": m2["UA"],
    "UA_m3": m3["UA"], "C_J_per_K": m3["C_J_per_K"], "V_win_m3_s": m3["V_win_m3_s"],
    "window_waste_kWh": waste["E_win_kWh"], "radiator_kWh": q_rad_kwh, "hours": len(h1)}, indent=2))

fig, ax = plt.subplots(figsize=(6, 3.2))
ax.barh(tab.method, tab.UA_W_per_K, color=["#8da0cb", "#66c2a5", "#fc8d62"])
for i, v in enumerate(tab.UA_W_per_K):
    ax.text(v, i, f" {v:.1f}", va="center")
ax.set_xlabel("UA (W/K)"); ax.invert_yaxis()
stamp(fig, source); save(fig, "02_UA_methods")
