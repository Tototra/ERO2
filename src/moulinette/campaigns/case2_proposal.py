"""Cas 2 — proposition d'un meilleur système d'attente et analyse multicritère.

Candidats : FIFO, barrages (Q2), priorité ING (règle cμ / jobs courts d'abord), priorité PREPA,
priorité avec vieillissement (bonus Δ min pour les ING, anti-famine PREPA), round-robin entre
populations, serveurs dédiés (partition K_I + K_P), SJF oracle (borne), ajout de serveurs (coût).
Critères (tous à minimiser) : E[T] ING, E[T] PREPA, p90 PREPA, refus, inéquité (Gini sur W), coût K.
Frontière de Pareto, scores pondérés par profil d'acteur, sensibilité aux poids (Dirichlet).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..plots import COLORS, errbar, plt, save
from ..stats import ci_mean, cohen_label, paired, pareto_mask, weighted_score
from .common import C2, campaign, case2_cfg, write_table

DELTAS = [0.5, 1.0, 2.0, 5.0, 10.0, 20.0]
CRIT = [("T_mean", "E[T] par tag"), ("T_mean_PREPA", "E[T] PREPA"), ("T_p90_PREPA", "p90 PREPA"),
        ("p_refused", "refus"), ("gini_slowdown", "Gini(ralentissement)"), ("K", "coût K")]
# seuils d'admissibilité (méthode des seuils du CM) — HYPOTHESE H16
MAX_REFUS = 0.01          # un refus massif de tags n'est pas acceptable (UX, H14)
MAX_PREPA_DEGRADATION = 1.25  # anti-famine : E[T] PREPA ≤ 1,25 × FIFO
# ordre des poids : E[T] par tag, E[T] PREPA, p90 PREPA, refus, Gini(ralentissement), coût K
PROFILES = {
    "étudiants": [0.35, 0.2, 0.15, 0.1, 0.1, 0.1],
    "équité pédagogique": [0.15, 0.2, 0.15, 0.1, 0.35, 0.05],
    "infra (coût)": [0.2, 0.1, 0.05, 0.1, 0.05, 0.5],
    "équilibré": [1 / 6] * 6,
}


def scenarios():
    K = C2["K"]
    s = {"FIFO (référence)": case2_cfg(),
         "barrage loss t_b=5": case2_cfg(gate={"pop": 0, "t_b": 5.0, "mode": "loss"}),
         "barrage hold t_b=5": case2_cfg(gate={"pop": 0, "t_b": 5.0, "mode": "hold"}),
         "priorité ING (cμ)": case2_cfg(discipline="priority", priority_order=(0, 1)),
         "priorité PREPA": case2_cfg(discipline="priority", priority_order=(1, 0)),
         "round-robin ING/PREPA": case2_cfg(discipline="rr")}
    for d in DELTAS:
        s[f"vieillissement Δ={d:g}"] = case2_cfg(discipline="aging", aging_bonus=(d, 0.0))
    s["dédiés 6+4"] = case2_cfg(discipline="dedicated", partition=(6, 4))
    for ki in (6, 7, 8):
        s[f"dédiés {ki}+{12 - ki} (K=12)"] = case2_cfg(K=12, discipline="dedicated", partition=(ki, 12 - ki))
    s["SJF oracle"] = case2_cfg(discipline="sjf")
    s["FIFO K=11"] = case2_cfg(K=K + 1)
    s["FIFO K=12"] = case2_cfg(K=K + 2)
    s["vieillissement Δ=5 K=11"] = case2_cfg(K=K + 1, discipline="aging", aging_bonus=(5.0, 0.0))
    return s


def main():
    scen = scenarios()
    raw, summ, out = campaign("case2_proposal", scen, meta={"part": "propositions + multicritère"})
    raw["K"] = raw.scenario.map({n: (sum(c.partition) if c.partition else c.K) for n, c in scen.items()})
    raw["p_refused"] = raw[["p_err", "p_gate"]].sum(axis=1)
    raw.to_parquet(out / "raw_enrichi.parquet", index=False)
    base = raw[raw.scenario == "FIFO (référence)"].set_index("rep")

    rows = []
    for name in scen:
        g = raw[raw.scenario == name].set_index("rep")
        r = {"candidat": name}
        for k, lab in CRIT + [("T_mean_ING", "E[T] ING"), ("T_p90_ING", "p90 ING"), ("gini_W", "Gini(W)"),
                              ("slowdown_ING", "ralentissement ING"), ("slowdown_PREPA", "ralentissement PREPA")]:
            r[lab] = g[k].mean()
            if k in ("T_mean_ING", "T_mean_PREPA"):
                r[f"±{lab}"] = ci_mean(g[k]).half
        for k, lab in (("T_mean", "par tag"), ("T_mean_PREPA", "PREPA")):
            if name != "FIFO (référence)":
                d = paired(base[k], g[k])
                r[f"Δ{lab} vs FIFO"] = f"{d['diff']:+.2f} [{d['lo']:+.2f}; {d['hi']:+.2f}] d={d['cohen_d']:.1f}"
        rows.append(r)
    tab = pd.DataFrame(rows)
    fifo = tab.set_index("candidat").loc["FIFO (référence)"]
    stable = ((tab["refus"] <= MAX_REFUS) & (tab["E[T] PREPA"] <= MAX_PREPA_DEGRADATION * fifo["E[T] PREPA"])
              & ~tab.candidat.str.contains("oracle"))  # SJF oracle : borne non implémentable (durées inconnues)
    tab["admissible"] = stable
    X = tab[[lab for _, lab in CRIT]].to_numpy(float)
    mask = np.zeros(len(tab), bool)
    mask[stable.to_numpy()] = pareto_mask(X[stable.to_numpy()])
    tab["Pareto"] = mask
    for prof, w in PROFILES.items():
        sc = np.full(len(tab), np.nan)
        sc[stable.to_numpy()] = weighted_score(X[stable.to_numpy()], w)
        tab[f"score {prof}"] = sc
    write_table(tab, out, "case2_proposal_candidats")
    short = tab[["candidat", "E[T] par tag", "E[T] ING", "E[T] PREPA", "p90 PREPA", "refus", "Gini(ralentissement)",
                 "Gini(W)", "coût K", "admissible", "Pareto"]
                + [f"score {p}" for p in PROFILES]]
    write_table(short, out, "case2_proposal_multicritere", floatfmt=".3g")

    # sensibilité aux poids : fréquence de 1re place sur 20 000 vecteurs de Dirichlet
    rng = np.random.default_rng(0)
    W = rng.dirichlet(np.ones(len(CRIT)), 20000)
    Xs = X[stable.to_numpy()]
    names = tab.candidat[stable].to_numpy()
    lo, hi = Xs.min(0), Xs.max(0)
    Z = (Xs - lo) / np.where(hi > lo, hi - lo, 1)
    winners = names[np.argmin(Z @ W.T, axis=0)]
    freq = pd.Series(winners).value_counts(normalize=True).rename_axis("candidat").reset_index(name="part des 1res places")
    # variante : équité mesurée par Gini sur les attentes W (définition du CM) au lieu du ralentissement
    Xw = Xs.copy()
    Xw[:, 4] = tab.loc[stable, "Gini(W)"].to_numpy(float)
    lo2, hi2 = Xw.min(0), Xw.max(0)
    Z2 = (Xw - lo2) / np.where(hi2 > lo2, hi2 - lo2, 1)
    w2 = pd.Series(names[np.argmin(Z2 @ W.T, axis=0)]).value_counts(normalize=True)
    freq["part des 1res places si équité = Gini(W)"] = freq.candidat.map(w2).fillna(0)
    for c in set(w2.index) - set(freq.candidat):
        freq.loc[len(freq)] = [c, 0.0, w2[c]]
    write_table(freq, out, "case2_proposal_sensibilite_poids")

    # figures : vieillissement Δ + nuage multicritère
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    xs = [0.0] + DELTAS + [40.0]
    names_d = ["FIFO (référence)"] + [f"vieillissement Δ={d:g}" for d in DELTAS] + ["priorité ING (cμ)"]
    for i, (k, lab) in enumerate((("T_mean_ING", "E[T] ING"), ("T_mean_PREPA", "E[T] PREPA"), ("T_p90_PREPA", "p90 PREPA"),
                                  ("T_mean", "E[T] par tag"))):
        cs = [ci_mean(raw[raw.scenario == n][k]) for n in names_d]
        errbar(ax[0], xs, [c.mean for c in cs], [c.half for c in cs], label=lab, color=COLORS[i])
    ax[0].set_xscale("symlog", linthresh=0.5)
    ax[0].set_xticks(xs, ["0\nFIFO"] + [f"{d:g}" for d in DELTAS] + ["∞\npriorité"])
    ax[0].set(xlabel="bonus de vieillissement Δ accordé aux ING (min)", ylabel="min",
              title="Priorité avec vieillissement : de FIFO (Δ=0) à la priorité stricte (Δ=∞)")
    ax[0].legend(fontsize=8)
    st = tab[tab["E[T] PREPA"] < 15]
    sc = ax[1].scatter(st["E[T] ING"], st["E[T] PREPA"], c=st["coût K"], cmap="viridis", s=45 + 400 * st["refus"],
                       edgecolor=np.where(st["Pareto"], "k", "none"), lw=1.2,
                       marker="o")
    ax[1].axhline(MAX_PREPA_DEGRADATION * fifo["E[T] PREPA"], color="#e0663a", ls="--", lw=0.8, label="seuil anti-famine PREPA")
    ax[1].legend(fontsize=7, loc="upper right")
    for _, r in st.iterrows():
        ax[1].annotate(r["candidat"], (r["E[T] ING"], r["E[T] PREPA"]), fontsize=6.5, xytext=(3, 3), textcoords="offset points")
    fig.colorbar(sc, ax=ax[1], label="coût K (serveurs)")
    ax[1].set(xlabel="E[T] ING (min)", ylabel="E[T] PREPA (min)", xscale="log",
              title="Candidats (contour noir = Pareto parmi admissibles ; taille ∝ refus)")
    save(fig, out, "case2_proposal")

    fig, ax = plt.subplots(figsize=(7, 3.4))
    ax.barh(freq.candidat[::-1], freq["part des 1res places"][::-1], color=COLORS[0])
    ax.set(xlabel="part des 20 000 jeux de poids (Dirichlet) où le candidat est classé 1er",
           title="Robustesse du classement aux poids des critères")
    save(fig, out, "case2_proposal_poids")


if __name__ == "__main__":
    main()
