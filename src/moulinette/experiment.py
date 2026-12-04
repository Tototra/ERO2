"""Campagnes versionnées : scénarios × B réplications (parallèles), CRN entre scénarios.

Chaque campagne écrit results/<campagne>/<horodatage>_<githash>/ :
  config.yaml (paramètres, seeds, B, version du code), raw.parquet (1 ligne = 1 réplication
  × 1 scénario, toutes les métriques), summary.csv (moyenne, IC 95 % Student, quantiles).
Rien n'est écrasé : un nouveau run crée un nouveau dossier.
"""
from __future__ import annotations

import datetime as dt
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .models.tandem import Config, simulate
from .stats import ci_mean

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results"


def git_hash() -> str:
    try:
        h = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "src"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        return (h or "nogit") + ("-dirty" if dirty else "")
    except OSError:
        return "nogit"


def _worker(args):
    name, cfg_dict, seed, reps = args
    cfg = Config.from_dict(cfg_dict)
    rows = []
    for b in reps:
        m = simulate(cfg, seed, b)["metrics"]
        m["scenario"], m["rep"] = name, b
        rows.append(m)
    return rows


def run_scenarios(scenarios: dict[str, Config], B: int, seed: int = 2027, n_jobs: int | None = None,
                  chunk: int = 10) -> pd.DataFrame:
    """Lance B réplications de chaque scénario. La réplication b utilise les mêmes flux (CRN)."""
    tasks = [(name, cfg.to_dict(), seed, list(range(s, min(s + chunk, B))))
             for name, cfg in scenarios.items() for s in range(0, B, chunk)]
    n_jobs = n_jobs or max(1, (os.cpu_count() or 2) - 1)
    rows = []
    with ProcessPoolExecutor(n_jobs) as ex:
        for r in ex.map(_worker, tasks):
            rows.extend(r)
    df = pd.DataFrame(rows)
    order = {n: i for i, n in enumerate(scenarios)}
    return df.sort_values(["scenario", "rep"], key=lambda s: s.map(order) if s.name == "scenario" else s).reset_index(drop=True)


def summarize(raw: pd.DataFrame, by: str = "scenario", level: float = 0.95) -> pd.DataFrame:
    rows = []
    num = [c for c in raw.columns if c not in (by, "rep") and pd.api.types.is_numeric_dtype(raw[c])]
    for key, g in raw.groupby(by, sort=False):
        for c in num:
            x = g[c].to_numpy(float)
            if not np.isfinite(x).any():
                continue
            ci = ci_mean(x, level)
            rows.append({by: key, "metric": c, "mean": ci.mean, "half": ci.half, "lo": ci.lo, "hi": ci.hi,
                         "sd": ci.s, "n": ci.n, "q05": np.nanquantile(x, 0.05), "q50": np.nanquantile(x, 0.5),
                         "q95": np.nanquantile(x, 0.95)})
    return pd.DataFrame(rows)


def wide(summary: pd.DataFrame, metrics, by: str = "scenario") -> pd.DataFrame:
    s = summary[summary.metric.isin(metrics)]
    m = s.pivot(index=by, columns="metric", values="mean")
    h = s.pivot(index=by, columns="metric", values="half").add_suffix("_half")
    return m.join(h).loc[s[by].unique()]


def save_campaign(name: str, raw: pd.DataFrame, scenarios: dict[str, Config] | None, B: int, seed: int,
                  meta: dict | None = None) -> Path:
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out = RESULTS / name / f"{stamp}_{git_hash()}"
    out.mkdir(parents=True, exist_ok=False)
    conf = {"campaign": name, "date": stamp, "git": git_hash(), "B": B, "seed": seed,
            "crn": "SeedSequence([seed, rep]).spawn(streams) — mêmes flux pour tous les scénarios",
            "meta": meta or {}, "scenarios": {k: v.to_dict() for k, v in (scenarios or {}).items()}}
    with open(out / "config.yaml", "w") as f:
        yaml.safe_dump(_plain(conf), f, allow_unicode=True, sort_keys=False)
    raw.to_parquet(out / "raw.parquet", index=False)
    summarize(raw).to_csv(out / "summary.csv", index=False)
    return out


def latest(name: str) -> Path:
    runs = sorted((RESULTS / name).glob("*_*"))
    if not runs:
        raise FileNotFoundError(f"aucune campagne {name} : lancer `make {name}`")
    return runs[-1]


def _plain(x):
    if isinstance(x, dict):
        return {str(k): _plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_plain(v) for v in x]
    if isinstance(x, (np.floating, np.integer)):
        return x.item()
    return x
