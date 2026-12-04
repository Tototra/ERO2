"""Cas 2 Q2 — barrage périodique pour les ING : fermé t_b, ouvert t_b/2 (cycle 1,5·t_b).

Hypothèse clé H12 : pendant la fermeture, un tag ING est soit REFUSÉ (« loss »), soit RETENU puis
libéré à l'ouverture (« hold », rafale). Les deux sont étudiés, comparés à FIFO sans barrage par
différences appariées (CRN : mêmes pushs, mêmes durées) + d de Cohen ; balayage de t_b.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..models.tandem import simulate
from ..plots import COLORS, errbar, plt, save
from ..stats import ci_mean, cohen_label, paired
from .common import C2, SIM, campaign, case2_cfg, write_table

TBS = [5.0, 10.0, 20.0, 30.0, 60.0, 120.0]
KEYS = [("T_mean_ING", "E[T] ING"), ("T_mean_PREPA", "E[T] PREPA"), ("T_mean", "E[T] global (livrés)"),
        ("T_p90_ING", "p90 ING"), ("T_p90_PREPA", "p90 PREPA"), ("p_refused_ING", "refus ING"), ("jain_W", "Jain(W)")]


def main():
    scen = {"FIFO sans barrage": case2_cfg()}
    for mode in ("loss", "hold"):
        for tb in TBS:
            scen[f"{mode} t_b={tb:g}"] = case2_cfg(gate={"pop": 0, "t_b": tb, "mode": mode})
    raw, summ, out = campaign("case2_q2", scen, meta={"part": "barrage t_b / t_b/2"})
    base = raw[raw.scenario == "FIFO sans barrage"].set_index("rep")

    rows = []
    for name in scen:
        g = raw[raw.scenario == name].set_index("rep")
        r = {"scénario": name}
        for k, lab in KEYS:
            c = ci_mean(g[k])
            r[lab] = f"{c.mean:.3g} ± {c.half:.2g}"
        rows.append(r)
    write_table(pd.DataFrame(rows), out, "case2_q2_scenarios")

    rows = []
    for name in [n for n in scen if n != "FIFO sans barrage"]:
        g = raw[raw.scenario == name].set_index("rep")
        for k, lab in KEYS[:3] + KEYS[3:5]:
            d = paired(base[k], g[k])
            rows.append({"scénario": name, "métrique": lab, "Δ vs FIFO": d["diff"], "IC95 bas": d["lo"], "IC95 haut": d["hi"],
                         "significatif": "oui" if d["significant"] else "non",
                         "d Cohen": d["cohen_d"], "effet": cohen_label(d["cohen_d"])})
    tab = pd.DataFrame(rows)
    write_table(tab[tab.scénario.isin(["loss t_b=30", "hold t_b=30", "loss t_b=5", "hold t_b=5"])], out, "case2_q2_apparie")
    tab.to_csv(out / "case2_q2_apparie_complet.csv", index=False)

    fig, ax = plt.subplots(1, 3, figsize=(14, 3.8))
    for i, mode in enumerate(("loss", "hold")):
        for j, (k, lab) in enumerate((("T_mean_ING", "ING"), ("T_mean_PREPA", "PREPA"))):
            cs = [ci_mean(raw[raw.scenario == f"{mode} t_b={tb:g}"][k]) for tb in TBS]
            errbar(ax[j], TBS, [c.mean for c in cs], [c.half for c in cs], label=f"barrage {mode}", color=COLORS[i])
        cs = [ci_mean(raw[raw.scenario == f"{mode} t_b={tb:g}"]["p_refused_ING"]) for tb in TBS]
        errbar(ax[2], TBS, [c.mean for c in cs], [c.half for c in cs], label=f"barrage {mode}", color=COLORS[i])
    for j, (k, lab) in enumerate((("T_mean_ING", "ING"), ("T_mean_PREPA", "PREPA"))):
        c = ci_mean(base[k])
        ax[j].axhspan(c.lo, c.hi, color="#999", alpha=0.3)
        ax[j].axhline(c.mean, color="k", lw=1, label="FIFO sans barrage")
        ax[j].set(xscale="log", xlabel="t_b (min)", ylabel="E[T] (min)", title=f"Temps de séjour {lab}")
        ax[j].legend(fontsize=8)
    ax[1].set_yscale("log")
    ax[0].plot(TBS, [ci_mean(base["T_mean_ING"]).mean + tb / 3 for tb in TBS], "k:", lw=0.8, label="FIFO + t_b/3 (rétention moyenne)")
    ax[0].legend(fontsize=8)
    ax[2].set(xscale="log", xlabel="t_b (min)", ylabel="proportion de tags ING refusés", title="Refus ING (message d'erreur)")
    ax[2].legend(fontsize=8)
    save(fig, out, "case2_q2_barrage")

    # dynamique : le barrage qui se vide (rafale à l'ouverture), mode hold, t_b = 30
    cfg = case2_cfg(gate={"pop": 0, "t_b": 30.0, "mode": "hold"}, horizon=600.0, warmup=0.0)
    tr = simulate(cfg, SIM["seed"], 0, trace=True)["trace"]
    tr0 = simulate(case2_cfg(horizon=600.0, warmup=0.0), SIM["seed"], 0, trace=True)["trace"]
    fig, ax = plt.subplots(figsize=(10, 3.2))
    ax.step(tr0["t"], tr0["N1"], where="post", lw=0.7, color="#999", label="FIFO sans barrage")
    ax.step(tr["t"], tr["N1"], where="post", lw=0.9, color=COLORS[1], label="barrage « hold » t_b = 30 min")
    for c0 in np.arange(0, 600, 45):
        ax.axvspan(c0, c0 + 30, color="#2a6fdb", alpha=0.06)
    ax.set(xlim=(0, 600), xlabel="t (min) — bandes bleues : barrage fermé pour les ING", ylabel="agents en station d'exécution",
           title="Effet « barrage qui se vide » : rafale de tags ING à chaque ouverture")
    ax.legend(fontsize=8)
    save(fig, out, "case2_q2_dynamique")


if __name__ == "__main__":
    main()
