"""Outils statistiques du CM « Simulation, benchmarking et démarche statistique ».

IC de Student, différence de Welch (réplications indépendantes) ou appariée (CRN),
d de Cohen, bootstrap, nombre de réplications requis, Pareto, score pondéré, Jain, Gini.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import stats as sps


@dataclass
class CI:
    mean: float
    half: float
    lo: float
    hi: float
    s: float
    n: int

    def contains(self, v: float) -> bool:
        return self.lo <= v <= self.hi

    def __str__(self) -> str:
        return f"{self.mean:.4g} ± {self.half:.2g}"


def ci_mean(x, level: float = 0.95) -> CI:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = x.size
    m = x.mean() if n else np.nan
    s = x.std(ddof=1) if n > 1 else np.nan
    h = sps.t.ppf(0.5 + level / 2, n - 1) * s / np.sqrt(n) if n > 1 else np.nan
    return CI(m, h, m - h, m + h, s, n)


def paired(x, y, level: float = 0.95) -> dict:
    """Différence appariée D_b = y_b - x_b (mêmes CRN). d de Cohen avec s_p du cours."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    c = ci_mean(y - x, level)
    return {"diff": c.mean, "lo": c.lo, "hi": c.hi, "half": c.half,
            "significant": not (c.lo <= 0 <= c.hi), "cohen_d": cohen_d(x, y), "n": c.n}


def welch(x, y, level: float = 0.95) -> dict:
    """Différence ȳ - x̄ entre réplications indépendantes (Welch-Satterthwaite)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    x, y = x[np.isfinite(x)], y[np.isfinite(y)]
    v1, v2 = x.var(ddof=1) / x.size, y.var(ddof=1) / y.size
    se = np.sqrt(v1 + v2)
    nu = (v1 + v2) ** 2 / (v1 ** 2 / (x.size - 1) + v2 ** 2 / (y.size - 1))
    d = y.mean() - x.mean()
    h = sps.t.ppf(0.5 + level / 2, nu) * se
    return {"diff": d, "lo": d - h, "hi": d + h, "half": h, "nu": nu,
            "significant": not (d - h <= 0 <= d + h), "cohen_d": cohen_d(x, y)}


def cohen_d(x, y) -> float:
    x, y = np.asarray(x, float), np.asarray(y, float)
    sp = np.sqrt((np.nanvar(x, ddof=1) + np.nanvar(y, ddof=1)) / 2)
    return (np.nanmean(y) - np.nanmean(x)) / sp if sp > 0 else (0.0 if np.nanmean(y) == np.nanmean(x) else np.inf)


def cohen_label(d: float) -> str:
    a = abs(d)
    return "négligeable" if a < 0.2 else "faible" if a < 0.5 else "moyen" if a < 0.8 else "important"


def bootstrap_ci(x, stat=np.mean, B: int = 2000, level: float = 0.95, seed: int = 0) -> tuple[float, float, float]:
    """IC bootstrap percentile d'une statistique quelconque (ex. variance)."""
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, x.size, (B, x.size))
    boots = np.apply_along_axis(stat, 1, x[idx])
    a = (1 - level) / 2
    return float(stat(x)), float(np.quantile(boots, a)), float(np.quantile(boots, 1 - a))


def required_reps(s: float, eps: float, level: float = 0.95, b_pilot: int = 30) -> int:
    """B ≈ (t·S/ε)² pour une demi-largeur d'IC ≤ ε (S estimé sur un pilote)."""
    t = sps.t.ppf(0.5 + level / 2, b_pilot - 1)
    return int(np.ceil((t * s / eps) ** 2))


def pareto_mask(X) -> np.ndarray:
    """Masque des solutions non dominées (toutes les colonnes à minimiser)."""
    X = np.asarray(X, float)
    n = X.shape[0]
    keep = np.ones(n, bool)
    for i in range(n):
        dominated = np.all(X <= X[i], axis=1) & np.any(X < X[i], axis=1)
        if dominated.any():
            keep[i] = False
    return keep


def weighted_score(X, weights, maximize=None) -> np.ndarray:
    """Normalisation min-max puis Σ w_j z_ij ; score faible = préférable."""
    X = np.asarray(X, float)
    w = np.asarray(weights, float)
    w = w / w.sum()
    lo, hi = X.min(0), X.max(0)
    span = np.where(hi > lo, hi - lo, 1.0)
    Z = (X - lo) / span
    if maximize is not None:
        mx = np.asarray(maximize, bool)
        Z[:, mx] = 1 - Z[:, mx]
    return Z @ w


def jain(v) -> float:
    v = np.asarray(v, float)
    return float(v.sum() ** 2 / (v.size * (v ** 2).sum()))


def gini(v) -> float:
    v = np.asarray(v, float)
    return float(np.abs(v[:, None] - v[None, :]).sum() / (2 * v.size ** 2 * v.mean()))
