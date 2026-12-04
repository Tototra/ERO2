"""Phase 5 — scénarios terrain et robustesse (critères 2 et 3).

S1 journée calme, S2 rush deadline (λ(t) non stationnaire), S3 Atelier C en pointe, S4 croissance
des effectifs (×1,5, ×2) ; sensibilité aux lois non exponentielles ; rétroaction humaine (re-tag des
étudiants impatients). Chaque scénario est joué sur la configuration actuelle ET sur les
configurations recommandées, pour qualifier le périmètre de validité des recommandations.
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .. import theory as th
from ..experiment import save_campaign
from ..models.tandem import Config, Population, simulate
from ..plots import COLORS, errbar, plt, save
from ..stats import ci_mean, paired
from .common import C1, C2, SIM, UX, campaign, case1_cfg, case2_cfg, case2_pops, write_table

# configurations du cas 1 comparées dans tous les scénarios
REC = dict(k_s=26, k_f=53, backup="overflow", backup_mean=C1["backup_mean"], storage_cap=200)
CONFIGS = {
    "actuelle (k_s=10, k_f=5)": dict(k_s=C1["k_s"], k_f=C1["k_f"]),
    "recommandée (k_s=26, k_f=53, back-up)": REC,
    "recommandée + front ×1,5": {**REC, "mu_f": 1.5 * C1["mu_f"]},
}


# ------------------------------------------------------------------ lois non exponentielles
def service_laws():  # noqa: D103
    scen = {}
    for law, cv in (("exp", 1.0), ("det", 0.0), ("lognorm", 0.5), ("lognorm", 2.0), ("lognorm", 3.0)):
        scen[f"{law} cv={cv:g}"] = case1_cfg(service_dist=law, service_cv=cv)
    raw, _, out = campaign("robustesse_lois", scen, meta={"part": "lois de service d'exécution non exponentielles"})
    j = th.tandem_jackson(C1["lam"], C1["K"], C1["mu_s"], C1["mu_f"])
    wq_exp = th.mmck(C1["lam"], C1["mu_s"], C1["K"])["Wq"]
    rows = []
    for name in scen:
        g = raw[raw.scenario == name]
        cv = float(name.split("cv=")[1])
        c, w, p = ci_mean(g.T_mean), ci_mean(g.W_exec_mean), ci_mean(g.T_p95)
        rows.append({"loi d'exécution": name, "E[T]": c.mean, "± IC95": c.half, "attente exécution": w.mean,
                     "Allen-Cunneen Wq·(1+cv²)/2": wq_exp * (1 + cv * cv) / 2, "p95(T)": p.mean, "Var(T)": g.T_var.mean(),
                     "écart E[T] à Jackson (%)": 100 * (c.mean - j["W"]) / j["W"]})
    write_table(pd.DataFrame(rows), out, "robustesse_lois")


# ------------------------------------------------------------------ rush deadline
RUSH_PROFILE = [(0.0, 1.0), (240.0, 1.5), (300.0, 0.2)]  # 4 h normales, 1 h de rush (×1,5), puis accalmie


def _rush_worker(args):
    cfg_d, seed, reps, bins = args
    cfg = Config.from_dict(cfg_d)
    out = []
    for b in reps:
        df = simulate(cfg, seed, b, agents=True)["agents"]
        df = df[~df.is_retag]
        idx = np.digitize(df.t_arval_queue, bins) - 1
        T = np.where(df.status == 1, df.t_sojourn, np.nan)
        g = pd.DataFrame({"bin": idx, "T": T, "blank": df.status == 3, "err": df.status == 2,
                          "late": (df.status == 1) & (df.t_sojourn > UX["unacceptable_min"])})
        s = g.groupby("bin").agg(T=("T", "mean"), blank=("blank", "mean"), err=("err", "mean"), late=("late", "mean"))
        s["rep"] = b
        out.append(s.reset_index())
    return pd.concat(out)


def rush():
    bins = np.arange(0, 361, 10.0)
    B = 100
    fig, ax = plt.subplots(1, 3, figsize=(14, 3.8), sharex=True)
    rows, raws = [], []
    for i, (name, kw) in enumerate(CONFIGS.items()):
        cfg = case1_cfg(horizon=360.0, warmup=0.0, populations=[Population("ALL", C1["lam"], C1["mu_s"], RUSH_PROFILE)], **kw)
        tasks = [(cfg.to_dict(), SIM["seed"], list(range(s, s + 10)), bins) for s in range(0, B, 10)]
        with ProcessPoolExecutor() as ex:
            res = pd.concat(ex.map(_rush_worker, tasks))
        m = res.drop(columns="rep").groupby("bin").agg(["mean", "std", "count"])
        t = bins[:-1][m.index.to_numpy()[m.index < len(bins) - 1]]
        sel = m.index < len(bins) - 1
        for k, (key, lab) in enumerate((("T", "E[T] livrés (min)"), ("blank", "P_blank"), ("err", "P_err"))):
            mu = m[(key, "mean")][sel]
            h = 1.98 * m[(key, "std")][sel] / np.sqrt(m[(key, "count")][sel])
            ax[k].plot(t + 5, mu, color=COLORS[i], label=name)
            ax[k].fill_between(t + 5, mu - h, mu + h, color=COLORS[i], alpha=0.2)
            ax[k].set(ylabel=lab, xlabel="date du push (min)")
        r = res[(res.bin >= 24) & (res.bin < 30)].groupby("rep").mean()  # heure de rush
        res["config"] = name
        raws.append(res)
        rows.append({"configuration": name, "E[T] pendant le rush": ci_mean(r["T"]).mean, "± IC95": ci_mean(r["T"]).half,
                     "P_blank rush": ci_mean(r["blank"]).mean, "P_err rush": ci_mean(r["err"]).mean,
                     f"P(T > {UX['unacceptable_min']:.0f} min) rush": ci_mean(r["late"]).mean})
    for a in ax:
        a.axvspan(240, 300, color="#e0663a", alpha=0.08)
    ax[0].legend(fontsize=7)
    ax[0].set_title("Rush deadline : λ × 1,5 entre 240 et 300 min")
    ax[1].set_title("Pages blanches pendant le rush")
    ax[2].set_title("Tags refusés pendant le rush")
    raw = pd.concat(raws)
    out = save_campaign("robustesse_rush", raw.rename(columns={"config": "scenario"}), None, B, SIM["seed"],
                        {"profile": RUSH_PROFILE, "configs": {k: str(v) for k, v in CONFIGS.items()}})
    save(fig, out, "robustesse_rush")
    write_table(pd.DataFrame(rows), out, "robustesse_rush")


# ------------------------------------------------------------------ scénarios S1-S4 + re-tag
def scenarios_terrain():
    S = {"S1 calme (λ=3)": dict(lam=3.0), "S2' pointe stationnaire (λ=7,5)": dict(lam=C1["lam_rush"]),
         "S4 croissance ×1,5 (λ=9)": dict(lam=1.5 * C1["lam"]), "S4 croissance ×2 (λ=12)": dict(lam=2 * C1["lam"])}
    scen = {}
    for sname, skw in S.items():
        for cname, ckw in CONFIGS.items():
            scen[f"{sname} | {cname}"] = case1_cfg(**{**ckw, **skw})
        if "×2" in sname:  # dimensionnement nécessaire à ×2 : K=32, front ×2
            scen[f"{sname} | K=32, front ×2, k_s=26, k_f=53, back-up"] = case1_cfg(**{**REC, "K": 32, "mu_f": 2 * C1["mu_f"]}, **skw)
    # rétroaction humaine : re-tag si attente > patience (H15)
    beh = P_beh = dict(retag_patience=10.0, retag_prob=0.5)
    for lam in (6.0, 7.5, 7.8):
        scen[f"re-tag λ={lam} | sans re-tag"] = case1_cfg(lam=lam)
        scen[f"re-tag λ={lam} | re-tag p=0,5 après 10 min"] = case1_cfg(lam=lam, **beh)
        scen[f"re-tag λ={lam} | re-tag p=0,5 après 5 min"] = case1_cfg(lam=lam, retag_patience=5.0, retag_prob=0.5)
    raw, _, out = campaign("robustesse_scenarios", scen, B=100, meta={"part": "S1-S4 + re-tag", "behaviour": P_beh})
    rows = []
    for name in scen:
        g = raw[raw.scenario == name]
        s, c = name.split(" | ")
        rows.append({"scénario": s, "configuration": c, "E[T]": ci_mean(g.T_mean).mean, "± IC95": ci_mean(g.T_mean).half,
                     "p90(T)": g.T_p90.mean(), f"P(T>{UX['unacceptable_min']:.0f})": g.p_T_gt15.mean(),
                     "P_err": g.p_err.mean(), "P_blank": g.p_blank.mean(), "U1": g.U1.mean(), "U2": g.U2.mean(),
                     "doublons re-tag / tag": g.retag_frac.mean(), "stockage max": g.max_orb.mean()})
    tab = pd.DataFrame(rows)
    write_table(tab[~tab.scénario.str.startswith("re-tag")], out, "robustesse_scenarios")
    write_table(tab[tab.scénario.str.startswith("re-tag")], out, "robustesse_retag")
    # effet apparié du re-tag (CRN : mêmes pushs initiaux)
    rows = []
    for lam in (6.0, 7.5, 7.8):
        a = raw[raw.scenario == f"re-tag λ={lam} | sans re-tag"].set_index("rep")
        for pat in ("10", "5"):
            b = raw[raw.scenario == f"re-tag λ={lam} | re-tag p=0,5 après {pat} min"].set_index("rep")
            d = paired(a.T_mean, b.T_mean)
            rows.append({"λ": lam, "patience (min)": pat, "ΔE[T] (min)": d["diff"], "IC95": f"[{d['lo']:.3f}; {d['hi']:.3f}]",
                         "d Cohen": d["cohen_d"], "charge ajoutée (doublons/tag)": b.retag_frac.mean()})
    write_table(pd.DataFrame(rows), out, "robustesse_retag_apparie")


# ------------------------------------------------------------------ cas 2 en pointe
def case2_peak():
    scen = {}
    for lab, li in (("Atelier C nominal (ρ1=0,85)", C2["ING"]["lam"]), ("Atelier C pointe ING ×1,2 (ρ1=0,95)", 1.2 * C2["ING"]["lam"])):
        pops = case2_pops(lam_I=li)
        scen[f"{lab} | FIFO"] = case2_cfg(populations=pops)
        scen[f"{lab} | priorité ING"] = case2_cfg(populations=pops, discipline="priority", priority_order=(0, 1))
        scen[f"{lab} | vieillissement Δ=10"] = case2_cfg(populations=pops, discipline="aging", aging_bonus=(10.0, 0.0))
        scen[f"{lab} | vieillissement Δ=5, K=11"] = case2_cfg(populations=pops, K=C2["K"] + 1, discipline="aging", aging_bonus=(5.0, 0.0))
        scen[f"{lab} | FIFO K=11"] = case2_cfg(populations=pops, K=C2["K"] + 1)
    raw, _, out = campaign("robustesse_cas2", scen, meta={"part": "Atelier C en pointe"})
    rows = []
    for name in scen:
        g = raw[raw.scenario == name]
        s, c = name.split(" | ")
        rows.append({"scénario": s, "politique": c, "E[T] ING": ci_mean(g.T_mean_ING).mean, "± ING": ci_mean(g.T_mean_ING).half,
                     "E[T] PREPA": ci_mean(g.T_mean_PREPA).mean, "± PREPA": ci_mean(g.T_mean_PREPA).half,
                     "p90 PREPA": g.T_p90_PREPA.mean(), "E[T] par tag": g.T_mean.mean(), "Gini(ralentissement)": g.gini_slowdown.mean()})
    write_table(pd.DataFrame(rows), out, "robustesse_cas2")


if __name__ == "__main__":
    service_laws()
    rush()
    scenarios_terrain()
    case2_peak()
