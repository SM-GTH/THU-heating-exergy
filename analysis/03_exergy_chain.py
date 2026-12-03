# %% [markdown]
# # 03 Exergy chain of the campus heating system (headline figure)
# Per m2 of heated floor per season. Energy (first law) vs exergy (second law) at each stage,
# and exergy destroyed B_D = T0 S_G at each stage. Runs with no hardware (public data + assumptions
# in heatex/constants.py). When sensor data exist, the over-heating stage can be replaced by the
# measured window/over-heating share from 02.

# %%
import pandas as pd
from _common import PROC, save, plt

from heatex import constants as k
from heatex import exergy

ch = exergy.campus_chain()
tab = pd.DataFrame([{"stage": s.name, "energy_in": s.energy_in, "energy_out": s.energy_out,
                     "exergy_in": s.exergy_in, "exergy_out": s.exergy_out,
                     "exergy_destroyed": s.exergy_destroyed,
                     "share_of_gas_exergy": s.exergy_destroyed / ch.gas_exergy} for s in ch.stages])
tab.to_csv(PROC / "03_exergy_chain.csv", index=False)
pd.set_option("display.width", 160)
print(tab.round(4).to_string(index=False))
print(f"\nFirst-law (useful heat / gas LHV): {ch.energy_eff:.1%}")
print(f"Second-law (useful exergy / gas exergy): {ch.exergy_eff:.2%}")
print(f"Implied over-heating share of room heat: {exergy.overheating_fraction():.0%} "
      f"(literature {k.UNREGULATED_WASTE_RANGE[0]:.0%}-{k.UNREGULATED_WASTE_RANGE[1]:.0%})")
print("Stream exergy factors: primary {:.3f}, secondary {:.3f}, room {:.3f}".format(
    exergy.stream_exergy_factor(k.PRIMARY_SUPPLY_C, k.PRIMARY_RETURN_C),
    exergy.stream_exergy_factor(k.SECONDARY_SUPPLY_C, k.SECONDARY_RETURN_C),
    exergy.carnot_factor(exergy.c2k(k.ROOM_C))))

# %% Sensitivity to the dead state T0 and to boiler efficiency
sens = []
for t0 in (-5, 0, 5):
    for eta in (0.85, 0.90, 0.95):
        c = exergy.campus_chain(t0_c=t0, boiler_eff=eta)
        sens.append({"T0_C": t0, "boiler_eff": eta, "exergy_eff": c.exergy_eff, "energy_eff": c.energy_eff})
sens = pd.DataFrame(sens)
sens.to_csv(PROC / "03_sensitivity.csv", index=False)
print("\n", sens.pivot(index="T0_C", columns="boiler_eff", values="exergy_eff").round(4))

# %% Figure: energy vs exergy remaining after each stage (Grassmann-style step chart)
labels = ["Gas"] + [s.name.split(" ", 1)[1].split(" (")[0] for s in ch.stages[:-1]] + ["Needed heat"]
e_left = [ch.gas_energy] + [s.energy_out for s in ch.stages[:-1]]
x_left = [ch.gas_exergy] + [s.exergy_out for s in ch.stages[:-1]]
e_left = e_left[:4] + [ch.useful_heat]
x_left = x_left[:4] + [ch.useful_exergy]
labels = ["Natural gas", "Hot water\n(primary 90/60)", "Water at buildings\n(secondary 60/45)",
          "Heat in rooms\n(20 C)", "Heat actually\nneeded"]
fig, ax = plt.subplots(figsize=(9, 4))
xs = range(len(labels))
ax.bar([x - 0.2 for x in xs], [v / ch.gas_exergy * 100 for v in e_left], 0.4, label="Energy (1st law)", color="#9ecae1")
ax.bar([x + 0.2 for x in xs], [v / ch.gas_exergy * 100 for v in x_left], 0.4, label="Exergy (2nd law)", color="#e6550d")
for x, v in zip(xs, x_left):
    ax.text(x + 0.2, v / ch.gas_exergy * 100 + 1.5, f"{v / ch.gas_exergy:.1%}", ha="center", fontsize=8)
ax.set_xticks(list(xs)); ax.set_xticklabels(labels, fontsize=8)
ax.set_ylabel("% of the gas's exergy")
ax.set_title(f"Only {ch.exergy_eff:.1%} of the gas's work potential ends up as needed room heat")
ax.legend(frameon=False)
save(fig, "03_exergy_chain")

fig, ax = plt.subplots(figsize=(7, 3.2))
ax.barh(tab.stage, tab.share_of_gas_exergy * 100, color="#e6550d")
for i, v in enumerate(tab.share_of_gas_exergy):
    ax.text(v * 100, i, f" {v:.1%}", va="center", fontsize=8)
ax.invert_yaxis(); ax.set_xlabel("Exergy destroyed (% of gas exergy)")
save(fig, "03_exergy_destroyed_by_stage")
