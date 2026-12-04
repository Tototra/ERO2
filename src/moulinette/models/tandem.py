"""Modèle unifié de la moulinette : tandem exécution (K serveurs) -> envoi front (1 serveur).

Un seul simulateur à événements discrets couvre tous les cas du sujet, par configuration :
  - Cas 1 Q1 : files infinies (k_s = k_f = None)            -> réseau de Jackson M/M/K -> M/M/1
  - Cas 1 Q2 : files finies k_s, k_f (refus / page blanche)  -> M/M/K/(K+k_s) -> ~M/M/1/(1+k_f)
  - Cas 1 Q3 : back-up avant la station 2 (retry ou débordement, systématique ou aléatoire p)
  - Cas 2    : plusieurs populations, disciplines (FIFO, priorité, RR, vieillissement, SJF,
               serveurs dédiés), barrage périodique t_b fermé / t_b/2 ouvert (perte ou rétention)
  - Facteurs humains : profil λ(t) (rush deadline), re-tag des étudiants impatients.

Convention de capacité (cf. rapport/hypotheses.md, H4) : k_s et k_f comptent les places
d'ATTENTE ; capacité système station 1 = K + k_s, station 2 = 1 + k_f.
Unité de temps : la minute.
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import asdict, dataclass, field

import numpy as np

from ..engine import EventQueue
from ..rng import make_streams
from ..stations import ClassQueue, FIFOQueue, SJFQueue

# statuts d'un agent (= un push tag)
PENDING, DELIVERED, REFUSED, BLANK, GATE_REFUSED = 0, 1, 2, 3, 4
# types d'événements
EXEC_DONE, BACKUP_DONE, FRONT_DONE, RETRY, PATIENCE = 0, 1, 2, 3, 4


@dataclass
class Population:
    name: str
    lam: float                      # taux d'arrivée des tags (1/min)
    mu_s: float                     # taux d'exécution d'une test-suite (1/min)
    profile: list | None = None     # λ(t) = lam * mult, liste [(t_debut, mult), ...] triée


@dataclass
class Config:
    populations: list = field(default_factory=lambda: [Population("ALL", 6.0, 0.5)])
    K: int = 16                     # serveurs d'exécution
    mu_f: float | None = 8.0        # taux du serveur front (None = pas de station 2)
    k_s: int | None = None          # places d'attente station 1 (None = infini)
    k_f: int | None = None          # places d'attente station 2 (None = infini)
    service_dist: str = "exp"       # loi du service d'exécution : exp | det | lognorm
    service_cv: float = 1.0         # coefficient de variation (lognorm)
    discipline: str = "fifo"        # fifo | priority | rr | aging | sjf | dedicated
    priority_order: tuple = (0, 1)
    aging_bonus: tuple = (0.0, 0.0)
    partition: tuple | None = None  # serveurs par population (dedicated)
    backup: str | None = None       # None | "retry" | "overflow"
    backup_p: float = 1.0           # proba qu'un résultat soit sauvegardé (1 = systématique)
    backup_mean: float = 0.0        # durée moyenne d'écriture du back-up (min), Exp
    retry_mean: float = 0.5         # délai moyen avant re-tentative (min), Exp
    storage_cap: int | None = None  # nb max de résultats en attente dans le stockage
    gate: dict | None = None        # {"pop": 0, "t_b": 30.0, "mode": "loss"|"hold"}
    retag_patience: float | None = None  # au-delà, l'étudiant re-pousse un tag ...
    retag_prob: float = 0.0              # ... avec cette probabilité
    horizon: float = 2000.0         # fin des arrivées (min) ; le système est ensuite vidé
    warmup: float = 200.0           # les agents arrivés avant sont exclus des statistiques

    def to_dict(self) -> dict:
        d = asdict(self)
        d["populations"] = [asdict(p) if not isinstance(p, dict) else p for p in self.populations]
        return d

    @staticmethod
    def from_dict(d: dict) -> "Config":
        d = dict(d)
        d["populations"] = [Population(**p) for p in d["populations"]]
        for k in ("priority_order", "aging_bonus", "partition"):
            if d.get(k) is not None:
                d[k] = tuple(d[k])
        return Config(**d)


# --------------------------------------------------------------------------- tirages
def poisson_times(rng: np.random.Generator, lam: float, horizon: float, profile=None) -> np.ndarray:
    if lam <= 0:
        return np.empty(0)
    if profile:
        mults = np.array([m for _, m in profile], float)
        starts = np.array([s for s, _ in profile], float)
        lam_max = lam * mults.max()
        cand = poisson_times(rng, lam_max, horizon)
        m = mults[np.searchsorted(starts, cand, side="right") - 1]
        return cand[rng.random(cand.size) < m / mults.max()]  # amincissement (thinning)
    n = int(lam * horizon + 6 * math.sqrt(lam * horizon) + 20)
    t = np.cumsum(rng.exponential(1.0 / lam, n))
    while t[-1] < horizon:
        t = np.concatenate([t, t[-1] + np.cumsum(rng.exponential(1.0 / lam, n))])
    return t[t < horizon]


def service_draw(rng: np.random.Generator, mean: float, n: int, dist: str, cv: float) -> np.ndarray:
    if dist == "exp":
        return rng.exponential(mean, n)
    if dist == "det":
        rng.exponential(mean, n)  # consomme le flux pour garder les CRN alignés
        return np.full(n, mean)
    if dist == "lognorm":
        s2 = math.log(1 + cv * cv)
        return rng.lognormal(math.log(mean) - s2 / 2, math.sqrt(s2), n)
    raise ValueError(dist)


# --------------------------------------------------------------------------- simulateur
def simulate(cfg: Config, seed: int = 0, rep: int = 0, trace: bool = False, agents: bool = False):
    """Une réplication. Renvoie dict de métriques (+ trace N(t) et table des agents si demandés)."""
    S = make_streams(seed, rep)
    P = len(cfg.populations)

    # ---- arrivées et tirages par agent (CRN : un flux par population et par usage)
    t_push, cls, s_exec, s_front, coin, bkt, rcoin = [], [], [], [], [], [], []
    for p, pop in enumerate(cfg.populations):
        tp = poisson_times(S[f"arrival_{p}"], pop.lam, cfg.horizon, pop.profile)
        n = tp.size
        t_push.append(tp)
        cls.append(np.full(n, p))
        s_exec.append(service_draw(S[f"exec_{p}"], 1.0 / pop.mu_s, n, cfg.service_dist, cfg.service_cv))
        s_front.append(S[f"front_{p}"].exponential(1.0 / cfg.mu_f, n) if cfg.mu_f else np.zeros(n))
        coin.append(S[f"backup_coin_{p}"].random(n))
        bkt.append(S[f"backup_time_{p}"].exponential(cfg.backup_mean, n) if cfg.backup_mean > 0 else np.zeros(n))
        rcoin.append(S[f"retag_coin_{p}"].random(n))
    t_push = np.concatenate(t_push)
    order = np.argsort(t_push, kind="stable")
    t_push = t_push[order]
    cls = np.concatenate(cls)[order]
    s_exec = np.concatenate(s_exec)[order]
    s_front = np.concatenate(s_front)[order]
    coin = np.concatenate(coin)[order]
    bkt = np.concatenate(bkt)[order]
    rcoin = np.concatenate(rcoin)[order]
    n0 = t_push.size

    # ---- barrage périodique (Cas 2 Q2) : fermé [0, t_b), ouvert [t_b, 1.5 t_b), ...
    t_entry = t_push.copy()
    status = np.zeros(n0, np.int8)
    if cfg.gate:
        g = cfg.gate
        tb, cyc = g["t_b"], 1.5 * g["t_b"]
        phase = np.mod(t_push, cyc)
        closed = (cls == g["pop"]) & (phase < tb)
        if g["mode"] == "loss":
            status[closed] = GATE_REFUSED
        elif g["mode"] == "hold":
            t_entry[closed] = t_push[closed] - phase[closed] + tb  # libérés en rafale à l'ouverture
        else:
            raise ValueError(g["mode"])
    entry_order = np.argsort(t_entry, kind="stable")

    # tableaux par agent en listes Python (extensibles : les re-tags créent des agents)
    t_push_l, t_entry_l, cls_l = t_push.tolist(), t_entry.tolist(), cls.tolist()
    s_exec_l, s_front_l, coin_l, bkt_l, rcoin_l = (a.tolist() for a in (s_exec, s_front, coin, bkt, rcoin))
    status_l = status.tolist()
    nan = math.nan
    t_srv_exec = [nan] * n0
    t_dep_exec = [nan] * n0
    t_arr_front = [nan] * n0
    t_srv_front = [nan] * n0
    t_dep_sys = [nan] * n0
    n_retry = [0] * n0
    backed_l = [False] * n0
    is_retag = [False] * n0

    # ---- station 1 : pools de serveurs (1 pool partagé, ou 1 pool par population si dédié)
    disc = cfg.discipline
    if disc == "dedicated":
        servers = list(cfg.partition)
        pool_of = list(range(P))
        queues = [FIFOQueue() for _ in range(P)]
    else:
        servers = [cfg.K]
        pool_of = [0] * P
        if disc == "fifo":
            queues = [FIFOQueue()]
        elif disc in ("priority", "rr", "aging"):
            queues = [ClassQueue(P, disc, cls_l, t_entry_l, cfg.priority_order, cfg.aging_bonus)]
        elif disc == "sjf":
            queues = [SJFQueue(s_exec_l)]
        else:
            raise ValueError(disc)
    busy = [0] * len(servers)
    K_tot = sum(servers)
    k_s = cfg.k_s if cfg.k_s is not None else math.inf
    has_front = cfg.mu_f is not None
    cap2 = (1 + cfg.k_f) if cfg.k_f is not None else math.inf
    storage_cap = cfg.storage_cap if cfg.storage_cap is not None else math.inf
    backup, bp, bmean = cfg.backup, cfg.backup_p, cfg.backup_mean
    retry_rng = S["retry"]
    retry_mean = cfg.retry_mean
    patience, rprob = cfg.retag_patience, cfg.retag_prob

    ev = EventQueue()
    n1 = n2 = n_bk = n_orb = 0
    front_busy = False
    front_q: deque[int] = deque()
    overflow: deque[int] = deque()

    # intégrales exactes des fonctions en escalier sur [warmup, horizon]
    w0, w1 = cfg.warmup, cfg.horizon
    A1 = A2 = Abk = Aorb = Abusy = Abusy2 = 0.0
    max_n1 = max_orb = 0
    t_last = 0.0
    tr_t, tr_n1, tr_n2, tr_orb = ([] for _ in range(4))
    deliveries_in_window = 0

    def start_front(i: int, t: float) -> None:
        nonlocal front_busy
        front_busy = True
        t_srv_front[i] = t
        ev.push(t + s_front_l[i], FRONT_DONE, i)

    def enter_front(i: int, t: float) -> None:
        nonlocal n2
        n2 += 1
        t_arr_front[i] = t
        if front_busy:
            front_q.append(i)
        else:
            start_front(i, t)

    def to_front(i: int, t: float, backed: bool) -> None:
        nonlocal n_orb, max_orb
        if n2 < cap2:
            enter_front(i, t)
        elif backed:
            if n_orb >= storage_cap:
                status_l[i] = BLANK
            elif backup == "retry":
                n_orb += 1
                n_retry[i] += 1
                ev.push(t + retry_rng.exponential(retry_mean), RETRY, i)
            else:  # overflow : stockage persistant FIFO réinjecté dès qu'une place se libère
                n_orb += 1
                overflow.append(i)
            if n_orb > max_orb:
                max_orb = n_orb
        else:
            status_l[i] = BLANK  # page blanche

    def deliver(i: int, t: float) -> None:
        nonlocal deliveries_in_window
        status_l[i] = DELIVERED
        t_dep_sys[i] = t
        if w0 <= t < w1:
            deliveries_in_window += 1

    def arrive(i: int, t: float) -> None:
        nonlocal n1, max_n1
        pool = pool_of[cls_l[i]]
        if busy[pool] < servers[pool]:
            busy[pool] += 1
            t_srv_exec[i] = t
            ev.push(t + s_exec_l[i], EXEC_DONE, i)
        elif len(queues[pool]) < k_s:
            queues[pool].push(i, t)
        else:
            status_l[i] = REFUSED  # message d'erreur : tag refusé
            return
        n1 += 1
        if n1 > max_n1 and t >= w0:
            max_n1 = n1
        if patience is not None and not is_retag[i]:
            ev.push(t_push_l[i] + patience, PATIENCE, i)

    ia = 0
    INF = math.inf
    while True:
        t_a = t_entry_l[entry_order[ia]] if ia < n0 else INF
        t_e = ev.next_time()
        if t_a == INF and t_e == INF:
            break
        t = t_a if t_a <= t_e else t_e
        # ---- intégration de N(t) sur la fenêtre d'observation
        if t > t_last:
            a, b = (t_last if t_last > w0 else w0), (t if t < w1 else w1)
            if b > a:
                dt = b - a
                A1 += n1 * dt
                A2 += n2 * dt
                Abk += n_bk * dt
                Aorb += n_orb * dt
                Abusy += sum(busy) * dt
                Abusy2 += front_busy * dt
            t_last = t
        if trace:
            tr_t.append(t); tr_n1.append(n1); tr_n2.append(n2); tr_orb.append(n_orb)

        if t_a <= t_e:
            i = int(entry_order[ia])
            ia += 1
            if status_l[i] != GATE_REFUSED:
                arrive(i, t)
            continue

        t, _, kind, i = ev.pop()
        if kind == EXEC_DONE:
            pool = pool_of[cls_l[i]]
            busy[pool] -= 1
            n1 -= 1
            t_dep_exec[i] = t
            q = queues[pool]
            if len(q):
                j = q.pop(t)
                busy[pool] += 1
                t_srv_exec[j] = t
                ev.push(t + s_exec_l[j], EXEC_DONE, j)
            if not has_front:
                deliver(i, t)
            else:
                backed = backup is not None and coin_l[i] < bp
                backed_l[i] = backed
                if backed and bmean > 0:
                    n_bk += 1
                    ev.push(t + bkt_l[i], BACKUP_DONE, i)
                else:
                    to_front(i, t, backed)
        elif kind == FRONT_DONE:
            n2 -= 1
            deliver(i, t)
            if front_q:
                start_front(front_q.popleft(), t)
            else:
                front_busy = False
            if overflow and n2 < cap2:
                n_orb -= 1
                enter_front(overflow.popleft(), t)
        elif kind == BACKUP_DONE:
            n_bk -= 1
            to_front(i, t, True)
        elif kind == RETRY:
            n_orb -= 1
            to_front(i, t, True)
        elif kind == PATIENCE:
            if status_l[i] == PENDING and rcoin_l[i] < rprob:
                # re-tag : nouvel agent identique (même population), nouvelles durées
                p = cls_l[i]
                j = len(t_push_l)
                t_push_l.append(t); t_entry_l.append(t); cls_l.append(p)
                s_exec_l.append(float(service_draw(S[f"exec_{p}"], 1.0 / cfg.populations[p].mu_s, 1,
                                                   cfg.service_dist, cfg.service_cv)[0]))
                s_front_l.append(float(S[f"front_{p}"].exponential(1.0 / cfg.mu_f)) if cfg.mu_f else 0.0)
                coin_l.append(float(S[f"backup_coin_{p}"].random()))
                bkt_l.append(float(S[f"backup_time_{p}"].exponential(bmean)) if bmean > 0 else 0.0)
                rcoin_l.append(1.0)
                status_l.append(PENDING)
                for lst in (t_srv_exec, t_dep_exec, t_arr_front, t_srv_front, t_dep_sys):
                    lst.append(nan)
                n_retry.append(0); backed_l.append(False); is_retag.append(True)
                arrive(j, t)

    window = w1 - w0
    tops = {
        "population": np.array(cls_l), "t_arval_queue": np.array(t_push_l),
        "t_arval_queue_exec": np.array(t_entry_l), "t_arval_srv_exec": np.array(t_srv_exec),
        "t_depart_exec": np.array(t_dep_exec), "t_arval_queue_front": np.array(t_arr_front),
        "t_arval_srv_front": np.array(t_srv_front), "t_depart_sys": np.array(t_dep_sys),
        "status": np.array(status_l), "n_retry": np.array(n_retry), "backed": np.array(backed_l),
        "is_retag": np.array(is_retag), "s_exec": np.array(s_exec_l),
    }
    from ..metrics import replication_metrics
    integrals = dict(N1=A1 / window, N2=A2 / window, Nbk=Abk / window, Norb=Aorb / window,
                     U1=Abusy / (window * K_tot), U2=Abusy2 / window, max_N1=max_n1, max_orb=max_orb,
                     throughput=deliveries_in_window / window)
    m = replication_metrics(tops, cfg, integrals)
    out = {"metrics": m}
    if trace:
        out["trace"] = {"t": np.array(tr_t), "N1": np.array(tr_n1), "N2": np.array(tr_n2), "Norb": np.array(tr_orb)}
    if agents:
        import pandas as pd
        df = pd.DataFrame(tops)
        df["t_sojourn"] = df["t_depart_sys"] - df["t_arval_queue"]
        df["t_waiting"] = df["t_arval_srv_exec"] - df["t_arval_queue"]
        df["blocked"] = df["status"] == REFUSED
        out["agents"] = df
    return out
