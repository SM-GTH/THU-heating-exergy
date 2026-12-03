"""Shared setup for the analysis scripts: paths, figure style, source stamp."""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
FIG = ROOT / "docs" / "figures"
PROC = ROOT / "data" / "processed"
FIG.mkdir(parents=True, exist_ok=True)
PROC.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({"figure.dpi": 130, "savefig.dpi": 200, "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False})


def stamp(fig, source: str):
    """Mark figures made from synthetic data so they never go into the report by mistake."""
    if source != "real":
        fig.text(0.99, 0.01, "SYNTHETIC TEST DATA - not a result", ha="right", va="bottom",
                 color="crimson", fontsize=8, alpha=0.8)


def save(fig, name: str):
    fig.tight_layout()
    fig.savefig(FIG / f"{name}.png")
    print(f"figure -> docs/figures/{name}.png")
