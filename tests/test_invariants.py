"""Invariants du simulateur : conservation, ordre des dates, FIFO, reproductibilité, CRN."""
import numpy as np
import pytest

from moulinette import Config, Population, simulate
from moulinette.models.tandem import BLANK, DELIVERED, GATE_REFUSED, PENDING, REFUSED

FIN = Config(populations=[Population("A", 9.0, 0.5)], k_s=4, k_f=2, horizon=800, warmup=100)


def agents(cfg, seed=3, rep=0):
    return simulate(cfg, seed, rep, agents=True)["agents"]


def test_conservation_et_statut_final():
    df = agents(FIN)
    assert not (df.status == PENDING).any()  # tout agent finit livré / refusé / page blanche
    assert set(df.status.unique()) <= {DELIVERED, REFUSED, BLANK}


def test_ordre_des_dates():
    df = agents(FIN)
    d = df[df.status == DELIVERED]
    cols = ["t_arval_queue", "t_arval_srv_exec", "t_depart_exec", "t_arval_queue_front",
            "t_arval_srv_front", "t_depart_sys"]
    v = d[cols].to_numpy()
    assert np.all(np.diff(v, axis=1) >= -1e-12)
    assert (df.t_sojourn.dropna() >= 0).all()


def test_fifo_station_1():
    df = agents(Config(horizon=500, warmup=0))
    ex = df.sort_values("t_arval_queue")
    assert ex.t_arval_srv_exec.is_monotonic_increasing


def test_reproductibilite():
    a = simulate(FIN, 5, 2)["metrics"]
    b = simulate(FIN, 5, 2)["metrics"]
    assert a == b
    c = simulate(FIN, 5, 3)["metrics"]
    assert a["T_mean"] != c["T_mean"]


def test_crn_memes_arrivees_entre_scenarios():
    a = agents(Config(K=12, horizon=300, warmup=0))
    b = agents(Config(K=20, k_s=3, horizon=300, warmup=0))
    assert np.array_equal(a.t_arval_queue, b.t_arval_queue)
    assert np.array_equal(a.s_exec, b.s_exec)


def test_backup_p0_identique_sans_backup():
    """Back-up aléatoire avec p = 0 : exactement le modèle sans back-up (CRN)."""
    base = simulate(FIN, 1, 0)["metrics"]
    p0 = simulate(Config(**{**FIN.__dict__, "backup": "retry", "backup_p": 0.0}), 1, 0)["metrics"]
    assert base["p_blank"] == p0["p_blank"] and base["T_mean"] == p0["T_mean"]


@pytest.mark.parametrize("mode", ["retry", "overflow"])
def test_backup_systematique_supprime_pages_blanches(mode):
    m = simulate(Config(**{**FIN.__dict__, "backup": mode, "backup_p": 1.0}), 1, 0)["metrics"]
    assert m["p_blank"] == 0.0


def test_barrage_perte_un_tiers_ouvert():
    cfg = Config(populations=[Population("ING", 3, 1.0), Population("PREPA", 0.3, 0.2)], K=10,
                 gate={"pop": 0, "t_b": 30.0, "mode": "loss"}, horizon=6000, warmup=300)
    m = simulate(cfg, 1, 0)["metrics"]
    assert m["p_gate_ING"] == pytest.approx(2 / 3, abs=0.02)
    assert m["p_gate_PREPA"] == 0


def test_barrage_retention_aucun_refus():
    cfg = Config(populations=[Population("ING", 3, 1.0), Population("PREPA", 0.3, 0.2)], K=10,
                 gate={"pop": 0, "t_b": 30.0, "mode": "hold"}, horizon=3000, warmup=300)
    df = agents(cfg)
    assert not (df.status == GATE_REFUSED).any()
    held = df[(df.population == 0) & (df.t_arval_queue_exec > df.t_arval_queue)]
    assert len(held) > 0 and (np.mod(held.t_arval_queue_exec, 45.0).round(9) == 30.0).all()


def test_serveurs_dedies_isolent_les_populations():
    cfg = Config(populations=[Population("ING", 3, 1.0), Population("PREPA", 0.3, 0.2)], K=10,
                 discipline="dedicated", partition=(5, 5), horizon=2000, warmup=200)
    m = simulate(cfg, 1, 0)["metrics"]
    assert np.isfinite(m["T_mean_ING"]) and np.isfinite(m["T_mean_PREPA"])


def test_retag_cree_des_doublons():
    cfg = Config(populations=[Population("A", 7.9, 0.5)], retag_patience=3.0, retag_prob=0.5,
                 horizon=1500, warmup=150)
    m = simulate(cfg, 1, 0)["metrics"]
    assert m["retag_frac"] > 0
