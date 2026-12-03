"""Daily AI agent: summarise one day, ask an AI model for anomalies and waste, then CHECK it.

Steps
  1. Build a summary of the day (aggregates only - no personal data).
  2. Write the prompt to ai/prompts/YYYY-MM-DD.txt
  3a. If ANTHROPIC_API_KEY is set and `pip install anthropic` is done: call the API.
  3b. Otherwise: paste the prompt into Claude yourself and save the JSON reply as
      ai/responses/YYYY-MM-DD.json   (this manual route is fine and still counts).
  4. Re-compute the AI's numeric claim with the physics model and append a row to
     ai/validation_table.csv  (accepted / corrected / rejected).

Run:  python ai/daily_agent.py 2026-12-08
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from heatex import io, room  # noqa: E402

PROMPT = """You are an energy analyst. Below is a one-day summary of a heated room on Tsinghua campus
(district hot-water radiator heating, Beijing winter). Hourly data are aggregates from my own sensors.

Room parameters (fitted by me): UA = {UA:.1f} W/K, window ventilation when open = {Vwin:.3f} m3/s.
Air: rho = 1.2 kg/m3, cp = 1005 J/(kg K).

Hourly data (CSV: hour, T_in C, T_out C, T_sup C, T_ret C, window fraction open):
{table}

Return ONLY JSON with keys:
  "window_waste_kWh": number   (extra heat lost because the window was open, show it is rho*cp*V*w*(T_in-T_out) summed),
  "anomalies": list of short strings (e.g. window left open, radiator cold, overheating > 24 C),
  "recommendation": one sentence.
"""


def summarise(day: str):
    cfg_sum = json.loads((ROOT / "data" / "processed" / "02_UA_summary.json").read_text())
    h, source = io.load_dataset("1h")
    d = h[h.index.strftime("%Y-%m-%d") == day]
    if d.empty:
        raise SystemExit(f"no data for {day} (source: {source}); days available: "
                         f"{sorted(set(h.index.strftime('%Y-%m-%d')))[:5]} ...")
    tab = d.round(2).assign(hour=d.index.hour)[["hour", "T_in", "T_out", "T_sup", "T_ret", "window"]]
    return d, tab, cfg_sum, source


def main(day: str):
    d, tab, p, source = summarise(day)
    prompt = PROMPT.format(UA=p["UA_m3"], Vwin=p["V_win_m3_s"], table=tab.to_csv(index=False))
    (ROOT / "ai" / "prompts").mkdir(exist_ok=True)
    (ROOT / "ai" / "responses").mkdir(exist_ok=True)
    (ROOT / "ai" / "prompts" / f"{day}.txt").write_text(prompt)
    resp_file = ROOT / "ai" / "responses" / f"{day}.json"

    if not resp_file.exists() and os.environ.get("ANTHROPIC_API_KEY"):
        import anthropic
        msg = anthropic.Anthropic().messages.create(
            model=os.environ.get("AGENT_MODEL", "claude-sonnet-5-5"), max_tokens=800,
            messages=[{"role": "user", "content": prompt}])
        text = msg.content[0].text
        resp_file.write_text(text[text.find("{"): text.rfind("}") + 1])
    if not resp_file.exists():
        print(f"Prompt saved to ai/prompts/{day}.txt. Paste it into Claude, save the JSON reply to "
              f"ai/responses/{day}.json, then run this again.")
        return

    ai = json.loads(resp_file.read_text())
    physics = room.window_waste(d, p["V_win_m3_s"])["E_win_kWh"]
    claim = float(ai.get("window_waste_kWh", float("nan")))
    diff = claim - physics
    rel = abs(diff) / max(physics, 0.05)
    verdict = "accepted" if rel <= 0.10 else ("corrected" if rel <= 0.5 else "rejected")
    row = {"date": day, "data_source": source, "claim": "window_waste_kWh", "ai_value": round(claim, 3),
           "physics_value": round(physics, 3), "difference": round(diff, 3), "verdict": verdict,
           "reason": "auto: |diff| <=10% accept, <=50% correct, else reject. EDIT this with your own explanation.",
           "ai_anomalies": "; ".join(ai.get("anomalies", []))}
    vt = ROOT / "ai" / "validation_table.csv"
    pd.DataFrame([row]).to_csv(vt, mode="a", header=not vt.exists() or vt.stat().st_size == 0, index=False)
    print(json.dumps(row, indent=2))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else pd.Timestamp.now(tz="Asia/Shanghai").strftime("%Y-%m-%d"))
