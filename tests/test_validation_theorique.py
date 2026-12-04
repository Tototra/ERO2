"""Le simulateur doit retrouver la théorie : l'IC 99,9 % des B réplications contient la valeur exacte.

(Niveau 99,9 % plutôt que 95 % pour les tests automatiques : sur ~30 assertions, un IC 95 %
manquerait la cible ~1,5 fois par pur hasard. Le tableau du rapport utilise l'IC 95 %.)
"""
import numpy as np
import pytest

from moulinette import Config, Population, simulate
from moulinette import theory as th
from moulinette.stats import ci_mean

B = 40


def run(cfg, B=B, seed=11):
    return [simulate(cfg, seed, b)["metrics"] for b in range(B)]


def check(ms, key, target, level=0.999):
    c = ci_mean([m[key] for m in ms], level)
    assert c.lo <= target <= c.hi, f"{key}: IC [{c.lo:.4g}, {c.hi:.4g}] ne contient pas {target:.4g}"


def single(lam, mu, c, K=None, horizon=4000):
    k_s = None if K is None else K - c
    return Config(populations=[Population("A", lam, mu)], K=c, mu_f=None, k_s=k_s, horizon=horizon, warmup=400)


@pytest.mark.parametrize("lam,mu,c", [(5, 6, 1), (5, 3, 2), (7.2, 1, 8), (12, 0.8, 16)])
def test_mmc(lam, mu, c):
    t = th.mmck(lam, mu, c)
    ms = run(single(lam, mu, c))
    check(ms, "T_mean", t["W"])
    check(ms, "W_exec_mean", t["Wq"])
    check(ms, "N1", t["L"])
    check(ms, "U1", t["U"])
    check(ms, "T_var", t["VarW"])


def test_exemple_du_cm():
    """CM : M/M/1 (λ=5, μ=6) vs M/M/2 (μ=3). Théorie 1 et 12/11."""
    assert th.mmck(5, 6, 1)["W"] == pytest.approx(1.0)
    assert th.mmck(5, 3, 2)["W"] == pytest.approx(12 / 11)
    assert th.erlang_c(2, 5 / 3) == pytest.approx(0.7576, abs=1e-4)


@pytest.mark.parametrize("lam,mu,c,K", [(10, 30, 1, 3), (8, 1, 6, 6), (8, 1, 6, 10), (20, 1, 16, 20)])
def test_mmck(lam, mu, c, K):
    t = th.mmck(lam, mu, c, K)
    ms = run(single(lam, mu, c, K))
    check(ms, "p_err", t["P_block"])
    check(ms, "N1", t["L"])
    check(ms, "T_mean", t["W"])


def test_erlang_b():
    assert th.mmck(8, 1, 6, 6)["P_block"] == pytest.approx(th.erlang_b(6, 8))


def test_tandem_jackson():
    t = th.tandem_jackson(6, 16, 0.5, 8)
    ms = run(Config(horizon=3000, warmup=300))
    for k, tk in [("T_mean", "W"), ("T_var", "VarW"), ("T_p50", "p50"), ("T_p90", "p90"),
                  ("N1", "L1"), ("N2", "L2")]:
        check(ms, k, t[tk])


@pytest.mark.parametrize("lam,ks,kf", [(7.5, 5, 3), (6.0, 2, 1), (9.0, 10, 5)])
def test_tandem_fini_ctmc(lam, ks, kf):
    t = th.tandem_finite_ctmc(lam, 16, 0.5, ks, 8, kf)
    ms = run(Config(populations=[Population("A", lam, 0.5)], k_s=ks, k_f=kf, horizon=3000, warmup=300))
    check(ms, "p_err", t["P_err"])
    check(ms, "p_blank", t["P_blank"])
    check(ms, "N1", t["L1"])
    check(ms, "N2", t["L2"])


def test_pollaczek_khinchine_melange():
    """Deux populations exponentielles sur 1 serveur FIFO = M/H2/1 -> P-K."""
    lams, means = [0.5, 0.05], [0.6, 4.0]
    ES, ES2 = th.hyperexp_moments(lams, means)
    t = th.pk_mg1(sum(lams), ES, ES2)
    cfg = Config(populations=[Population("I", lams[0], 1 / means[0]), Population("P", lams[1], 1 / means[1])],
                 K=1, mu_f=None, horizon=40000, warmup=4000)
    ms = run(cfg)
    check(ms, "W_exec_mean", t["Wq"])


def test_priorite_cobham():
    lams, means = [0.5, 0.05], [0.6, 4.0]
    ES2 = [2 * m * m for m in means]
    t = th.priority_mg1(lams, means, ES2, order=[0, 1])
    cfg = Config(populations=[Population("I", lams[0], 1 / means[0]), Population("P", lams[1], 1 / means[1])],
                 K=1, mu_f=None, discipline="priority", priority_order=(0, 1), horizon=40000, warmup=4000)
    ms = run(cfg)
    check(ms, "T_mean_I", t[0]["W"])
    check(ms, "T_mean_P", t[1]["W"])


def test_ctmc_numerique_vs_naissance_mort():
    lam, mu, c, K = 4.0, 1.5, 3, 7
    Q = np.zeros((K + 1, K + 1))
    for n in range(K + 1):
        if n < K:
            Q[n, n + 1] = lam
        if n > 0:
            Q[n, n - 1] = min(n, c) * mu
        Q[n, n] = -Q[n].sum()
    assert np.allclose(th.ctmc_stationary(Q), th.mmck(lam, mu, c, K)["pi"], atol=1e-10)


def test_fini_tend_vers_infini():
    a, b = th.mmck(5, 1, 8), th.mmck(5, 1, 8, 400)
    assert b["W"] == pytest.approx(a["W"], rel=1e-9)


def test_quantiles_tandem_vs_monte_carlo_exact():
    """p99 théorique du tandem (quadrature) vs tirage direct de T1 + T2 indépendants."""
    lam, mu, c, mf = 6, 0.5, 16, 8
    m = th.mmck(lam, mu, c)
    r = np.random.default_rng(0)
    n = 2_000_000
    T = r.exponential(1 / mu, n) + (r.random(n) < m["P_wait"]) * r.exponential(1 / m["theta"], n) \
        + r.exponential(1 / (mf - lam), n)
    j = th.tandem_jackson(lam, c, mu, mf)
    for q in (50, 90, 99):
        assert j[f"p{q}"] == pytest.approx(np.percentile(T, q), rel=0.01)
