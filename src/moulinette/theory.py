"""Formules théoriques de référence (validation du simulateur, critère 2).

M/M/c/K générique (couvre M/M/1, M/M/c Erlang C, M/M/1/K, M/M/c/c Erlang B),
tandem de Jackson (Burke), tandem fini par CTMC exacte (πQ = 0), Pollaczek-Khinchine,
priorités non préemptives (Cobham). Notations du cours : λ, μ, c, ρ = λ/(cμ), a = λ/μ.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import integrate, optimize, sparse
from scipy.sparse.linalg import spsolve
from scipy.special import gammaln, logsumexp


def erlang_b(c: int, a: float) -> float:
    b = 1.0
    for n in range(1, c + 1):
        b = a * b / (n + a * b)
    return b


def erlang_c(c: int, a: float) -> float:
    if a >= c:
        return 1.0
    b = erlang_b(c, a)
    return c * b / (c - a * (1 - b))


def mmck(lam: float, mu: float, c: int, K: int | None = None) -> dict:
    """File M/M/c/K (K = capacité TOTALE, None = infinie). Métriques stationnaires."""
    a, rho = lam / mu, lam / (c * mu)
    if K is None:
        if rho >= 1:
            return {"stable": False, "rho": rho}
        C = erlang_c(c, a)
        theta = c * mu - lam
        Wq = C / theta
        W = Wq + 1 / mu
        var_q = C * (2 - C) / theta ** 2
        return {"stable": True, "rho": rho, "P_wait": C, "P_block": 0.0, "lam_eff": lam,
                "Wq": Wq, "W": W, "Lq": lam * Wq, "L": lam * W, "U": rho,
                "VarW": var_q + 1 / mu ** 2, "theta": theta}
    n = np.arange(K + 1)
    logt = np.where(n <= c, n * math.log(a) - gammaln(n + 1),
                    c * math.log(a) - gammaln(c + 1) + (n - c) * math.log(rho))
    pi = np.exp(logt - logsumexp(logt))
    Pb = pi[-1]
    lam_eff = lam * (1 - Pb)
    L = float((n * pi).sum())
    Lq = float((np.maximum(n - c, 0) * pi).sum())
    return {"stable": True, "rho": rho, "pi": pi, "P_block": float(Pb), "lam_eff": lam_eff,
            "L": L, "Lq": Lq, "W": L / lam_eff, "Wq": Lq / lam_eff, "U": (L - Lq) / c,
            "P_wait": float(pi[c:K].sum() / (1 - Pb)) if K > c else 0.0}


def mmc_sojourn_cdf(t, lam: float, mu: float, c: int):
    """CDF du temps de séjour FIFO d'une M/M/c : T = Tq + S, Tq = 0 w.p. 1-C, sinon Exp(cμ-λ)."""
    m = mmck(lam, mu, c)
    C, th = m["P_wait"], m["theta"]
    t = np.asarray(t, float)
    Fs = 1 - np.exp(-mu * t)
    if abs(th - mu) < 1e-12:
        Fhyp = 1 - np.exp(-mu * t) * (1 + mu * t)
    else:
        Fhyp = 1 - (mu * np.exp(-th * t) - th * np.exp(-mu * t)) / (mu - th)
    return (1 - C) * Fs + C * Fhyp


def mmc_sojourn_pdf(t, lam, mu, c):
    m = mmck(lam, mu, c)
    C, th = m["P_wait"], m["theta"]
    t = np.asarray(t, float)
    fs = mu * np.exp(-mu * t)
    if abs(th - mu) < 1e-12:
        fh = mu * mu * t * np.exp(-mu * t)
    else:
        fh = mu * th * (np.exp(-th * t) - np.exp(-mu * t)) / (mu - th)
    return (1 - C) * fs + C * fh


def tandem_jackson(lam: float, K: int, mu_s: float, mu_f: float, quantiles=(50, 90, 95, 99)) -> dict:
    """Waterfall files infinies : M/M/K -> M/M/1 (Burke). Temps de séjour indépendants aux 2 stations."""
    s1, s2 = mmck(lam, mu_s, K), mmck(lam, mu_f, 1)
    if not (s1["stable"] and s2["stable"]):
        return {"stable": False, "rho1": s1["rho"], "rho2": s2["rho"]}
    out = {"stable": True, "rho1": s1["rho"], "rho2": s2["rho"], "W1": s1["W"], "W2": s2["W"],
           "W": s1["W"] + s2["W"], "VarW": s1["VarW"] + s2["VarW"], "L1": s1["L"], "L2": s2["L"],
           "P_wait1": s1["P_wait"]}
    # quantiles de T1 + T2 (indépendants) : P(T ≤ x) = ∫ f1(s) (1 - e^{-β(x-s)}) ds, β = μ_f - λ
    # (une première version par np.convolve sur grille sous-estimait p99 de 1 % : repérée
    #  grâce à la validation simu vs théorie, cf. rapport/iterations.md)
    beta = mu_f - lam
    cdf = lambda x: integrate.quad(lambda s: mmc_sojourn_pdf(s, lam, mu_s, K) * -np.expm1(-beta * (x - s)),  # noqa: E731
                                   0, x, limit=200)[0]
    hi = out["W"] + 40 * math.sqrt(out["VarW"])
    for q in quantiles:
        out[f"p{q}"] = optimize.brentq(lambda x: cdf(x) - q / 100, 0, hi)
    return out


def tandem_finite_approx(lam, K, mu_s, k_s, mu_f, k_f) -> dict:
    """Approximation par décomposition : station 2 vue comme M/M/1/(1+k_f) de taux λ(1-P_err)."""
    s1 = mmck(lam, mu_s, K, K + k_s)
    s2 = mmck(s1["lam_eff"], mu_f, 1, 1 + k_f)
    return {"P_err": s1["P_block"], "P_blank": (1 - s1["P_block"]) * s2["P_block"],
            "L1": s1["L"], "L2": s2["L"], "W1": s1["W"], "W2": s2["W"], "W": s1["W"] + s2["W"]}


def tandem_finite_ctmc(lam, K, mu_s, k_s, mu_f, k_f) -> dict:
    """Tandem fini EXACT : CTMC sur (n1, n2), page blanche si n2 = 1+k_f à la fin d'une exécution."""
    C1, C2 = K + k_s, 1 + k_f
    n_states = (C1 + 1) * (C2 + 1)
    idx = lambda i, j: i * (C2 + 1) + j  # noqa: E731
    rows, cols, vals = [], [], []

    def add(s, d, r):
        rows.append(s); cols.append(d); vals.append(r)

    for i in range(C1 + 1):
        for j in range(C2 + 1):
            s = idx(i, j)
            if i < C1:
                add(s, idx(i + 1, j), lam)
            if i > 0:
                r = min(i, K) * mu_s
                add(s, idx(i - 1, min(j + 1, C2)), r)  # si j = C2 : résultat perdu (page blanche)
            if j > 0:
                add(s, idx(i, j - 1), mu_f)
    Q = sparse.csr_matrix((vals, (rows, cols)), shape=(n_states, n_states))
    Q = Q - sparse.diags(np.asarray(Q.sum(axis=1)).ravel())
    A = Q.T.tolil()
    A[-1, :] = np.ones(n_states)
    b = np.zeros(n_states)
    b[-1] = 1.0
    pi = spsolve(A.tocsr(), b).reshape(C1 + 1, C2 + 1)
    n1 = np.arange(C1 + 1)[:, None]
    n2 = np.arange(C2 + 1)[None, :]
    P_err = float(pi[C1, :].sum())
    blank_rate = float((pi[:, C2] * np.minimum(np.arange(C1 + 1), K) * mu_s).sum())
    lam1 = lam * (1 - P_err)
    lam2 = lam1 - blank_rate
    L1, L2 = float((n1 * pi).sum()), float((n2 * pi).sum())
    return {"P_err": P_err, "P_blank": blank_rate / lam, "P_blank_exec": blank_rate / lam1,
            "L1": L1, "L2": L2, "W1": L1 / lam1, "W2": L2 / lam2, "W": L1 / lam1 + L2 / lam2,
            "U2": float(pi[:, 1:].sum()), "throughput": lam2, "pi": pi}


def ctmc_stationary(Q) -> np.ndarray:
    """Loi stationnaire d'une CTMC de générateur Q dense : πQ = 0, Σπ = 1."""
    Q = np.asarray(Q, float)
    A = np.vstack([Q.T, np.ones(Q.shape[0])])
    b = np.zeros(Q.shape[0] + 1)
    b[-1] = 1
    return np.linalg.lstsq(A, b, rcond=None)[0]


def pk_mg1(lam: float, ES: float, ES2: float) -> dict:
    """Pollaczek-Khinchine (M/G/1) : E[Tq] = λE[S²] / (2(1-ρ))."""
    rho = lam * ES
    Wq = lam * ES2 / (2 * (1 - rho))
    return {"rho": rho, "Wq": Wq, "W": Wq + ES}


def priority_mg1(lams, ES, ES2, order) -> dict:
    """Priorité non préemptive M/G/1 (Cobham) : E[Tq,k] = W0 / ((1-σ_{k-1})(1-σ_k))."""
    lams, ES, ES2 = map(np.asarray, (lams, ES, ES2))
    W0 = float((lams * ES2).sum() / 2)
    out, sigma = {}, 0.0
    for k in order:
        s_prev = sigma
        sigma += lams[k] * ES[k]
        Wq = W0 / ((1 - s_prev) * (1 - sigma))
        out[k] = {"Wq": Wq, "W": Wq + ES[k]}
    return out


def hyperexp_moments(lams, means) -> tuple[float, float]:
    """Moments du service d'un mélange de populations exponentielles (pondéré par λ)."""
    lams, means = np.asarray(lams, float), np.asarray(means, float)
    w = lams / lams.sum()
    return float((w * means).sum()), float((w * 2 * means ** 2).sum())


def stability(lam, K, mu_s, mu_f) -> dict:
    r1, r2 = lam / (K * mu_s), lam / mu_f
    return {"rho1": r1, "rho2": r2, "stable": r1 < 1 and r2 < 1,
            "bottleneck": "exécution" if r1 >= r2 else "front"}


def solve_quantile(cdf, q, hi=1e4) -> float:
    return optimize.brentq(lambda t: cdf(t) - q, 0, hi)
