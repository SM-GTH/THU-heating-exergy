# AI-use disclosure

Course rules (Lecture 0): transparency, verification, privacy, human judgement.
One row per use. Keep prompts/outputs in `ai/prompts/` and `ai/responses/` (daily agent) or summarise here.

| Date | Tool | Purpose | Prompt (or summary) | Key output | What I changed | How I checked it |
|---|---|---|---|---|---|---|
| 2026-11-15 | Claude | Topic anyalsis and project plan | Gave a big-scale thermo project on the whole campus that estimates energy usage on campus from a Thermodynamics perspctive; then a full plan | Exergy-audit analysis, first estimates (~4 % exergy efficiency, ~42 Mm³ gas), plan | Chose scope with Prof. Lu in the one-on-one | Recomputed the estimates by hand (see `tests/test_core.py`) |
| 2026-12-03 | Claude | Repository scaffold and analysis code | Asked for all modelling that does not need the ESP32 to pretest the models | `heatex/` library, scripts 01–05, twin, daily agent, firmware draft | TODO: note your own edits | Unit tests against hand calculations; synthetic recovery test (fit returns known UA, C, V_win) |
| | | | | | | |

## Things the AI got wrong (keep adding)
| Date | What | How I found it |
|---|---|---|
| 2026-11-15 | First estimate of overall exergy efficiency 5–7 %, corrected to ~4 % after including network losses and gas exergy (1.04 × LHV) | Recalculated the chain |
| 2026-12-03 | Plain regression on dT/dt under-estimated C by ~20 % and window flow by ~55 % on synthetic data | Synthetic test with known true values (`analysis/01`) → switched to output-error fit |
