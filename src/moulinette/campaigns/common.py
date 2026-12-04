"""Paramètres partagés et aides des campagnes."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from ..experiment import ROOT, run_scenarios, save_campaign, summarize
from ..models.tandem import Config, Population

TABLES = ROOT / "rapport" / "tables"


def params() -> dict:
    """config/base.yaml, surchargé par config/parametres_terrain.yaml s'il existe (vraies réponses)."""
    p = yaml.safe_load(open(ROOT / "config" / "base.yaml"))
    terrain = ROOT / "config" / "parametres_terrain.yaml"
    if terrain.exists():
        t = yaml.safe_load(open(terrain)) or {}
        for sec, vals in (t.get("overrides") or {}).items():
            p.setdefault(sec, {}).update(vals)
    return p


P = params()
SIM = P["simulation"]
C1 = P["case1"]
C2 = P["case2"]
UX = P["ux"]


def case1_cfg(**kw) -> Config:
    lam = kw.pop("lam", C1["lam"])
    mu_s = kw.pop("mu_s", C1["mu_s"])
    base = dict(populations=[Population("ALL", lam, mu_s)], K=C1["K"], mu_f=C1["mu_f"],
                horizon=SIM["horizon"], warmup=SIM["warmup"])
    base.update(kw)
    return Config(**base)


def case2_pops(lam_I=None, lam_P=None, s_I=None, s_P=None):
    return [Population("ING", lam_I if lam_I is not None else C2["ING"]["lam"], 1 / (s_I or C2["ING"]["mean_service"])),
            Population("PREPA", lam_P if lam_P is not None else C2["PREPA"]["lam"], 1 / (s_P or C2["PREPA"]["mean_service"]))]


def case2_cfg(**kw) -> Config:
    pops = kw.pop("populations", None) or case2_pops()
    base = dict(populations=pops, K=C2["K"], mu_f=C2["mu_f"], horizon=SIM["horizon"], warmup=SIM["warmup"])
    base.update(kw)
    return Config(**base)


def campaign(name: str, scenarios: dict[str, Config], B: int | None = None, meta=None, seed=None):
    B = B or SIM["B"]
    seed = seed if seed is not None else SIM["seed"]
    raw = run_scenarios(scenarios, B, seed)
    out = save_campaign(name, raw, scenarios, B, seed, meta)
    print(f"[{name}] {len(scenarios)} scénarios × B={B} -> {out.relative_to(ROOT)}")
    return raw, summarize(raw), out


def write_table(df: pd.DataFrame, run_dir: Path, name: str, floatfmt=".4g") -> str:
    md = df.to_markdown(index=False, floatfmt=floatfmt)
    (Path(run_dir) / f"{name}.md").write_text(md + "\n")
    TABLES.mkdir(parents=True, exist_ok=True)
    (TABLES / f"{name}.md").write_text(md + "\n")
    df.to_csv(Path(run_dir) / f"{name}.csv", index=False)
    df.to_csv(TABLES / f"{name}.csv", index=False)  # lu par moulinette.report pour le rapport
    return md


def fmt_ci(mean, half, digits=3):
    if not np.isfinite(mean):
        return "—"
    return f"{mean:.{digits}g} ± {half:.2g}"
