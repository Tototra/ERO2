"""Cas 2 Q1 — Atelier C : ING (arrivées fréquentes, service court) + PREPA (rares, service long), FIFO commun.

Effet de la variabilité du service (mélange = hyperexponentielle) : comparaison au système
« homogène » de même charge (service exponentiel de même moyenne), à Pollaczek-Khinchine (c = 1)
et à l'approximation d'Allen-Cunneen pour M/G/c : Wq ≈ Wq(M/M/c) · (1 + C_s²)/2.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import theory as th
from ..models.tandem import Population, simulate
from ..plots import COLORS, errbar, plt, save
from ..stats import ci_mean, welch
from .common import C2, SIM, campaign, case2_cfg, case2_pops, write_table

LI, SI = C2["ING"]["lam"], C2["ING"]["mean_service"]
LP, SP = C2["PREPA"]["lam"], C2["PREPA"]["mean_service"]
K = C2["K"]


def allen_cunneen(lams, means, c):
    ES, ES2 = th.hyperexp_moments(lams, means)
    lam = sum(lams)
    cs2 = (ES2 - ES ** 2) / ES ** 2
    return th.mmck(lam, 1 / ES, c)["Wq"] * (1 + cs2) / 2, cs2, ES


def main():
    lam = LI + LP
    ES, ES2 = th.hyperexp_moments([LI, LP], [SI, SP])
    scen = {"FIFO 2 populations": case2_cfg(),
            "homogène (même charge, service Exp)": case2_cfg(populations=[Population("ALL", lam, 1 / ES)])}
    # sensibilité : durée PREPA s_P à charge totale constante (ρ1 = 0,85)
    load = LI * SI + LP * SP
    for sp in (1.0, 2.0, 4.0, 7.0, 10.0, 14.0, 20.0):
        lp = (load - LI * SI) / sp
        scen[f"s_P={sp}"] = case2_cfg(populations=case2_pops(lam_P=lp, s_P=sp))
    # sensibilité au rapport des flux à charge constante
    for share in (0.2, 0.41, 0.6, 0.8):  # part de la charge apportée par PREPA
        lp = share * load / SP
        li = (1 - share) * load / SI
        scen[f"part PREPA={share}"] = case2_cfg(populations=case2_pops(lam_I=li, lam_P=lp))
    raw, summ, out = campaign("case2_q1", scen, meta={"part": "2 populations FIFO + sensibilités"})

    g = raw[raw.scenario == "FIFO 2 populations"]
    h = raw[raw.scenario == "homogène (même charge, service Exp)"]
    rows = []
    for k, lab in (("T_mean_ING", "E[T] ING"), ("T_mean_PREPA", "E[T] PREPA"), ("T_mean", "E[T] global"),
                   ("T_p90_ING", "p90 ING"), ("T_p90_PREPA", "p90 PREPA"), ("W_mean_ING", "attente W ING"),
                   ("W_mean_PREPA", "attente W PREPA"), ("slowdown_ING", "ralentissement E[T]/E[S] ING"),
                   ("slowdown_PREPA", "ralentissement E[T]/E[S] PREPA"), ("jain_T", "Jain sur T"), ("jain_W", "Jain sur W"),
                   ("U1", "utilisation exécution"), ("U2", "utilisation front")):
        c = ci_mean(g[k])
        rows.append({"métrique": lab, "moyenne": c.mean, "± IC95": c.half, "p5 entre réplications": g[k].quantile(0.05),
                     "p95 entre réplications": g[k].quantile(0.95)})
    write_table(pd.DataFrame(rows), out, "case2_q1_populations")

    ac, cs2, _ = allen_cunneen([LI, LP], [SI, SP], K)
    mm = th.mmck(lam, 1 / ES, K)["Wq"]
    w = welch(h.W_exec_mean, g.W_exec_mean)
    cg, ch = ci_mean(g.W_exec_mean), ci_mean(h.W_exec_mean)
    write_table(pd.DataFrame([
        {"système": "homogène M/M/10 (simulé)", "attente station 1 W (min)": ch.mean, "± IC95": ch.half, "théorie": mm, "C_s²": 1.0},
        {"système": "mélange ING+PREPA FIFO (simulé)", "attente station 1 W (min)": cg.mean, "± IC95": cg.half,
         "théorie": ac, "C_s²": cs2},
        {"système": "différence (Welch) mélange − homogène", "attente station 1 W (min)": w["diff"], "± IC95": w["half"],
         "théorie": ac - mm, "C_s²": np.nan}]), out, "case2_q1_variabilite")

    # figures : distributions par population + sensibilité à s_P
    df = simulate(case2_cfg(horizon=20000.0), SIM["seed"], 0, agents=True)["agents"]
    d = df[(df.status == 1) & (df.t_arval_queue >= SIM["warmup"])]
    fig, ax = plt.subplots(1, 3, figsize=(14, 3.7))
    for p, nm in enumerate(("ING", "PREPA")):
        x = np.sort(d[d.population == p].t_sojourn.to_numpy())
        ax[0].plot(x, 1 - np.arange(1, x.size + 1) / x.size, color=COLORS[p], label=f"{nm} (T)")
        y = np.sort(d[d.population == p].t_waiting.to_numpy())
        ax[0].plot(y, 1 - np.arange(1, y.size + 1) / y.size, color=COLORS[p], ls=":", label=f"{nm} (attente W)")
    ax[0].set(yscale="log", ylim=(1e-3, 1), xlim=(0, 40), xlabel="t (min)", ylabel="P(X > t)",
              title="FIFO : même attente, séjours très différents")
    ax[0].legend(fontsize=8)
    sps_ = (1.0, 2.0, 4.0, 7.0, 10.0, 14.0, 20.0)
    cw = [ci_mean(raw[raw.scenario == f"s_P={s}"].W_exec_mean) for s in sps_]
    errbar(ax[1], sps_, [c.mean for c in cw], [c.half for c in cw], label="attente W simulée (les deux populations)")
    acs = [allen_cunneen([LI, (load - LI * SI) / s], [SI, s], K)[0] for s in sps_]
    ax[1].plot(sps_, acs, "--", label="Allen-Cunneen Wq(M/M/c)·(1+C_s²)/2")
    ax[1].set(xlabel="durée moyenne d'une moulinette PREPA s_P (min)", ylabel="attente moyenne (min)",
              title=f"Variabilité du service à charge constante ρ1 = {load / K:.2f}")
    ax[1].legend(fontsize=8)
    for k, key in enumerate(("T_mean_ING", "T_mean_PREPA")):
        cs = [ci_mean(raw[raw.scenario == f"s_P={s}"][key]) for s in sps_]
        errbar(ax[2], sps_, [c.mean / (SI if k == 0 else s) for c, s in zip(cs, sps_)],
               [c.half / (SI if k == 0 else s) for c, s in zip(cs, sps_)], label=f"ralentissement {key[7:]} = E[T]/s", color=COLORS[k])
    ax[2].set(xlabel="s_P (min)", ylabel="E[T] / durée de service", title="Les ING paient la variabilité apportée par les PREPA")
    ax[2].legend(fontsize=8)
    save(fig, out, "case2_q1_populations")
    rows = []
    for share in (0.2, 0.41, 0.6, 0.8):
        gg = raw[raw.scenario == f"part PREPA={share}"]
        rows.append({"part de la charge PREPA": share, "E[T] ING": gg.T_mean_ING.mean(), "E[T] PREPA": gg.T_mean_PREPA.mean(),
                     "attente W": gg.W_exec_mean.mean(), "± IC95 W": ci_mean(gg.W_exec_mean).half,
                     "C_s² du mélange": allen_cunneen([(1 - share) * load / SI, share * load / SP], [SI, SP], K)[1]})
    write_table(pd.DataFrame(rows), out, "case2_q1_part_prepa")


if __name__ == "__main__":
    main()
