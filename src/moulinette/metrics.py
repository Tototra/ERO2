"""Métriques d'une réplication, calculées sur les agents dont le push tombe dans [warmup, horizon).

Les moyennes en temps (N1, N2, U1…) sont des intégrales exactes des fonctions en escalier
(calculées par le simulateur) ; les moyennes par agent (T, P_err…) sont calculées ici.
"""
from __future__ import annotations

import numpy as np

from .stats import gini, jain

DELIVERED, REFUSED, BLANK, GATE_REFUSED = 1, 2, 3, 4
QUANTILES = (50, 90, 95, 99)


def _tstats(T: np.ndarray, prefix: str) -> dict:
    if T.size == 0:
        return {f"{prefix}_mean": np.nan, f"{prefix}_var": np.nan,
                **{f"{prefix}_p{q}": np.nan for q in QUANTILES}}
    qs = np.percentile(T, QUANTILES)
    d = {f"{prefix}_mean": T.mean(), f"{prefix}_var": T.var(ddof=1) if T.size > 1 else np.nan}
    d.update({f"{prefix}_p{q}": v for q, v in zip(QUANTILES, qs)})
    return d


def replication_metrics(tops: dict, cfg, integrals: dict) -> dict:
    tp = tops["t_arval_queue"]
    st = tops["status"]
    obs = (~tops["is_retag"]) & (tp >= cfg.warmup) & (tp < cfg.horizon)
    n = int(obs.sum())
    deliv = obs & (st == DELIVERED)
    executed = obs & (st != REFUSED) & (st != GATE_REFUSED)
    T = (tops["t_depart_sys"] - tp)[deliv]
    m = {"n_obs": n, "lam_obs": n / (cfg.horizon - cfg.warmup)}
    m["p_err"] = (obs & (st == REFUSED)).sum() / n if n else np.nan
    m["p_gate"] = (obs & (st == GATE_REFUSED)).sum() / n if n else np.nan
    m["p_blank"] = (obs & (st == BLANK)).sum() / n if n else np.nan
    m["p_blank_exec"] = (obs & (st == BLANK)).sum() / executed.sum() if executed.sum() else np.nan
    m["p_delivered"] = deliv.sum() / n if n else np.nan
    m.update(_tstats(T, "T"))
    m["T_max"] = T.max() if T.size else np.nan
    # seuils UX (H14 : 5 min gênant, 15 min inacceptable) — proportion des pushs concernés
    for thr in (5, 15):
        m[f"p_T_gt{thr}"] = (T > thr).mean() if T.size else np.nan
    m["W_exec_mean"] = np.nanmean((tops["t_arval_srv_exec"] - tp)[executed]) if executed.any() else np.nan
    m["T1_mean"] = np.nanmean((tops["t_depart_exec"] - tp)[executed]) if executed.any() else np.nan
    m["T2_mean"] = np.mean((tops["t_depart_sys"] - tops["t_depart_exec"])[deliv]) if deliv.any() else np.nan
    se = tops["s_exec"]
    m["wasted_frac"] = se[obs & (st == BLANK)].sum() / se[executed].sum() if executed.any() else np.nan
    m["backup_rate"] = tops["backed"][executed].mean() if executed.any() else np.nan
    m["retries_per_job"] = tops["n_retry"][executed].mean() if executed.any() else np.nan
    retag_win = tops["is_retag"] & (tp >= cfg.warmup) & (tp < cfg.horizon)
    m["retag_frac"] = retag_win.sum() / n if n else np.nan
    m.update(integrals)

    pops = cfg.populations
    if len(pops) > 1:
        means, waits, slows = [], [], []
        for p, pop in enumerate(pops):
            o = obs & (tops["population"] == p)
            npop = int(o.sum())
            Tp = (tops["t_depart_sys"] - tp)[o & (st == DELIVERED)]
            nm = pop.name if not isinstance(pop, dict) else pop["name"]
            m[f"n_{nm}"] = npop
            m[f"T_mean_{nm}"] = Tp.mean() if Tp.size else np.nan
            m[f"T_p90_{nm}"] = np.percentile(Tp, 90) if Tp.size else np.nan
            m[f"T_var_{nm}"] = Tp.var(ddof=1) if Tp.size > 1 else np.nan
            Wp = (tops["t_arval_srv_exec"] - tp)[o & (st == DELIVERED)]
            m[f"W_mean_{nm}"] = Wp.mean() if Wp.size else np.nan
            # ralentissement = E[T]/E[S] (et non E[T/S] : E[1/S] est infini pour un service exponentiel)
            m[f"slowdown_{nm}"] = Tp.mean() / tops["s_exec"][o & (st == DELIVERED)].mean() if Tp.size else np.nan
            waits.append(m[f"W_mean_{nm}"])
            slows.append(m[f"slowdown_{nm}"])
            m[f"p_err_{nm}"] = (o & (st == REFUSED)).sum() / npop if npop else np.nan
            m[f"p_gate_{nm}"] = (o & (st == GATE_REFUSED)).sum() / npop if npop else np.nan
            m[f"p_refused_{nm}"] = m[f"p_err_{nm}"] + m[f"p_gate_{nm}"] if npop else np.nan
            means.append(m[f"T_mean_{nm}"])
        means = np.array(means)
        m["jain_T"] = jain(means) if np.all(np.isfinite(means)) else np.nan
        m["gini_T"] = gini(means) if np.all(np.isfinite(means)) else np.nan
        # équité au sens du CM : indices sur les temps moyens d'ATTENTE W_i par population
        waits = np.array(waits)
        ok = np.all(np.isfinite(waits)) and waits.sum() > 0
        m["jain_W"] = jain(waits) if ok else np.nan
        m["gini_W"] = gini(waits) if ok else np.nan
        # équité relative : chacun attend en proportion de la taille de son travail
        slows = np.array(slows)
        ok = np.all(np.isfinite(slows))
        m["jain_slowdown"] = jain(slows) if ok else np.nan
        m["gini_slowdown"] = gini(slows) if ok else np.nan
    return m
