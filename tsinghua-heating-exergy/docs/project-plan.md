---
title: "How Much of the Gas Reaches Your Room?"
subtitle: "An exergy audit of Tsinghua University's heating with an ESP32 sensor network and an AI digital twin. Bonus project, Chemical Engineering Thermodynamics, Autumn 2026. Plan v2 (3 Dec 2026)"
---

# What changed in v2 (3 December)

- Prof. Lu has **approved** the project. Nothing had been built yet, so the dates are reset from today.
- All modelling that does not need sensors is **done and runs** (this repository). Sensors are the only missing piece.
- The 13 Dec date was our own target, not a course rule. **Ask the TA for the real bonus deadline this week.** Ten days of sensor data cannot be ready by 13 Dec if the parts are ordered today, so the plan below aims for **20 Dec**, before final-exam revision takes over.
- Method change found by testing on synthetic data: method 3 (dynamic UA fit) is now an **output-error fit on 5-min data**. Plain regression on dT/dt under-estimated C and the window flow.
- Found by testing: UA from methods 2 and 3 scales almost 1:1 with the assumed radiator rating Q_n. Read the radiator label carefully, and keep method 1 (envelope) as the independent check.

# Schedule from today

| When | Tasks | Done when |
|---|---|---|
| **Thu 3 Dec (today)** | Order the parts (Taobao/JD, next-day delivery in Beijing). Create the GitHub repo and push this scaffold. Ask the TA for the bonus deadline. Send the heating-section email (or ask Prof. Lu to forward it). | Parts ordered; repo public; first commit |
| **Fri 4 – Sun 6 Dec** (no sensors needed) | Measure Room A (floor, walls, window, radiator label) → `hardware/room.json`. Fetch the weather (`python -m heatex.weather`). Run `run_all.py`. Read and understand scripts 01–05; edit constants with your own sources. Film the chimneys, radiator and the synthetic test. | Envelope UA done; real degree-hours; first figures |
| **Sun 6 – Mon 7 Dec** (parts arrive) | Flash the nodes; ice-bath calibration; install; check 24 h of data. | Clean data flowing into `data/raw/` |
| **8 – 16 Dec** | Logging runs by itself (≥ 10 days). Each evening: `run_all.py` + `ai/daily_agent.py` (2 minutes). Fill the validation table. Write the report Methods section. | ≥ 10 days data; validation table has ≥ 5 rows incl. one AI error |
| **17 – 20 Dec** | Final numbers; report (≤ 3 pages); record and edit the video; tag `v1.0`; submit. | Submitted |

Time budget: about 6 h this weekend, then about 15 min a day while logging, then about 8 h for the report and video.

# Proposal (as approved)

**Motivation.** Since the 2014 coal-to-gas conversion, a single gas boiler house in the northeast of campus heats about 3 million m² of floor area. Hot water goes through 12 heat-exchange stations to buildings from 15 November to 15 March. By the **first law** a gas boiler looks excellent (about 90%). By the **second law** it is poor: fuel that could produce flame temperatures near 2000 °C is used to keep rooms at about 20 °C. A first estimate is that only **about 4% of the gas's exergy** reaches the rooms as needed heat.

**Research questions.**

1. What is the energy and exergy efficiency of Tsinghua's heating chain (gas → boiler → network → radiator → room)?
2. Where is most exergy destroyed, and how much is wasted by over-heating (for example, windows open)?
3. How would combined heat and power, an air-source heat pump or waste-heat recovery compare on the same exergy basis?

**Thermodynamic approach.** First-law balances of each stage; exergy of heat streams $B = Q(1 - T_0/T_{lm})$; entropy generation and lost work $W_{lost} = T_0S_G$ (Lectures 2 and 6); heat-pump COP vs the Carnot limit (Lecture 7); scaling up from measured rooms to the campus with heating degree-hours.

**Measurement.** ESP32 nodes in one room log radiator supply and return, room and outdoor temperatures and window openings every 30 s for at least 10 days. The room's heat-loss coefficient (UA) is estimated from these data.

**AI use** (declared). A digital twin predicts heating demand; a daily AI agent reports anomalies and waste. **Every AI number is checked against the physics model**; prompts and outputs are kept in the repository.

**Deliverables.** Report (≤ 3 pages), video (≤ 20 min), public GitHub repository.

# First results from the model (public data + assumptions, no sensors yet)

| Quantity | Value | Source of the number |
|---|---|---|
| Exergy factor of primary water 90→60 °C | 0.215 | $T_{lm}$ = 74.8 °C, $T_0$ = 0 °C |
| Exergy factor of secondary water 60→45 °C | 0.161 | $T_{lm}$ = 52.4 °C |
| Exergy factor of room heat at 20 °C | 0.068 | $1 - 273.15/293.15$ |
| **Overall exergy efficiency** | **3.9%** | 0.30 × 0.068 ÷ (1.04 × 0.45/0.90) |
| Range for $T_0$ = −5…+5 °C, boiler 85–95% | 2.8–5.2% | `data/processed/03_sensitivity.csv` |
| Exergy destroyed in combustion + boiler | 81% of gas exergy | Stage 1 |
| Network + stations / radiators / over-heating / envelope | 6.1% / 7.2% / 1.4% / 3.9% | Stages 2–5 |
| Implied over-heating share of room heat | 26% | Literature 15–30%; **the sensors test this** |
| Campus gas / CO₂ per season | 42 million m³ / 83 kt (±30%) | 3×10⁶ m² × 0.45 GJ/m² ÷ 0.90 |
| Heat pump (COP 3) fuel vs boiler | 0.67 (grid 40%), 0.45 (grid 60%) | per GJ of room heat |
| Gas CHP exergy efficiency | 37% | 35% electricity + 50% heat |

**Why the boiler dominates.** Burning gas (exergy ≈ 1.04 × LHV) to make 75 °C water throws away the temperature difference of roughly 2000 K that a power cycle could have used. That is why CHP (electricity first, then heat) wins on the second law, and why the network and radiator stages, which engineers usually optimise, are small in comparison. This is the story of the report.

# Thermodynamic methods

## The exergy chain

| Stage | Energy in → out | Exergy factor | Main irreversibility |
|---|---|---|---|
| 1. Combustion + boiler | Gas (LHV) → hot water, ~90% | 1.04 → 0.215 | Combustion; heat transfer across ~1000 K |
| 2. Network + stations | Primary → secondary water, ~10% heat lost | 0.215 → 0.161 | ΔT in exchangers, pipe heat loss |
| 3. Radiator → room | Water → room air | 0.161 → 0.068 | Heat transfer from ~50 °C water to 20 °C air |
| 4. Over-heating | Room heat → needed heat | 0.068 | Heat delivered but not needed (windows, too warm) |
| 5. Room → outdoors | Needed heat → environment | 0.068 → 0 | Envelope and ventilation (all destroyed) |

$$T_{lm} = \frac{T_{in} - T_{out}}{\ln(T_{in}/T_{out})},\qquad B = Q\left(1 - \frac{T_0}{T_{lm}}\right),\qquad B_D = T_0 S_G$$

Code: `heatex/exergy.py`, `analysis/03_exergy_chain.py`. Check: the destroyed exergy of all stages adds up to the gas exergy (tested).

## Room model and the three UA methods

$$C\frac{dT_{in}}{dt} = \dot Q_{rad} + \dot Q_{int} - UA\,(T_{in} - T_{out}) - \rho c_p \dot V_{win}\,w\,(T_{in}-T_{out})$$

$$\dot Q_{rad} = \dot Q_n\left(\frac{\Delta T}{\Delta T_n}\right)^{n},\quad \Delta T = \frac{T_{sup}+T_{ret}}{2} - T_{in},\quad n \approx 1.3$$

1. **Envelope:** $UA = \sum U_iA_i + \rho c_p \dot V_{vent}$ (0.5 air changes per hour). Independent of the radiator.
2. **Steady state:** $UA = (\dot Q_{rad} + \dot Q_{int})/(T_{in} - T_{out})$ over window-closed, near-steady hours.
3. **Dynamic output-error fit** on 5-min data: choose UA, C and $\dot V_{win}$ so the simulated $T_{in}$ matches the measured one (restarted every 24 h). Verified on synthetic data: recovers UA, C and $\dot V_{win}$ within about 1%.

Radiator rating: Chinese GB ratings use 95/70/18 °C ($\Delta T_n$ = 64.5 K); European EN 442 uses 75/65/20 °C ($\Delta T_n$ = 50 K). Use the one on the label.

No co-heating test with an electric heater in dorms (high-power appliances are banned).

## Scale-up to the campus

$$q_{season} = \frac{UA}{A_{floor}}\sum (T_{in} - T_{out})\,\Delta t$$

Degree-hours from Open-Meteo for the whole season (the fallback until fetched is about 59 500 K h). Compare with 0.30 GJ/m², then × 3×10⁶ m². A room with an outside wall loses more per m² than the campus average; say so.

## Window waste

$\dot Q_{win} = \rho c_p \dot V_{win} w (T_{in} - T_{out})$, with $\dot V_{win}$ from the dynamic fit. Sum it over the record and give it as a % of radiator heat. Compare with the 15–30% literature figure for unregulated heating.

## Alternatives (per GJ of room heat, two grid efficiencies)

Heat pump: Carnot heating COP for 45 °C supply and 0 °C outdoors = 318.15/45 = 7.1; a real COP of 3 is 42% of Carnot. Its advantage depends on the grid, so always show 40% and 60%. CHP: credit the electricity against the grid fuel it replaces.

# Hardware (for after the parts arrive)

See `hardware/bom.csv` (about ¥200–300). Installation:

- **Pipe probes:** tape the DS18B20 to bare pipe with thermal paste, then cover with insulation. Expect 1–2 K error; calibrate.
- **Room probe:** 1.1 m high, away from the radiator, window and sun. **Outdoor probe:** shaded, away from the wall.
- **Calibration:** all probes together in an ice bath (0 °C) and a warm bath next to a reference thermometer for 10 min. Offsets → `hardware/calibration.csv` and `hardware/sensor_map.csv`.
- **Never** touch valves or open radiators. Ask before placing anything in a shared room. Gloves for hot pipes.
- **Network:** campus Wi-Fi needs a login page, so use a phone hotspot with the laptop running Mosquitto and `firmware/logger.py`. NTP from ntp.aliyun.com.

# AI layer

1. **Digital twin** (`ai/twin_model.py`): physics twin (fitted UA, C, $\dot V_{win}$) vs a gradient-boosting model, both scored on held-out days. On synthetic data the ML model has lower error, because it learns the radiator formula from T_sup. Discuss why the physics model is still the one to trust for scale-up (it extrapolates and has physical meaning).
2. **Daily agent** (`ai/daily_agent.py`): writes a prompt with the day's aggregate data. It calls the API if a key is set; otherwise paste the prompt into Claude and save the JSON. It then recomputes the AI's window-waste number with physics and appends a row to `ai/validation_table.csv`.
3. **Validation table:** AI claim, physics value, difference, verdict and **your own reason**. Include at least one case where the AI was wrong.

# GitHub practice

- Commit little and often with clear messages; the history is your lab notebook.
- Issues as the task list; one milestone per phase of the schedule.
- Tags: `v0.1-model` (this week), `v0.5-data`, `v1.0-submission`.
- `python run_all.py` rebuilds everything from raw data; `python -m pytest -q` checks the numbers.
- Privacy: "Room A", no names, room numbers or faces.
- README first screen: one sentence, the exergy-chain figure, three numbers, links to report and video.

# Report outline (≤ 3 pages)

1. Introduction and question (1/3 page)
2. Methods (3/4 page): exergy chain, room model, three UA methods, scale-up, AI twin and validation
3. Results (1 page): exergy chain figure, UA table, window waste, campus totals, alternatives table
4. Discussion (1/2 page): uncertainty, one room vs campus, grid assumption, Q_n sensitivity, what the AI got right and wrong
5. Conclusions and recommendations (1/4 page) + references + AI statement + GitHub link

# Email to the heating section (修缮管理中心供暖科)

> 尊敬的修缮管理中心供暖科老师：
>
> 您好！我是化学工程系本科生（化43班）。我在《化工热力学》课程中（任课教师：卢滇楠老师）开展一个关于清华校园供暖系统能量与㶲（exergy）效率的课程研究项目。
>
> 如方便，想请教并申请以下汇总数据（仅用于课程学习，不涉及任何个人信息，结果可与贵科分享）：
> 1. 本供暖季或上一供暖季的天然气总耗量（或月度数据）；
> 2. 一次网与二次网的典型供回水温度和流量；
> 3. 锅炉的额定效率或实测效率。
>
> 如有任何数据不便提供，完全理解。非常感谢您和各位老师为清华供暖付出的辛勤工作！
>
> 此致
> 敬礼
>
> 赛默 · 化学工程系 · 2024080073 · [邮箱]

Tip: a request forwarded by Prof. Lu or the TA is more likely to be answered. If data arrive, put them in `heatex/constants.py` with the source.

# Risks and safety

| Risk | Mitigation |
|---|---|
| No data from the heating section | Project works without it (public data + own measurements) |
| Campus Wi-Fi blocks the ESP32 | Phone hotspot + laptop logger; serial output as a backup |
| Probe contact errors on pipes | Paste, insulation, ice-bath calibration, report ±1–2 K |
| Wrong radiator rating | Read the label; show the Q_n sensitivity; cross-check with method 1 |
| One room is not the campus | State it; give a range; compare with 0.30 GJ/m² |
| Time pressure before the final | Modelling done first; logging runs by itself; hard stop 20 Dec |
| Hot pipes (60–90 °C), dorm rules | Gloves; only USB-powered electronics; no heaters |

# Checklist

- [ ] Parts ordered; repo pushed; real deadline confirmed with TA
- [ ] Heating-section email sent
- [ ] Room A measured → `room.json`; weather fetched; `run_all.py` runs
- [ ] Probes calibrated; nodes installed; ≥ 10 days of data
- [ ] UA from three methods, with an agreement check
- [ ] Exergy chain, campus scale-up and alternatives with measured inputs
- [ ] Twin + daily agent; validation table with at least one AI error
- [ ] Report ≤ 3 pages; video ≤ 20 min; AI log complete; tag `v1.0`; submitted
