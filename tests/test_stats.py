"""Outils statistiques : exemples numériques du CM et du TD3."""
import numpy as np
import pytest
from scipy import stats as sps

from moulinette import stats as st


def test_ci_student():
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    c = st.ci_mean(x)
    assert c.mean == 3.0
    assert c.half == pytest.approx(2.776 * np.std(x, ddof=1) / np.sqrt(5), rel=1e-3)


def test_welch_td3_hopital():
    """TD3 Q1-2 : A (15,0 ; S=3,0) vs B (13,8 ; S=4,0), B=100 réplications."""
    rng = np.random.default_rng(0)
    a = rng.normal(0, 1, 100); a = (a - a.mean()) / a.std(ddof=1) * 3 + 15
    b = rng.normal(0, 1, 100); b = (b - b.mean()) / b.std(ddof=1) * 4 + 13.8
    w = st.welch(a, b)
    assert w["diff"] == pytest.approx(-1.2)
    assert w["half"] == pytest.approx(sps.t.ppf(0.975, w["nu"]) * 0.5, rel=1e-6)
    assert w["significant"]
    assert st.cohen_d(a, b) == pytest.approx(-1.2 / np.sqrt(12.5))


def test_paired_plus_precis_que_welch_avec_crn():
    rng = np.random.default_rng(1)
    common = rng.normal(10, 3, 50)
    x, y = common + rng.normal(0, 0.3, 50), common + 0.4 + rng.normal(0, 0.3, 50)
    assert st.paired(x, y)["half"] < st.welch(x, y)["half"] / 3
    assert st.paired(x, y)["significant"]


def test_pareto_cm():
    """CM : A(12,80,2.0) B(15,65,2.5) C(10,95,1.2) D(16,90,3.0) -> D dominé par A."""
    X = [[12, 80, 2.0], [15, 65, 2.5], [10, 95, 1.2], [16, 90, 3.0]]
    assert st.pareto_mask(X).tolist() == [True, True, True, False]


def test_score_td3():
    X = [[120, 45, 0.95], [150, 30, 0.80], [110, 50, 0.90], [130, 45, 0.92]]
    s = st.weighted_score(X, [0.5, 0.3, 0.2], maximize=[False, False, True])
    assert s.shape == (4,) and np.argmin(s) in (0, 2)


def test_jain_gini():
    assert st.jain([1, 1, 1]) == pytest.approx(1)
    assert st.gini([2, 2]) == pytest.approx(0)
    assert st.jain([1, 3]) == pytest.approx(16 / 20)
    assert st.gini([1, 3]) == pytest.approx(4 / (2 * 4 * 2))


def test_required_reps():
    assert st.required_reps(s=1.0, eps=0.1) == int(np.ceil((sps.t.ppf(0.975, 29) * 10) ** 2))
