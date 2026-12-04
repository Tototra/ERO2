"""Dépouillement de l'enquête de terrain (docs/ENQUETE_TERRAIN.md) -> paramètres du modèle.

Entrée : data/enquete/reponses.csv — export brut du formulaire (Google/Microsoft Forms), anonymisé.
  Colonnes acceptées : soit q1..q15 (préfixes « q1_… »), soit l'export brut dans l'ordre des
  questions (une éventuelle première colonne d'horodatage est ignorée).
Sorties : rapport/tables/enquete_*.md, rapport/figures/enquete_*.png et config/parametres_terrain.yaml
  (surcharge les HYPOTHESES de config/base.yaml : seuils UX, part de re-tag, profil de rush).

Règle du projet : ce script ne fabrique AUCUNE réponse ; sans fichier, il s'arrête.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
CSV = ROOT / "data" / "enquete" / "reponses.csv"
N_Q = 15

DURATION_BINS = {"< 1 min": 0.5, "1–5 min": 3.0, "1-5 min": 3.0, "5–15 min": 10.0, "5-15 min": 10.0,
                 "15–60 min": 37.5, "15-60 min": 37.5, "> 1 h": 90.0}
TAGS_BINS = {"1": 1.0, "2–3": 2.5, "2-3": 2.5, "4–10": 7.0, "4-10": 7.0, "> 10": 15.0}


def load(path: Path = CSV) -> pd.DataFrame:
    df = pd.read_csv(path)
    cols = list(df.columns)
    if all(re.match(r"q\d+", str(c)) for c in cols[:N_Q]):
        df.columns = [re.match(r"(q\d+)", str(c)).group(1) for c in cols]
        return df
    if re.search(r"horodat|timestamp|date", str(cols[0]), re.I):
        df = df.iloc[:, 1:]
    df = df.iloc[:, :N_Q]
    df.columns = [f"q{i + 1}" for i in range(df.shape[1])]
    return df


def minutes(x) -> float:
    if pd.isna(x):
        return np.nan
    s = str(x).strip()
    if s in DURATION_BINS:
        return DURATION_BINS[s]
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(h|min)?", s)
    if not m:
        return np.nan
    v = float(m.group(1).replace(",", "."))
    return v * 60 if m.group(2) == "h" else v


def analyse(df: pd.DataFrame) -> dict:
    out = {"n": int(len(df))}
    out["population"] = df["q1"].value_counts().to_dict()
    tol_g = df["q7"].map(minutes)
    tol_i = df["q8"].map(minutes)
    out["seuil_genant_median_min"] = float(tol_g.median())
    out["seuil_inacceptable_median_min"] = float(tol_i.median())
    out["part_inacceptable_au_dela_15min"] = float((tol_i <= 15).mean())
    out["attente_habituelle_median_min"] = float(df["q5"].map(minutes).median())
    out["tags_par_exercice_moyen"] = float(df["q3"].astype(str).str.strip().map(TAGS_BINS).mean())
    q4 = df["q4"].astype(str).str.lower()
    out["part_derniere_heure"] = float(q4.str.contains("derni").mean())
    out["part_veille"] = float(q4.str.contains("veille").mean())
    q9 = df["q9"].astype(str).str.lower()
    out["part_re_tag_si_attente"] = float(q9.str.contains("re-pouss|repouss|re-tag|retag").mean())
    for q, lab in (("q10", "refus"), ("q11", "page_blanche")):
        out[f"experience_{lab}"] = df[q].value_counts(normalize=True).to_dict()
    out["preference_q13"] = df["q13"].value_counts(normalize=True).to_dict()
    out["retour_partiel_q14_moyen"] = float(pd.to_numeric(df["q14"], errors="coerce").mean())
    return out


def overrides(res: dict) -> dict:
    """Traduction terrain -> paramètres (remplace les HYPOTHESES H14, H15, H2b)."""
    o = {"ux": {}, "behaviour": {}}
    if np.isfinite(res["seuil_genant_median_min"]):
        o["ux"]["annoying_min"] = res["seuil_genant_median_min"]
    if np.isfinite(res["seuil_inacceptable_median_min"]):
        o["ux"]["unacceptable_min"] = res["seuil_inacceptable_median_min"]
    o["behaviour"]["retag_prob"] = res["part_re_tag_si_attente"]
    return o


def main() -> int:
    if not CSV.exists():
        print(f"Aucune réponse : déposer l'export anonymisé dans {CSV.relative_to(ROOT)} "
              "(cf. docs/ENQUETE_TERRAIN.md). Les paramètres restent des HYPOTHESES (config/base.yaml).")
        return 1
    df = load()
    res = analyse(df)
    tables = ROOT / "rapport" / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    flat = {k: v for k, v in res.items() if not isinstance(v, dict)}
    (tables / "enquete_synthese.md").write_text(pd.Series(flat).rename("valeur").to_frame().to_markdown() + "\n")
    for k in ("population", "experience_refus", "experience_page_blanche", "preference_q13"):
        (tables / f"enquete_{k}.md").write_text(pd.Series(res[k]).rename("effectif/part").to_frame().to_markdown() + "\n")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
    for q, lab, c in (("q7", "gênant", "#2a6fdb"), ("q8", "inacceptable", "#e0663a")):
        v = df[q].map(minutes).value_counts().sort_index()
        ax[0].bar(v.index.astype(str) + " " + lab[0], v.values, color=c, label=lab)
    ax[0].set(title=f"Tolérance à l'attente (n = {res['n']})", ylabel="répondants")
    ax[0].legend()
    df["q1"].value_counts().plot.bar(ax=ax[1], color="#2e9e5b", title="Population des répondants")
    fig.tight_layout()
    fig.savefig(ROOT / "rapport" / "figures" / "enquete_tolerance.png", dpi=160)
    with open(ROOT / "config" / "parametres_terrain.yaml", "w") as f:
        yaml.safe_dump({"source": "data/enquete/reponses.csv", "n_repondants": res["n"], "synthese": flat,
                        "overrides": overrides(res)}, f, allow_unicode=True, sort_keys=False)
    print(f"{res['n']} réponses analysées -> config/parametres_terrain.yaml")
    return 0


if __name__ == "__main__":
    sys.exit(main())
