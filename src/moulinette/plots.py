"""Figures homogènes : style commun, sauvegarde dans la campagne ET dans rapport/figures/."""
from __future__ import annotations

import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .experiment import ROOT  # noqa: E402

FIG_DIR = ROOT / "rapport" / "figures"
COLORS = ["#2a6fdb", "#e0663a", "#2e9e5b", "#8b5cc4", "#c9a227", "#5f6b7a", "#d14d8b"]

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 160, "font.size": 10, "axes.titlesize": 11,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.alpha": 0.25, "axes.prop_cycle": matplotlib.cycler(color=COLORS), "legend.frameon": False,
})


def save(fig, run_dir: Path, name: str) -> Path:
    fig.tight_layout()
    p = Path(run_dir) / f"{name}.png"
    fig.savefig(p, bbox_inches="tight")
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy(p, FIG_DIR / p.name)
    plt.close(fig)
    return p


def errbar(ax, x, mean, half, label=None, **kw):
    return ax.errorbar(x, mean, yerr=half, fmt="o-", ms=3.5, capsize=2.5, lw=1.2, label=label, **kw)
