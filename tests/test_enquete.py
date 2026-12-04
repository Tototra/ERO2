"""Le dépouillement de l'enquête parse correctement le format attendu.

Les 3 lignes ci-dessous sont un JEU DE TEST SYNTHÉTIQUE pour vérifier le parseur : ce ne sont pas
des réponses d'enquête et elles ne sont utilisées nulle part ailleurs.
"""
import pandas as pd

from analysis.enquete import analyse, load, minutes, overrides

ROWS = [
    ["2026-12-05 10:00", "ING1", "Ateliers", "4–10", "surtout la dernière heure avant la deadline", "1–5 min", "20 min",
     "5", "15", "re-pousse un tag", "Rarement", "Jamais", "3", "une file prioritaire pour les rendus courts", "4", ""],
    ["2026-12-05 10:01", "PREPA 1ʳᵉ année", "Projets", "2–3", "régulièrement", "5–15 min", "1 h",
     "15", "30", "attends", "Souvent", "Rarement", "4", "un quota de tags fixe connu à l'avance", "5", ""],
    ["2026-12-05 10:02", "ING1", "TP", "> 10", "surtout la veille", "< 1 min", "10 min",
     "5", "15", "re-pousse un tag;attends", "Jamais", "Jamais", "2", "pas de limite mais une attente variable", "3", ""],
]


def test_parse_export_brut(tmp_path):
    p = tmp_path / "reponses.csv"
    pd.DataFrame(ROWS, columns=["Horodateur"] + [f"Question {i}" for i in range(1, 16)]).to_csv(p, index=False)
    df = load(p)
    assert list(df.columns[:3]) == ["q1", "q2", "q3"]
    res = analyse(df)
    assert res["n"] == 3
    assert res["seuil_genant_median_min"] == 5
    assert res["seuil_inacceptable_median_min"] == 15
    assert abs(res["part_re_tag_si_attente"] - 2 / 3) < 1e-12
    assert overrides(res)["ux"]["unacceptable_min"] == 15


def test_minutes():
    assert minutes("1 h") == 60
    assert minutes("5–15 min") == 10
    assert minutes("7,5 min") == 7.5
