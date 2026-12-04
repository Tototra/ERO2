"""Cas 1 Q2 — files finies k_s (exécution) et k_f (front) : refus (message d'erreur) et pages blanches.

Station 1 = M/M/K/(K+k_s) exacte ; station 2 ≈ M/M/1/(1+k_f) de taux λ(1−P_err) (approximation :
la sortie d'une file finie n'est pas poissonnienne) ; tandem exact par CTMC (n1, n2).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import theory as th
from ..plots import COLORS, errbar, plt, save
from ..stats import ci_mean
from .common import C1, UX, campaign, case1_cfg, write_table

KS = [0, 1, 2, 5, 10, 20, 40]
KF = [0, 1, 2, 5, 10, 20, 40]
LAM_R = C1["lam_rush"]


def heat(ax, M, xs, ys, title, fmt="{:.1%}", vmax=None):
    im = ax.imshow(M, origin="lower", cmap="magma_r", aspect="auto", vmin=0, vmax=vmax)
    ax.set_xticks(range(len(xs)), xs)
    ax.set_yticks(range(len(ys)), ys)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M[i, j]
            ax.text(j, i, fmt.format(v), ha="center", va="center", fontsize=6.5,
                    color="white" if v > 0.55 * (vmax or np.nanmax(M)) else "black")
    ax.set_title(title)
    return im


def grid_buffers():
    scen = {f"ks={a} kf={b}": case1_cfg(lam=LAM_R, k_s=a, k_f=b) for a in KS for b in KF}
    raw, summ, out = campaign("case1_q2_buffers", scen, B=50, meta={"part": "grille k_s × k_f", "lam": LAM_R})
    Perr, Pbl, ET, P90, Wst = (np.zeros((len(KS), len(KF))) for _ in range(5))
    rows = []
    for i, a in enumerate(KS):
        for j, b in enumerate(KF):
            g = raw[raw.scenario == f"ks={a} kf={b}"]
            ex = th.tandem_finite_ctmc(LAM_R, C1["K"], C1["mu_s"], a, C1["mu_f"], b)
            Perr[i, j], Pbl[i, j] = g.p_err.mean(), g.p_blank.mean()
            ET[i, j], P90[i, j], Wst[i, j] = g.T_mean.mean(), g.T_p90.mean(), g.wasted_frac.mean()
            ce, cb = ci_mean(g.p_err), ci_mean(g.p_blank)
            rows.append({"k_s": a, "k_f": b, "P_err simulé": ce.mean, "±": ce.half, "P_err exact": ex["P_err"],
                         "P_blank simulé": cb.mean, "± ": cb.half, "P_blank exact": ex["P_blank"],
                         "E[T] livrés": g.T_mean.mean(), "p90(T)": g.T_p90.mean(), "travail gaspillé": g.wasted_frac.mean()})
    write_table(pd.DataFrame(rows), out, "case1_q2_grille_buffers")
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
    heat(ax[0], Perr, KF, KS, f"P_err (tag refusé) — λ = {LAM_R}")
    heat(ax[1], Pbl, KF, KS, "P_blank (page blanche)")
    heat(ax[2], ET, KF, KS, "E[T] des résultats livrés (min)", fmt="{:.2f}")
    for a in ax:
        a.set(xlabel="k_f (places d'attente front)", ylabel="k_s (places d'attente exécution)")
    save(fig, out, "case1_q2_heatmaps_buffers")
    return out


def grid_load():
    Ks = [12, 14, 16, 20, 24]
    lams = [4, 5, 6, 7, 7.5, 8, 9, 10]
    ks, kf = C1["k_s"], C1["k_f"]
    scen = {f"K={k} lam={l}": case1_cfg(lam=l, K=k, k_s=ks, k_f=kf) for k in Ks for l in lams}
    raw, summ, out = campaign("case1_q2_charge", scen, B=50, meta={"part": "grille K × λ", "k_s": ks, "k_f": kf})
    Perr, Pbl = np.zeros((len(Ks), len(lams))), np.zeros((len(Ks), len(lams)))
    for i, k in enumerate(Ks):
        for j, l in enumerate(lams):
            g = raw[raw.scenario == f"K={k} lam={l}"]
            Perr[i, j], Pbl[i, j] = g.p_err.mean(), g.p_blank.mean()
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    heat(ax[0], Perr, lams, Ks, f"P_err, k_s = {ks}, k_f = {kf}")
    heat(ax[1], Pbl, lams, Ks, "P_blank")
    for a in ax:
        a.set(xlabel="λ (tags/min)", ylabel="K")
    save(fig, out, "case1_q2_heatmaps_charge")
    return out


def curves():
    ks, kf = C1["k_s"], C1["k_f"]
    lams = [4, 5, 6, 6.5, 7, 7.5, 8, 8.5, 9, 10, 12]
    scen = {f"lam={l}": case1_cfg(lam=l, k_s=ks, k_f=kf) for l in lams}
    kfs = [0, 2, 5, 10, 20, 40, 80]
    for b in kfs:
        scen[f"kf={b}"] = case1_cfg(lam=LAM_R, k_s=ks, k_f=b)
    raw, summ, out = campaign("case1_q2", scen, meta={"part": "courbes vs λ et compromis k_f", "k_s": ks, "k_f": kf})
    fig, ax = plt.subplots(1, 3, figsize=(14, 3.8))
    for key, lab, col in (("p_err", "P_err", COLORS[0]), ("p_blank", "P_blank", COLORS[1]), ("wasted_frac", "travail gaspillé", COLORS[3])):
        cs = [ci_mean(raw[raw.scenario == f"lam={l}"][key]) for l in lams]
        errbar(ax[0], lams, [c.mean for c in cs], [c.half for c in cs], label=f"{lab} simulé", color=col)
    lg = np.linspace(4, 12, 60)
    ex = [th.tandem_finite_ctmc(x, C1["K"], C1["mu_s"], ks, C1["mu_f"], kf) for x in lg]
    ap = [th.tandem_finite_approx(x, C1["K"], C1["mu_s"], ks, C1["mu_f"], kf) for x in lg]
    ax[0].plot(lg, [e["P_err"] for e in ex], color=COLORS[0], lw=0.8, ls="--", label="P_err exact M/M/K/(K+k_s)")
    ax[0].plot(lg, [e["P_blank"] for e in ex], color=COLORS[1], lw=0.8, ls="--", label="P_blank CTMC exacte")
    ax[0].plot(lg, [a["P_blank"] for a in ap], color="k", lw=0.8, ls=":", label="P_blank approx. M/M/1/(1+k_f)")
    ax[0].axvline(C1["mu_f"], color="#999", lw=0.8)
    ax[0].set(xlabel="λ (tags/min)", ylabel="proportion", title=f"Refus vs charge (k_s = {ks}, k_f = {kf})")
    ax[0].legend(fontsize=7)
    cs = [ci_mean(raw[raw.scenario == f"lam={l}"]["T_mean"]) for l in lams]
    errbar(ax[1], lams, [c.mean for c in cs], [c.half for c in cs], label="E[T] livrés simulé")
    cs = [ci_mean(raw[raw.scenario == f"lam={l}"]["T_p90"]) for l in lams]
    errbar(ax[1], lams, [c.mean for c in cs], [c.half for c in cs], label="p90(T) simulé")
    ax[1].plot(lg, [e["W"] for e in ex], "k:", lw=0.8, label="W1 + W2 (CTMC, Little)")
    ax[1].axhline(UX["annoying_min"], color="#e0663a", lw=0.8, ls="--", label=f"seuil « gênant » {UX['annoying_min']:.0f} min (H14)")
    ax[1].set(xlabel="λ (tags/min)", ylabel="min", title="Temps de séjour borné par les buffers")
    ax[1].legend(fontsize=7)
    pb = [ci_mean(raw[raw.scenario == f"kf={b}"]["p_blank"]) for b in kfs]
    t2 = [ci_mean(raw[raw.scenario == f"kf={b}"]["T_p90"]) for b in kfs]
    ax[2].errorbar([c.mean for c in t2], [c.mean for c in pb], xerr=[c.half for c in t2], yerr=[c.half for c in pb], fmt="o-", capsize=2)
    for b, x, y in zip(kfs, t2, pb):
        ax[2].annotate(f"k_f={b}", (x.mean, y.mean), textcoords="offset points", xytext=(4, 4), fontsize=7)
    ax[2].set(yscale="log", xlabel="p90(T) des livrés (min)", ylabel="P_blank",
              title=f"Compromis k_f : pages blanches vs attente (λ = {LAM_R})")
    save(fig, out, "case1_q2_courbes")
    rows = []
    for b in kfs:
        g = raw[raw.scenario == f"kf={b}"]
        rows.append({"k_f": b, "P_blank": ci_mean(g.p_blank).mean, "±": ci_mean(g.p_blank).half,
                     "E[T]": ci_mean(g.T_mean).mean, "p90(T)": ci_mean(g.T_p90).mean, "p99(T)": ci_mean(g.T_p99).mean,
                     "travail gaspillé": ci_mean(g.wasted_frac).mean})
    write_table(pd.DataFrame(rows), out, "case1_q2_compromis_kf")
    return out


def dimensioning(out):
    """Plus petits buffers respectant P_err ≤ 1 % et P_blank ≤ 0,1 % (CTMC exacte, validée par simulation)."""
    rows = []
    for lam in (6.0, 7.0, LAM_R, 7.8):
        for K in (16, 20):
            ks = next((a for a in range(0, 200) if th.mmck(lam, C1["mu_s"], K, K + a)["P_block"] <= UX["p_err_max"]), None)
            kf = next((b for b in range(0, 400)
                       if th.tandem_finite_ctmc(lam, K, C1["mu_s"], ks, C1["mu_f"], b)["P_blank"] <= UX["p_blank_max"]), None)
            ex = th.tandem_finite_ctmc(lam, K, C1["mu_s"], ks, C1["mu_f"], kf)
            rows.append({"λ": lam, "K": K, "ρ1": lam / (K * C1["mu_s"]), "ρ2": lam / C1["mu_f"], "k_s min": ks, "k_f min": kf,
                         "P_err": ex["P_err"], "P_blank": ex["P_blank"], "W1+W2 (min)": ex["W"],
                         "attente front max ≈ k_f/μ_f (min)": kf / C1["mu_f"]})
    tab = pd.DataFrame(rows)
    # vérification par simulation des configurations recommandées
    scen = {f"lam={r['λ']} K={r['K']}": case1_cfg(lam=r["λ"], K=int(r["K"]), k_s=int(r["k_s min"]), k_f=int(r["k_f min"]))
            for _, r in tab.iterrows()}
    raw, _, out2 = campaign("case1_q2_dimensionnement", scen, meta={"part": "vérification du dimensionnement"})
    tab["P_err simulé"] = [ci_mean(raw[raw.scenario == n].p_err).mean for n in scen]
    tab["P_blank simulé"] = [ci_mean(raw[raw.scenario == n].p_blank).mean for n in scen]
    tab["± IC95 P_blank"] = [ci_mean(raw[raw.scenario == n].p_blank).half for n in scen]
    tab["p90(T) simulé"] = [ci_mean(raw[raw.scenario == n].T_p90).mean for n in scen]
    write_table(tab, out2, "case1_q2_dimensionnement")


if __name__ == "__main__":
    grid_buffers()
    grid_load()
    out = curves()
    dimensioning(out)
