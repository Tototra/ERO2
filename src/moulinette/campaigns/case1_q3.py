"""Cas 1 Q3 — back-up des résultats avant la station 2.

Stratégies (cf. hypothèses H7-H10) :
  - « retry »    : un résultat sauvegardé qui trouve la file front pleine re-tente après Exp(θ) ;
  - « overflow » : il est placé dans un stockage persistant FIFO, réinjecté dès qu'une place se libère ;
  - systématique (p = 1) vs aléatoire (chaque résultat sauvegardé avec probabilité p) ;
  - coût : écriture Exp(backup_mean) sur le chemin critique, stockage éventuellement borné.
Questions : effet sur P_blank, problèmes, intérêt de l'aléatoire, E[T] et variance empirique (IC).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import theory as th
from ..plots import COLORS, errbar, plt, save
from ..stats import bootstrap_ci, ci_mean, cohen_label, pareto_mask, paired
from .common import C1, UX, campaign, case1_cfg, write_table

LAM = C1["lam_rush"]
KS, KF = C1["k_s"], C1["k_f"]
PS = [0.0, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0]


def cfg(**kw):
    base = dict(lam=LAM, k_s=KS, k_f=KF, backup_mean=C1["backup_mean"], retry_mean=C1["retry_mean"])
    base.update(kw)
    return case1_cfg(**base)


def main_strategies():
    scen = {"sans back-up": case1_cfg(lam=LAM, k_s=KS, k_f=KF)}
    for mode in ("retry", "overflow"):
        for p in PS[1:]:
            scen[f"{mode} p={p}"] = cfg(backup=mode, backup_p=p)
    for cap in (5, 20, 100):
        scen[f"overflow p=1 stockage={cap}"] = cfg(backup="overflow", storage_cap=cap)
    for th_ in (0.05, 2.0):
        scen[f"retry p=1 délai={th_}"] = cfg(backup="retry", retry_mean=th_)
    scen["overflow p=1 sans coût IO"] = cfg(backup="overflow", backup_mean=0.0)
    raw, summ, out = campaign("case1_q3", scen, meta={"part": "stratégies de back-up", "lam": LAM, "k_s": KS, "k_f": KF})

    base = raw[raw.scenario == "sans back-up"].set_index("rep")
    rows = []
    for name in scen:
        g = raw[raw.scenario == name].set_index("rep")
        r = {"stratégie": name}
        for k, lab in (("p_blank", "P_blank"), ("T_mean", "E[T]"), ("T_var", "Var(T)"), ("T_p95", "p95"), ("T_p99", "p99"),
                       ("backup_rate", "taux de back-up (IO)"), ("retries_per_job", "re-tentatives/job"),
                       ("Norb", "stockage moyen"), ("max_orb", "stockage max"), ("p_T_gt15", "P(T>15)")):
            c = ci_mean(g[k])
            r[lab] = c.mean
            if k in ("p_blank", "T_mean", "T_var"):
                r[f"±{lab}"] = c.half
        if name != "sans back-up":
            d = paired(base["T_mean"], g["T_mean"])
            r["ΔE[T] vs sans (IC95)"] = f"{d['diff']:+.3f} [{d['lo']:+.3f}; {d['hi']:+.3f}]"
            r["d Cohen"] = f"{d['cohen_d']:.2f} ({cohen_label(d['cohen_d'])})"
        rows.append(r)
    tab = pd.DataFrame(rows)
    write_table(tab, out, "case1_q3_strategies")

    # P_blank et coût vs p (aléatoire), pour retry et overflow
    fig, ax = plt.subplots(1, 3, figsize=(14, 3.8))
    p0 = ci_mean(raw[raw.scenario == "sans back-up"].p_blank).mean
    for i, mode in enumerate(("retry", "overflow")):
        names = ["sans back-up"] + [f"{mode} p={p}" for p in PS[1:]]
        cs = [ci_mean(raw[raw.scenario == n].p_blank) for n in names]
        errbar(ax[0], PS, [c.mean for c in cs], [c.half for c in cs], label=f"{mode} simulé", color=COLORS[i])
        ct = [ci_mean(raw[raw.scenario == n].T_mean) for n in names]
        errbar(ax[1], PS, [c.mean for c in ct], [c.half for c in ct], label=f"{mode}", color=COLORS[i])
        cv = [ci_mean(raw[raw.scenario == n].T_var) for n in names]
        errbar(ax[2], PS, [c.mean for c in cv], [c.half for c in cv], label=f"{mode}", color=COLORS[i])
    ax[0].plot(PS, [(1 - p) * p0 for p in PS], "k:", label="(1 − p)·P_blank(sans)")
    ax[0].set(xlabel="probabilité de back-up p", ylabel="P_blank", title=f"Pages blanches (λ = {LAM}, k_s = {KS}, k_f = {KF})")
    ax[0].legend(fontsize=8)
    ax[1].set(xlabel="p", ylabel="E[T] des livrés (min)", title="Temps de séjour moyen (IC 95 %)")
    ax[1].legend(fontsize=8)
    jk = th.tandem_jackson(LAM, C1["K"], C1["mu_s"], C1["mu_f"])
    ax[2].axhline(jk["VarW"], color="#e0663a", ls="--", lw=1, label=f"Var Jackson (files ∞) = {jk['VarW']:.1f}")
    ax[2].set(xlabel="p", ylabel="Var(T) empirique (min²)", title="Variance empirique (IC 95 %)")
    ax[2].legend(fontsize=8)
    save(fig, out, "case1_q3_vs_p")

    # E[T], variance : IC Student sur la moyenne des variances par réplication + bootstrap
    rows = []
    for name in ("sans back-up", "retry p=1.0", "overflow p=1.0", "retry p=0.5", "overflow p=0.5"):
        g = raw[raw.scenario == name]
        cm, cv = ci_mean(g.T_mean), ci_mean(g.T_var)
        _, blo, bhi = bootstrap_ci(g.T_var.to_numpy(), seed=1)
        rows.append({"stratégie": name, "E[T] (min)": cm.mean, "IC95 E[T]": f"[{cm.lo:.3f}; {cm.hi:.3f}]",
                     "Var(T) (min²)": cv.mean, "IC95 Student Var": f"[{cv.lo:.3f}; {cv.hi:.3f}]",
                     "IC95 bootstrap Var": f"[{blo:.3f}; {bhi:.3f}]", "écart-type (min)": np.sqrt(cv.mean)})
    rows.append({"stratégie": f"théorie Jackson files infinies λ={LAM}", "E[T] (min)": jk["W"], "Var(T) (min²)": jk["VarW"],
                 "écart-type (min)": np.sqrt(jk["VarW"])})
    j6 = th.tandem_jackson(C1["lam"], C1["K"], C1["mu_s"], C1["mu_f"])
    rows.append({"stratégie": f"théorie Jackson files infinies λ={C1['lam']}", "E[T] (min)": j6["W"], "Var(T) (min²)": j6["VarW"],
                 "écart-type (min)": np.sqrt(j6["VarW"])})
    write_table(pd.DataFrame(rows), out, "case1_q3_variance")

    # front de Pareto : P_blank, p95(T), coût IO
    crit = tab[["P_blank", "p95", "taux de back-up (IO)"]].to_numpy()
    mask = pareto_mask(crit)
    tab["Pareto"] = mask
    write_table(tab[["stratégie", "P_blank", "p95", "taux de back-up (IO)", "stockage max", "Pareto"]], out, "case1_q3_pareto")
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    sc = ax.scatter(tab["p95"], tab["P_blank"] + 1e-5, c=tab["taux de back-up (IO)"], cmap="viridis", s=40, edgecolor="k", lw=0.4)
    for _, r in tab[mask].iterrows():
        ax.annotate(r["stratégie"], (r["p95"], r["P_blank"] + 1e-5), fontsize=6.5, xytext=(4, 2), textcoords="offset points")
    fig.colorbar(sc, label="proportion de résultats sauvegardés (coût IO)")
    ax.set(yscale="log", xlabel="p95(T) des livrés (min)", ylabel="P_blank (+1e-5)",
           title="Front de Pareto des stratégies (annotées : non dominées)")
    save(fig, out, "case1_q3_pareto")
    return out


def load_sweep():
    """Le back-up ne crée pas de capacité : avec λ ≥ μ_f, le stockage croît sans limite."""
    lams = [6, 7, 7.5, 7.8, 8.2, 9]
    scen = {}
    for l in lams:
        scen[f"sans lam={l}"] = case1_cfg(lam=l, k_s=KS, k_f=KF)
        scen[f"overflow lam={l}"] = cfg(lam=l, backup="overflow")
        scen[f"retry lam={l}"] = cfg(lam=l, backup="retry")
    raw, summ, out = campaign("case1_q3_charge", scen, B=100, meta={"part": "back-up vs charge"})
    fig, ax = plt.subplots(1, 3, figsize=(14, 3.6))
    for i, s in enumerate(("sans", "retry", "overflow")):
        for k, key in enumerate(("p_blank", "T_mean", "max_orb")):
            if s == "sans" and key == "max_orb":
                continue
            cs = [ci_mean(raw[raw.scenario == f"{s} lam={l}"][key]) for l in lams]
            errbar(ax[k], lams, [c.mean for c in cs], [c.half for c in cs], label=s, color=COLORS[i])
    for a in ax:
        a.axvline(C1["mu_f"], color="#999", lw=0.8, ls="--")
        a.legend(fontsize=8)
        a.set_xlabel("λ (tags/min)")
    ax[0].set(ylabel="P_blank", title="Pages blanches")
    ax[1].set(ylabel="E[T] livrés (min)", yscale="log", title="Temps de séjour (échelle log)")
    ax[2].set(ylabel="résultats en stockage (max)", yscale="log", title="Saturation du stockage de back-up")
    save(fig, out, "case1_q3_charge")
    rows = []
    for l in lams:
        r = {"λ": l}
        for s in ("sans", "retry", "overflow"):
            g = raw[raw.scenario == f"{s} lam={l}"]
            r[f"P_blank {s}"] = g.p_blank.mean()
            r[f"E[T] {s}"] = g.T_mean.mean()
        r["stockage max overflow"] = raw[raw.scenario == f"overflow lam={l}"].max_orb.mean()
        r["re-tentatives/job retry"] = raw[raw.scenario == f"retry lam={l}"].retries_per_job.mean()
        rows.append(r)
    write_table(pd.DataFrame(rows), out, "case1_q3_charge")


if __name__ == "__main__":
    main_strategies()
    load_sweep()
