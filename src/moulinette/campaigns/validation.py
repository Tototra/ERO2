"""Validation théorique (critère 2) + méthodologie statistique.

1. Tableau simulation vs théorie (IC 95 %) sur M/M/1, M/M/c, M/M/1/K, Erlang B, M/M/c/K,
   tandem de Jackson, tandem fini (CTMC exacte vs approximation), P-K, Cobham.
2. Exemple du CM (M/M/1 vs M/M/2) : un run trompeur vs B réplications appariées (CRN).
3. Warm-up (méthode graphique de Welch) et effet de l'horizon.
4. Nombre de réplications requis.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import theory as th
from ..experiment import run_scenarios, save_campaign
from ..models.tandem import Config, Population, simulate
from ..plots import errbar, plt, save
from ..stats import ci_mean, paired, required_reps, welch
from .common import C1, SIM, write_table

B = 200


def single(lam, mu, c, K=None, horizon=6000.0):
    return Config(populations=[Population("A", lam, mu)], K=c, mu_f=None,
                  k_s=None if K is None else K - c, horizon=horizon, warmup=horizon / 10)


def theory_cases():
    """(nom, config, {métrique simulée: valeur théorique}, modèle)."""
    cases = []
    for lam, mu, c in [(5, 6, 1), (5, 3, 2), (7.2, 1, 8), (7.2, 0.5, 16)]:
        t = th.mmck(lam, mu, c)
        cases.append((f"M/M/{c} λ={lam} μ={mu} (ρ={t['rho']:.2f})", single(lam, mu, c),
                      {"T_mean": t["W"], "W_exec_mean": t["Wq"], "N1": t["L"], "T_var": t["VarW"], "U1": t["U"]}, "Erlang C"))
    for lam, mu, c, K, lab in [(10, 30, 1, 3, "M/M/1/3 (TP)"), (8, 1, 6, 6, "M/M/6/6 Erlang B"),
                               (7.5, 0.5, 16, 26, "M/M/16/26 (station 1, k_s=10)")]:
        t = th.mmck(lam, mu, c, K)
        cases.append((lab, single(lam, mu, c, K), {"p_err": t["P_block"], "N1": t["L"], "T_mean": t["W"]}, "M/M/c/K"))
    j = th.tandem_jackson(C1["lam"], C1["K"], C1["mu_s"], C1["mu_f"])
    cases.append(("Tandem Jackson M/M/16→M/M/1 λ=6",
                  Config(populations=[Population("A", C1["lam"], C1["mu_s"])], K=C1["K"], mu_f=C1["mu_f"],
                         horizon=SIM["horizon"], warmup=SIM["warmup"]),
                  {"T_mean": j["W"], "T_var": j["VarW"], "T_p50": j["p50"], "T_p90": j["p90"],
                   "T_p99": j["p99"], "N1": j["L1"], "N2": j["L2"]}, "Burke/Jackson"))
    lam, ks, kf = 7.5, 10, 5
    ex = th.tandem_finite_ctmc(lam, C1["K"], C1["mu_s"], ks, C1["mu_f"], kf)
    cases.append((f"Tandem fini λ={lam} k_s={ks} k_f={kf}",
                  Config(populations=[Population("A", lam, C1["mu_s"])], K=C1["K"], mu_f=C1["mu_f"], k_s=ks, k_f=kf,
                         horizon=SIM["horizon"], warmup=SIM["warmup"]),
                  {"p_err": ex["P_err"], "p_blank": ex["P_blank"], "N1": ex["L1"], "N2": ex["L2"], "U2": ex["U2"]},
                  "CTMC exacte (n1,n2)"))
    lams, means = [0.5, 0.05], [0.6, 4.0]
    ES, ES2 = th.hyperexp_moments(lams, means)
    pk = th.pk_mg1(sum(lams), ES, ES2)
    two = [Population("I", lams[0], 1 / means[0]), Population("P", lams[1], 1 / means[1])]
    cases.append(("M/H2/1 (2 populations FIFO)", Config(populations=two, K=1, mu_f=None, horizon=60000, warmup=6000),
                  {"W_exec_mean": pk["Wq"], "T_mean": pk["W"]}, "Pollaczek-Khinchine"))
    pr = th.priority_mg1(lams, means, [2 * m * m for m in means], [0, 1])
    cases.append(("M/H2/1 priorité non préemptive I>P",
                  Config(populations=two, K=1, mu_f=None, discipline="priority", horizon=60000, warmup=6000),
                  {"T_mean_I": pr[0]["W"], "T_mean_P": pr[1]["W"]}, "Cobham"))
    return cases


def theory_table(run_dir_holder):
    cases = theory_cases()
    scen = {name: cfg for name, cfg, _, _ in cases}
    # graine distincte par cas : les tests de validation doivent être INDÉPENDANTS entre eux
    # (avec des CRN communs, un tirage malchanceux fait échouer tous les cas corrélés à la fois)
    raw = pd.concat([run_scenarios({n: c}, B, SIM["seed"] + 1000 * (k + 1)) for k, (n, c) in enumerate(scen.items())],
                    ignore_index=True)
    out = save_campaign("validation", raw, scen, B, SIM["seed"], {"part": "simu vs théorie"})
    rows = []
    for name, _, targets, model in cases:
        g = raw[raw.scenario == name]
        for k, v in targets.items():
            c = ci_mean(g[k])
            rows.append({"Modèle": name, "Référence": model, "Métrique": k, "Théorie": v,
                         "Simulation (IC 95 %)": f"{c.mean:.4g} ± {c.half:.2g}",
                         "Écart rel. (%)": 100 * (c.mean - v) / v if v else np.nan,
                         "IC ∋ théorie": "oui" if c.contains(v) else "NON", "z": (c.mean - v) / (c.s / np.sqrt(c.n))})
    tab = pd.DataFrame(rows)
    write_table(tab, out, "validation_theorie")
    # approximation de décomposition vs CTMC exacte vs simulation (tandem fini) sur une grille
    grid = []
    for lam in (6.0, 7.0, 7.5, 8.0, 9.0):
        for ks, kf in ((2, 1), (10, 5)):
            ex = th.tandem_finite_ctmc(lam, C1["K"], C1["mu_s"], ks, C1["mu_f"], kf)
            ap = th.tandem_finite_approx(lam, C1["K"], C1["mu_s"], ks, C1["mu_f"], kf)
            grid.append((lam, ks, kf, ex, ap))
    scen2 = {f"lam={lam} ks={ks} kf={kf}": Config(populations=[Population("A", lam, C1["mu_s"])], K=C1["K"],
                                                   mu_f=C1["mu_f"], k_s=ks, k_f=kf, horizon=SIM["horizon"],
                                                   warmup=SIM["warmup"]) for lam, ks, kf, _, _ in grid}
    raw2 = run_scenarios(scen2, B, SIM["seed"])
    rows = []
    for (lam, ks, kf, ex, ap), name in zip(grid, scen2):
        c = ci_mean(raw2[raw2.scenario == name]["p_blank"])
        rows.append({"λ": lam, "k_s": ks, "k_f": kf, "P_err exact": ex["P_err"], "P_blank CTMC exacte": ex["P_blank"],
                     "P_blank approx. M/M/1/(1+k_f)": ap["P_blank"],
                     "Erreur approx. (%)": 100 * (ap["P_blank"] - ex["P_blank"]) / ex["P_blank"],
                     "P_blank simulé (IC 95 %)": f"{c.mean:.4g} ± {c.half:.2g}", "IC ∋ exact": "oui" if c.contains(ex["P_blank"]) else "NON"})
    write_table(pd.DataFrame(rows), out, "validation_approx_tandem_fini")
    raw2.to_parquet(out / "raw_approx.parquet", index=False)
    run_dir_holder.append(out)
    return out, tab


def cm_example(out):
    """M/M/1 (μ=6) vs M/M/2 (μ=3), λ=5 : runs isolés courts vs B réplications appariées."""
    short = dict(horizon=20.0, warmup=0.0)  # ~100 agents comme dans le CM
    I = Config(populations=[Population("A", 5, 6)], K=1, mu_f=None, **short)
    II = Config(populations=[Population("A", 5, 3)], K=2, mu_f=None, **short)
    Bc = 200
    a = np.array([simulate(I, 0, b)["metrics"]["T_mean"] for b in range(Bc)])
    b_ = np.array([simulate(II, 0, b)["metrics"]["T_mean"] for b in range(Bc)])  # mêmes flux (CRN)
    # sans CRN (comme dans le CM) : II tiré avec une autre graine
    b_ind = np.array([simulate(II, 1, b)["metrics"]["T_mean"] for b in range(Bc)])
    wrong = np.mean(b_ind < a)
    pr, we = paired(a, b_), welch(a, b_ind)
    longI = Config(populations=[Population("A", 5, 6)], K=1, mu_f=None, horizon=2000, warmup=200)
    longII = Config(populations=[Population("A", 5, 3)], K=2, mu_f=None, horizon=2000, warmup=200)
    la = np.array([simulate(longI, 0, b)["metrics"]["T_mean"] for b in range(Bc)])
    lb = np.array([simulate(longII, 0, b)["metrics"]["T_mean"] for b in range(Bc)])
    prl = paired(la, lb)

    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    d = b_ind - a
    ax[0].hist(d, bins=40, color="#9db7e8")
    ax[0].axvline(0, color="k", lw=1)
    ax[0].axvline(12 / 11 - 1, color="#e0663a", lw=1.5, label="Δ théorique = 0,091")
    ax[0].set(title=f"200 paires de runs isolés indépendants (~100 agents)\n{100*wrong:.0f} % concluent à tort « II meilleure »",
              xlabel="Δ (min)", ylabel="nb de runs")
    ax[0].legend()
    labels = ["Welch\n(sans CRN)", "Apparié CRN\n(runs courts)", "Apparié CRN\n(runs longs)"]
    vals = [we, pr, prl]
    for k, v in enumerate(vals):
        ax[1].errorbar(k, v["diff"], yerr=v["half"], fmt="o", capsize=4, ms=6)
    ax[1].axhline(12 / 11 - 1, color="#e0663a", lw=1.2, ls="--", label="théorie")
    ax[1].axhline(0, color="k", lw=0.8)
    ax[1].set_xticks(range(3), labels)
    ax[1].set(title="IC 95 % de Δ = T_II − T_I (B = 200)", ylabel="Δ (min)")
    ax[1].legend()
    save(fig, out, "cm_exemple_mm1_mm2")
    rows = [{"Méthode": "Welch, runs courts indépendants", "Δ": we["diff"], "IC bas": we["lo"], "IC haut": we["hi"], "d Cohen": we["cohen_d"]},
            {"Méthode": "Apparié CRN, runs courts", "Δ": pr["diff"], "IC bas": pr["lo"], "IC haut": pr["hi"], "d Cohen": pr["cohen_d"]},
            {"Méthode": "Apparié CRN, runs longs (2000 min)", "Δ": prl["diff"], "IC bas": prl["lo"], "IC haut": prl["hi"], "d Cohen": prl["cohen_d"]}]
    write_table(pd.DataFrame(rows), out, "cm_exemple")
    return wrong


def warmup_study(out):
    """Méthode de Welch : T moyen par date d'arrivée, moyenné sur B réplications partant à vide."""
    rows = []
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    for k, lam in enumerate((6.0, 7.5)):
        cfg = Config(populations=[Population("A", lam, C1["mu_s"])], K=C1["K"], mu_f=C1["mu_f"], horizon=600, warmup=0)
        bins = np.arange(0, 601, 5.0)
        acc = np.zeros(bins.size - 1)
        for b in range(200):
            df = simulate(cfg, 7, b, agents=True)["agents"]
            idx = np.digitize(df.t_arval_queue, bins) - 1
            s = pd.Series(df.t_sojourn.to_numpy()).groupby(idx).mean()
            acc[s.index[s.index < acc.size]] += s[s.index < acc.size].to_numpy()
        acc /= 200
        mov = pd.Series(acc).rolling(5, center=True, min_periods=1).mean()
        theo = th.tandem_jackson(lam, C1["K"], C1["mu_s"], C1["mu_f"])["W"]
        ax[k].plot(bins[:-1], acc, color="#9db7e8", lw=0.8, label="moyenne sur 200 réplications")
        ax[k].plot(bins[:-1], mov, lw=1.6, label="moyenne glissante (25 min)")
        ax[k].axhline(theo, color="#e0663a", ls="--", label=f"théorie E[T] = {theo:.2f}")
        ax[k].axvline(SIM["warmup"], color="k", lw=0.8, ls=":", label=f"warm-up retenu {SIM['warmup']:.0f} min")
        ax[k].set(title=f"λ = {lam} (ρ = {lam / C1['mu_f']:.2f})", xlabel="date du push (min)", ylabel="T moyen (min)")
        ax[k].legend(fontsize=8)
        within = np.where(np.abs(mov - theo) / theo < 0.02)[0]
        rows.append({"λ": lam, "ρ max": lam / C1["mu_f"], "E[T] théorie": theo,
                     "date à partir de laquelle la moyenne glissante est à ±2 % (min)": bins[within[0]] if within.size else np.nan})
    save(fig, out, "warmup_welch")
    write_table(pd.DataFrame(rows), out, "warmup")


def horizon_and_reps(out):
    rows = []
    lam = 7.5
    hs = [250, 500, 1000, 3000, 6000]
    scen = {f"H={h}": Config(populations=[Population("A", lam, C1["mu_s"])], K=C1["K"], mu_f=C1["mu_f"],
                             horizon=float(h), warmup=min(SIM["warmup"], h / 5)) for h in hs}
    raw = run_scenarios(scen, B, SIM["seed"])
    theo = th.tandem_jackson(lam, C1["K"], C1["mu_s"], C1["mu_f"])["W"]
    for h, name in zip(hs, scen):
        c = ci_mean(raw[raw.scenario == name]["T_mean"])
        rows.append({"horizon (min)": h, "E[T] simulé": c.mean, "demi-largeur IC": c.half,
                     "écart à la théorie (%)": 100 * (c.mean - theo) / theo, "S (entre réplications)": c.s,
                     "B requis pour ±1 %": required_reps(c.s, 0.01 * theo)})
    write_table(pd.DataFrame(rows), out, "horizon_reps")
    raw.to_parquet(out / "raw_horizon.parquet", index=False)
    # demi-largeur vs B (décroissance en 1/√B)
    g = raw[raw.scenario == f"H={int(SIM['horizon'])}"]["T_mean"].to_numpy()
    Bs = np.arange(5, B + 1, 5)
    fig, ax = plt.subplots(figsize=(5, 3.4))
    ax.plot(Bs, [ci_mean(g[:b]).half for b in Bs], "o-", ms=3, label="demi-largeur observée")
    s = g.std(ddof=1)
    ax.plot(Bs, 1.98 * s / np.sqrt(Bs), "--", label="t·S/√B")
    ax.axhline(0.01 * theo, color="#e0663a", ls=":", label="cible ±1 % de E[T]")
    ax.set(xlabel="nombre de réplications B", ylabel="demi-largeur IC 95 % (min)",
           title=f"Précision vs B (λ = {lam}, horizon {SIM['horizon']:.0f} min)")
    ax.legend()
    save(fig, out, "precision_vs_B")


def main():
    holder = []
    out, tab = theory_table(holder)
    wrong = cm_example(out)
    warmup_study(out)
    horizon_and_reps(out)
    n_ok = (tab["IC ∋ théorie"] == "oui").sum()
    print(f"validation : {n_ok}/{len(tab)} IC 95 % contiennent la théorie ; exemple CM : {100*wrong:.0f} % de runs trompeurs")


if __name__ == "__main__":
    main()
