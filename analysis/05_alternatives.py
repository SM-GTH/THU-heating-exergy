# %% [markdown]
# # 05 Alternatives on the same exergy basis
# Gas boiler (now) vs air-source heat pump vs gas CHP, per 1 GJ of heat delivered into rooms.
# Reported for TWO grid efficiencies, because a heat pump's advantage depends on how the
# electricity is made (be honest about this in the report).

# %%
import pandas as pd
from _common import PROC, save, plt

from heatex import alternatives
from heatex import constants as k

rows, meta = alternatives.compare()
tab = pd.DataFrame(rows)
tab.to_csv(PROC / "05_alternatives.csv", index=False)
pd.set_option("display.width", 160)
print(tab[["option", "fuel_GJ", "fuel_vs_boiler", "elec_out_GJ", "exergy_eff"]].round(3).to_string(index=False))
print(f"\nCarnot heating COP (45 C supply, {k.T0_C:.0f} C outdoor): {meta['carnot_COP_heating']:.2f}; "
      f"real COP {k.HP_COP_REAL} -> heat pump is {meta['hp_second_law_eff_elec']:.0%} of Carnot")
print(f"Exergy factor of room heat (1 - T0/T_room): {meta['f_room']:.4f}")

# COP sensitivity for the heat pump
cop_rows = []
for cop in (2.0, 2.5, 3.0, 3.5, 4.0):
    r, _ = alternatives.compare(cop=cop)
    cop_rows += [{"COP": cop, "grid": x["option"].split("grid ")[1], "fuel_vs_boiler": x["fuel_vs_boiler"]}
                 for x in r if "heat pump" in x["option"]]
cop_tab = pd.DataFrame(cop_rows).pivot(index="COP", columns="grid", values="fuel_vs_boiler")
print("\nHeat-pump fuel use relative to the boiler (below 1 = saves fuel):\n", cop_tab.round(2))
cop_tab.to_csv(PROC / "05_hp_cop_sensitivity.csv")

fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
short = [o.replace(" + district network", "").replace(" + network", "").replace("Air-source heat pump", "Heat pump")
         for o in tab.option]
ax[0].barh(short, tab.exergy_eff * 100, color="#31a354"); ax[0].invert_yaxis()
ax[0].set_xlabel("Exergy efficiency (%)")
for i, v in enumerate(tab.exergy_eff):
    ax[0].text(v * 100, i, f" {v:.1%}", va="center", fontsize=8)
ax[1].barh(short, tab.fuel_GJ, color="#3182bd"); ax[1].invert_yaxis(); ax[1].set_yticklabels([])
ax[1].set_xlabel("Primary fuel per GJ of room heat (GJ)")
for i, v in enumerate(tab.fuel_GJ):
    ax[1].text(v, i, f" {v:.2f}", va="center", fontsize=8)
save(fig, "05_alternatives")
