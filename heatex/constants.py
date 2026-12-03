"""Assumptions used across the project, with their sources.

Every number here is an ASSUMPTION or a PUBLIC FIGURE, not a measurement.
Change them in one place; every script reads them from here.
When you get real data (sensors, heating section), replace the value
and write the source in the comment.
"""

KELVIN = 273.15

# --- Dead state (environment) -------------------------------------------
# Mean Beijing outdoor temperature over the heating season is about -1 to 0 C.
# 0 C is used as the dead state T0. Sensitivity is tested in 03_exergy_chain.
T0_C = 0.0

# --- Campus (public sources: Tsinghua News 2016/2023, building-energy centre) --
CAMPUS_FLOOR_AREA_M2 = 3.0e6        # heated floor area served by the boiler house
SEASON_START = "11-15"              # heating season 15 Nov ...
SEASON_END = "03-15"                # ... to 15 Mar
N_HEAT_STATIONS = 12
Q_DEMAND_GJ_PER_M2 = 0.30           # heat buildings actually need per season
Q_SUPPLY_GJ_PER_M2 = 0.45           # heat the source supplies per season
UNREGULATED_WASTE_RANGE = (0.15, 0.30)  # literature: waste from no room control

# --- Fuel -----------------------------------------------------------------
GAS_LHV_MJ_PER_M3 = 35.6            # natural gas, lower heating value (standard m3)
GAS_EXERGY_TO_LHV = 1.04            # chemical exergy / LHV for natural gas (Szargut)
CO2_KG_PER_M3_GAS = 1.96            # combustion CO2 per m3 of natural gas
BOILER_EFF_LHV = 0.90               # first-law boiler efficiency (assumed; ask heating section)

# --- Water temperatures along the chain (C) (assumed typical values) -----
PRIMARY_SUPPLY_C, PRIMARY_RETURN_C = 90.0, 60.0
SECONDARY_SUPPLY_C, SECONDARY_RETURN_C = 60.0, 45.0
ROOM_C = 20.0

# --- Split of the 0.45 -> 0.30 GJ/m2 gap (assumption; the sensors test the second part)
# Fraction of SUPPLIED heat lost in the primary + secondary pipe networks.
NETWORK_LOSS_FRAC = 0.10
# The rest of the gap is heat that reaches rooms but is not needed (over-heating,
# windows open). It is computed, not set: 1 - demand/supply - network loss.

# --- Alternatives -------------------------------------------------------
HP_COP_REAL = 3.0                   # air-source heat pump at about 0 C outdoors
GRID_EFFICIENCIES = (0.40, 0.60)    # primary-energy -> electricity, report both
CHP_ELEC_EFF = 0.35                 # gas CHP: electrical efficiency (LHV basis)
CHP_HEAT_EFF = 0.50                 # gas CHP: useful heat efficiency (LHV basis)

# --- Air ------------------------------------------------------------------
RHO_AIR = 1.20      # kg/m3 at about 20 C
CP_AIR = 1005.0     # J/(kg K)
