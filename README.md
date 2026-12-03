# How much of the gas reaches your room?
**An exergy audit of Tsinghua University's campus heating, with an ESP32 sensor network and an AI digital twin.**
Bonus project, Chemical Engineering Thermodynamics (化工热力学), Autumn 2026, Prof. Diannan Lu.

![Exergy chain](docs/figures/03_exergy_chain.png)

| Key number (first estimate, public data + assumptions) | Value |
|---|---|
| Share of the gas's exergy that ends up as *needed* room heat | **≈ 3.9 %** (first law: 60 %) |
| Exergy destroyed in combustion + boiler alone | **≈ 81 %** of the gas exergy |
| Campus gas use / CO₂ per heating season | ≈ 42 million m³ / ≈ 83 kt (±30 %) |

*These are replaced by measured values once the sensor data are in. Status: modelling done, sensors pending.*

## The question
A gas boiler is about 90 % efficient by the first law. By the second law it is poor: fuel that could make
~2000 °C flame is used to keep rooms at 20 °C. This project measures and maps where the exergy is destroyed
(boiler → network → radiator → room → outdoors) and compares better options (heat pump, combined heat and power).

## Repository map
| Folder | What |
|---|---|
| `heatex/` | Python library: exergy of heat streams, room model + 3 UA methods, scale-up, alternatives, data loading |
| `analysis/` | `01`–`05` scripts (open as notebooks in VS Code / Jupytext), one per result |
| `ai/` | Digital twin (physics vs ML), daily AI agent, **validation table** |
| `firmware/` | ESP32 node (PlatformIO) + laptop MQTT logger |
| `hardware/` | Parts list, room geometry, sensor map, calibration |
| `data/` | `raw/` (never edited), `processed/` (generated), `external/` (weather); see `data/README.md` |
| `docs/` | Project plan, proposal, AI-use log, email template, figures, final report |
| `video/` | Storyboard |
| `tests/` | Hand-checked numbers (`python -m pytest -q`) |

## Reproduce everything
```bash
pip install -r requirements.txt
python -m heatex.weather 2025-11-15 2026-03-15   # once, needs internet: real Beijing degree-hours
python run_all.py                                 # all tables -> data/processed, figures -> docs/figures
python -m pytest -q                               # checks against hand calculations
```
Until logger files exist in `data/raw/`, the room analysis runs on **synthetic test data** (stamped red
"SYNTHETIC" on every figure). This verifies the method: the fit recovers the known UA, C and window flow within 1 %.

## Methods (short)
- Exergy of heat from a cooling water stream: B = Q (1 − T₀/T_lm), T_lm = (T_in − T_out)/ln(T_in/T_out)
- Exergy destroyed per stage: B_D = T₀ S_G (lost work)
- Room: C dT/dt = Q_rad + Q_int − UA (T_in − T_out) − ρ c_p V̇_win w (T_in − T_out)
- UA three ways: envelope (ΣUA + ventilation), steady-state hours, output-error fit of the dynamic model
- Campus: q = UA/A × Σ(T_in − T_out)Δt, compared with 0.30 GJ/m² literature, × 3×10⁶ m²
- Alternatives per GJ of room heat, for two grid efficiencies (40 %, 60 %)

## AI use
Declared in [`docs/ai-log.md`](docs/ai-log.md). Every AI number is recomputed with the physics model in
[`ai/validation_table.csv`](ai/validation_table.csv). Principle from the course: *AI supports computation;
students justify models and validate results.*

## Links
Report: `docs/report.pdf` (to come) · Video: (to come) · Plan: [`docs/project-plan.md`](docs/project-plan.md)
