# %% [markdown]
# # 01 Pipeline test on synthetic data (method verification)
# **Why:** before trusting UA from real sensors, show that the fitting methods recover
# known values. The synthetic room has UA = 45 W/K, C = 3.0 MJ/K, window flow 0.05 m3/s.
# Also tests how wrong UA gets if the radiator rating Q_n is wrong (it usually is).
# Runs with no hardware.

# %%
from _common import PROC, save, stamp, plt
import pandas as pd

from heatex import io, room, synth

rows = []
for seed in (1, 2, 3, 4, 5):
    temps, win, smap, p = synth.make(seed=seed)
    h1 = io.to_hourly(temps, win, smap, freq="1h")
    h5 = io.to_hourly(temps, win, smap, freq="5min")
    m2 = room.ua_steady_state(h1, p["q_nominal_w"], p["q_int_w"])
    m3r = room.fit_grey_box(h1, p["q_nominal_w"], p["q_int_w"])
    m3 = room.fit_output_error(h5, p["q_nominal_w"], p["q_int_w"])
    rows.append({"seed": seed, "UA_true": p["ua"], "UA_m2_steady": m2["UA"], "UA_m3_regression_1h": m3r["UA"],
                 "UA_m3_outputerror": m3["UA"], "C_true_MJ": p["c"] / 1e6,
                 "C_regression_MJ": m3r["C_J_per_K"] / 1e6, "C_outputerror_MJ": m3["C_J_per_K"] / 1e6,
                 "Vwin_true": p["v_win_m3_s"], "Vwin_regression": m3r["V_win_m3_s"],
                 "Vwin_outputerror": m3["V_win_m3_s"], "rmse_K": m3["rmse_K"]})
res = pd.DataFrame(rows)
res.to_csv(PROC / "01_synthetic_recovery.csv", index=False)
print(res.round(3).to_string(index=False))
print("\nMean recovery error, output-error fit: UA {:.1%}, C {:.1%}, V_win {:.1%}".format(
    (res.UA_m3_outputerror / res.UA_true - 1).abs().mean(),
    (res.C_outputerror_MJ / res.C_true_MJ - 1).abs().mean(),
    (res.Vwin_outputerror / res.Vwin_true - 1).abs().mean()))

# %% [markdown]
# **Finding to report:** plain regression on dT/dt recovers UA but under-estimates C and
# the window flow (noise in the derivative). The output-error fit recovers all three.
# So method 3 in the report = output-error fit on 5-min data.

# %% Sensitivity: wrong radiator rating
temps, win, smap, p = synth.make(seed=1)
h5 = io.to_hourly(temps, win, smap, freq="5min")
sens = []
for f in (0.8, 0.9, 1.0, 1.1, 1.2):
    r = room.fit_output_error(h5, p["q_nominal_w"] * f, p["q_int_w"])
    sens.append({"Qn_assumed_over_true": f, "UA_fit": r["UA"], "UA_error": r["UA"] / p["ua"] - 1})
sens = pd.DataFrame(sens)
sens.to_csv(PROC / "01_Qn_sensitivity.csv", index=False)
print("\n", sens.round(3).to_string(index=False))
print("-> UA scales almost 1:1 with the assumed radiator rating. Temperatures alone cannot separate them.\n"
      "   That is why method 1 (envelope, independent of the radiator) is needed as a cross-check.")

# %% Figure: measured vs simulated room temperature (one synthetic run)
r = room.fit_output_error(h5, p["q_nominal_w"], p["q_int_w"])
sim = room.simulate_room(h5.T_out, h5.T_sup, h5.T_ret, h5.window, r["UA"], r["C_J_per_K"],
                         p["q_nominal_w"], p["q_int_w"], r["V_win_m3_s"], t_in0=h5.T_in.iloc[0], dt_s=300)
fig, ax = plt.subplots(2, 1, figsize=(9, 5), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
ax[0].plot(h5.index, h5.T_in, lw=0.8, label="'measured' T_in")
ax[0].plot(h5.index, sim, lw=0.8, label=f"model, UA={r['UA']:.1f} W/K")
ax[0].set_ylabel("Room T (C)"); ax[0].legend(frameon=False)
ax[1].fill_between(h5.index, h5.window, step="mid", alpha=0.6, label="window open")
ax[1].set_ylabel("window"); ax[1].set_yticks([0, 1])
stamp(fig, "SYNTHETIC"); save(fig, "01_synthetic_fit")
