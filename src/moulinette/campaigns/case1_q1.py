"""Cas 1 Q1 — Waterfall, files infinies : M/M/K -> M/M/1 (réseau de Jackson).

Paramètres en jeu : λ, K, μ_s, μ_f. Stabilité : λ < K μ_s ET λ < μ_f.
Livrables : carte de stabilité, E[T] et quantiles simu vs théorie, goulot d'étranglement,
N(t) en régimes stable / critique / instable, distribution de T.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import theory as th
from ..models.tandem import simulate
from ..plots import COLORS, errbar, plt, save
from ..stats import ci_mean
from .common import C1, SIM, campaign, case1_cfg, write_table

B_GRID = 50


def stability_and_grid():
    lams = [2, 3, 4, 5, 6, 7, 7.5, 7.8]
    Ks = [8, 12, 16, 24, 32]
    scen = {f"lam={l} K={k}": case1_cfg(lam=l, K=k) for l in lams for k in Ks if l < k * C1["mu_s"]}
    raw, summ, out = campaign("case1_q1_grid", scen, B=B_GRID, meta={"part": "grille λ×K"})
    rows = []
    for l in lams:
        for k in Ks:
            name = f"lam={l} K={k}"
            st = th.stability(l, k, C1["mu_s"], C1["mu_f"])
            r = {"λ": l, "K": k, "ρ1": st["rho1"], "ρ2": st["rho2"], "goulot": st["bottleneck"]}
            if name in scen:
                j = th.tandem_jackson(l, k, C1["mu_s"], C1["mu_f"])
                c = ci_mean(raw[raw.scenario == name]["T_mean"])
                r.update({"E[T] théorie": j["W"], "E[T] simulé": c.mean, "± IC95": c.half, "IC ∋ théorie": c.contains(j["W"])})
            rows.append(r)
    tab = pd.DataFrame(rows)
    write_table(tab, out, "case1_q1_grille")

    # carte de stabilité théorique (ρ max) + région du goulot
    L = np.linspace(0.5, 12, 200)
    KK = np.arange(2, 41)
    R1 = L[None, :] / (KK[:, None] * C1["mu_s"])
    R2 = np.broadcast_to(L[None, :] / C1["mu_f"], R1.shape)
    R = np.maximum(R1, R2)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    im = ax[0].pcolormesh(L, KK, np.minimum(R, 1.5), cmap="RdYlGn_r", vmin=0, vmax=1.5, shading="auto")
    ax[0].contour(L, KK, R, levels=[0.8, 1.0], colors=["#555", "k"], linewidths=[0.8, 1.6])
    ax[0].contour(L, KK, R1 - R2, levels=[0], colors=["#2a6fdb"], linestyles="--")
    ax[0].text(9.4, 30, "instable\n(λ ≥ μ_f :\nle front sature)", fontsize=8)
    ax[0].text(1.0, 5.5, "instable\n(λ ≥ K μ_s)", fontsize=8)
    ax[0].text(4.2, 30, "goulot = front\n(1 serveur)", fontsize=8, color="#2a6fdb")
    ax[0].text(4.2, 9.5, "goulot =\nexécution", fontsize=8, color="#2a6fdb")
    ax[0].plot(C1["lam"], C1["K"], "k*", ms=10)
    ax[0].set(xlabel="λ (tags/min)", ylabel="K (serveurs d'exécution)",
              title=f"max(ρ1, ρ2), μ_s = {C1['mu_s']}, μ_f = {C1['mu_f']} (★ = référence)")
    fig.colorbar(im, ax=ax[0], label="ρ max (tronqué à 1,5)")
    for i, k in enumerate([8, 12, 16, 24]):
        sub = tab[(tab.K == k) & tab["E[T] simulé"].notna()]
        errbar(ax[1], sub["λ"], sub["E[T] simulé"], sub["± IC95"], label=f"K={k} simulé", color=COLORS[i])
        lg = np.linspace(0.5, min(k * C1["mu_s"], C1["mu_f"]) - 0.05, 200)
        ax[1].plot(lg, [th.tandem_jackson(x, k, C1["mu_s"], C1["mu_f"])["W"] for x in lg], color=COLORS[i], lw=0.8, ls="--")
    ax[1].set(xlabel="λ (tags/min)", ylabel="E[T] (min)", ylim=(0, 15),
              title=f"Temps de séjour moyen (B = {B_GRID}, IC 95 %) — tirets : Jackson")
    ax[1].legend(fontsize=8)
    save(fig, out, "case1_q1_stabilite")
    return out


def baseline_and_bottleneck():
    lam = C1["lam"]
    scen = {"référence": case1_cfg()}
    Ks = [15, 16, 18, 20, 24, 32, 48]  # K ≥ 15 : stable à λ = 7 (K μ_s > λ)
    for k in Ks:
        scen[f"K={k} λ=7"] = case1_cfg(lam=7.0, K=k)
    mus = [7.2, 7.5, 8, 9, 10, 12, 16]
    for m in mus:
        scen[f"mu_f={m} λ=7"] = case1_cfg(lam=7.0, mu_f=m)
    for ms_ in [0.4, 0.45, 0.5, 0.6, 0.75, 1.0]:
        scen[f"mu_s={ms_}"] = case1_cfg(mu_s=ms_)
    raw, summ, out = campaign("case1_q1", scen, meta={"part": "référence, goulot, sensibilités"})
    # tableau de référence simu vs théorie
    j = th.tandem_jackson(lam, C1["K"], C1["mu_s"], C1["mu_f"])
    g = raw[raw.scenario == "référence"]
    rows = []
    for k, tk, lab in [("T_mean", "W", "E[T] (min)"), ("T_var", "VarW", "Var(T) (min²)"), ("T_p50", "p50", "p50(T)"),
                       ("T_p90", "p90", "p90(T)"), ("T_p95", "p95", "p95(T)"), ("T_p99", "p99", "p99(T)"),
                       ("N1", "L1", "E[N1]"), ("N2", "L2", "E[N2]"), ("U1", "rho1", "U1 = ρ1"), ("U2", "rho2", "U2 = ρ2"),
                       ("T1_mean", "W1", "E[T1]"), ("T2_mean", "W2", "E[T2]")]:
        c = ci_mean(g[k])
        rows.append({"métrique": lab, "théorie": j[tk], "simulation": c.mean, "± IC95": c.half, "IC ∋ théorie": c.contains(j[tk])})
    write_table(pd.DataFrame(rows), out, "case1_q1_reference")

    fig, ax = plt.subplots(1, 3, figsize=(13, 3.6))
    m = [ci_mean(raw[raw.scenario == f"K={k} λ=7"]["T_mean"]) for k in Ks]
    errbar(ax[0], Ks, [c.mean for c in m], [c.half for c in m], label="simulé")
    ax[0].plot(Ks, [th.tandem_jackson(7.0, k, C1["mu_s"], C1["mu_f"])["W"] for k in Ks], "--", label="Jackson")
    ax[0].axhline(1 / C1["mu_s"] + 1 / (C1["mu_f"] - 7.0), color="k", ls=":", lw=1, label="plancher 1/μ_s + 1/(μ_f−λ)")
    ax[0].set(xlabel="K", ylabel="E[T] (min)", title="λ = 7 : ajouter des serveurs d'exécution…", ylim=(0, None))
    ax[0].legend(fontsize=8)
    m = [ci_mean(raw[raw.scenario == f"mu_f={x} λ=7"]["T_mean"]) for x in mus]
    errbar(ax[1], mus, [c.mean for c in m], [c.half for c in m], label="simulé")
    ax[1].plot(mus, [th.tandem_jackson(7.0, C1["K"], C1["mu_s"], x)["W"] for x in mus], "--", label="Jackson")
    ax[1].set(xlabel="μ_f (envois/min)", ylabel="E[T] (min)", title="… vs accélérer l'unique serveur front", ylim=(0, None))
    ax[1].legend(fontsize=8)
    mss = [0.4, 0.45, 0.5, 0.6, 0.75, 1.0]
    m = [ci_mean(raw[raw.scenario == f"mu_s={x}"]["T_mean"]) for x in mss]
    errbar(ax[2], [1 / x for x in mss], [c.mean for c in m], [c.half for c in m], label="simulé")
    ax[2].plot([1 / x for x in mss], [th.tandem_jackson(lam, C1["K"], x, C1["mu_f"])["W"] for x in mss], "--", label="Jackson")
    ax[2].set(xlabel="durée moyenne d'une test-suite 1/μ_s (min)", ylabel="E[T] (min)",
              title=f"Sensibilité à la test-suite (λ = {lam}, K = {C1['K']})")
    ax[2].legend(fontsize=8)
    save(fig, out, "case1_q1_goulot")

    # distribution de T : ECDF simulée vs CDF théorique
    df = simulate(case1_cfg(horizon=20000.0), SIM["seed"], 0, agents=True)["agents"]
    T = df[(df.status == 1) & (df.t_arval_queue >= SIM["warmup"])].t_sojourn.sort_values().to_numpy()
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
    ax[0].hist(T, bins=120, density=True, color="#9db7e8", label="simulé (1 run long)")
    for q, ls in ((50, "-"), (90, "--"), (99, ":")):
        ax[0].axvline(j[f"p{q}"], color="#e0663a", ls=ls, lw=1, label=f"p{q} théorique = {j[f'p{q}']:.2f}")
    ax[0].set(xlim=(0, 14), xlabel="T (min)", ylabel="densité", title="Distribution du temps de séjour (référence)")
    ax[0].legend(fontsize=8)
    ax[1].plot(T, 1 - np.arange(1, T.size + 1) / T.size, lw=1.2, label="simulé")
    xs = np.linspace(0.05, 20, 60)
    cdf = [th.integrate.quad(lambda s: th.mmc_sojourn_pdf(s, lam, C1["mu_s"], C1["K"]) * -np.expm1(-(C1["mu_f"] - lam) * (x - s)), 0, x)[0] for x in xs]
    ax[1].plot(xs, 1 - np.array(cdf), "--", label="théorie (T1 ⊥ T2)")
    ax[1].set(yscale="log", ylim=(1e-4, 1), xlim=(0, 20), xlabel="t (min)", ylabel="P(T > t)", title="Queue de distribution")
    ax[1].legend(fontsize=8)
    save(fig, out, "case1_q1_distribution")
    return out


def trajectories(run_dir):
    """N(t) : stable (ρ=0,75), critique (ρ=0,975) et instable (λ > μ_f)."""
    regimes = [(6.0, "stable ρ2 = 0,75"), (7.8, "critique ρ2 = 0,975"), (9.0, "instable λ = 9 > K μ_s = μ_f = 8")]
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.4), sharex=True)
    rows = []
    for k, (lam, lab) in enumerate(regimes):
        cfg = case1_cfg(lam=lam, horizon=600.0, warmup=0.0)
        grid = np.linspace(0, 600, 601)
        acc = np.zeros_like(grid)
        for b in range(50):
            tr = simulate(cfg, SIM["seed"], b, trace=True)["trace"]
            N = tr["N1"] + tr["N2"]
            idx = np.searchsorted(tr["t"], grid, side="right") - 1
            Ng = np.where(idx >= 0, N[np.maximum(idx, 0)], 0)
            acc += Ng
            if b == 0:
                ax[k].step(tr["t"], tr["N1"], where="post", lw=0.6, alpha=0.8, label="N1 exécution (1 run)")
                ax[k].step(tr["t"], tr["N2"], where="post", lw=0.6, alpha=0.8, label="N2 front (1 run)")
        ax[k].plot(grid, acc / 50, "k", lw=1.4, label="N total moyen (50 runs)")
        if lam < C1["mu_f"]:
            j = th.tandem_jackson(lam, C1["K"], C1["mu_s"], C1["mu_f"])
            ax[k].axhline(j["L1"] + j["L2"], color="#e0663a", ls="--", label=f"E[N] théorique = {j['L1'] + j['L2']:.1f}")
        else:
            ax[k].plot(grid, (lam - min(C1["mu_f"], C1["K"] * C1["mu_s"])) * grid, color="#e0663a", ls="--",
                       label="croissance linéaire, pente λ − 8 = 1 /min")
        ax[k].set(title=lab, xlabel="t (min)", ylabel="agents dans le système")
        ax[k].legend(fontsize=7, loc="upper left")
        rows.append({"λ": lam, "régime": lab, "N moyen à t=600 (50 runs)": acc[-1] / 50})
    save(fig, run_dir, "case1_q1_trajectoires")
    write_table(pd.DataFrame(rows), run_dir, "case1_q1_trajectoires")

    # en régime instable, la « moyenne » dépend de l'horizon : hors périmètre de validité
    scen = {f"H={h}": case1_cfg(lam=9.0, horizon=float(h), warmup=0.0) for h in (100, 200, 400, 800)}
    raw, _, out = campaign("case1_q1_instable", scen, B=50, meta={"part": "dépendance à l'horizon, λ=9"})
    rows = [{"horizon (min)": int(n.split("=")[1]), "E[T] « mesuré »": ci_mean(raw[raw.scenario == n]["T_mean"]).mean,
             "± IC95": ci_mean(raw[raw.scenario == n]["T_mean"]).half} for n in scen]
    write_table(pd.DataFrame(rows), out, "case1_q1_instable_horizon")


if __name__ == "__main__":
    stability_and_grid()
    trajectories(baseline_and_bottleneck())
