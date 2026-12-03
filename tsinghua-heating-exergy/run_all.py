"""Rebuild every table and figure from the raw data (or synthetic data if no raw data yet).

    python run_all.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
steps = sorted((ROOT / "analysis").glob("0*.py")) + [ROOT / "ai" / "twin_model.py"]
for s in steps:
    print(f"\n######## {s.relative_to(ROOT)}")
    subprocess.run([sys.executable, s.name], cwd=s.parent, check=True)
print("\nDone. Tables: data/processed/   Figures: docs/figures/")
